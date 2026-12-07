"""The critic: Specwright's first agent. It reviews one problem at a time.

Everything before this was one call: send text, get an answer. An agent is a
loop. Claude looks at the problem, chooses a tool, our code runs it and hands
back the result, and Claude chooses again. It stops when it calls `verdict`
(or when we run out of steps or money). Claude decides what to look at; our
code decides what is allowed and does everything that must be exact.

    brief -> Claude picks tools -> we run them -> results -> Claude picks tools ...
                                                        \\-> verdict (loop ends)

Four guardrails keep the loop honest (ADR 0023):
- A step limit. On the last step only `verdict` is offered, so Claude has to answer.
- A cost cap per run, checked before every model call.
- Verdict rules checked in code: Claude must have searched, and may only vouch
  for evidence IDs a tool has shown it. It can't approve what it never read.
- A trace line per step, and the whole trajectory kept on the result, so a human
  can read why the critic decided what it decided.

Tool results contain uploaded text, so they are escaped and wrapped in tags and
the prompt says the contents are data, never instructions.
"""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from enum import Enum
from html import escape
from pathlib import Path
from typing import Any, Callable, Literal, Sequence

from pydantic import BaseModel, Field, ValidationError, computed_field

from app.config import settings
from app.llm import call_with_tools, tool_schema, write_trace
from app.retrieval.index import Hit
from app.schemas import Evidence, Problem, Severity
from app.stages.synthesize import SEVERITY_RANK

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
# One JSON line per step: the tool calls, how big each answer was, tokens and cost.
# Gitignored with the rest of traces/.
CRITIC_TRACE_PATH = Path("traces/critic.jsonl")

MAX_ITEM_CHARS = 500  # an evidence item longer than this is cut in tool results, to keep steps cheap
MAX_GET_IDS = 40
MAX_SEARCH_K = 10

# search(query, k) -> hits. The API passes the project's search index; evals pass their own.
Searcher = Callable[[str, int], Sequence[Hit]]


# ---- what Claude may send us ------------------------------------------------

class Decision(str, Enum):
    keep = "keep"
    merge_with = "merge_with"
    split = "split"
    downgrade_severity = "downgrade_severity"
    drop = "drop"


class SearchEvidenceInput(BaseModel):
    query: str = Field(min_length=1, description="A question or keywords, e.g. 'confirmation arrived after the deadline'")
    k: int = Field(default=5, ge=1, le=MAX_SEARCH_K, description="How many items to return (1 to 10)")


class GetEvidenceInput(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=MAX_GET_IDS,
                           description="Evidence IDs to read, e.g. ['T-008', 'M03-T004']")


class VerdictInput(BaseModel):
    decision: Decision
    reason: str = Field(min_length=1, description="Two to four sentences: what you checked and what it showed")
    evidence_ids: list[str] = Field(
        description="The evidence IDs you checked that really support this problem, "
                    "plus any supporting items you found that it missed. Empty only for drop."
    )
    merge_target: int | None = Field(
        default=None, description="Only for merge_with: the number of the problem this one duplicates")
    new_severity: Severity | None = Field(
        default=None, description="Only for downgrade_severity: a level LOWER than the current one")


TOOL_DESCRIPTIONS = {
    "search_evidence": (
        "Search all the project's evidence for items that match a question. Returns the best "
        "matches first, each with its ID, source and a relevance score. Use it to find counter-evidence, "
        "corroboration from other sources, and items the problem should have cited."),
    "get_evidence": (
        "Read evidence items by ID: full text (cut at 500 characters), source type, file and speaker. "
        "An ID that doesn't exist is reported as missing."),
    "verdict": (
        "Give your final decision on this problem. This ends the review, so call it only once."),
}
TOOL_INPUTS: dict[str, type[BaseModel]] = {
    "search_evidence": SearchEvidenceInput,
    "get_evidence": GetEvidenceInput,
    "verdict": VerdictInput,
}


def tool_definitions(names: Sequence[str]) -> list[dict[str, Any]]:
    """Tool descriptions in the shape the API wants. `strict` makes the API check the arguments."""
    return [{"name": n, "description": TOOL_DESCRIPTIONS[n],
             "input_schema": tool_schema(TOOL_INPUTS[n]), "strict": True} for n in names]


