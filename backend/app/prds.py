"""Saved PRDs, and the one function the API route and the MCP tool call. Session 21 and 22, ADR 0027 and 0028.

    accepted features ──► write (Sonnet) ──► citation checker (Opus) ──► fix loop, up to 2 rounds ──► code checks ──► saved as version N
                                       ▲
                       past decisions ─┘ (decisions.py)

Every run is saved as a new version with its checks attached, even one that fails some: a PM reads
the report and decides. Nothing edits a saved PRD. Writing again makes the next version.

A PM can then accept a version (`PrdStore.accept`). Acceptance is the one thing here that refuses: a version whose
code checks fail, or that still has a sentence the checker flagged, can't be accepted, and the refusal says which.
"""

from datetime import datetime

from pydantic import BaseModel, Field, computed_field
from sqlalchemy import func, select

from app.agents.citation_checker import CitationReport, check_prd
from app.agents.critic import CostBudget
from app.config import settings
from app.db import Database, PrdAcceptanceRow, PrdRow, as_utc, database as default_database, touch_project, utcnow
from app.decisions import DecisionLog
from app.features import FeatureStore, problems_for  # problems_for lives with the features now: specs.py needs it too
from app.schemas import Evidence
from app.stages.define import Feature
from app.specs import SpecStore, functional_spec
from app.stages.prd import (
    CheckResult, Prd, allowed_evidence_ids, iter_sentences, render_markdown, run_code_checks, write_prd,
)
from app.stages.prd_fix import run_fix_loop
from app.store import ProblemStore


class PrdRecord(BaseModel):
    """A saved PRD: the content, the file, and what the checks said."""

    project_id: str
    version: int
    created_at: datetime
    prd: Prd
    markdown: str
    code_checks: list[CheckResult]
    citations: CitationReport
    feature_ids: list[str]
    accepted_at: datetime | None = None
    accepted_by: str | None = None

    @computed_field
    @property
    def accepted(self) -> bool:
        return self.accepted_at is not None

    @computed_field
    @property
    def code_checks_passed(self) -> bool:
        return all(c.passed for c in self.code_checks)

    @computed_field
    @property
    def cost_usd(self) -> float:
        """The citation checker's Opus calls, re-checks included. The Sonnet writing and fixing calls aren't counted, like define's."""
        return self.citations.cost_usd

    @property
    def blockers(self) -> list[str]:
        """Why this version can't be accepted, one line each. Empty means it can (ADR 0028)."""
        out = []
        for c in self.code_checks:
            if not c.passed:
                out.append(f"Code check {c.name} failed: " + " | ".join(c.problems[:5]) + (f" (and {len(c.problems) - 5} more)" if len(c.problems) > 5 else ""))
        for f in self.citations.unsupported:
            out.append(f"Unresolved checker flag on {f.ref}: \"{f.text}\" Checker: {f.reason}")
        # A fact nobody read is a fact nobody checked (its batch ran out of steps or money). An unread choice doesn't block.
        sentences = {r.ref: r.sentence for r in iter_sentences(self.prd)}
        for ref in self.citations.unchecked:
            sentence = sentences.get(ref)
            if sentence is not None and sentence.kind == "fact":
                out.append(f"Unread fact on {ref}: \"{sentence.text}\" The checker never read it. Write the PRD again.")
        return out


class PrdSummary(BaseModel):
    """One line of the history."""

    version: int
    created_at: datetime
    feature_ids: list[str]
    checks_passed: int
    checks_total: int
    sentences_checked: int
    sentences_unsupported: int
    sentences_unchecked: int
    # The fix loop (Session 22): supported sentences at the start, then after each round.
    supported_by_round: list[int] = Field(default_factory=list)
    fix_rounds: int = 0
    accepted: bool = False


def _summary(record: PrdRecord) -> PrdSummary:
    rounds = record.citations.rounds
    supported = sum(f.supported for f in record.citations.findings)
    by_round = ([rounds[0].supported_before] + [r.supported_after for r in rounds]) if rounds else [supported]
    return PrdSummary(
        version=record.version, created_at=record.created_at, feature_ids=record.feature_ids,
        checks_passed=sum(c.passed for c in record.code_checks), checks_total=len(record.code_checks),
        sentences_checked=len(record.citations.findings), sentences_unsupported=len(record.citations.unsupported),
        sentences_unchecked=len(record.citations.unchecked), supported_by_round=by_round, fix_rounds=len(rounds),
        accepted=record.accepted)


class PrdNotFoundError(KeyError):
    """The project has no PRD yet, or not that version."""


class PrdNotAcceptableError(ValueError):
    """The version fails a check or still has a flagged sentence. The message says which (the API answers 409)."""


class PrdStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    @staticmethod
    def _record(session, row: PrdRow) -> PrdRecord:
        accepted = session.get(PrdAcceptanceRow, (row.project_id, row.version))
        return PrdRecord(
            project_id=row.project_id, version=row.version, created_at=as_utc(row.created_at),
            prd=Prd.model_validate(row.data), markdown=row.markdown,
            code_checks=[CheckResult.model_validate(c) for c in row.code_checks],
            citations=CitationReport.model_validate(row.citations), feature_ids=list(row.feature_ids),
            accepted_at=as_utc(accepted.accepted_at) if accepted else None, accepted_by=accepted.accepted_by if accepted else None)

    def save(self, project_id: str, prd: Prd, code_checks: list[CheckResult], citations: CitationReport,
             feature_ids: list[str]) -> PrdRecord:
        """Save as the next version and render the Markdown with that version in its title."""
        with self.db.begin() as s:
            version = (s.scalar(select(func.max(PrdRow.version)).where(PrdRow.project_id == project_id)) or 0) + 1
            row = PrdRow(project_id=project_id, version=version, data=prd.model_dump(mode="json"),
                         markdown=render_markdown(prd, title=f"Product requirements document, version {version}"),
                         code_checks=[c.model_dump(mode="json") for c in code_checks],
                         citations=citations.model_dump(mode="json"), feature_ids=feature_ids)
            s.add(row)
            touch_project(s, project_id)
            s.flush()  # fills created_at
            return self._record(s, row)

    def latest(self, project_id: str) -> PrdRecord:
        with self.db.begin() as s:
            row = s.scalar(select(PrdRow).where(PrdRow.project_id == project_id).order_by(PrdRow.version.desc()).limit(1))
            if row is None:
                raise PrdNotFoundError(project_id)
            return self._record(s, row)

    def latest_accepted(self, project_id: str) -> PrdRecord | None:
        """The newest version a PM accepted, or None. The design stage (Session 23) starts from this one."""
        with self.db.begin() as s:
            version = s.scalar(select(func.max(PrdAcceptanceRow.version)).where(PrdAcceptanceRow.project_id == project_id))
            row = s.get(PrdRow, (project_id, version)) if version is not None else None
            return self._record(s, row) if row else None

    def get(self, project_id: str, version: int) -> PrdRecord:
        with self.db.begin() as s:
            row = s.get(PrdRow, (project_id, version))
            if row is None:
                raise PrdNotFoundError(f"{project_id} version {version}")
            return self._record(s, row)

    def accept(self, project_id: str, version: int, accepted_by: str = "api") -> PrdRecord:
        """Accept one saved version. Raises PrdNotAcceptableError, naming every failed check and flagged sentence.

        Accepting a version that is already accepted changes nothing (the first who and when stay).
        """
        with self.db.begin() as s:
            row = s.get(PrdRow, (project_id, version))
            if row is None:
                raise PrdNotFoundError(f"{project_id} version {version}")
            record = self._record(s, row)
            if record.accepted:
                return record
            if record.blockers:
                raise PrdNotAcceptableError(
                    f"PRD version {version} can't be accepted yet. " + " ".join(f"({n}) {b}" for n, b in enumerate(record.blockers, start=1))
                    + " Write the PRD again for a new version, or edit the features and write again.")
            s.add(PrdAcceptanceRow(project_id=project_id, version=version, accepted_at=utcnow(), accepted_by=accepted_by))
            touch_project(s, project_id)
            s.flush()
            return self._record(s, row)

    def history(self, project_id: str) -> list[PrdSummary]:
        """Every version, oldest first, one line each."""
        with self.db.begin() as s:
            rows = s.scalars(select(PrdRow).where(PrdRow.project_id == project_id).order_by(PrdRow.version))
            return [_summary(self._record(s, r)) for r in rows]


def write_and_save(
    problems: ProblemStore, features: FeatureStore, prds: PrdStore, project_id: str, evidence: list[Evidence],
    specs: SpecStore | None = None,
) -> PrdRecord:
    """What the API route and the MCP tool call. Raises NoAcceptedFeaturesError if no feature is accepted.

    Raises SpecsNotReadyError if any accepted feature has no accepted spec (Session 33, ADR 0047): the PRD's Functional
    specification is built from those specs, and nothing is written, so no model call is spent on a PRD that can't be made.

    Raises StructuredOutputError if the model never returns a valid draft. The checks and the fix loop
    never raise: a step that can't finish says so in the record.
    """
    accepted = features.require_accepted(project_id)  # the approval gate (ADR 0026)
    specs = specs or SpecStore(features.db)
    accepted_specs = specs.require_accepted(project_id, accepted)  # the second gate: every accepted feature has an accepted spec
    built = functional_spec(accepted_specs, accepted)  # code builds it, from what the PM reviewed
    evidence_by_id = {e.id: e for e in evidence}
    by_feature = problems_for(problems, project_id, accepted)
    allowed = allowed_evidence_ids(accepted, by_feature, evidence_by_id)  # plus the question before each answer (ADR 0030)
    past = DecisionLog(features.db).past(project_id)  # what the PM already decided (ADR 0029)
    prd = write_prd(accepted, by_feature, evidence_by_id, decisions=past, functional_spec=built)
    budget = CostBudget(settings.critic_max_cost_usd)  # one cap for the first read and every re-check
    citations = check_prd(prd, evidence_by_id, budget)
    prd, citations = run_fix_loop(prd, citations, evidence_by_id, allowed, budget)  # ADR 0028
    checks = run_code_checks(prd, accepted, by_feature, evidence_by_id, allowed=allowed, functional_spec=built)  # on the PRD as it will be saved
    return prds.save(project_id, prd, checks, citations, [f.id for f in accepted])
