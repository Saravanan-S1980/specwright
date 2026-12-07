"""The fix loop: send each flagged PRD sentence back to the writer, then read only the new sentences. Session 22, ADR 0028.

    checker flags sentences ──► writer fixes each one ──► code applies the fixes ──► checker reads only the new ones
              ▲                                                                              │
              └──────────────────────── at most two rounds, or until nothing is flagged ◄────┘

The checker reports and never edits (ADR 0024). The writer is the one who changes a sentence, and
code decides what a change may be. The writer can:
- correct a flagged sentence: cite an item that says the clause (the question before an answer counts), or take
  the clause out and send it along as `moved_to_confirm`, which code lists under "Choices to confirm" (ADR 0030),
- turn it into an open question, which takes it out of its section.
No claim is deleted: it stays in the sentence, moves to the choices, or the whole sentence becomes a question.
It can't touch a sentence nobody flagged, can't cite an ID it wasn't shown, and can't turn a fact
into a choice (a choice with no citation is never read by the checker, so that would be a way to
make a flag disappear). A correction code refuses leaves the sentence flagged, with the reason.

If a sentence is still flagged after the last round, there is one more pass (ADR 0037): the writer is told to take
the unsupported clause out and list it under Choices to confirm, and the checker reads the result. A sentence that
still fails (or that the writer didn't answer) moves to the choices whole, when its section can spare it. The text the
checker keeps rejecting is never what the PM gets back, and nothing is deleted.

Every round is written down as a `FixRound` (stages/prd.py) and saved with the PRD version.
Nothing here raises: a writer that fails ends the loop and the PRD keeps its flags.
"""

import json
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from app.agents.citation_checker import CheckedSentence, CitationReport, check_refs
from app.agents.critic import CostBudget
from app.config import settings
from app.llm import StructuredOutputError, call_structured
from app.schemas import Evidence
from app.stages.define import format_items
from app.stages.prd import (
    AppliedCorrection, FixRound, OpenQuestion, Prd, Sentence, iter_sentences, refresh_choice_questions,
)

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
LIST_SECTIONS = ("summary", "problem_statement", "goals", "non_goals", "dependencies", "risks")  # a sentence here can be removed


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("prd_fix_v*.md"))


def load_final_prompt() -> str:
    """The last-pass prompt. Not in `available_prompts`: it isn't a version of the round prompt, it is its own job."""
    return (PROMPT_DIR / f"{settings.prd_fix_final_prompt}.md").read_text(encoding="utf-8")


def load_prompt(version: str | None = None) -> str:
    version = version or settings.prd_fix_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- what the writer may send us --------------------------------------------

class Correction(BaseModel):
    ref: str = Field(description="The flagged sentence's ref, exactly as in <flagged>")
    action: Literal["corrected", "open_question"]
    text: str = Field(min_length=1, description="The corrected sentence, or the question it becomes")
    evidence_ids: list[str] = Field(
        default_factory=list, description="IDs of the items that show the corrected sentence. Empty for an open question")
    moved_to_confirm: list[str] = Field(
        default_factory=list,
        description="One plain sentence for each claim taken out of the original. Empty only if nothing was taken out")


class CorrectionSet(BaseModel):
    corrections: list[Correction]


SHORTER_BY = 0.8  # a rewrite with under 80% of the original's words is "shorter": see apply_corrections


def _words(text: str) -> int:
    return len(text.split())


def build_brief(flagged: list[CheckedSentence], items: list[Evidence]) -> str:
    """The user message: each flagged sentence with the checker's reason, then the evidence the writer may cite."""
    shown = [{"ref": f.ref, "kind": f.kind, "text": f.text, "cites": f.evidence_ids, "checker_reason": f.reason}
             for f in flagged]
    body = escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)
    return f"<flagged>\n{body}\n</flagged>\n\nThe evidence you may cite:\n\n{format_items(items, mark_answers=True)}"


# ---- changing the PRD, in code ----------------------------------------------

def _parts(ref: str) -> tuple[str, int, str | None]:
    """'success_metrics.2.baseline' -> ('success_metrics', 1, 'baseline'). The index is 0-based."""
    parts = ref.split(".")
    return parts[0], int(parts[1]) - 1, parts[2] if len(parts) > 2 else None


def replace_sentence(prd: Prd, ref: str, new: Sentence) -> None:
    """Put `new` where `ref` points. A new object each time, so the identity map below can tell it from the old one."""
    section, i, part = _parts(ref)
    if section in LIST_SECTIONS:
        getattr(prd, section)[i] = new
    elif section == "target_users":
        prd.target_users[i].description = new
    elif section == "success_metrics":
        setattr(prd.success_metrics[i], part, new)
    elif section == "open_questions":
        old = prd.open_questions[i]
        prd.open_questions[i] = OpenQuestion(**new.model_dump(), origin=old.origin, feature_id=old.feature_id)
    else:
        raise ValueError(f"Can't replace {ref}")


