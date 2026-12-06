"""Stage 3: define. Turn selected problems into features.

Claude writes what needs judgment: the title, user stories, acceptance criteria,
edge cases and out-of-scope items. Our code does everything that has one right
answer (ADR 0004 again, ADR 0024 for this stage):
- which evidence the feature may cite (only what the problem cites, or what the critic vouched for),
- dropping story citations that point at nothing,
- the RICE numbers. Reach, Impact and Confidence are arithmetic on facts we hold,
  so a model never gets to "feel" a score. Effort is left for the PM.

The pipeline runs in three phases:
    1. the problem critic (agents/critic.py) reviews every selected problem, unless it already has
    2. problems the critic called duplicates are folded into the feature of the problem they
       duplicate (when both are selected), so one pain gets one feature
    3. Claude (the main model) writes each feature, then the feature critic
       (agents/feature_critic.py) checks its stories and criteria

A problem the critic drops gets no feature: it comes back in `skipped` with the reason.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from pydantic import BaseModel, Field

from app.agents import critic
from app.agents.critic import Critique, CostBudget, Decision, Searcher
from app.agents.feature_critic import FeatureReview, review_feature
from app.config import settings
from app.ingest.transcript import question_before
from app.llm import StructuredOutputError, call_structured
from app.schemas import (
    AcceptanceCriterion, Evidence, FeatureDraft, FeatureStatus, Problem, RespectedDecision, Rice, Severity, UserStory,
)
from app.decisions import PastDecisions, clean_respected
from app.stages.synthesize import SEVERITY_RANK
from app.store import ProblemStore, StoredProblem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("define_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.define_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- what we hand back ------------------------------------------------------

class ProblemReview(BaseModel):
    """The problem critic's verdict, kept on the feature so the RICE confidence can be traced."""

    outcome: str
    decision: str | None = None
    reason: str | None = None
    evidence_removed: list[str] = Field(default_factory=list)
    evidence_added: list[str] = Field(default_factory=list)
    cost_usd: float = 0.0


class Folded(BaseModel):
    """A problem that was folded into another problem's feature because the critic called it a duplicate."""

    problem_id: str
    title: str
    reason: str = Field(description="The critic's reason for the merge")


class Feature(BaseModel):
    id: str = Field(description="FT-n, where n is the number of the first problem (PR-n) it addresses")
    title: str
    problem_ids: list[str] = Field(description="The problems this feature addresses. The first one is the target the others were folded into")
    folded: list[Folded] = Field(default_factory=list)
    user_stories: list[UserStory]
    acceptance_criteria: list[AcceptanceCriterion]
    edge_cases: list[str]
    out_of_scope: list[str]
    rice: Rice
    problem_review: ProblemReview
    review: FeatureReview
    warnings: list[str] = Field(default_factory=list, description="Things the PM should know before trusting this")
    # Which past decisions (decisions.py) the writer says it kept to. Code dropped any ID it wasn't shown.
    respected_decisions: list[RespectedDecision] = Field(default_factory=list)
    # Review state (Session 20). Define always writes a draft. The PM changes these through
    # PATCH /features/{id} (app/features.py), and the saved copy is the one that counts.
    status: FeatureStatus = FeatureStatus.draft
    reject_reason: str | None = Field(default=None, description="One line. Required when status is rejected")
    stale: bool = Field(default=False, description="True when a file it cited was deleted or re-typed")
    stale_reason: str | None = None


class Skipped(BaseModel):
    problem_id: str
    reason: str


class FeatureResult(BaseModel):
    features: list[Feature]
    skipped: list[Skipped] = Field(default_factory=list)
    cost_usd: float = Field(description="Opus calls (both critics). The Sonnet writing call isn't counted.")
    # Verdicts earned in this run, so the caller can store them. Not part of the JSON answer.
    new_critiques: dict[str, Critique] = Field(default_factory=dict, exclude=True)


# ---- RICE, in code ----------------------------------------------------------

# Intercom's RICE scale for impact: 0.5 low, 1 medium, 2 high, 3 massive.
IMPACT = {Severity.low: 0.5, Severity.medium: 1.0, Severity.high: 2.0, Severity.critical: 3.0}

