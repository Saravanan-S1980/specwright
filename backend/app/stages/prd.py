"""Stage 4: the PRD. Turn accepted features into a product requirements document where every claim is cited.

Claude writes what needs judgment: the summary, the problem statement, the users, the goals, the
success metrics, the dependencies and the risks. Our code does everything that has one right answer
(ADR 0004 again, ADR 0027 for this stage):
- scope: the accepted features are COPIED in with their stories and criteria. The model never
  rewrites what a PM approved, so there is nothing to drift,
- open questions: every assumption a story labelled lands here, added by code,
- the functional specification (Session 33, ADR 0047): how each feature behaves, copied from its ACCEPTED spec. The PM
  already reviewed every proposal in it, so nothing here is written by the model or read by the citation checker,
- the evidence appendix: the text of every cited item, copied from the store,
- the checks: do the citations exist, are the numbers sourced, is every section there, is scope
  unchanged. None of them calls a model.

Then agents/citation_checker.py (a second agent, Opus) reads each cited sentence against its evidence.
It reports and never edits: a PRD comes back with its checks attached and the PM decides (ADR 0024).

A sentence is either a `fact` (it says something the evidence shows, so it must cite evidence and any
number in it must be in that evidence) or a `choice` (something the team decides or proposes: a goal,
a target, a risk, a question). Numbers in choices are fine. That one field is what lets code check
"every number is sourced or is a target" without reading the sentence.
"""

import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from typing import Iterator, Literal

from pydantic import BaseModel, Field

from app.config import settings
from app.decisions import PastDecisions
from app.ingest.transcript import question_before
from app.llm import call_structured
from app.schemas import AcceptanceCriterion, Evidence, RespectedDecision, UserStory
from app.stages.define import Feature, format_items
from app.store import StoredProblem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"