def removable(prd: Prd, ref: str, already_leaving: int = 0) -> bool:
    """A sentence can leave its section if the section keeps another one, or if it is a metric's optional baseline.

    `already_leaving` is how many sentences of this section are leaving in the same round, so two of two can't both go.
    """
    section, _, part = _parts(ref)
    return (section in LIST_SECTIONS and len(getattr(prd, section)) - already_leaving > 1) or (
        section == "success_metrics" and part == "baseline")


def remove_sentence(prd: Prd, ref: str) -> None:
    section, i, _ = _parts(ref)
    if section == "success_metrics":
        prd.success_metrics[i].baseline = None  # "No baseline in the evidence." is a true thing to print
    else:
        del getattr(prd, section)[i]


def _sentence_ids(prd: Prd) -> dict[int, str]:
    """id(sentence object) -> its ref now. How a finding finds its sentence again after others moved or went."""
    return {id(r.sentence): r.ref for r in iter_sentences(prd)}


def apply_corrections(
    prd: Prd, flagged: list[CheckedSentence], corrections: list[Correction], allowed: set[str], evidence_ids: set[str],
    final: bool = False,
) -> list[AppliedCorrection]:
    """Apply what is allowed to `prd` (in place) and say what happened to each flagged sentence.

    A correction is refused, and its sentence stays flagged, if it names a sentence that wasn't flagged,
    cites an ID the writer wasn't shown, leaves a fact with no citation, repeats the original text,
    asks to remove a sentence that has to stay, or comes back clearly shorter (under 80% of the words)
    without saying what it took out in `moved_to_confirm`. In the last pass (`final=True`) a correction must also take a clause
    out, or cite something new: the same citations with nothing moved is what the earlier rounds already tried. That last rule is a size test, not a reading of
    meaning: code can't tell a dropped claim from a tighter phrasing, so it asks the writer to say. A flagged sentence the writer didn't answer is listed as refused too.
    """
    by_ref = {f.ref: f for f in flagged}
    current = {r.ref: r.sentence for r in iter_sentences(prd)}
    answered: dict[str, Correction] = {}
    for c in corrections:
        if c.ref in by_ref and c.ref not in answered:  # the first answer for a ref counts
            answered[c.ref] = c

    results: list[AppliedCorrection] = []
    to_remove: list[str] = []
    new_questions: list[OpenQuestion] = []
    new_removed: list[OpenQuestion] = []  # claims a correction took out of a sentence (origin "removed")

    for f in flagged:
        c = answered.get(f.ref)
        if c is None:
            results.append(AppliedCorrection(ref=f.ref, action="corrected", applied=False, before=f.text, flag_reason=f.reason,
                                             note="The writer sent no correction for this sentence."))
            continue
        text, ids = c.text.strip(), list(dict.fromkeys(c.evidence_ids))
        moved = [m.strip() for m in c.moved_to_confirm if m.strip()]
        action = c.action
        if action == "open_question" and f.ref.startswith("open_questions."):
            action = "corrected"  # already a question: it is fixed where it stands

        def refuse(why: str, action=action, f=f, text=text) -> None:
            results.append(AppliedCorrection(ref=f.ref, action=action, applied=False, before=f.text, flag_reason=f.reason, after=text, note=why))

        if action == "open_question":
            if not text.endswith("?"):
                refuse("An open question has to be a question: it must end with a question mark.")
            elif not removable(prd, f.ref, sum(_parts(r)[0] == _parts(f.ref)[0] for r in to_remove)):
                refuse("The sentence can't leave its section because it is the only one there. Correct it instead.")
            else:
                to_remove.append(f.ref)
                new_questions.append(OpenQuestion(text=text, kind="choice", evidence_ids=[], origin="writer"))
                results.append(AppliedCorrection(ref=f.ref, action="open_question", applied=True, before=f.text, flag_reason=f.reason, after=text,
                                                 note="Moved out of its section into the open questions."))
            continue

        unknown = [i for i in ids if i not in allowed or i not in evidence_ids]
        if unknown:
            refuse(f"It cites {', '.join(unknown)}, which the writer wasn't shown.")
        elif f.kind == "fact" and not ids:
            refuse("A fact has to cite at least one item.")
        elif final and not moved and set(ids) == set(f.evidence_ids):
            refuse("This is the last pass: take the unsupported clause out and list it in moved_to_confirm.")
        elif text == f.text.strip() and ids == list(dict.fromkeys(f.evidence_ids)):
            refuse("The sentence and its citations are unchanged.")
        elif not moved and _words(text) < SHORTER_BY * _words(f.text):
            refuse("The sentence got shorter and nothing was listed in moved_to_confirm. Say what you took out, or keep it.")
        else:
            # The kind stays what it was: a fact can't be relabelled a choice to get past the checker.
            replace_sentence(prd, f.ref, Sentence(text=text, kind=current[f.ref].kind, evidence_ids=ids))
            new_removed += [OpenQuestion(text=m, kind="choice", evidence_ids=[], origin="removed", source_ref=f.ref) for m in moved]
            results.append(AppliedCorrection(ref=f.ref, action="corrected", applied=True, before=f.text, flag_reason=f.reason, after=text,
                                             moved_to_confirm=moved,
                                             note=f"{len(moved)} claim(s) moved to Choices to confirm." if moved else ""))

    # Remove last and from the back, so an earlier removal doesn't move the sentence a later one points at.
    for ref in sorted(to_remove, key=lambda r: (_parts(r)[0], _parts(r)[1]), reverse=True):
        remove_sentence(prd, ref)
    if new_questions:
        last_writer = max((n for n, q in enumerate(prd.open_questions) if q.origin == "writer"), default=-1)
        prd.open_questions[last_writer + 1:last_writer + 1] = new_questions  # after the writer's own, before the code-added ones
    prd.open_questions += new_removed  # "removed" claims show with the choices, and refresh_choice_questions leaves them alone
    refresh_choice_questions(prd)  # a changed or removed sentence changes what "Choices to confirm" holds
    return results