# How much the critic's decision lowers our confidence. A kept problem is fully trusted.
# A problem the critic had to shrink or restructure is real but less certain. With no
# verdict at all (the critic ran out of steps or money) we are guessing.
VERDICT_FACTOR = {
    Decision.keep: 1.0, Decision.downgrade_severity: 0.9, Decision.merge_with: 0.7, Decision.split: 0.7,
}
NO_VERDICT_FACTOR = 0.5


def source_spread(evidence: list[Evidence]) -> int:
    """How many different files the evidence comes from. One loud source is one file."""
    return len({e.metadata.get("source") or e.source_type.value for e in evidence})


def spread_factor(n_sources: int) -> float:
    return {0: 0.5, 1: 0.6, 2: 0.8}.get(n_sources, 1.0)


def severity_after(problem: Problem, critique: Critique | None) -> Severity:
    v = critique.verdict if critique else None
    if v and v.decision is Decision.downgrade_severity and v.new_severity:
        return v.new_severity
    return problem.severity


def evidence_ids_after(problem: Problem, critique: Critique | None) -> list[str]:
    """What the feature may cite: what the critic vouched for, or the problem's own list if it gave no verdict."""
    v = critique.verdict if critique else None
    return list(v.evidence_ids) if v else list(dict.fromkeys(problem.evidence_ids))


def compute_rice(problems: list[Problem], critiques: list[Critique | None], evidence: list[Evidence]) -> Rice:
    """Reach from the evidence count, Impact from severity, Confidence from the verdict and the source spread.

    `problems[0]` is the feature's own problem. Any others were folded into it as duplicates.
    Impact is the highest severity among them. The verdict factor is the first problem's: the
    others are copies of it, so they add evidence and spread but not extra doubt (ADR 0024).
    """
    problem, critique = problems[0], critiques[0]
    v = critique.verdict if critique else None
    severities = [severity_after(p, c) for p, c in zip(problems, critiques)]
    severity = max(severities, key=lambda sv: SEVERITY_RANK[sv])
    verdict_factor = VERDICT_FACTOR[v.decision] if v else NO_VERDICT_FACTOR
    n_sources = source_spread(evidence)
    sources_factor = spread_factor(n_sources)
    folded = len(problems) - 1
    notes = [
        f"Reach {len(evidence)}: evidence items "
        + ("the critic vouched for" if v else "the problem cites (no critic verdict)")
        + (f", from {len(problems)} problems folded together." if folded else "."),
        f"Impact {IMPACT[severity]}: severity {severity.value}"
        + (f" (the critic lowered it from {problem.severity.value})." if severity != problem.severity and not folded else
           ", the highest of the folded problems." if folded else "."),
        f"Confidence {round(verdict_factor * sources_factor, 2)}: critic "
        + (f"decision {v.decision.value} ({verdict_factor})" if v else f"gave no verdict ({verdict_factor})")
        + f" x {n_sources} source file(s) ({sources_factor}).",
    ]
    return Rice(reach=len(evidence), impact=IMPACT[severity],
                confidence=round(verdict_factor * sources_factor, 2), notes=notes)


# ---- checking what Claude wrote ---------------------------------------------

def clean_stories(stories: list[UserStory], allowed: set[str]) -> tuple[list[UserStory], int]:
    """Drop cited IDs that aren't allowed, and stories left with none. Returns (stories, citations removed)."""
    kept, removed = [], 0
    for s in stories:
        ids = [i for i in dict.fromkeys(s.evidence_ids) if i in allowed]
        removed += len(s.evidence_ids) - len(ids)
        if ids:
            kept.append(s.model_copy(update={"evidence_ids": ids}))
    return kept, removed


def format_items(items: list[Evidence], *, mark_answers: bool = False) -> str:
    """Evidence as tagged blocks for the writer.

    With `mark_answers`, an answer whose question is also in `items` carries `answers="M08-T033"`, so the writer
    can see which turn it replies to (ADR 0030). Off for define, whose briefs stay as they were.

    Like synthesize's `format_evidence`, plus the speaker: a story's persona has to be
    named in the evidence, and in an interview the speaker is who is talking.
    """
    blocks = []
    by_id = {i.id: i for i in items}
    for item in items:
        text = escape(item.text)
        if item.title:
            text = f"Subject: {escape(item.title)}\n{text}"
        attrs = f'id="{escape(item.id, quote=True)}" type="{item.source_type.value}"'
        for key in ("source", "speaker"):
            value = item.metadata.get(key)
            if value:
                attrs += f' {key}="{escape(value, quote=True)}"'
        question = question_before(item, by_id) if mark_answers else None
        if question:
            attrs += f' answers="{escape(question.id, quote=True)}"'
        blocks.append(f"<evidence {attrs}>\n{text}\n</evidence>")
    return "\n\n".join(blocks)


