"""The citation checker: a third agent. It reads PRD sentences against the evidence they cite.

The code checks (stages/prd.py) ask questions with one right answer: does the ID exist, is the number
in the item. They can't ask "does this item say what the sentence says?". That needs reading, so an
agent does it. It is the same loop as the problem critic and the feature critic, and it shares their
pieces instead of copying them (ADR 0027):
- the `get_evidence` tool and its input, so uploaded text reaches the model escaped and tagged,
- `CostBudget`, so one PRD run stops spending at the critics' cap,
- `Step` and `ToolCall`, so the trajectory reads the same in a trace,
- the critics' step limit and effort settings.

Claude calls `get_evidence` to read what the sentences cite, then `submit_check` once. Our code checks
the answer: every sentence is covered exactly once, and a sentence can only be called supported if
every item it cites was read. The checker reports and never edits. Unsupported sentences are flagged
on the saved PRD and the PM decides (ADR 0024).

The sentences are split into batches that run in parallel, each batch its own short loop. A batch holds
neighbouring sentences, so they tend to cite the same items and the checker reads each item once.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field, ValidationError, computed_field

from app.agents.critic import CostBudget, GetEvidenceInput, MAX_GET_IDS, Step, ToolCall, run_get_evidence
from app.config import settings
from app.ingest.transcript import question_before
from app.llm import call_with_tools, tool_schema, write_trace
from app.schemas import Evidence
from app.stages.prd import FixRound, Prd, Ref, iter_sentences

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
TRACE_PATH = Path("traces/citation_checker.jsonl")


# ---- what Claude may send us ------------------------------------------------

class SentenceFinding(BaseModel):
    sentence: int = Field(ge=1, description="The sentence's number in the message, starting at 1")
    supported: bool = Field(description="True only if the cited items show what the sentence says")
    reason: str = Field(min_length=1, description="One line: what the cited items show or lack")


class CheckInput(BaseModel):
    findings: list[SentenceFinding]


TOOL_DESCRIPTIONS = {
    "get_evidence": (
        "Read evidence items by ID: text (cut at 500 characters), source type, file and speaker. "
        "An ID that doesn't exist is reported as missing."),
    "submit_check": "Give your findings for every sentence. This ends the check, so call it only once.",
}
TOOL_INPUTS: dict[str, type[BaseModel]] = {"get_evidence": GetEvidenceInput, "submit_check": CheckInput}


def tool_definitions(names: Sequence[str]) -> list[dict[str, Any]]:
    return [{"name": n, "description": TOOL_DESCRIPTIONS[n],
             "input_schema": tool_schema(TOOL_INPUTS[n]), "strict": True} for n in names]


ALL_TOOLS = tool_definitions(["get_evidence", "submit_check"])
CHECK_ONLY = tool_definitions(["submit_check"])  # offered on the last step


# ---- what we hand back ------------------------------------------------------

Outcome = Literal["checked", "step_limit", "cost_cap", "error"]


class CheckedSentence(BaseModel):
    ref: str  # 'summary.2', see stages/prd.py
    section: str
    text: str
    kind: str
    evidence_ids: list[str]
    supported: bool
    reason: str


class BatchRun(BaseModel):
    """One checker loop over a few sentences. `steps` is the trajectory."""

    refs: list[str]
    outcome: Outcome = "step_limit"
    error: str | None = None
    steps: list[Step] = Field(default_factory=list)


class CitationReport(BaseModel):
    """What the checker found across the whole PRD."""

    findings: list[CheckedSentence] = Field(default_factory=list)
    # Cited sentences nobody read: the batch ran out of steps or money, or the API failed.
    unchecked: list[str] = Field(default_factory=list)
    batches: list[BatchRun] = Field(default_factory=list)
    # The fix loop's history (Session 22). `findings` always describes the PRD as saved, after the rounds.
    # Kept here, not in a new column, so PRDs saved before the loop still load.
    rounds: list[FixRound] = Field(default_factory=list)

    @computed_field
    @property
    def cost_usd(self) -> float:
        return round(sum(s.cost_usd for b in self.batches for s in b.steps), 6)

    @property
    def unsupported(self) -> list[CheckedSentence]:
        return [f for f in self.findings if not f.supported]

    @computed_field
    @property
    def supported_share(self) -> float | None:
        """Of the sentences the checker read, the share it found supported. None if it read none."""
        return round(sum(f.supported for f in self.findings) / len(self.findings), 4) if self.findings else None


# ---- prompt, brief and checks -----------------------------------------------

def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("citation_checker_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.citation_checker_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


def cited_sentences(prd: Prd) -> list[Ref]:
    """The sentences worth reading: the model's own, with at least one evidence ID.

    Left out: sentences with no citation (a choice that cites nothing has nothing to check), the
    assumptions code copied from the stories, and the scope, which is the approved feature as it was.
    """
    return [r for r in iter_sentences(prd, with_assumptions=False) if r.sentence.evidence_ids]


def make_batches(refs: list[Ref], size: int, max_ids: int = MAX_GET_IDS) -> list[list[Ref]]:
    """Group neighbouring sentences, at most `size` per batch and at most `max_ids` distinct IDs (one get_evidence call)."""
    batches: list[list[Ref]] = []
    current: list[Ref] = []
    ids: set[str] = set()
    for r in refs:
        new_ids = ids | set(r.sentence.evidence_ids)
        if current and (len(current) >= size or len(new_ids) > max_ids):
            batches.append(current)
            current, new_ids = [], set(r.sentence.evidence_ids)
        current.append(r)
        ids = new_ids
    if current:
        batches.append(current)
    return batches


def build_brief(batch: list[Ref], max_steps: int) -> str:
    """The first user message: the numbered sentences, each with its kind and the IDs it cites."""
    shown = [{"number": n, "kind": r.sentence.kind, "text": r.sentence.text, "cites": r.sentence.evidence_ids}
             for n, r in enumerate(batch, start=1)]
    return (f"Check these sentences. You have {max_steps} steps. Step {max_steps} may only call submit_check.\n\n"
            f"<sentences>\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</sentences>")


def check_findings(args: CheckInput, batch: list[Ref], seen: set[str]) -> list[SentenceFinding] | str:
    """Check the answer in code. Returns the findings, or a message telling Claude what to fix.

    Every sentence is covered exactly once, and a sentence is only called supported if every item
    it cites was read in this check (a made-up or missing ID can never support anything).
    """
    numbers = [f.sentence for f in args.findings]
    if sorted(numbers) != list(range(1, len(batch) + 1)):
        return f"`findings` must hold exactly one entry for each of the {len(batch)} sentences, numbered 1 to {len(batch)}."
    for f in args.findings:
        unread = [i for i in batch[f.sentence - 1].sentence.evidence_ids if i not in seen]
        if f.supported and unread:
            return (f"Sentence {f.sentence} is marked supported, but you haven't read: {', '.join(unread)}. "
                    "Read them with get_evidence first, or mark the sentence unsupported.")
    return sorted(args.findings, key=lambda f: f.sentence)


def read_evidence(args: GetEvidenceInput, evidence_by_id: dict[str, Evidence], seen: set[str]) -> str:
    """`get_evidence`, plus the question before each answer (ADR 0030).

    "About 35 chats this month." is only about a waitlist next to the question before it. So an item that
    answers a question comes back followed by a `<question_before>` block. The checker may treat both as
    read, and a sentence that cites both is judged on both together.
    """
    text = run_get_evidence(args, evidence_by_id, seen)
    asked = set(args.ids)
    extra = []
    for item_id in dict.fromkeys(args.ids):
        item = evidence_by_id.get(item_id)
        q = question_before(item, evidence_by_id) if item else None
        if q is None or q.id in asked:
            continue
        who = q.metadata.get("speaker")
        attrs = f'id="{escape(q.id, quote=True)}" answered_by="{escape(item_id, quote=True)}"' + (f' speaker="{escape(who, quote=True)}"' if who else "")
        extra.append(f"<question_before {attrs}>\n{escape(q.text)}\n</question_before>")
        seen.add(q.id)
        asked.add(q.id)
    return text + ("\n\n" + "\n\n".join(extra) if extra else "")


def _run_tool(call: Any, evidence_by_id: dict[str, Evidence], batch: list[Ref], seen: set[str],
              allowed: set[str]) -> tuple[str, bool, list[SentenceFinding] | None]:
    """Run one tool call. Returns (text for Claude, is_error, the findings if this call ended the check)."""
    name = call.name
    if name not in allowed:
        return f"The tool {name!r} isn't available now. Available: {sorted(allowed)}.", True, None
    try:
        args = TOOL_INPUTS[name].model_validate(call.input)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Invalid input for {name}: {problems}", True, None
    if isinstance(args, GetEvidenceInput):
        return read_evidence(args, evidence_by_id, seen), False, None
    result = check_findings(args, batch, seen)
    if isinstance(result, str):
        return result, True, None
    return "Check recorded.", False, result


# ---- the loop ---------------------------------------------------------------

def check_batch(
    batch: list[Ref], evidence_by_id: dict[str, Evidence], budget: CostBudget, *,
    model: str | None = None, prompt_version: str | None = None,
    max_steps: int | None = None, effort: str | None = None, label: str = "",
) -> tuple[list[CheckedSentence], BatchRun]:
    """Run the loop for one batch. A failure never raises: it comes back as the run's outcome, with no findings."""
    model = model or settings.model_deep
    max_steps = max_steps or settings.critic_max_steps
    effort = effort or settings.critic_effort
    system = load_prompt(prompt_version)
    messages: list[dict[str, Any]] = [{"role": "user", "content": build_brief(batch, max_steps)}]
    run = BatchRun(refs=[r.ref for r in batch])
    seen: set[str] = set()  # IDs a tool result has shown Claude

    for step_no in range(1, max_steps + 1):
        if budget.exhausted():
            run.outcome = "cost_cap"
            break
        # Last step: offer only the answer tool (Opus 5.5 rejects a forced tool_choice, ADR 0003).
        tools = CHECK_ONLY if step_no == max_steps else ALL_TOOLS
        allowed = {t["name"] for t in tools}
        try:
            turn = call_with_tools(model, system, messages, tools, effort=effort)
        except Exception as exc:  # network, rate limit, bad request
            run.outcome, run.error = "error", f"{type(exc).__name__}: {exc}"
            break
        cost = turn.cost(model)
        budget.add(cost)
        step = Step(number=step_no, text=turn.text, input_tokens=turn.input_tokens,
                    output_tokens=turn.output_tokens, cost_usd=round(cost, 6), latency_ms=turn.latency_ms)
        run.steps.append(step)
        messages.append({"role": "assistant", "content": turn.content})

        results: list[dict[str, Any]] = []
        done: list[SentenceFinding] | None = None
        for call in turn.tool_calls:
            output, is_error, done = _run_tool(call, evidence_by_id, batch, seen, allowed)
            step.tool_calls.append(ToolCall(tool=call.name, input=dict(call.input), output=output,
                                            output_chars=len(output), error=is_error))
            if done:
                break
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": output, "is_error": is_error})
        write_trace({
            "batch": label, "step": step.number,
            "tool_calls": [{"tool": c.tool, "input": c.input, "output_chars": c.output_chars, "error": c.error}
                           for c in step.tool_calls],
            "input_tokens": step.input_tokens, "output_tokens": step.output_tokens,
            "cost_usd": step.cost_usd, "latency_ms": step.latency_ms,
        }, path=TRACE_PATH)

        if done:
            run.outcome = "checked"
            return [CheckedSentence(ref=r.ref, section=r.section, text=r.sentence.text, kind=r.sentence.kind,
                                    evidence_ids=r.sentence.evidence_ids, supported=f.supported, reason=f.reason)
                    for r, f in zip(batch, done)], run
        if not turn.tool_calls:
            reminder = "You didn't call a tool. Call a tool now. The check ends when you call submit_check."
        else:
            reminder = f"Step {step_no} of {max_steps} used."
            if step_no == max_steps - 1:
                reminder += " Your next step is your last: you may only call submit_check."
        results.append({"type": "text", "text": reminder})
        messages.append({"role": "user", "content": results})
    return [], run  # no check submitted: outcome stays step_limit (or cost_cap, error)