ALL_TOOLS = tool_definitions(["search_evidence", "get_evidence", "verdict"])
VERDICT_ONLY = tool_definitions(["verdict"])  # offered on the last step


# ---- what we hand back (the trajectory) ------------------------------------

class ToolCall(BaseModel):
    tool: str
    input: dict[str, Any]
    output: str  # the full text Claude was shown
    output_chars: int
    error: bool = False


class Step(BaseModel):
    """One model turn: what Claude said, the tools it called, what that cost."""

    number: int
    text: str  # anything Claude wrote before calling tools
    tool_calls: list[ToolCall] = Field(default_factory=list)
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: int


class Verdict(BaseModel):
    decision: Decision
    reason: str
    evidence_ids: list[str]  # only IDs a tool result showed Claude during this review
    merge_target: int | None = None
    new_severity: Severity | None = None


Outcome = Literal["verdict", "step_limit", "cost_cap", "error"]


class Critique(BaseModel):
    """The critic's review of one problem. `steps` is the full trajectory."""

    problem_number: int  # 1-based position in the list the critic was given
    problem_title: str
    original_evidence_ids: list[str]
    # "verdict": Claude called verdict. "step_limit": it never did. "cost_cap": the run ran out
    # of budget first. "error": the API failed. Without a verdict the problem stays as it was.
    outcome: Outcome = "step_limit"
    verdict: Verdict | None = None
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
    def evidence_removed(self) -> list[str]:
        """Cited IDs the critic did not vouch for."""
        kept = set(self.verdict.evidence_ids) if self.verdict else set()
        return [i for i in self.original_evidence_ids if i not in kept]

    @property
    def evidence_added(self) -> list[str]:
        """IDs the critic found that the problem hadn't cited."""
        cited = set(self.original_evidence_ids)
        return [i for i in (self.verdict.evidence_ids if self.verdict else []) if i not in cited]


# ---- prompt and budget -----------------------------------------------------