def build_brief(members: list[tuple[StoredProblem, Critique | None]], items: list[Evidence],
                decisions: PastDecisions | None = None) -> str:
    """The user message for the writing call: the problem(s), the critic's notes, the PM's past decisions and the evidence it may cite."""
    parts = []
    for stored, critique in members:
        p = stored.problem
        shown = {
            "title": p.title, "description": p.description, "persona": p.persona,
            "severity": severity_after(p, critique).value, "kind": p.kind.value if p.kind else None,
            "variants": [v.title for v in p.variants],
        }
        parts.append(f'<problem id="{escape(stored.id)}">\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</problem>')
        if critique and critique.verdict:
            parts.append(f'<critic_note problem="{escape(stored.id)}">\n{escape(critique.verdict.reason, quote=False)}\n</critic_note>')
    if decisions:
        parts.append(decisions.block())
    parts.append("The evidence you may cite:\n\n" + format_items(items))
    return "\n\n".join(parts)


def number_of(problem_id: str) -> int:
    return int(problem_id.split("-")[1])


# ---- folding duplicates -------------------------------------------------------

def merge_target(stored: StoredProblem, critique: Critique | None) -> str | None:
    """The ID of the problem the critic says this one duplicates, or None."""
    v = critique.verdict if critique else None
    if v and v.decision is Decision.merge_with and v.merge_target:
        return f"PR-{v.merge_target}"
    return None


def group_problems(
    selected: list[StoredProblem], critiques: dict[str, Critique]
) -> tuple[list[tuple[StoredProblem, list[StoredProblem]]], dict[str, str]]:
    """Fold duplicates into the problem they duplicate. Returns (groups, unselected targets).

    A group is (target, [problems folded into it]). A problem folds only when the critic called
    it a duplicate (`merge_with`) of another problem that is also selected and not dropped. A
    chain (A into B, B into C) ends at C. A cycle (A into B, B into A) folds nothing, because
    neither is the "bigger" problem the critic's rules point at. A problem whose target wasn't
    selected stays on its own, and `unselected` says which target it duplicates, so the PM is told.
    Dropped problems are in no group.
    """
    by_id = {s.id: s for s in selected}

    def alive(pid: str) -> bool:
        c = critiques.get(pid)
        return not (c and c.verdict and c.verdict.decision is Decision.drop)

    def step(pid: str) -> str | None:
        t = merge_target(by_id[pid], critiques.get(pid))
        return t if t in by_id and t != pid and alive(t) else None

    def root(pid: str) -> str:
        seen, cur = {pid}, pid
        while (nxt := step(cur)) is not None:
            if nxt in seen:
                return pid  # a cycle: this problem stays on its own
            seen.add(nxt)
            cur = nxt
        return cur

    members: dict[str, list[StoredProblem]] = {}
    for s in selected:
        if alive(s.id):
            members.setdefault(root(s.id), [])
            if root(s.id) != s.id:
                members[root(s.id)].append(s)
    groups = [(by_id[r], folded) for r, folded in members.items()]
    groups.sort(key=lambda g: number_of(g[0].id))
    unselected = {}
    for target, _ in groups:
        t = merge_target(target, critiques.get(target.id))
        if t and t not in by_id:
            unselected[target.id] = t
    return groups, unselected


# ---- the pipeline -------------------------------------------------------------