def check_refs(
    refs: list[Ref], evidence_by_id: dict[str, Evidence], budget: CostBudget | None = None, *,
    model: str | None = None, prompt_version: str | None = None, max_steps: int | None = None,
    effort: str | None = None, workers: int | None = None, batch_size: int | None = None,
) -> CitationReport:
    """Read these sentences (only those) against their evidence. Batches run in parallel and share one budget.

    The fix loop calls this with just the sentences it rewrote (ADR 0028). `check_prd` calls it with all of them.
    """
    budget = budget or CostBudget(settings.critic_max_cost_usd)
    batches = make_batches([r for r in refs if r.sentence.evidence_ids], batch_size or settings.citation_batch_size)

    def run(item: tuple[int, list[Ref]]) -> tuple[list[CheckedSentence], BatchRun]:
        n, batch = item
        return check_batch(batch, evidence_by_id, budget, model=model, prompt_version=prompt_version,
                           max_steps=max_steps, effort=effort, label=f"batch-{n}")

    n_workers = max(1, workers or settings.critic_workers)
    numbered = list(enumerate(batches, start=1))
    if n_workers == 1 or len(numbered) <= 1:
        outcomes = [run(i) for i in numbered]
    else:
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            outcomes = list(pool.map(run, numbered))  # map keeps the input order

    report = CitationReport()
    for findings, batch_run in outcomes:
        report.findings += findings
        report.batches.append(batch_run)
        if batch_run.outcome != "checked":
            report.unchecked += batch_run.refs
    return report


def check_prd(prd: Prd, evidence_by_id: dict[str, Evidence], budget: CostBudget | None = None, **kwargs: Any) -> CitationReport:
    """Read every cited sentence of the PRD against its evidence. Same options as `check_refs`."""
    return check_refs(cited_sentences(prd), evidence_by_id, budget, **kwargs)