# ---- the loop ----------------------------------------------------------------

def _counts(report: CitationReport) -> tuple[int, int]:
    return len(report.findings), sum(f.supported for f in report.findings)


def _rekey(report: CitationReport, before: dict[str, Sentence], prd: Prd) -> None:
    """Make the report's refs match the PRD after a round (in place).

    Sentences move when one before them leaves a section, so a ref alone can't be trusted. A finding
    follows its sentence OBJECT: look the object up by its old ref, then find it again in the PRD as it
    is now. A sentence that was rewritten or removed is a different object, or gone, so its finding goes.
    """
    now = {id(r.sentence): r.ref for r in iter_sentences(prd)}
    new_ref = {old: now.get(id(obj)) for old, obj in before.items()}
    report.findings = [f.model_copy(update={"ref": new_ref[f.ref]}) for f in report.findings if new_ref.get(f.ref)]
    report.unchecked = [new_ref[r] for r in report.unchecked if new_ref.get(r)]


def _recheck(prd: Prd, report: CitationReport, evidence_by_id: dict[str, Evidence], budget: CostBudget, **checker_options) -> tuple[int, float]:
    """Read again only what was rewritten: sentences that cite something and have no finding yet. Returns (how many, cost)."""
    have = {f.ref for f in report.findings} | set(report.unchecked)
    fresh = [r for r in iter_sentences(prd, with_assumptions=False) if r.sentence.evidence_ids and r.ref not in have]
    rechecked = check_refs(fresh, evidence_by_id, budget, **checker_options)
    order = {r.ref: n for n, r in enumerate(iter_sentences(prd))}
    report.findings = sorted(report.findings + rechecked.findings, key=lambda f: order[f.ref])
    report.unchecked += rechecked.unchecked
    report.batches += rechecked.batches
    return len(fresh), rechecked.cost_usd


def move_whole_sentences(prd: Prd, flagged: list[CheckedSentence]) -> list[AppliedCorrection]:
    """Last resort for a sentence the writer couldn't fix: send the whole sentence to Choices to confirm (in place).

    Code can't tell which clause failed, so the whole sentence is the clause. It is only done where the section keeps
    another sentence, or for a metric's optional baseline (the same rule as an open question). A sentence that has to
    stay (a persona, a question, a metric's name) is left flagged: it is better to show a flag than to lose the section.
    """
    results: list[AppliedCorrection] = []
    leaving: list[str] = []
    for f in flagged:
        if f.ref.startswith("open_questions.") or not removable(prd, f.ref, sum(_parts(r)[0] == _parts(f.ref)[0] for r in leaving)):
            continue
        leaving.append(f.ref)
        prd.open_questions.append(OpenQuestion(text=f.text, kind="choice", evidence_ids=[], origin="removed", source_ref=f.ref))
        results.append(AppliedCorrection(
            ref=f.ref, action="moved_to_confirm", applied=True, before=f.text, flag_reason=f.reason, moved_to_confirm=[f.text],
            note="Still unsupported after the last pass, so the whole sentence moved to Choices to confirm."))
    for ref in sorted(leaving, key=lambda r: (_parts(r)[0], _parts(r)[1]), reverse=True):
        remove_sentence(prd, ref)
    refresh_choice_questions(prd)
    return results