# The order of the sections in the document and in `check_sections`.
SECTIONS = [
    "summary", "problem_statement", "target_users", "goals", "non_goals", "success_metrics",
    "scope", "dependencies", "risks", "open_questions", "evidence_appendix",
]
TITLES = {
    "summary": "Summary", "problem_statement": "Problem statement", "target_users": "Target users",
    "goals": "Goals", "non_goals": "Non-goals", "success_metrics": "Success metrics", "scope": "Scope",
    "dependencies": "Dependencies", "risks": "Risks", "open_questions": "Open questions",
    "evidence_appendix": "Evidence appendix",
    "functional_spec": "Functional specification",  # not in SECTIONS: only the products with accepted specs have it (see Prd.functional_spec)
}
# The six sections of a spec, as the Functional specification shows them (the same titles as stages/specify.py: a test keeps them equal).
FUNCTIONAL_SECTIONS = {
    "problem_statement": "Problem statement", "scope": "Scope boundary", "solution_overview": "Solution overview",
    "solution_details": "Solution details", "evals": "Evals", "open_items": "Open items and dependencies",
}
# The sections the model writes. Code writes the other two (scope, evidence_appendix) and adds to open_questions.
WRITTEN_SECTIONS = [s for s in SECTIONS if s not in ("scope", "evidence_appendix")]


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("prd_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.prd_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- what Claude writes -----------------------------------------------------

class Sentence(BaseModel):
    """One sentence of the PRD with the evidence behind it."""

    text: str = Field(min_length=1, description="One sentence. Never put evidence IDs in the text: they go in evidence_ids")
    kind: Literal["fact", "choice"] = Field(
        description="fact: the evidence shows it, so it must cite items. "
                    "choice: something the team decides or proposes (a goal, a target, a risk, a question)")
    evidence_ids: list[str] = Field(
        default_factory=list,
        description="IDs of the evidence items that show it. Required for a fact. A choice cites the items it rests on, if any")


class Persona(BaseModel):
    name: str = Field(min_length=1, description="The persona in the words the evidence uses, e.g. 'support agents'")
    description: Sentence = Field(description="A fact: who they are and what they do, citing the items that show it")


class Metric(BaseModel):
    name: str = Field(min_length=1, description="What is measured, e.g. 'Notifications delivered before the deadline'")
    baseline: Sentence | None = Field(
        description="A fact with the current number from the evidence. null when no item gives one: never guess a baseline")
    target: Sentence = Field(description="A choice: the number the team aims for, and by when if the evidence suggests it")
    measurement: Sentence = Field(description="A choice: how it is measured, and from what data")


class PrdDraft(BaseModel):
    """What Claude writes. Code adds scope, the assumptions in open questions, and the appendix."""

    summary: list[Sentence] = Field(min_length=1)
    problem_statement: list[Sentence] = Field(min_length=1)
    target_users: list[Persona] = Field(min_length=1)
    goals: list[Sentence] = Field(min_length=1)
    non_goals: list[Sentence] = Field(min_length=1)
    success_metrics: list[Metric] = Field(min_length=1)
    dependencies: list[Sentence] = Field(min_length=1)
    risks: list[Sentence] = Field(min_length=1)
    open_questions: list[Sentence] = Field(min_length=1, description="Questions the evidence leaves open. Code adds the story assumptions")
    respected_decisions: list[RespectedDecision] = Field(
        default_factory=list, description="Only when the brief has <past_decisions>: which ones you kept to, and how")


# ---- what we hand back ------------------------------------------------------

class ScopeItem(BaseModel):
    """An accepted feature as approved: a copy, never rewritten."""

    feature_id: str
    title: str
    user_stories: list[UserStory]
    acceptance_criteria: list[AcceptanceCriterion]

    @classmethod
    def of(cls, feature: Feature) -> "ScopeItem":
        # A deep copy: the scope must be its own snapshot, not the same objects the feature holds.
        return cls(feature_id=feature.id, title=feature.title,
                   user_stories=[s.model_copy(deep=True) for s in feature.user_stories],
                   acceptance_criteria=[c.model_copy(deep=True) for c in feature.acceptance_criteria])


class OpenQuestion(Sentence):
    """A sentence in the open questions, and who put it there.

    writer: the model asked it (an evidence gap). assumption: code copied it from a story's label.
    choice: code copied an uncited choice sentence from another section, so a PM confirms it (`source_ref` says where from).
    removed: a claim the fix loop took out of a sentence because no cited item says it (`source_ref` is the sentence it left),
    kept here so no claim is lost (ADR 0030). It is listed with the choices, since a PM has to confirm it too.
    """

    origin: Literal["writer", "assumption", "choice", "removed"] = "writer"
    feature_id: str | None = None
    source_ref: str | None = None


class AppendixEntry(BaseModel):
    """One cited evidence item, copied so the PRD can be read without the project."""

    id: str
    source_type: str
    source: str | None = None
    speaker: str | None = None
    text: str


class FunctionalLine(BaseModel):
    """One statement of the Functional specification.

    evidence: a finding, with the items that show it (the citation checker read it when the spec was written).
    feature: restates the accepted feature, and says where ('story 2').
    decision: the writer proposed it and a person confirmed it, or wrote it themselves (`edited`). It cites nothing and
    reads as a plain statement, attributed to the PM's decision. `open` is a question the PM confirmed is still open.
    """

    text: str
    basis: Literal["evidence", "feature", "decision"]
    evidence_ids: list[str] = Field(default_factory=list)
    feature_refs: list[str] = Field(default_factory=list)
    label: str = ""  # a metric's "Baseline" or "Target"
    decided_by: str | None = None
    decided_at: datetime | None = None
    edited: bool = False
    open: bool = False


class FunctionalPart(BaseModel):
    section: str  # a key of FUNCTIONAL_SECTIONS
    name: str  # "Business rules", "Metric: Reminders on time"
    lines: list[FunctionalLine]


class FunctionalFeature(BaseModel):
    """One accepted feature's spec as the PRD carries it. Built by code (specs.functional_spec_for), never by the model."""

    feature_id: str
    title: str
    spec_version: int  # the accepted spec this came from
    parts: list[FunctionalPart]
    flowchart: str | None = None  # Mermaid text, when the PM confirmed the flow as it was drawn


class Prd(BaseModel):
    summary: list[Sentence]
    problem_statement: list[Sentence]
    target_users: list[Persona]
    goals: list[Sentence]
    non_goals: list[Sentence]
    success_metrics: list[Metric]
    scope: list[ScopeItem]
    dependencies: list[Sentence]
    risks: list[Sentence]
    open_questions: list[OpenQuestion]
    evidence_appendix: list[AppendixEntry]
    # How each accepted feature behaves, from its accepted spec (Session 33). An older PRD, saved before this, has none.
    functional_spec: list[FunctionalFeature] = Field(default_factory=list)
    # Past decisions the writer kept to (Session 22, Part B). Code drops any ID it wasn't shown.
    respected_decisions: list[RespectedDecision] = Field(default_factory=list)
    # How it was made, so a saved PRD can be traced to a prompt and a model.
    prompt: str = ""
    model: str = ""


class CheckResult(BaseModel):
    """One code check: did it pass, and if not, every problem it found (one line each)."""

    name: str
    passed: bool
    problems: list[str] = Field(default_factory=list)


class AppliedCorrection(BaseModel):
    """What happened to one flagged sentence in a fix round: what it said, what replaced it, or why nothing changed."""

    ref: str  # the ref in the PRD as it stood when the round began
    action: Literal["corrected", "open_question", "moved_to_confirm"]  # "moved_to_confirm": code moved a whole sentence (the last pass, ADR 0037)
    applied: bool
    before: str
    flag_reason: str = ""  # the checker's reason for flagging it, kept so a PM can judge the flag and the fix together
    after: str | None = None  # the new sentence, or the question it became. None if not applied
    note: str = ""  # why a correction was refused, or what code did ("moved to open questions")
    moved_to_confirm: list[str] = Field(default_factory=list)  # claims taken out of the sentence, now under "Choices to confirm"


class FixRound(BaseModel):
    """One pass of the fix loop (Session 22): which sentences were flagged, what the writer did, and where it left things.

    The counts are over the sentences the checker has read in the PRD as it stood at that point, so
    `supported_before` of round 1 is the Session 21 style number and the last round's `supported_after` is the saved one.
    """

    round: int
    final: bool = False  # the extra pass after the last round: take the unsupported clause out (ADR 0037)
    flagged: list[str]
    corrections: list[AppliedCorrection] = Field(default_factory=list)
    rechecked: int = 0  # rewritten sentences the checker read again (only those)
    checked_before: int = 0
    supported_before: int = 0
    checked_after: int = 0
    supported_after: int = 0
    still_flagged: list[str] = Field(default_factory=list)  # refs, in the PRD as it stands after the round
    checker_cost_usd: float = 0.0  # the re-check. The writer's Sonnet call isn't counted, like the write itself
    outcome: Literal["done", "writer_error"] = "done"
    error: str | None = None


# ---- walking a PRD ----------------------------------------------------------

class Ref(BaseModel):
    """A sentence and where it sits: 'summary.2', 'success_metrics.1.baseline'."""

    ref: str
    section: str
    sentence: Sentence


def iter_sentences(prd: Prd, *, with_assumptions: bool = True) -> Iterator[Ref]:
    """Every sentence the model wrote (plus the code-added assumptions if asked), in document order. 1-based."""
    for section in ("summary", "problem_statement", "goals", "non_goals"):
        for n, s in enumerate(getattr(prd, section), start=1):
            yield Ref(ref=f"{section}.{n}", section=section, sentence=s)
    for n, p in enumerate(prd.target_users, start=1):
        yield Ref(ref=f"target_users.{n}", section="target_users", sentence=p.description)
    for n, m in enumerate(prd.success_metrics, start=1):
        if m.baseline:
            yield Ref(ref=f"success_metrics.{n}.baseline", section="success_metrics", sentence=m.baseline)
        yield Ref(ref=f"success_metrics.{n}.target", section="success_metrics", sentence=m.target)
        yield Ref(ref=f"success_metrics.{n}.measurement", section="success_metrics", sentence=m.measurement)
    for section in ("dependencies", "risks"):
        for n, s in enumerate(getattr(prd, section), start=1):
            yield Ref(ref=f"{section}.{n}", section=section, sentence=s)
    for n, q in enumerate(prd.open_questions, start=1):
        if with_assumptions or q.origin == "writer":
            yield Ref(ref=f"open_questions.{n}", section="open_questions", sentence=q)


def cited_ids(prd: Prd) -> list[str]:
    """Every evidence ID the PRD cites, in first-seen order: its sentences, the scope stories, then the functional specification."""
    ids = [i for r in iter_sentences(prd) for i in r.sentence.evidence_ids]
    ids += [i for item in prd.scope for st in item.user_stories for i in st.evidence_ids]
    ids += [i for f in prd.functional_spec for p in f.parts for l in p.lines for i in l.evidence_ids]
    return list(dict.fromkeys(ids))


# ---- the brief Claude starts from -------------------------------------------

def _feature_for_brief(f: Feature) -> dict:
    return {
        "id": f.id, "title": f.title, "problems": f.problem_ids,
        "stories": [{"number": n, "story": s.story, "cites": s.evidence_ids, "assumption": s.assumption}
                    for n, s in enumerate(f.user_stories, start=1)],
        "criteria": [{"given": c.given, "when": c.when, "then": c.then} for c in f.acceptance_criteria],
        "edge_cases": f.edge_cases, "out_of_scope": f.out_of_scope,
    }


def allowed_evidence_ids(
    features: list[Feature], problems: dict[str, list[StoredProblem]], evidence_by_id: dict[str, Evidence] | None = None,
) -> list[str]:
    """The evidence the writer may cite: what the accepted features' stories cite, and what their problems cite.

    With `evidence_by_id`, an answer in a transcript brings the question before it (ADR 0030), listed just ahead of
    the answer. The writer, the checker and the fix loop all work from this one list, so they agree on what may be cited.
    """
    ids: list[str] = []
    for f in features:
        ids += [i for s in f.user_stories for i in s.evidence_ids]
        for p in problems.get(f.id, []):
            ids += p.problem.evidence_ids
    ids = list(dict.fromkeys(ids))
    if evidence_by_id is None:
        return ids
    with_questions: list[str] = []
    for i in ids:
        q = question_before(evidence_by_id[i], evidence_by_id) if i in evidence_by_id else None
        with_questions += [q.id] if q else []
        with_questions.append(i)
    return list(dict.fromkeys(with_questions))


def build_brief(features: list[Feature], problems: dict[str, list[StoredProblem]], items: list[Evidence],
                decisions: PastDecisions | None = None) -> str:
    """The user message: accepted features, the problems behind them, the PM's past decisions, and the evidence the writer may cite."""
    parts = []
    for f in features:
        body = json.dumps(_feature_for_brief(f), indent=1, ensure_ascii=False)
        parts.append(f'<feature id="{escape(f.id, quote=True)}">\n{escape(body, quote=False)}\n</feature>')
        for p in problems.get(f.id, []):
            shown = {"title": p.problem.title, "description": p.problem.description,
                     "persona": p.problem.persona, "severity": p.problem.severity.value}
            body = json.dumps(shown, indent=1, ensure_ascii=False)
            parts.append(f'<problem id="{escape(p.id, quote=True)}" feature="{escape(f.id, quote=True)}">\n'
                         f"{escape(body, quote=False)}\n</problem>")
    if decisions:
        parts.append(decisions.block())
    parts.append("The evidence you may cite:\n\n" + format_items(items, mark_answers=True))
    return "\n\n".join(parts)


# ---- building the PRD -------------------------------------------------------

def assumption_questions(features: list[Feature]) -> list[OpenQuestion]:
    """One open question per labelled assumption in an accepted feature's stories. Code, not the model."""
    out = []
    for f in features:
        for n, story in enumerate(f.user_stories, start=1):
            if story.assumption:
                out.append(OpenQuestion(
                    text=f"{f.id}, story {n}: {story.assumption}", kind="choice",
                    evidence_ids=list(story.evidence_ids), origin="assumption", feature_id=f.id))
    return out


def uncited_choices(prd: Prd) -> list[Ref]:
    """Every choice sentence the model wrote that cites nothing, outside the open questions (which are already questions)."""
    return [r for r in iter_sentences(prd, with_assumptions=False)
            if r.section != "open_questions" and r.sentence.kind == "choice" and not r.sentence.evidence_ids]


def choice_questions(prd: Prd) -> list[OpenQuestion]:
    """One "Choices to confirm" entry per uncited choice sentence. Code copies them: the model doesn't decide which (ADR 0028).

    The text is copied as it is, with `source_ref` saying where it came from, so a PM can find the original.
    """
    return [OpenQuestion(text=r.sentence.text, kind="choice", evidence_ids=[], origin="choice", source_ref=r.ref)
            for r in uncited_choices(prd)]


def refresh_choice_questions(prd: Prd) -> None:
    """Rebuild the copies after a sentence changed, so "Choices to confirm" always matches the PRD as it stands."""
    prd.open_questions = [q for q in prd.open_questions if q.origin != "choice"]
    prd.open_questions += choice_questions(prd)


def appendix_for(ids: list[str], evidence_by_id: dict[str, Evidence]) -> list[AppendixEntry]:
    """The text of each cited item that exists. A cited ID that doesn't exist is the citation check's to report."""
    return [AppendixEntry(id=i, source_type=e.source_type.value, source=e.metadata.get("source"),
                          speaker=e.metadata.get("speaker"), text=e.text)
            for i in ids if (e := evidence_by_id.get(i))]


def assemble(draft: PrdDraft, features: list[Feature], evidence_by_id: dict[str, Evidence], *,
             prompt: str = "", model: str = "", shown_decision_ids: set[str] | None = None,
             functional_spec: list[FunctionalFeature] | None = None) -> Prd:
    """The model's draft plus the parts code owns: scope, the assumptions, the choices to confirm, the appendix.

    `shown_decision_ids` is the set of past decisions the writer was shown. A respected-decision entry
    with any other ID is dropped: the model can't claim to have kept a decision it never saw.
    `functional_spec` is built by code from the accepted specs (specs.py) and is copied in whole, so its evidence IDs reach the appendix.
    """
    prd = Prd(
        summary=draft.summary, problem_statement=draft.problem_statement, target_users=draft.target_users,
        goals=draft.goals, non_goals=draft.non_goals, success_metrics=draft.success_metrics,
        scope=[ScopeItem.of(f) for f in features],
        dependencies=draft.dependencies, risks=draft.risks,
        open_questions=[OpenQuestion(**q.model_dump()) for q in draft.open_questions] + assumption_questions(features),
        respected_decisions=[d for d in draft.respected_decisions if d.decision_id in (shown_decision_ids or set())],
        functional_spec=[f.model_copy(deep=True) for f in functional_spec or []],  # copied in, like scope: the model never writes it
        evidence_appendix=[], prompt=prompt, model=model)
    prd.open_questions += choice_questions(prd)
    prd.evidence_appendix = appendix_for(cited_ids(prd), evidence_by_id)
    return prd


def write_prd(
    features: list[Feature], problems: dict[str, list[StoredProblem]], evidence_by_id: dict[str, Evidence], *,
    prompt_version: str | None = None, model: str | None = None, decisions: PastDecisions | None = None,
    functional_spec: list[FunctionalFeature] | None = None,
) -> Prd:
    """Ask Sonnet for the PRD, then add scope, assumptions, choices to confirm and the appendix in code.

    `features` are the accepted ones. `problems` maps a feature ID to the problems it addresses.
    `decisions` is the project's memory (decisions.py): shown to the writer, and the IDs it may say it respected.
    Raises StructuredOutputError if the model never returns a valid draft.
    """
    prompt_version = prompt_version or settings.prd_prompt
    model = model or settings.model_main
    allowed = allowed_evidence_ids(features, problems, evidence_by_id)
    items = [evidence_by_id[i] for i in allowed if i in evidence_by_id]
    draft = call_structured(model=model, system=load_prompt(prompt_version),
                            user=build_brief(features, problems, items, decisions), output_model=PrdDraft)
    return assemble(draft, features, evidence_by_id, prompt=prompt_version, model=model,
                    shown_decision_ids=decisions.ids if decisions else set(), functional_spec=functional_spec)


# ---- the code checks (no model) ---------------------------------------------

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
OWN_IDS = re.compile(r"\b(?:FT|PR)-\d+(?:-r\d+)?\b")  # a sentence may name a feature or problem


def numbers_in(text: str, ids_to_ignore: list[str] = ()) -> set[str]:
    """The numbers in a text, in one spelling each ('1,200' and '1200.0' are the same number).

    Evidence IDs are cut out first: 'T-0042' holds a number, but it is a name, not a claim.
    Only digits count. A spelled-out 'two' isn't seen: the citation checker is the net for that (ADR 0027).
    """
    for i in sorted(ids_to_ignore, key=len, reverse=True):
        text = text.replace(i, " ")
    text = OWN_IDS.sub(" ", text)
    out = set()
    for raw in NUMBER.findall(text):
        try:
            out.add(format(Decimal(raw.replace(",", "")).normalize(), "f"))
        except InvalidOperation:
            continue
    return out


def check_sections(prd: Prd) -> CheckResult:
    """Every section is there and has something in it."""
    problems = [f"{TITLES[s]} is empty." for s in SECTIONS if not getattr(prd, s)]
    return CheckResult(name="sections_present", passed=not problems, problems=problems)


def check_citations(prd: Prd, evidence_by_id: dict[str, Evidence], allowed: list[str] | None = None) -> CheckResult:
    """Every cited ID exists, was one the writer was shown, and every fact cites something.

    `allowed` is what the writer was shown. An ID outside it exists but the model made it up from
    the pattern of the others, so it counts. Leave it out to skip that part.
    """
    problems = []
    for r in iter_sentences(prd):
        s = r.sentence
        if s.kind == "fact" and not s.evidence_ids:
            problems.append(f"{r.ref}: a fact with no evidence IDs.")
        for i in dict.fromkeys(s.evidence_ids):
            if i not in evidence_by_id:
                problems.append(f"{r.ref}: cites {i}, which is not in the project's evidence.")
            elif allowed is not None and i not in allowed:
                problems.append(f"{r.ref}: cites {i}, which the writer wasn't shown.")
    for item in prd.scope:
        for n, st in enumerate(item.user_stories, start=1):
            for i in st.evidence_ids:
                if i not in evidence_by_id:
                    problems.append(f"scope {item.feature_id} story {n}: cites {i}, which is not in the project's evidence.")
    return CheckResult(name="citations_exist", passed=not problems, problems=problems)


def check_not_stale(features: list[Feature], problems: dict[str, list[StoredProblem]]) -> CheckResult:
    """No accepted feature, and no problem behind one, is stale (a file it cited was deleted or re-typed)."""
    found = []
    for f in features:
        if f.stale:
            found.append(f"{f.id} is stale: {f.stale_reason or 'a file it cited changed'}. Fix its stories with PATCH, which clears the flag.")
        for p in problems.get(f.id, []):
            if p.stale:
                found.append(f"{p.id}, behind {f.id}, is stale: {p.stale_reason or 'a file it cited changed'}.")
    return CheckResult(name="nothing_stale", passed=not found, problems=found)


def check_scope(prd: Prd, features: list[Feature]) -> CheckResult:
    """Scope holds exactly the accepted features, and each one is still what was approved."""
    problems = []
    in_scope = {item.feature_id: item for item in prd.scope}
    for f in features:
        item = in_scope.get(f.id)
        if item is None:
            problems.append(f"{f.id} is accepted but missing from scope.")
        elif item != ScopeItem.of(f):
            problems.append(f"{f.id} in scope differs from the approved feature (title, stories or criteria).")
    wanted = {f.id for f in features}
    problems += [f"{i} is in scope but isn't an accepted feature." for i in in_scope if i not in wanted]
    if len(in_scope) != len(prd.scope):
        problems.append("A feature appears in scope more than once.")
    return CheckResult(name="scope_unchanged", passed=not problems, problems=problems)


def check_functional_spec(prd: Prd, expected: list[FunctionalFeature]) -> CheckResult:
    """The Functional specification is exactly what the accepted specs say, one entry per accepted feature (nothing rewrote it)."""
    problems = []
    got = {f.feature_id: f for f in prd.functional_spec}
    for e in expected:
        f = got.get(e.feature_id)
        if f is None:
            problems.append(f"{e.feature_id} has an accepted spec but is missing from the functional specification.")
        elif f != e:
            problems.append(f"{e.feature_id} in the functional specification differs from its accepted spec (version {e.spec_version}).")
    wanted = {e.feature_id for e in expected}
    problems += [f"{i} is in the functional specification but has no accepted spec." for i in got if i not in wanted]
    if len(got) != len(prd.functional_spec):
        problems.append("A feature appears in the functional specification more than once.")
    return CheckResult(name="functional_spec_unchanged", passed=not problems, problems=problems)


def unsourced_numbers(prd: Prd, evidence_by_id: dict[str, Evidence]) -> list[tuple[str, str]]:
    """(ref, number) for every number in a fact that no cited item holds.

    A number is sourced if a cited item's text or title has it, or if it is the count of items
    the sentence itself cites ("12 tickets", with 12 IDs cited). Choices may hold any number: they are targets.
    """
    out = []
    everything = list(evidence_by_id)
    for r in iter_sentences(prd, with_assumptions=False):
        s = r.sentence
        if s.kind != "fact":
            continue
        cited = [i for i in dict.fromkeys(s.evidence_ids) if i in evidence_by_id]
        have: set[str] = {format(Decimal(len(cited)), "f")} if cited else set()
        for i in cited:
            e = evidence_by_id[i]
            have |= numbers_in(f"{e.title or ''} {e.text}", everything)
        out += [(r.ref, n) for n in sorted(numbers_in(s.text, everything) - have, key=float)]
    return out


def check_numbers(prd: Prd, evidence_by_id: dict[str, Evidence]) -> CheckResult:
    problems = [f"{ref}: the number {n} isn't in the evidence it cites, and the sentence isn't marked as a choice."
                for ref, n in unsourced_numbers(prd, evidence_by_id)]
    return CheckResult(name="numbers_sourced", passed=not problems, problems=problems)


def check_assumptions(prd: Prd, features: list[Feature]) -> CheckResult:
    """Every labelled assumption in the accepted features' stories is an open question."""
    listed = {(q.feature_id, q.text) for q in prd.open_questions if q.origin == "assumption"}
    problems = [f"{q.feature_id}: assumption missing from open questions: {q.text}"
                for q in assumption_questions(features) if (q.feature_id, q.text) not in listed]
    return CheckResult(name="assumptions_listed", passed=not problems, problems=problems)


def check_choices_listed(prd: Prd) -> CheckResult:
    """Every uncited choice sentence is also in the open questions under "Choices to confirm" (ADR 0028)."""
    listed = {(q.source_ref, q.text) for q in prd.open_questions if q.origin == "choice"}
    problems = [f"{r.ref}: an uncited choice that isn't in the open questions: {r.sentence.text}"
                for r in uncited_choices(prd) if (r.ref, r.sentence.text) not in listed]
    return CheckResult(name="choices_listed", passed=not problems, problems=problems)


def run_code_checks(
    prd: Prd, features: list[Feature], problems: dict[str, list[StoredProblem]],
    evidence_by_id: dict[str, Evidence], allowed: list[str] | None = None, functional_spec: list[FunctionalFeature] | None = None,
) -> list[CheckResult]:
    """All seven code checks, and an eighth when the project has accepted specs. No model, no network, same answer every time.

    `functional_spec` is what the accepted specs say. Leave it out (an eval run with no specs, or a PRD from before Session 33) and
    the check isn't run, so a PRD with no functional specification isn't failed for lacking one: the gate in prds.py is what requires it.
    """
    checks = [check_sections(prd), check_citations(prd, evidence_by_id, allowed), check_not_stale(features, problems),
              check_scope(prd, features), check_numbers(prd, evidence_by_id), check_assumptions(prd, features),
              check_choices_listed(prd)]
    if functional_spec is not None:
        checks.append(check_functional_spec(prd, functional_spec))
    return checks


# ---- the Markdown file ------------------------------------------------------

def _cite(s: Sentence) -> str:
    return f" [{', '.join(dict.fromkeys(s.evidence_ids))}]" if s.evidence_ids else ""


def _line(s: Sentence) -> str:
    return f"{s.text.strip()}{_cite(s)}"


def _functional_mark(line: FunctionalLine) -> str:
    """What follows a statement: evidence ends with its IDs, a feature line says where the feature says it, a decision says whose it is."""
    if line.basis == "evidence":
        return f" [{', '.join(dict.fromkeys(line.evidence_ids))}]"
    if line.basis == "feature":
        return f" *(Accepted feature: {', '.join(dict.fromkeys(line.feature_refs))}.)*"
    if line.open:
        return " *(Open question, kept open by the PM.)*"
    return " *(PM decision, edited.)*" if line.edited else " *(PM decision.)*"


def _functional_markdown(features: list[FunctionalFeature]) -> list[str]:
    out = ["Built by code from each feature's accepted spec. A statement marked *PM decision* was proposed by the writer and confirmed "
           "or changed by a person. A proposal the PM rejected is not here. The acceptance criteria are in Scope.", ""]
    for f in features:
        out.extend([f"### {f.feature_id}: {f.title} (spec version {f.spec_version})", ""])
        current = None
        for part in f.parts:
            if part.section != current:
                if current == "solution_overview" and f.flowchart:  # the flow closes its section
                    out.extend(["**Process flow**", "", "```mermaid", f.flowchart, "```", ""])
                current = part.section
                out.extend([f"#### {list(FUNCTIONAL_SECTIONS).index(part.section) + 1}. {FUNCTIONAL_SECTIONS[part.section]}", ""])
            out.extend([f"**{part.name}**", ""])
            out.extend([f"- {(l.label + ': ') if l.label else ''}{l.text.strip()}{_functional_mark(l)}" for l in part.lines] + [""])
        if current == "solution_overview" and f.flowchart:
            out.extend(["**Process flow**", "", "```mermaid", f.flowchart, "```", ""])
        elif f.flowchart and not any(p.section == "solution_overview" for p in f.parts):
            out.extend(["#### 3. Solution overview", "", "**Process flow**", "", "```mermaid", f.flowchart, "```", ""])
    return out


def render_markdown(prd: Prd, title: str = "Product requirements document") -> str:
    """The PRD as Markdown. Every sentence ends with the IDs of the evidence it rests on, in brackets."""
    out = [f"# {title}", ""]

    def section(key: str) -> None:
        out.extend([f"## {TITLES[key]}", ""])

    def bullets(items: list[Sentence]) -> None:
        out.extend([f"- {_line(s)}" for s in items] + [""])

    section("summary")
    out.extend([" ".join(_line(s) for s in prd.summary), ""])
    section("problem_statement")
    out.extend([" ".join(_line(s) for s in prd.problem_statement), ""])
    section("target_users")
    out.extend([f"- **{p.name}.** {_line(p.description)}" for p in prd.target_users] + [""])
    section("goals")
    bullets(prd.goals)
    section("non_goals")
    bullets(prd.non_goals)
    section("success_metrics")
    for m in prd.success_metrics:
        out.append(f"### {m.name}")
        out.append(f"- **Baseline:** {_line(m.baseline) if m.baseline else 'No baseline in the evidence.'}")
        out.append(f"- **Target:** {_line(m.target)}")
        out.append(f"- **Measured by:** {_line(m.measurement)}")
        out.append("")
    section("scope")
    for item in prd.scope:
        out.extend([f"### {item.feature_id}: {item.title}", "", "**User stories**", ""])
        for n, st in enumerate(item.user_stories, start=1):
            out.append(f"{n}. {st.story} [{', '.join(st.evidence_ids)}]" + (f" *Assumption: {st.assumption}*" if st.assumption else ""))
        out.extend(["", "**Acceptance criteria**", ""])
        for n, c in enumerate(item.acceptance_criteria, start=1):
            out.append(f"{n}. Given {c.given}, when {c.when}, then {c.then}")
        out.append("")
    if prd.functional_spec:
        section("functional_spec")
        out.extend(_functional_markdown(prd.functional_spec))
    section("dependencies")
    bullets(prd.dependencies)
    section("risks")
    bullets(prd.risks)
    section("open_questions")
    gaps = [q for q in prd.open_questions if q.origin not in ("choice", "removed")]
    choices = [q for q in prd.open_questions if q.origin in ("choice", "removed")]
    if choices:  # two groups, so a gap in the evidence isn't mixed up with a decision waiting for a yes
        out.extend(["### Evidence gaps", ""])
    out.extend([f"- {_line(q)}" + (" *(assumption in an approved story)*" if q.origin == "assumption" else "")
                for q in gaps] + [""])
    if choices:
        out.extend(["### Choices to confirm", "", "Nothing in the evidence backs these. Each was written by the model as a decision for the team.", ""])
        out.extend([f"- {q.text.strip()} *({q.source_ref})*" if q.origin == "choice" else
                    f"- {q.text.strip()} *(taken out of {q.source_ref}: no cited item says it)*" for q in choices] + [""])
    if prd.respected_decisions:  # not one of the eleven sections: it only appears when the project has a memory
        out.extend(["## Past decisions kept", ""])
        out.extend([f"- **{d.decision_id}:** {d.how.strip()}" for d in prd.respected_decisions] + [""])
    section("evidence_appendix")
    for e in prd.evidence_appendix:
        where = ", ".join(x for x in (e.source, f"speaker {e.speaker}" if e.speaker else None) if x)
        quoted = " ".join(e.text.split())
        out.append(f"- **{e.id}** ({e.source_type}{', ' + where if where else ''}): {quoted}")
    out.append("")
    return "\n".join(out)
