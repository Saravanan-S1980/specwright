"""Saved PRDs, and the one function the API route and the MCP tool call. Session 21, ADR 0027.

    accepted features ──► write (Sonnet) ──► code checks ──► citation checker (Opus) ──► saved as version N

Every run is saved as a new version with its checks attached, even one that fails some: a PM reads
the report and decides. Nothing here edits a PRD after it is written. Writing again makes the next version.
"""

from datetime import datetime

from pydantic import BaseModel, Field, computed_field
from sqlalchemy import func, select

from app.agents.citation_checker import CitationReport, check_prd
from app.agents.critic import CostBudget
from app.config import settings
from app.db import Database, PrdRow, as_utc, database as default_database
from app.features import FeatureStore, list_version_of
from app.schemas import Evidence
from app.stages.define import Feature
from app.stages.prd import CheckResult, Prd, allowed_evidence_ids, render_markdown, run_code_checks, write_prd
from app.store import ProblemStore, StoredProblem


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

    @computed_field
    @property
    def code_checks_passed(self) -> bool:
        return all(c.passed for c in self.code_checks)

    @computed_field
    @property
    def cost_usd(self) -> float:
        """The citation checker's Opus calls. The Sonnet writing call isn't counted, like define's."""
        return self.citations.cost_usd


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


def _summary(record: PrdRecord) -> PrdSummary:
    return PrdSummary(
        version=record.version, created_at=record.created_at, feature_ids=record.feature_ids,
        checks_passed=sum(c.passed for c in record.code_checks), checks_total=len(record.code_checks),
        sentences_checked=len(record.citations.findings), sentences_unsupported=len(record.citations.unsupported),
        sentences_unchecked=len(record.citations.unchecked))


class PrdNotFoundError(KeyError):
    """The project has no PRD yet."""


class PrdStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    @staticmethod
    def _record(row: PrdRow) -> PrdRecord:
        return PrdRecord(
            project_id=row.project_id, version=row.version, created_at=as_utc(row.created_at),
            prd=Prd.model_validate(row.data), markdown=row.markdown,
            code_checks=[CheckResult.model_validate(c) for c in row.code_checks],
            citations=CitationReport.model_validate(row.citations), feature_ids=list(row.feature_ids))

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
            s.flush()  # fills created_at
            return self._record(row)

    def latest(self, project_id: str) -> PrdRecord:
        with self.db.begin() as s:
            row = s.scalar(select(PrdRow).where(PrdRow.project_id == project_id).order_by(PrdRow.version.desc()).limit(1))
            if row is None:
                raise PrdNotFoundError(project_id)
            return self._record(row)

    def history(self, project_id: str) -> list[PrdSummary]:
        """Every version, oldest first, one line each."""
        with self.db.begin() as s:
            rows = s.scalars(select(PrdRow).where(PrdRow.project_id == project_id).order_by(PrdRow.version))
            return [_summary(self._record(r)) for r in rows]


def problems_for(problems: ProblemStore, project_id: str, features: list[Feature]) -> dict[str, list[StoredProblem]]:
    """Feature ID -> the problems it addresses. A feature from an older synthesize run reads that run's list."""
    lists: dict[int, dict[str, StoredProblem]] = {}
    out: dict[str, list[StoredProblem]] = {}
    for f in features:
        version = list_version_of(f.id)
        if version not in lists:
            lists[version] = {s.id: s for s in problems.get(project_id, version)}
        out[f.id] = [lists[version][pid] for pid in f.problem_ids if pid in lists[version]]
    return out


def write_and_save(
    problems: ProblemStore, features: FeatureStore, prds: PrdStore, project_id: str, evidence: list[Evidence],
) -> PrdRecord:
    """What the API route and the MCP tool call. Raises NoAcceptedFeaturesError if no feature is accepted.

    Raises StructuredOutputError if the model never returns a valid draft. The checks never raise:
    a check that can't finish says so in the record.
    """
    accepted = features.require_accepted(project_id)  # the approval gate (ADR 0026)
    evidence_by_id = {e.id: e for e in evidence}
    by_feature = problems_for(problems, project_id, accepted)
    prd = write_prd(accepted, by_feature, evidence_by_id)
    checks = run_code_checks(prd, accepted, by_feature, evidence_by_id, allowed=allowed_evidence_ids(accepted, by_feature))
    citations = check_prd(prd, evidence_by_id, CostBudget(settings.critic_max_cost_usd))
    return prds.save(project_id, prd, checks, citations, [f.id for f in accepted])