def _final_pass(prd: Prd, report: CitationReport, evidence_by_id: dict[str, Evidence], allowed_ids: list[str],
                budget: CostBudget, model: str, items: list[Evidence], writer_down: bool = False, **checker_options) -> None:
    """One more pass after the last round (in place, ADR 0037): clause out, then whole sentence out if it still fails."""
    flagged = report.unsupported
    checked_before, supported_before = _counts(report)
    round_ = FixRound(round=len(report.rounds) + 1, final=True, flagged=[f.ref for f in flagged], checked_before=checked_before,
                      supported_before=supported_before, checked_after=checked_before, supported_after=supported_before,
                      still_flagged=[f.ref for f in flagged])
    report.rounds.append(round_)
    answer = CorrectionSet(corrections=[])  # if the writer can't answer, the fallback below still keeps the flagged text out
    if writer_down:
        round_.outcome, round_.error = "writer_error", "The writer failed in an earlier round, so it was not asked again."
    else:
        try:
            answer = call_structured(model=model, system=load_final_prompt(), user=build_brief(flagged, items), output_model=CorrectionSet)
        except StructuredOutputError as exc:
            round_.outcome, round_.error = "writer_error", str(exc)
    before = {r.ref: r.sentence for r in iter_sentences(prd)}
    round_.corrections = apply_corrections(prd, flagged, answer.corrections, set(allowed_ids), set(evidence_by_id), final=True)
    _rekey(report, before, prd)
    round_.rechecked, round_.checker_cost_usd = _recheck(prd, report, evidence_by_id, budget, **checker_options)

    still = report.unsupported
    if still:
        before = {r.ref: r.sentence for r in iter_sentences(prd)}
        moved = move_whole_sentences(prd, still)
        round_.corrections += moved
        _rekey(report, before, prd)
    round_.checked_after, round_.supported_after = _counts(report)
    round_.still_flagged = [f.ref for f in report.unsupported]


def run_fix_loop(
    prd: Prd, report: CitationReport, evidence_by_id: dict[str, Evidence], allowed_ids: list[str],
    budget: CostBudget | None = None, *, max_rounds: int | None = None, model: str | None = None,
    prompt_version: str | None = None, **checker_options,
) -> tuple[Prd, CitationReport]:
    """Fix flagged sentences for up to `max_rounds`. Returns the PRD as it stands and a report that describes it.

    The report you get back has `findings` for the sentences of the returned PRD, `rounds` with every
    round, and the checker's runs from every round in `batches`. The PRD you pass in is not changed.
    Never raises: a writer that fails ends the loop with that round marked `writer_error`.
    """
    budget = budget or CostBudget(settings.critic_max_cost_usd)
    max_rounds = settings.prd_fix_rounds if max_rounds is None else max_rounds
    model = model or settings.model_main
    prd = prd.model_copy(deep=True)
    report = report.model_copy(deep=True)
    allowed = set(allowed_ids)
    items = [evidence_by_id[i] for i in allowed_ids if i in evidence_by_id]

    for number in range(1, max_rounds + 1):
        flagged = report.unsupported
        if not flagged:
            break
        checked_before, supported_before = _counts(report)
        round_ = FixRound(round=number, flagged=[f.ref for f in flagged], checked_before=checked_before,
                          supported_before=supported_before, checked_after=checked_before, supported_after=supported_before,
                          still_flagged=[f.ref for f in flagged])
        report.rounds.append(round_)

        try:
            answer = call_structured(model=model, system=load_prompt(prompt_version), user=build_brief(flagged, items),
                                     output_model=CorrectionSet)
        except StructuredOutputError as exc:
            round_.outcome, round_.error = "writer_error", str(exc)
            break

        before = {r.ref: r.sentence for r in iter_sentences(prd)}
        round_.corrections = apply_corrections(prd, flagged, answer.corrections, allowed, set(evidence_by_id))
        _rekey(report, before, prd)

        round_.rechecked, round_.checker_cost_usd = _recheck(prd, report, evidence_by_id, budget, **checker_options)
        round_.checked_after, round_.supported_after = _counts(report)
        round_.still_flagged = [f.ref for f in report.unsupported]
    # Flags left after the last round get one more pass. Not when the loop is off (max_rounds 0). If the writer was
    # down, the pass skips the model and only the code fallback runs, so the PM still doesn't get the flagged text back.
    if max_rounds > 0 and report.unsupported:
        writer_down = any(r.outcome == "writer_error" for r in report.rounds)
        _final_pass(prd, report, evidence_by_id, allowed_ids, budget, model, items, writer_down=writer_down, **checker_options)
    return prd, report