def _define_group(
    target: StoredProblem, folded: list[StoredProblem], unselected_target: str | None,
    critiques: dict[str, Critique], evidence_by_id: dict[str, Evidence], budget: CostBudget, *,
    define_prompt: str | None, feature_critic_prompt: str | None, writer_model: str | None,
    decisions: PastDecisions | None = None,
) -> tuple[Feature | None, Skipped | None]:
    """Write and review one feature (one problem, or a target with duplicates folded in). Never raises."""
    members = [target, *folded]
    crits = [critiques.get(m.id) for m in members]
    allowed_ids: list[str] = []
    for m, c in zip(members, crits):
        allowed_ids += evidence_ids_after(m.problem, c)
    allowed_ids = list(dict.fromkeys(allowed_ids))  # the target's own items come first
    items = [evidence_by_id[i] for i in allowed_ids if i in evidence_by_id]
    if not items:
        return None, Skipped(problem_id=target.id, reason="None of its cited evidence exists any more.")

    try:
        draft = call_structured(
            model=writer_model or settings.model_main, system=load_prompt(define_prompt),
            user=build_brief(list(zip(members, crits)), items, decisions), output_model=FeatureDraft)
    except StructuredOutputError as exc:
        return None, Skipped(problem_id=target.id, reason=f"The model didn't return a valid feature: {exc}")

    # Project memory (ADR 0029). The writer says this problem would only bring back a rejected feature:
    # code checks the ID, then saves nothing. An ID that isn't a rejected decision saves nothing either,
    # because the rest of such an answer was written to be ignored.
    if draft.repeats_rejected:
        rejected = {d.id: d for d in (decisions.of_kind("feature_rejected") if decisions else [])}
        hit = rejected.get(draft.repeats_rejected)
        if hit is None:
            return None, Skipped(problem_id=target.id, reason=(
                f"The writer said this repeats a rejected feature ({draft.repeats_rejected}), but the project has no such "
                "rejection in force, so nothing was written. Define it again."))
        return None, Skipped(problem_id=target.id, reason=f"Not defined, it would bring back a feature you rejected. {hit.id}: {hit.text}")

    stories, removed = clean_stories(draft.user_stories, {e.id for e in items})
    if not stories:
        return None, Skipped(problem_id=target.id, reason="No story kept a valid citation.")
    warnings = []
    respected = clean_respected(draft.respected_decisions, decisions.ids if decisions else set())
    if removed:
        warnings.append(f"{removed} cited ID(s) removed from the stories because they weren't in the evidence this feature may cite.")
    assumed = [n for n, s in enumerate(stories, start=1) if s.assumption]
    if assumed:
        warnings.append(f"Stories whose benefit is an assumption, not in the evidence: {assumed}.")

    number = number_of(target.id)
    review = review_feature(
        draft.title, stories, draft.acceptance_criteria, evidence_by_id, budget,
        prompt_version=feature_critic_prompt, label=f"FT-{number}")
    if review.outcome != "review":
        warnings.append(f"The feature critic didn't finish ({review.outcome}), so nothing here was checked.")
    if review.unsupported_stories:
        warnings.append(f"Stories the critic found unsupported: {review.unsupported_stories}.")
    if review.untestable_criteria:
        warnings.append(f"Acceptance criteria the critic found untestable: {review.untestable_criteria}.")
    first = crits[0]
    verdict = first.verdict if first else None
    if not verdict:
        warnings.append(f"The problem critic gave no verdict ({first.outcome if first else 'none'}), so confidence is a guess.")
    if unselected_target:
        warnings.append(f"The critic says this problem duplicates {unselected_target}, which you didn't select. "
                        f"Define {unselected_target} too to get one feature for both.")

    feature = Feature(
        id=f"FT-{number}", title=draft.title, problem_ids=[m.id for m in members],
        folded=[Folded(problem_id=m.id, title=m.problem.title,
                       reason=c.verdict.reason if c and c.verdict else "") for m, c in zip(folded, crits[1:])],
        user_stories=stories, acceptance_criteria=draft.acceptance_criteria,
        edge_cases=draft.edge_cases, out_of_scope=draft.out_of_scope,
        rice=compute_rice([m.problem for m in members], crits, items),
        problem_review=ProblemReview(
            outcome=first.outcome if first else "none", decision=verdict.decision.value if verdict else None,
            reason=verdict.reason if verdict else None,
            evidence_removed=first.evidence_removed if first else [], evidence_added=first.evidence_added if first else [],
            cost_usd=first.cost_usd if first else 0.0),
        review=review, warnings=warnings, respected_decisions=respected)
    return feature, None