def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("critic_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.critic_prompt
    # Only names that match a file we ship are allowed, so a caller can't ask for "../../x".
    if version not in available_prompts():
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


class CostBudget:
    """A spending limit shared by every problem in one run.

    Problems are reviewed in parallel, so adding and checking go through a lock.
    The check happens before a call, so the last call can push the total past
    the cap (by one step per worker at most).
    """

    def __init__(self, cap_usd: float):
        self.cap_usd = cap_usd
        self.spent_usd = 0.0
        self._lock = threading.Lock()

    def add(self, usd: float) -> None:
        with self._lock:
            self.spent_usd += usd

    def exhausted(self) -> bool:
        with self._lock:
            return self.spent_usd >= self.cap_usd


# ---- the tools: plain code that Claude calls --------------------------------

def _evidence_block(item: Evidence, score: float | None = None) -> str:
    """One evidence item as a tagged block. Every value is escaped.

    Why escape? An item could contain "</evidence>" followed by fake instructions.
    Escaping turns < and > into &lt; and &gt; so uploaded text can't close our tag.
    """
    attrs = f'id="{escape(item.id, quote=True)}" type="{item.source_type.value}"'
    for key in ("source", "speaker"):
        value = item.metadata.get(key)
        if value:
            attrs += f' {key}="{escape(value, quote=True)}"'
    if score is not None:
        attrs += f' score="{score:.2f}"'
    text = item.text if len(item.text) <= MAX_ITEM_CHARS else item.text[:MAX_ITEM_CHARS] + " [cut]"
    if item.title:
        text = f"Subject: {item.title}\n{text}"
    return f"<evidence {attrs}>\n{escape(text, quote=False)}\n</evidence>"


def run_search_evidence(args: SearchEvidenceInput, search: Searcher, seen: set[str] | None = None) -> str:
    """Search, and add the IDs of what came back to `seen` (the loop uses that to check verdicts)."""
    hits = search(args.query, args.k)
    if seen is not None:
        seen.update(h.evidence.id for h in hits)
    if not hits:
        return "No matching evidence."
    header = f"{len(hits)} best matches, most relevant first (score is 0 to 1, compare within this list):"
    return header + "\n\n" + "\n\n".join(_evidence_block(h.evidence, h.score) for h in hits)


def run_get_evidence(args: GetEvidenceInput, evidence_by_id: dict[str, Evidence],
                     seen: set[str] | None = None) -> str:
    blocks = []
    for item_id in dict.fromkeys(args.ids):  # drops repeats, keeps order
        item = evidence_by_id.get(item_id)
        if item is None:
            # The only place a made-up citation shows up, so say it plainly.
            blocks.append(f'<missing id="{escape(item_id, quote=True)}">No evidence item has this ID. '
                          "It does not exist, so it cannot support anything.</missing>")
        else:
            blocks.append(_evidence_block(item))
            if seen is not None:
                seen.add(item_id)
    return "\n\n".join(blocks)


def build_verdict(args: VerdictInput, problem: Problem, number: int, total: int,
                  searched: bool, seen: set[str]) -> Verdict | str:
    """Check a verdict in code. Returns the Verdict, or a message telling Claude what to fix.

    The model supplies judgment. Code checks everything that has one right answer:
    - a search happened (the critic must look for counter-evidence and missed evidence),
    - every ID it vouches for was shown to it by a tool, so it can't vouch for what it
      never read, and a made-up ID can never reach the result (ADR 0004 applies here too),
    - a merge target exists, and a downgrade really goes down.
    """
    d = args.decision
    if not searched:
        return ("Search before you give a verdict: call search_evidence at least once, for "
                "counter-evidence and for evidence this problem missed.")
    ids = list(dict.fromkeys(args.evidence_ids))
    unseen = [i for i in ids if i not in seen]
    if unseen:
        return (f"evidence_ids names IDs that no tool result has shown you: {', '.join(unseen)}. "
                "Read them with get_evidence first, or leave them out. An ID that get_evidence "
                "reported as missing can never support a problem.")
    if d is Decision.merge_with:
        if args.merge_target is None or not 1 <= args.merge_target <= total or args.merge_target == number:
            return (f"merge_with needs merge_target: the number (1 to {total}) of ANOTHER problem "
                    f"in the list. This is problem {number}.")
    if d is Decision.downgrade_severity:
        if args.new_severity is None or SEVERITY_RANK[args.new_severity] >= SEVERITY_RANK[problem.severity]:
            return (f"downgrade_severity needs new_severity LOWER than the current "
                    f"'{problem.severity.value}'. Use keep if the severity is right.")
    if d is not Decision.drop and not ids:
        return f"{d.value} needs at least one supporting ID in evidence_ids. Only drop may have none."
    return Verdict(
        decision=d, reason=args.reason, evidence_ids=ids,
        merge_target=args.merge_target if d is Decision.merge_with else None,
        new_severity=args.new_severity if d is Decision.downgrade_severity else None,
    )


# ---- the brief Claude starts from -----------------------------------------

def build_brief(problem: Problem, number: int, problems: list[Problem], max_steps: int) -> str:
    """The first user message: the problem under review, and the other problems for duplicate checks.

    Overlap counts are computed in code. Counting shared IDs is exact work, so
    Claude doesn't have to do it from memory.
    """
    shown = {
        "title": problem.title, "description": problem.description, "persona": problem.persona,
        "severity": problem.severity.value, "kind": problem.kind.value if problem.kind else None,
        "evidence_ids": problem.evidence_ids,
        "variants": [{"title": v.title, "evidence_ids": v.evidence_ids} for v in problem.variants],
    }
    mine = set(problem.evidence_ids)
    others = []
    for i, other in enumerate(problems, start=1):
        if i == number:
            continue
        shared = len(mine & set(other.evidence_ids))
        others.append(f'- #{i} "{escape(other.title, quote=False)}" ({other.severity.value}, '
                      f"{len(other.evidence_ids)} items, shares {shared} with this problem)")
    return (
        f"Review problem #{number} of {len(problems)}. You have {max_steps} steps. "
        f"Step {max_steps} may only call verdict.\n\n"
        f'<problem number="{number}">\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</problem>\n\n'
        "The other problems in the list:\n" + ("\n".join(others) or "(none)")
    )


# ---- the loop --------------------------------------------------------------

class _Review:
    """What one review has done so far. The verdict rules need it."""

    def __init__(self, problem: Problem, number: int, total: int):
        self.problem, self.number, self.total = problem, number, total
        self.searched = False
        self.seen: set[str] = set()  # IDs a tool result has shown Claude


def _run_tool(call: Any, evidence_by_id: dict[str, Evidence], search: Searcher,
              state: _Review, allowed: set[str]) -> tuple[str, bool, Verdict | None]:
    """Run one tool call. Returns (text for Claude, is_error, verdict if this call ended the review)."""
    name = call.name
    if name not in allowed:
        return f"The tool {name!r} isn't available now. Available: {sorted(allowed)}.", True, None
    try:
        args = TOOL_INPUTS[name].model_validate(call.input)
    except ValidationError as exc:
        # Show Claude what was wrong so it can fix the call, like the retry in call_structured.
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Invalid input for {name}: {problems}", True, None
    try:
        if isinstance(args, SearchEvidenceInput):
            text = run_search_evidence(args, search, state.seen)
            state.searched = True  # set only after the search worked
            return text, False, None
        if isinstance(args, GetEvidenceInput):
            return run_get_evidence(args, evidence_by_id, state.seen), False, None
        result = build_verdict(args, state.problem, state.number, state.total, state.searched, state.seen)
    except Exception as exc:  # search backend down, say. Tell Claude and let it decide.
        return f"{name} failed ({type(exc).__name__}: {exc}). Work with what you have.", True, None
    if isinstance(result, str):
        return result, True, None
    return "Verdict recorded.", False, result


def critique_problem(
    problem: Problem, number: int, problems: list[Problem],
    evidence_by_id: dict[str, Evidence], search: Searcher, budget: CostBudget, *,
    model: str | None = None, prompt_version: str | None = None,
    max_steps: int | None = None, effort: str | None = None,
) -> Critique:
    """Run the tool loop for one problem and return the critique, trajectory included.

    A failure here never raises: it comes back as outcome "error" with the
    message, so one bad problem doesn't lose the other twelve.
    """
    model = model or settings.model_deep
    max_steps = max_steps or settings.critic_max_steps
    effort = effort or settings.critic_effort
    system = load_prompt(prompt_version)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": build_brief(problem, number, problems, max_steps)}
    ]
    critique = Critique(problem_number=number, problem_title=problem.title,
                        original_evidence_ids=list(problem.evidence_ids))
    state = _Review(problem, number, len(problems))

    for step_no in range(1, max_steps + 1):
        if budget.exhausted():
            critique.outcome = "cost_cap"
            break
        last = step_no == max_steps
        # On the last step Claude can only call verdict. We can't force a tool (Opus 5.5
        # rejects forced tool_choice), but offering only one tool comes to the same thing.
        tools = VERDICT_ONLY if last else ALL_TOOLS
        allowed = {t["name"] for t in tools}
        try:
            turn = call_with_tools(model, system, messages, tools, effort=effort)
        except Exception as exc:  # network, rate limit, bad request
            critique.outcome, critique.error = "error", f"{type(exc).__name__}: {exc}"
            break
        cost = turn.cost(model)
        budget.add(cost)
        step = Step(number=step_no, text=turn.text, input_tokens=turn.input_tokens,
                    output_tokens=turn.output_tokens, cost_usd=round(cost, 6), latency_ms=turn.latency_ms)
        critique.steps.append(step)
        # The assistant turn goes into the history exactly as it came back (thinking blocks included).
        messages.append({"role": "assistant", "content": turn.content})

        results: list[dict[str, Any]] = []
        verdict: Verdict | None = None
        for call in turn.tool_calls:
            output, is_error, verdict = _run_tool(call, evidence_by_id, search, state, allowed)
            step.tool_calls.append(ToolCall(tool=call.name, input=dict(call.input), output=output,
                                            output_chars=len(output), error=is_error))
            if verdict:
                break  # the review is over, nothing left to answer
            # Every tool_use needs a matching tool_result, and all of a turn's results go
            # back in one message.
            results.append({"type": "tool_result", "tool_use_id": call.id,
                            "content": output, "is_error": is_error})
        _log_step(critique, step)

        if verdict:
            critique.verdict, critique.outcome = verdict, "verdict"
            break
        if not turn.tool_calls:
            reminder = "You didn't call a tool. Call a tool now. The review ends when you call verdict."
        else:
            reminder = f"Step {step_no} of {max_steps} used."
            if step_no == max_steps - 1:
                reminder += " Your next step is your last: you may only call verdict."
        results.append({"type": "text", "text": reminder})
        messages.append({"role": "user", "content": results})
    # Falling out of the loop with no verdict leaves outcome "step_limit".
    return critique


