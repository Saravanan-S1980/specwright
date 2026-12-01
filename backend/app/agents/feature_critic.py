"""The feature critic: a second agent that reviews a feature definition.

The problem critic (critic.py) asks "is this problem real?". This one asks two
narrower questions about a finished feature:
- is each user story backed by the evidence it cites?
- is each acceptance criterion testable?

It is the same kind of loop: Claude calls `get_evidence` to read what the stories
cite, then calls `submit_review`. Our code runs the tools and checks the answer.
It reports and never edits: the feature comes back with the review attached and
the PM decides (ADR 0024). The loop pieces (evidence tool, cost budget, step and
tool-call records) are shared with critic.py instead of copied.
"""

import json
from html import escape
from pathlib import Path
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field, ValidationError, computed_field

from app.agents.critic import (
    CostBudget, GetEvidenceInput, Step, ToolCall, run_get_evidence,
)
from app.config import settings
from app.llm import call_with_tools, tool_schema, write_trace
from app.schemas import AcceptanceCriterion, Evidence, UserStory

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
TRACE_PATH = Path("traces/feature_critic.jsonl")


# ---- what Claude may send us ------------------------------------------------

class StoryFinding(BaseModel):
    story: int = Field(ge=1, description="The story's number in the feature, starting at 1")
    supported: bool = Field(description="True only if the items the story cites show this persona wants this, for this reason")
    reason: str = Field(min_length=1, description="One line: what the cited items show or lack")


class CriterionFinding(BaseModel):
    criterion: int = Field(ge=1, description="The criterion's number in the feature, starting at 1")
    testable: bool = Field(description="True if a tester could pass or fail it without asking the writer")
    reason: str = Field(min_length=1, description="One line. If not testable, what is missing")


class ReviewInput(BaseModel):
    summary: str = Field(min_length=1, description="Two sentences: how well backed is the feature, and the main weakness")
    stories: list[StoryFinding]
    criteria: list[CriterionFinding]


TOOL_DESCRIPTIONS = {
    "get_evidence": (
        "Read evidence items by ID: text (cut at 500 characters), source type, file and speaker. "
        "An ID that doesn't exist is reported as missing."),
    "submit_review": "Give your review of the feature. This ends the review, so call it only once.",
}
TOOL_INPUTS: dict[str, type[BaseModel]] = {"get_evidence": GetEvidenceInput, "submit_review": ReviewInput}


def tool_definitions(names: Sequence[str]) -> list[dict[str, Any]]:
    return [{"name": n, "description": TOOL_DESCRIPTIONS[n],
             "input_schema": tool_schema(TOOL_INPUTS[n]), "strict": True} for n in names]


ALL_TOOLS = tool_definitions(["get_evidence", "submit_review"])
REVIEW_ONLY = tool_definitions(["submit_review"])  # offered on the last step


# ---- what we hand back ------------------------------------------------------

Outcome = Literal["review", "step_limit", "cost_cap", "error"]


class FeatureReview(BaseModel):
    """The feature critic's findings for one feature. `steps` is the full trajectory."""

    outcome: Outcome = "step_limit"
    summary: str = ""
    story_findings: list[StoryFinding] = Field(default_factory=list)
    criterion_findings: list[CriterionFinding] = Field(default_factory=list)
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
    def unsupported_stories(self) -> list[int]:
        return [f.story for f in self.story_findings if not f.supported]

    @property
    def untestable_criteria(self) -> list[int]:
        return [f.criterion for f in self.criterion_findings if not f.testable]


# ---- prompt, brief and checks -----------------------------------------------

