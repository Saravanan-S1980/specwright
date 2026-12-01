"""Stage 3: define. Turn selected problems into features.

Claude writes what needs judgment: the title, user stories, acceptance criteria,
edge cases and out-of-scope items. Our code does everything that has one right
answer (ADR 0004 again, ADR 0024 for this stage):
- which evidence the feature may cite (only what the problem cites, or what the critic vouched for),
- dropping story citations that point at nothing,
- the RICE numbers. Reach, Impact and Confidence are arithmetic on facts we hold,
  so a model never gets to "feel" a score. Effort is left for the PM.

For each selected problem the pipeline runs three steps:
    1. the problem critic (agents/critic.py) reviews the problem, unless it already has
    2. Claude (the main model) writes the feature
    3. the feature critic (agents/feature_critic.py) checks stories and criteria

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
from app.llm import StructuredOutputError, call_structured
from app.schemas import (
    AcceptanceCriterion, Evidence, FeatureDraft, Problem, Rice, Severity, UserStory,
)
from app.stages.synthesize import format_evidence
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


class Feature(BaseModel):
    id: str = Field(description="FT-n, where n is the number of the problem (PR-n) it was written from")
    title: str
    problem_ids: list[str] = Field(description="The problems this feature addresses")
    user_stories: list[UserStory]
    acceptance_criteria: list[AcceptanceCriterion]
    edge_cases: list[str]
    out_of_scope: list[str]
    rice: Rice
    problem_review: ProblemReview
    review: FeatureReview
    warnings: list[str] = Field(default_factory=list, description="Things the PM should know before trusting this")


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


def compute_rice(problem: Problem, critique: Critique | None, evidence: list[Evidence]) -> Rice:
    """Reach from the evidence count, Impact from severity, Confidence from the verdict and the source spread."""
    v = critique.verdict if critique else None
    severity = severity_after(problem, critique)
    verdict_factor = VERDICT_FACTOR[v.decision] if v else NO_VERDICT_FACTOR
    n_sources = source_spread(evidence)
    sources_factor = spread_factor(n_sources)
    notes = [
        f"Reach {len(evidence)}: evidence items " + ("the critic vouched for" if v else "the problem cites (no critic verdict)") + ".",
        f"Impact {IMPACT[severity]}: severity {severity.value}"
        + (f" (the critic lowered it from {problem.severity.value})." if severity != problem.severity else "."),
        f"Confidence {round(verdict_factor * sources_factor, 2)}: critic "
        + (f"decision {v.decision.value} ({verdict_factor})" if v else f"gave no verdict ({verdict_factor})")
        + f" x {n_sources} source file(s) ({sources_factor}).",
    ]
    return Rice(reach=len(evidence), impact=IMPACT[severity], confidence=round(verdict_factor * sources_factor, 2),
                notes=notes)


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


def build_brief(stored: StoredProblem, critique: Critique | None, items: list[Evidence]) -> str:
    """The user message for the writing call: the problem, the critic's note and the evidence it may cite."""
    p = stored.problem
    shown = {
        "title": p.title, "description": p.description, "persona": p.persona,
        "severity": severity_after(p, critique).value, "kind": p.kind.value if p.kind else None,
        "variants": [v.title for v in p.variants],
    }
    parts = [f'<problem id="{escape(stored.id)}">\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</problem>']
    if critique and critique.verdict:
        parts.append(f"<critic_note>\n{escape(critique.verdict.reason, quote=False)}\n</critic_note>")
    parts.append("The evidence you may cite:\n\n" + format_evidence(items))
    return "\n\n".join(parts)


def number_of(problem_id: str) -> int:
    return int(problem_id.split("-")[1])


# ---- the pipeline -------------------------------------------------------------