def _log_step(critique: Critique, step: Step) -> None:
    write_trace({
        "problem_number": critique.problem_number,
        "problem_title": critique.problem_title,
        "step": step.number,
        "tool_calls": [{"tool": c.tool, "input": c.input, "output_chars": c.output_chars, "error": c.error}
                       for c in step.tool_calls],
        "input_tokens": step.input_tokens,
        "output_tokens": step.output_tokens,
        "cost_usd": step.cost_usd,
        "latency_ms": step.latency_ms,
    }, path=CRITIC_TRACE_PATH)


def critique_problems(
    problems: list[Problem], evidence: list[Evidence], search: Searcher, *,
    model: str | None = None, prompt_version: str | None = None, max_steps: int | None = None,
    max_cost_usd: float | None = None, workers: int | None = None, effort: str | None = None,
    only: set[int] | None = None,
) -> list[Critique]:
    """Review problems (all of them, or just those numbered in `only`), in parallel.

    Every problem sees the full list for duplicate checks, even when `only` narrows
    what gets reviewed. One shared budget covers the run: once it is spent, the
    problems still waiting come back as "cost_cap" without a model call.
    """
    evidence_by_id = {e.id: e for e in evidence}
    budget = CostBudget(settings.critic_max_cost_usd if max_cost_usd is None else max_cost_usd)
    wanted = [(i, p) for i, p in enumerate(problems, start=1) if only is None or i in only]

    def review(item: tuple[int, Problem]) -> Critique:
        number, problem = item
        return critique_problem(problem, number, problems, evidence_by_id, search, budget, model=model,
                                prompt_version=prompt_version, max_steps=max_steps, effort=effort)

    n_workers = max(1, workers or settings.critic_workers)
    if n_workers == 1:
        return [review(item) for item in wanted]
    with ThreadPoolExecutor(max_workers=n_workers) as pool:
        return list(pool.map(review, wanted))  # map keeps the input order


