"""The design critic: an agent that reads a feature's acceptance criteria against its flows.

Code can check that a criterion is NAMED where its surface says: by a state or a step, or by a message
template (stages/design.py). It can't check that the design really lets a user satisfy it: that the action
exists, that a component offers it, that the screen shows the number the Then asks for, that the message
names the order within two minutes. That takes reading, so this agent does it.

It reviews `screen` and `message` criteria. A `system` criterion has no screen and no message to read: it is
tested behind the scenes, so it isn't sent here (ADR 0032).

It is the same kind of loop as the feature critic (feature_critic.py) and reuses its pieces
(the cost budget, the step and tool-call records). The brief shows the flows, which are only
screen IDs and actions. To judge, Claude has to call `get_screen` to read what the screens hold, then
call `submit_review`. Our code runs the tools and checks the answer:
- every criterion of the feature is judged exactly once,
- Claude may only call a screen criterion satisfiable if it names the story whose flow does it,
  and has read every screen that flow walks through. It can't vouch for a path it never looked at.
- It may only call a message criterion satisfiable if it names a message template that exists.

It reports and never edits (ADR 0024): a flagged criterion goes back to the PM, who decides.
One review runs per feature, because criteria belong to features here, not to single stories.
The reviews run in parallel and share one cost cap.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field, ValidationError, computed_field

from app.agents.critic import CostBudget, MAX_GET_IDS, Step, ToolCall
from app.config import settings
from app.llm import call_with_tools, tool_schema, write_trace
from app.stages.design import CriterionRef, DesignSpec, Flow, Message, Screen, StoryRef

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
TRACE_PATH = Path("traces/design_critic.jsonl")


# ---- what Claude may send us ------------------------------------------------

class GetScreenInput(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=MAX_GET_IDS, description="Screen IDs to read, e.g. ['SC-1', 'SC-3']")


class CriterionFinding(BaseModel):
    criterion: str = Field(description="The criterion's ID, like FT-4.AC3")
    satisfiable: bool = Field(description="True only if the design lets a user set up the Given, do the When and see the Then")
    via_story: str | None = Field(default=None, description="For a satisfiable screen criterion: the ID of the story whose flow does it")
    via_message: str | None = Field(default=None, description="For a satisfiable message criterion: the ID of the message template that does it")
    reason: str = Field(min_length=1, description="One line, under 30 words: which step or state does it, or what is missing")


class ReviewInput(BaseModel):
    summary: str = Field(min_length=1, description="Two sentences: how well the flows cover the feature, and the main gap")
    criteria: list[CriterionFinding]


TOOL_DESCRIPTIONS = {
    "get_screen": ("Read screens by ID: purpose, persona, states (with what each shows) and components (with their data and actions). "
                   "An ID that doesn't exist is reported as missing."),
    "submit_review": "Give your review of the feature's flows. This ends the review, so call it only once.",
}
TOOL_INPUTS: dict[str, type[BaseModel]] = {"get_screen": GetScreenInput, "submit_review": ReviewInput}


def tool_definitions(names: Sequence[str]) -> list[dict[str, Any]]:
    return [{"name": n, "description": TOOL_DESCRIPTIONS[n],
             "input_schema": tool_schema(TOOL_INPUTS[n]), "strict": True} for n in names]


ALL_TOOLS = tool_definitions(["get_screen", "submit_review"])
REVIEW_ONLY = tool_definitions(["submit_review"])  # offered on the last step


# ---- what we hand back ------------------------------------------------------

Outcome = Literal["review", "step_limit", "cost_cap", "error", "no_flows", "nothing_to_review"]


class Finding(CriterionFinding):
    """A finding with the criterion's words attached, so a reader doesn't have to look it up."""

    text: str = ""


class DesignReview(BaseModel):
    """The critic's findings for one feature. `steps` is the full trajectory."""

    feature_id: str
    outcome: Outcome = "step_limit"
    summary: str = ""
    findings: list[Finding] = Field(default_factory=list)
    # Criteria nobody judged because the review didn't finish (or the feature has no flows at all).
    unreviewed: list[str] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    error: str | None = None

    @computed_field
    @property
    def steps_used(self) -> int:
        return len(self.steps)

    @computed_field
    @property
    def cost_usd(self) -> float:
        return round(sum(s.cost_usd for s in self.steps), 6)

    @property
    def flagged(self) -> list[Finding]:
        return [f for f in self.findings if not f.satisfiable]