def _define_one(
    stored: StoredProblem, everyone: list[StoredProblem], evidence_by_id: dict[str, Evidence],
    search: Searcher, budget: CostBudget, cached: Critique | None, *,
    define_prompt: str | None, feature_critic_prompt: str | None, writer_model: str | None,
) -> tuple[Feature | None, Skipped | None, Critique | None]:
    """The three steps for one problem. Never raises: a failure comes back as `Skipped`."""
    number = number_of(stored.id)
    problems = [s.problem for s in everyone]

    critique = cached
    new_critique = None
    if critique is None:
        critique = new_critique = critic.critique_problem(
            stored.problem, number, problems, evidence_by_id, search, budget)
    verdict = critique.verdict

    if verdict and verdict.decision is Decision.drop:
        return None, Skipped(problem_id=stored.id, reason=f"The critic dropped this problem: {verdict.reason}"), new_critique

    allowed_ids = evidence_ids_after(stored.problem, critique)
    items = [evidence_by_id[i] for i in allowed_ids if i in evidence_by_id]
    if not items:
        return None, Skipped(problem_id=stored.id, reason="None of its cited evidence exists any more."), new_critique

    try:
        draft = call_structured(
            model=writer_model or settings.model_main, system=load_prompt(define_prompt),
            user=build_brief(stored, critique, items), output_model=FeatureDraft)
    except StructuredOutputError as exc:
        return None, Skipped(problem_id=stored.id, reason=f"The model didn't return a valid feature: {exc}"), new_critique

    stories, removed = clean_stories(draft.user_stories, {e.id for e in items})
    if not stories:
        return None, Skipped(problem_id=stored.id, reason="No story kept a valid citation."), new_critique
    warnings = []
    if removed:
        warnings.append(f"{removed} cited ID(s) removed from the stories because they weren't in the evidence this feature may cite.")

    review = review_feature(
        draft.title, stories, draft.acceptance_criteria, evidence_by_id, budget,
        prompt_version=feature_critic_prompt, label=f"FT-{number}")
    if review.outcome != "review":
        warnings.append(f"The feature critic didn't finish ({review.outcome}), so nothing here was checked.")
    if review.unsupported_stories:
        warnings.append(f"Stories the critic found unsupported: {review.unsupported_stories}.")
    if review.untestable_criteria:
        warnings.append(f"Acceptance criteria the critic found untestable: {review.untestable_criteria}.")
    if not verdict:
        warnings.append(f"The problem critic gave no verdict ({critique.outcome}), so confidence is a guess.")

    feature = Feature(
        id=f"FT-{number}", title=draft.title, problem_ids=[stored.id], user_stories=stories,
        acceptance_criteria=draft.acceptance_criteria, edge_cases=draft.edge_cases,
        out_of_scope=draft.out_of_scope, rice=compute_rice(stored.problem, critique, items),
        problem_review=ProblemReview(
            outcome=critique.outcome, decision=verdict.decision.value if verdict else None,
            reason=verdict.reason if verdict else None, evidence_removed=critique.evidence_removed,
            evidence_added=critique.evidence_added, cost_usd=critique.cost_usd),
        review=review, warnings=warnings)
    return feature, None, new_critique


def define_features(
    selected: list[StoredProblem], everyone: list[StoredProblem], evidence: list[Evidence],
    search: Searcher, *, cached_critiques: dict[str, Critique] | None = None,
    max_cost_usd: float | None = None, workers: int | None = None,
    define_prompt: str | None = None, feature_critic_prompt: str | None = None, writer_model: str | None = None,
) -> FeatureResult:
    """Define a feature for each selected problem, in parallel. `everyone` is the full list (duplicate checks need it)."""
    evidence_by_id = {e.id: e for e in evidence}
    cached_critiques = cached_critiques or {}
    budget = CostBudget(settings.critic_max_cost_usd if max_cost_usd is None else max_cost_usd)

    def run(stored: StoredProblem):
        return _define_one(stored, everyone, evidence_by_id, search, budget, cached_critiques.get(stored.id),
                           define_prompt=define_prompt, feature_critic_prompt=feature_critic_prompt,
                           writer_model=writer_model)

    n_workers = max(1, workers or settings.critic_workers)
    if n_workers == 1 or len(selected) == 1:
        outcomes = [run(s) for s in selected]
    else:
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            outcomes = list(pool.map(run, selected))  # map keeps the input order

    features = [f for f, _, _ in outcomes if f]
    new = {s.id: c for s, (_, _, c) in zip(selected, outcomes) if c}
    spent = sum(c.cost_usd for c in new.values()) + sum(f.review.cost_usd for f in features)
    return FeatureResult(features=features, skipped=[k for _, k, _ in outcomes if k],
                         cost_usd=round(spent, 6), new_critiques=new)


class UnknownProblemError(ValueError):
    """problem_ids named problems that aren't in the project's stored list."""


class NoProblemsError(ValueError):
    """Nothing has been synthesized for this project yet."""


def define_for_project(
    problems: ProblemStore, project_id: str, problem_ids: list[str],
    evidence: list[Evidence], search: Searcher,
) -> FeatureResult:
    """What the API route and the MCP tool both call: look up, define, remember the critic's verdicts."""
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
    result = define_features(selected, everyone, evidence, search,
                             cached_critiques=problems.critiques(project_id))
    problems.save_critiques(project_id, result.new_critiques)
    return result