def define_features(
    selected: list[StoredProblem], everyone: list[StoredProblem], evidence: list[Evidence],
    search: Searcher, *, cached_critiques: dict[str, Critique] | None = None,
    max_cost_usd: float | None = None, workers: int | None = None,
    define_prompt: str | None = None, feature_critic_prompt: str | None = None, writer_model: str | None = None,
    decisions: PastDecisions | None = None,
) -> FeatureResult:
    """Define a feature for each selected problem, in parallel, folding duplicates together.

    `everyone` is the full list (the critic's duplicate check needs it).
    """
    evidence_by_id = {e.id: e for e in evidence}
    cached_critiques = cached_critiques or {}
    budget = CostBudget(settings.critic_max_cost_usd if max_cost_usd is None else max_cost_usd)
    problems = [s.problem for s in everyone]
    n_workers = max(1, workers or settings.critic_workers)

    def pmap(fn, items):
        if n_workers == 1 or len(items) <= 1:
            return [fn(i) for i in items]
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            return list(pool.map(fn, items))  # map keeps the input order

    # Phase 1: the problem critic, for every selected problem that has no stored verdict.
    def review(stored: StoredProblem) -> Critique:
        return critic.critique_problem(stored.problem, number_of(stored.id), problems, evidence_by_id, search, budget)

    todo = [s for s in selected if s.id not in cached_critiques]
    new = dict(zip([s.id for s in todo], pmap(review, todo)))
    critiques = {**{s.id: cached_critiques[s.id] for s in selected if s.id in cached_critiques}, **new}

    # Phase 2: drop, then fold duplicates into their targets.
    skipped = []
    for s in selected:
        v = critiques[s.id].verdict
        if v and v.decision is Decision.drop:
            skipped.append(Skipped(problem_id=s.id, reason=f"The critic dropped this problem: {v.reason}"))
    groups, unselected = group_problems(selected, critiques)

    # Phase 3: write and review each feature.
    def write(group):
        target, folded = group
        return _define_group(target, folded, unselected.get(target.id), critiques, evidence_by_id, budget,
                             define_prompt=define_prompt, feature_critic_prompt=feature_critic_prompt,
                             writer_model=writer_model, decisions=decisions)

    outcomes = pmap(write, groups)
    features = [f for f, _ in outcomes if f]
    skipped += [k for _, k in outcomes if k]
    skipped.sort(key=lambda k: number_of(k.problem_id))
    spent = sum(c.cost_usd for c in new.values()) + sum(f.review.cost_usd for f in features)
    return FeatureResult(features=features, skipped=skipped, cost_usd=round(spent, 6), new_critiques=new)


class UnknownProblemError(ValueError):
    """problem_ids named problems that aren't in the project's stored list."""


class NoProblemsError(ValueError):
    """Nothing has been synthesized for this project yet."""


def define_for_project(
    problems: ProblemStore, project_id: str, problem_ids: list[str],
    evidence: list[Evidence], search: Searcher, *, exclude: dict[str, str] | None = None,
    decisions: PastDecisions | None = None,
) -> FeatureResult:
    """Look up, define, remember the critic's verdicts. Saving the features is app/features.py's job.

    `exclude` maps a problem ID to why it must not be defined again (a PM already reviewed its
    feature). Those problems cost nothing: the critic never sees them, and they come back in `skipped`.
    """
    everyone = problems.get(project_id)
    if not everyone:
        raise NoProblemsError("No problems yet for this project. Run synthesize (or find_problems) first.")
    if len(set(problem_ids)) > settings.define_max_problems:
        raise ValueError(f"Define at most {settings.define_max_problems} problems at a time.")
    try:
        selected = problems.select(project_id, problem_ids)
    except KeyError as exc:
        raise UnknownProblemError(
            f"Unknown problem ID(s): {', '.join(exc.args[0])}. Known: {', '.join(s.id for s in everyone)}.") from exc
    exclude = exclude or {}
    result = define_features([s for s in selected if s.id not in exclude], everyone, evidence, search,
                             cached_critiques=problems.critiques(project_id), decisions=decisions)
    problems.save_critiques(project_id, result.new_critiques)
    result.skipped = sorted(result.skipped + [Skipped(problem_id=i, reason=why) for i, why in exclude.items()
                                              if i in {s.id for s in selected}],
                            key=lambda k: number_of(k.problem_id))
    return result