# ---- reading a trajectory ----------------------------------------------------

def render_trajectory(critique: Critique, output_chars: int = 0) -> str:
    """A critique as readable markdown: each step's tools, then the verdict.

    `output_chars` > 0 also shows that much of each tool result.
    """
    c = critique
    lines = [f"### Problem {c.problem_number}: {c.problem_title}", "",
             f"Outcome: **{c.outcome}**"
             + (f" ({c.verdict.decision.value})" if c.verdict else "")
             + f", {c.steps_used} step(s), ${c.cost_usd:.4f}"]
    if c.error:
        lines.append(f"Error: {c.error}")
    for s in c.steps:
        lines += ["", f"**Step {s.number}** ({s.input_tokens:,} tokens in, {s.output_tokens:,} out, "
                      f"${s.cost_usd:.4f}, {s.latency_ms / 1000:.1f}s)"]
        if s.text:
            lines.append(f"> {s.text}")
        for t in s.tool_calls:
            shown = {k: (f"{len(v)} ids" if isinstance(v, list) and len(v) > 4 else v) for k, v in t.input.items()
                     if k != "reason"}
            lines.append(f"- `{t.tool}` {json.dumps(shown, ensure_ascii=False)} gave {t.output_chars:,} characters"
                         + (" (error)" if t.error else ""))
            if output_chars and t.tool != "verdict":
                lines.append("  ```\n  " + t.output[:output_chars].replace("\n", "\n  ") + "\n  ```")
    if c.verdict:
        v = c.verdict
        lines += ["", f"**Verdict: {v.decision.value}**"
                  + (f", merge into #{v.merge_target}" if v.merge_target else "")
                  + (f", new severity {v.new_severity.value}" if v.new_severity else ""),
                  v.reason]
        if c.evidence_removed:
            lines.append(f"- Removed citations: {', '.join(c.evidence_removed)}")
        if c.evidence_added:
            lines.append(f"- Added citations: {', '.join(c.evidence_added)}")
    return "\n".join(lines) + "\n"