class DesignReport(BaseModel):
    """Every feature's review."""

    reviews: list[DesignReview] = Field(default_factory=list)
    # Opus spend on reviews that aren't this report: the first look at the design before the fix loop, and rounds that
    # were thrown away. The loop sets it so the saved cost is what the run really cost, not just the last review.
    other_reviews_cost_usd: float = 0.0

    @computed_field
    @property
    def cost_usd(self) -> float:
        return round(sum(r.cost_usd for r in self.reviews) + self.other_reviews_cost_usd, 6)

    @computed_field
    @property
    def criteria_reviewed(self) -> int:
        return sum(len(r.findings) for r in self.reviews)

    @computed_field
    @property
    def flagged(self) -> list[Finding]:
        """The criteria the critic says no flow lets a user satisfy. These are what a PM reads."""
        return [f for r in self.reviews for f in r.flagged]

    @computed_field
    @property
    def unreviewed(self) -> list[str]:
        return [c for r in self.reviews for c in r.unreviewed]


# ---- prompt, brief and checks -----------------------------------------------

def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("design_critic_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.design_critic_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


def _json(data: object) -> str:
    return escape(json.dumps(data, indent=1, ensure_ascii=False), quote=False)


def _screen_name(spec: DesignSpec, screen_id: str) -> str:
    screen = spec.screen(screen_id)
    return f"{screen_id} {screen.name}" if screen else f"{screen_id} (not a screen)"


def _step_for_brief(spec: DesignSpec, n: int, step) -> dict:
    return {"step": n, "on": _screen_name(spec, step.screen), "action": step.action,
            "lands_on": _screen_name(spec, step.next_screen), "state": step.next_state,
            "tagged_criteria": step.criteria}


def _flow_for_brief(spec: DesignSpec, flow: Flow) -> dict:
    return {
        "story": flow.story_id,
        "steps": [_step_for_brief(spec, n, s) for n, s in enumerate(flow.steps, start=1)],
        "branches": [{"leaves_step": b.at_step, "when": b.condition,
                      "steps": [_step_for_brief(spec, n, s) for n, s in enumerate(b.steps, start=1)]} for b in flow.branches],
    }


def _message_for_brief(m: Message) -> dict:
    return {"id": m.id, "name": m.name, "channel": m.channel, "to": m.recipient, "trigger": m.trigger,
            "timing": m.timing, "text": m.text, "tagged_criteria": m.criteria}


def build_brief(spec: DesignSpec, feature_id: str, stories: list[StoryRef], criteria: list[CriterionRef], max_steps: int) -> str:
    """The first user message: the feature's stories and reviewable criteria, the flows for its stories and every message template."""
    flows = [f for s in stories if (f := spec.flow_for(s.id))]
    feature = {"id": feature_id,
               "stories": [{"id": s.id, "story": s.text} for s in stories],
               "criteria": [{"id": c.id, "surface": c.surface, "given": c.given, "when": c.when, "then": c.then} for c in criteria]}
    return (f"Review this feature's design. You have {max_steps} steps. Step {max_steps} may only call submit_review.\n\n"
            f"<feature>\n{_json(feature)}\n</feature>\n\n"
            f"<flows>\n{_json([_flow_for_brief(spec, f) for f in flows])}\n</flows>\n\n"
            f"<messages>\n{_json([_message_for_brief(m) for m in spec.messages])}\n</messages>")


def run_get_screen(args: GetScreenInput, spec: DesignSpec, seen: set[str]) -> str:
    """What `get_screen` returns. Every value is escaped, because it came from a model reading uploaded files."""
    blocks = []
    for sid in dict.fromkeys(args.ids):
        screen: Screen | None = spec.screen(sid)
        if screen is None:
            blocks.append(f'<missing id="{escape(sid, quote=True)}">No screen has this ID.</missing>')
            continue
        seen.add(sid)
        states = "\n".join(f"- {st.name}: {st.description}" + (f" (covers {', '.join(st.criteria)})" if st.criteria else "")
                           for st in screen.states)
        parts = "\n".join(f"- {c.type} '{c.name}'. Shows: {'; '.join(c.shows) or 'nothing'}. Actions: {'; '.join(c.actions) or 'none'}"
                          + (f". On screen only in: {', '.join(c.shown_in)}" if c.shown_in else "")
                          for c in screen.components)
        body = f"Purpose: {screen.purpose}\nUsed by: {screen.persona}\nStates:\n{states}\nComponents:\n{parts}"
        blocks.append(f'<screen id="{escape(sid, quote=True)}" name="{escape(screen.name, quote=True)}">\n'
                      f"{escape(body, quote=False)}\n</screen>")
    return "\n\n".join(blocks)


def check_review(args: ReviewInput, spec: DesignSpec, feature_id: str, stories: list[StoryRef],
                 criteria: list[CriterionRef], seen: set[str]) -> DesignReview | str:
    """Check a review in code. Returns a DesignReview, or a message telling Claude what to fix.

    Code checks what has one right answer: every criterion is judged exactly once, and a criterion is
    only called satisfiable through a story that has a flow whose screens Claude has read (screen criteria)
    or through a message template that exists (message criteria).
    """
    wanted = [c.id for c in criteria]
    got = [f.criterion for f in args.criteria]
    if sorted(got) != sorted(wanted):
        missing = [c for c in wanted if c not in got]
        extra = [c for c in got if c not in wanted]
        repeated = sorted({c for c in got if got.count(c) > 1})
        bits = ([f"missing: {', '.join(missing)}"] if missing else []) + ([f"not in this feature: {', '.join(extra)}"] if extra else []) \
            + ([f"given twice: {', '.join(repeated)}"] if repeated else [])
        return f"`criteria` must hold exactly one entry for each of the {len(wanted)} criteria ({'; '.join(bits)})."
    own_stories = {s.id for s in stories}
    surface = {c.id: c.surface for c in criteria}
    for f in args.criteria:
        if not f.satisfiable:
            continue
        if surface[f.criterion] == "message":
            if not f.via_message or spec.message(f.via_message) is None:
                return (f"{f.criterion} is a message criterion marked satisfiable, but `via_message` must be the ID of a message template "
                        f"({', '.join(m.id for m in spec.messages) or 'there are none'}). Fix it, or mark the criterion not satisfiable.")
            continue
        if not f.via_story or f.via_story not in own_stories or spec.flow_for(f.via_story) is None:
            return (f"{f.criterion} is marked satisfiable, but `via_story` must be the ID of one of this feature's stories "
                    f"that has a flow ({', '.join(sorted(s for s in own_stories if spec.flow_for(s)))}). Fix it, or mark the criterion not satisfiable.")
        flow = spec.flow_for(f.via_story)
        path = list(dict.fromkeys(i for s in flow.steps for i in (s.screen, s.next_screen)))
        unread = [i for i in path if i not in seen]
        if unread:
            return (f"{f.criterion} is marked satisfiable via {f.via_story}, but you haven't read these screens on its path: "
                    f"{', '.join(unread)}. Read them with get_screen first, or mark the criterion not satisfiable.")
    text = {c.id: c.text for c in criteria}
    by_id = {f.criterion: f for f in args.criteria}
    return DesignReview(
        feature_id=feature_id, outcome="review", summary=args.summary,
        findings=[Finding(**by_id[c].model_dump(), text=text[c]) for c in wanted])


def _run_tool(call: Any, spec: DesignSpec, feature_id: str, stories: list[StoryRef], criteria: list[CriterionRef],
              seen: set[str], allowed: set[str]) -> tuple[str, bool, DesignReview | None]:
    """Run one tool call. Returns (text for Claude, is_error, the review if this call ended it)."""
    name = call.name
    if name not in allowed:
        return f"The tool {name!r} isn't available now. Available: {sorted(allowed)}.", True, None
    try:
        args = TOOL_INPUTS[name].model_validate(call.input)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Invalid input for {name}: {problems}", True, None
    if isinstance(args, GetScreenInput):
        return run_get_screen(args, spec, seen), False, None
    result = check_review(args, spec, feature_id, stories, criteria, seen)
    if isinstance(result, str):
        return result, True, None
    return "Review recorded.", False, result


# ---- the loop ---------------------------------------------------------------

def review_feature_design(
    spec: DesignSpec, feature_id: str, budget: CostBudget, *,
    model: str | None = None, prompt_version: str | None = None,
    max_steps: int | None = None, effort: str | None = None,
) -> DesignReview:
    """Run the review loop for one feature. A failure never raises: it comes back as outcome "error"."""
    stories = [s for s in spec.stories if s.feature_id == feature_id]
    # System criteria are tested behind the scenes: there is no screen and no message to read (ADR 0032).
    criteria = [c for c in spec.criteria if c.feature_id == feature_id and c.surface != "system"]
    review = DesignReview(feature_id=feature_id)
    if not criteria:
        review.outcome = "nothing_to_review"
        return review
    if not any(spec.flow_for(s.id) for s in stories) and not spec.messages:
        # Nothing to read. The code check "stories_have_flows" already says why.
        review.outcome, review.unreviewed = "no_flows", [c.id for c in criteria]
        return review
    model = model or settings.model_deep
    max_steps = max_steps or settings.critic_max_steps
    effort = effort or settings.critic_effort
    system = load_prompt(prompt_version)
    messages: list[dict[str, Any]] = [{"role": "user", "content": build_brief(spec, feature_id, stories, criteria, max_steps)}]
    seen: set[str] = set()  # screen IDs a tool result has shown Claude

    for step_no in range(1, max_steps + 1):
        if budget.exhausted():
            review.outcome = "cost_cap"
            break
        # Last step: offer only the answer tool (a forced tool_choice is rejected by Opus 5.5, ADR 0003).
        tools = REVIEW_ONLY if step_no == max_steps else ALL_TOOLS
        allowed = {t["name"] for t in tools}
        try:
            turn = call_with_tools(model, system, messages, tools, effort=effort)
        except Exception as exc:  # network, rate limit, bad request
            review.outcome, review.error = "error", f"{type(exc).__name__}: {exc}"
            break
        cost = turn.cost(model)
        budget.add(cost)
        step = Step(number=step_no, text=turn.text, input_tokens=turn.input_tokens,
                    output_tokens=turn.output_tokens, cost_usd=round(cost, 6), latency_ms=turn.latency_ms)
        review.steps.append(step)
        messages.append({"role": "assistant", "content": turn.content})

        results: list[dict[str, Any]] = []
        done: DesignReview | None = None
        for call in turn.tool_calls:
            output, is_error, done = _run_tool(call, spec, feature_id, stories, criteria, seen, allowed)
            step.tool_calls.append(ToolCall(tool=call.name, input=dict(call.input), output=output,
                                            output_chars=len(output), error=is_error))
            if done:
                break
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": output, "is_error": is_error})
        write_trace({
            "feature": feature_id, "step": step.number,
            "tool_calls": [{"tool": c.tool, "input": c.input, "output_chars": c.output_chars, "error": c.error}
                           for c in step.tool_calls],
            "input_tokens": step.input_tokens, "output_tokens": step.output_tokens,
            "cost_usd": step.cost_usd, "latency_ms": step.latency_ms,
        }, path=TRACE_PATH)

        if done:
            done.steps = review.steps  # keep the steps we already recorded
            return done
        if not turn.tool_calls:
            reminder = "You didn't call a tool. Call a tool now. The review ends when you call submit_review."
        else:
            reminder = f"Step {step_no} of {max_steps} used."
            if step_no == max_steps - 1:
                reminder += " Your next step is your last: you may only call submit_review."
        results.append({"type": "text", "text": reminder})
        messages.append({"role": "user", "content": results})
    review.unreviewed = [c.id for c in criteria]  # no review submitted: outcome stays step_limit (or cost_cap, error)
    return review


def review_design(spec: DesignSpec, budget: CostBudget | None = None, *, workers: int | None = None, **kwargs: Any) -> DesignReport:
    """Review every feature of the design, in parallel. One shared cost cap, like the other critics."""
    budget = budget or CostBudget(settings.critic_max_cost_usd)
    feature_ids = list(dict.fromkeys(s.feature_id for s in spec.stories))
    n_workers = max(1, workers or settings.critic_workers)
    if n_workers == 1 or len(feature_ids) <= 1:
        reviews = [review_feature_design(spec, f, budget, **kwargs) for f in feature_ids]
    else:
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            reviews = list(pool.map(lambda f: review_feature_design(spec, f, budget, **kwargs), feature_ids))
    return DesignReport(reviews=reviews)