def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("feature_critic_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.feature_critic_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


def build_brief(title: str, stories: list[UserStory], criteria: list[AcceptanceCriterion], max_steps: int) -> str:
    """The first user message: the feature, numbered, with the IDs each story cites."""
    shown = {
        "title": title,
        "stories": [{"number": n, "story": s.story, "cites": s.evidence_ids} for n, s in enumerate(stories, start=1)],
        "criteria": [{"number": n, "given": c.given, "when": c.when, "then": c.then}
                     for n, c in enumerate(criteria, start=1)],
    }
    return (f"Review this feature. You have {max_steps} steps. Step {max_steps} may only call submit_review.\n\n"
            f"<feature>\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</feature>")


def check_review(args: ReviewInput, stories: list[UserStory], n_criteria: int, seen: set[str]) -> FeatureReview | str:
    """Check a review in code. Returns a FeatureReview, or a message telling Claude what to fix.

    Code checks what has one right answer: every story and criterion is covered
    exactly once, and a story is only called supported if every item it cites was
    read in this review.
    """
    story_numbers = [f.story for f in args.stories]
    if sorted(story_numbers) != list(range(1, len(stories) + 1)):
        return f"`stories` must hold exactly one entry for each of the {len(stories)} stories, numbered 1 to {len(stories)}."
    criterion_numbers = [f.criterion for f in args.criteria]
    if sorted(criterion_numbers) != list(range(1, n_criteria + 1)):
        return f"`criteria` must hold exactly one entry for each of the {n_criteria} criteria, numbered 1 to {n_criteria}."
    for f in args.stories:
        unread = [i for i in stories[f.story - 1].evidence_ids if i not in seen]
        if f.supported and unread:
            return (f"Story {f.story} is marked supported, but you haven't read: {', '.join(unread)}. "
                    "Read them with get_evidence first, or mark the story unsupported.")
    return FeatureReview(
        outcome="review", summary=args.summary,
        story_findings=sorted(args.stories, key=lambda f: f.story),
        criterion_findings=sorted(args.criteria, key=lambda f: f.criterion),
    )


def _run_tool(call: Any, evidence_by_id: dict[str, Evidence], stories: list[UserStory], n_criteria: int,
              seen: set[str], allowed: set[str]) -> tuple[str, bool, FeatureReview | None]:
    """Run one tool call. Returns (text for Claude, is_error, the review if this call ended it)."""
    name = call.name
    if name not in allowed:
        return f"The tool {name!r} isn't available now. Available: {sorted(allowed)}.", True, None
    try:
        args = TOOL_INPUTS[name].model_validate(call.input)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Invalid input for {name}: {problems}", True, None
    if isinstance(args, GetEvidenceInput):
        return run_get_evidence(args, evidence_by_id, seen), False, None
    result = check_review(args, stories, n_criteria, seen)
    if isinstance(result, str):
        return result, True, None
    return "Review recorded.", False, result


# ---- the loop ---------------------------------------------------------------

def review_feature(
    title: str, stories: list[UserStory], criteria: list[AcceptanceCriterion],
    evidence_by_id: dict[str, Evidence], budget: CostBudget, *,
    model: str | None = None, prompt_version: str | None = None,
    max_steps: int | None = None, effort: str | None = None, label: str = "",
) -> FeatureReview:
    """Run the review loop for one feature. A failure never raises: it comes back as outcome "error"."""
    model = model or settings.model_deep
    max_steps = max_steps or settings.critic_max_steps
    effort = effort or settings.critic_effort
    system = load_prompt(prompt_version)
    messages: list[dict[str, Any]] = [{"role": "user", "content": build_brief(title, stories, criteria, max_steps)}]
    review = FeatureReview()
    seen: set[str] = set()  # IDs a tool result has shown Claude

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
        done: FeatureReview | None = None
        for call in turn.tool_calls:
            output, is_error, done = _run_tool(call, evidence_by_id, stories, len(criteria), seen, allowed)
            step.tool_calls.append(ToolCall(tool=call.name, input=dict(call.input), output=output,
                                            output_chars=len(output), error=is_error))
            if done:
                break
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": output, "is_error": is_error})
        write_trace({
            "feature": label, "step": step.number,
            "tool_calls": [{"tool": c.tool, "input": c.input, "output_chars": c.output_chars, "error": c.error}
                           for c in step.tool_calls],
            "input_tokens": step.input_tokens, "output_tokens": step.output_tokens,
            "cost_usd": step.cost_usd, "latency_ms": step.latency_ms,
        }, path=TRACE_PATH)

        if done:
            # Keep the steps we already recorded, and take the findings from the checked review.
            done.steps = review.steps
            return done
        if not turn.tool_calls:
            reminder = "You didn't call a tool. Call a tool now. The review ends when you call submit_review."
        else:
            reminder = f"Step {step_no} of {max_steps} used."
            if step_no == max_steps - 1:
                reminder += " Your next step is your last: you may only call submit_review."
        results.append({"type": "text", "text": reminder})
        messages.append({"role": "user", "content": results})
    return review  # no review submitted: outcome stays step_limit (or cost_cap, error)
