"""Saved designs, and the one function the API route and the MCP tool call. Session 23, ADR 0031.

    accepted PRD ──► screens, messages, flows (Sonnet) ──► code checks + design critic (Opus)
                          ──► fix loop: failed checks and critic flags go back to the writer, up to 2 rounds ──► saved as version N

Like the PRD, every run is saved as a new version with its checks attached, even one that fails some:
a PM reads the report and decides. Nothing edits a saved design. Writing again makes the next version.

Two things refuse. The start: a design is made only from an ACCEPTED PRD (`NoAcceptedPrdError`), the same way a PRD
is made only from accepted features. And acceptance (Session 26, ADR 0039): a design version whose code checks fail, or
that still has a criterion the design critic flagged, can't be accepted (`DesignNotAcceptableError`), exactly like a PRD.
The prototype builder starts only from an ACCEPTED design. A PM's sign-off is what moves each stage on.
"""

from datetime import datetime

from pydantic import BaseModel, computed_field
from sqlalchemy import func, select

from app.agents.critic import CostBudget
from app.agents.design_critic import DesignReport, review_design
from app.config import settings
from app.db import Database, DesignAcceptanceRow, DesignRow, as_utc, database as default_database, touch_project, utcnow
from app.prds import PrdStore
from app.stages.design import CriterionRef, DesignSpec, render_markdown, run_code_checks, write_design
from app.stages.design_fix import run_fix_loop
from app.stages.prd import CheckResult


class NoAcceptedPrdError(ValueError):
    """The project has no accepted PRD to design from (the API answers 409)."""


class DesignNotFoundError(KeyError):
    """The project has no design yet."""


class DesignNotAcceptableError(ValueError):
    """The version fails a check or still has a criterion the critic flagged. The message says which (the API answers 409)."""


class DesignRecord(BaseModel):
    """A saved design: the spec, the file, and what the checks said."""

    project_id: str
    version: int
    created_at: datetime
    prd_version: int
    spec: DesignSpec
    markdown: str
    code_checks: list[CheckResult]
    review: DesignReport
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

    @property
    def blockers(self) -> list[str]:
        """Why this version can't be accepted, one line each. Empty means it can (ADR 0039, the same rule as a PRD's)."""
        out = []
        for c in self.code_checks:
            if not c.passed:
                out.append(f"Code check {c.name} failed: " + " | ".join(c.problems[:5]) + (f" (and {len(c.problems) - 5} more)" if len(c.problems) > 5 else ""))
        for f in self.review.flagged:
            out.append(f"Unresolved critic flag on {f.criterion}: \"{f.text}\" Critic: {f.reason}")
        # A criterion nobody read is one nobody checked (its review ran out of steps or money, or its feature has no flows).
        for criterion in self.review.unreviewed:
            out.append(f"Unreviewed criterion {criterion}: the design critic never read it. Write the design again.")
        return out

    @computed_field
    @property
    def uncertain_surfaces(self) -> list[CriterionRef]:
        """Criteria the design stage classified without being sure (a feature that set its own surface never lands here)."""
        return self.spec.uncertain_surfaces

    @computed_field
    @property
    def cost_usd(self) -> float:
        """The design critic's Opus calls. The Sonnet writing calls aren't counted, like the PRD's."""
        return self.review.cost_usd


class DesignSummary(BaseModel):
    """One line of the history."""

    version: int
    created_at: datetime
    prd_version: int
    checks_passed: int
    checks_total: int
    screens: int
    flows: int
    criteria_flagged: int
    criteria_unreviewed: int
    system_criteria: int  # tested behind the scenes, not in the design
    uncertain_surfaces: int
    fix_rounds: int
    accepted: bool = False


def _summary(record: DesignRecord) -> DesignSummary:
    return DesignSummary(
        version=record.version, created_at=record.created_at, prd_version=record.prd_version,
        checks_passed=sum(c.passed for c in record.code_checks), checks_total=len(record.code_checks),
        screens=len(record.spec.screens), flows=len(record.spec.flows),
        criteria_flagged=len(record.review.flagged), criteria_unreviewed=len(record.review.unreviewed),
        system_criteria=sum(c.surface == "system" for c in record.spec.criteria),
        uncertain_surfaces=len(record.spec.uncertain_surfaces), fix_rounds=len(record.spec.fix_rounds), accepted=record.accepted)


class DesignStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    @staticmethod
    def _record(session, row: DesignRow) -> DesignRecord:
        accepted = session.get(DesignAcceptanceRow, (row.project_id, row.version))
        return DesignRecord(
            project_id=row.project_id, version=row.version, created_at=as_utc(row.created_at), prd_version=row.prd_version,
            spec=DesignSpec.model_validate(row.data), markdown=row.markdown,
            code_checks=[CheckResult.model_validate(c) for c in row.code_checks],
            review=DesignReport.model_validate(row.review),
            accepted_at=as_utc(accepted.accepted_at) if accepted else None, accepted_by=accepted.accepted_by if accepted else None)

    def save(self, project_id: str, prd_version: int, spec: DesignSpec, code_checks: list[CheckResult],
             review: DesignReport) -> DesignRecord:
        """Save as the next version and render the Markdown with that version in its title."""
        with self.db.begin() as s:
            version = (s.scalar(select(func.max(DesignRow.version)).where(DesignRow.project_id == project_id)) or 0) + 1
            row = DesignRow(
                project_id=project_id, version=version, prd_version=prd_version, data=spec.model_dump(mode="json"),
                markdown=render_markdown(spec, title=f"Design spec, version {version} (from PRD version {prd_version})"),
                code_checks=[c.model_dump(mode="json") for c in code_checks], review=review.model_dump(mode="json"))
            s.add(row)
            touch_project(s, project_id)
            s.flush()  # fills created_at
            return self._record(s, row)

    def latest(self, project_id: str) -> DesignRecord:
        with self.db.begin() as s:
            row = s.scalar(select(DesignRow).where(DesignRow.project_id == project_id).order_by(DesignRow.version.desc()).limit(1))
            if row is None:
                raise DesignNotFoundError(project_id)
            return self._record(s, row)

    def get(self, project_id: str, version: int) -> DesignRecord:
        with self.db.begin() as s:
            row = s.get(DesignRow, (project_id, version))
            if row is None:
                raise DesignNotFoundError(f"{project_id} version {version}")
            return self._record(s, row)

    def latest_accepted(self, project_id: str) -> DesignRecord | None:
        """The newest version a PM accepted, or None. The prototype builder (Session 26) starts from this one."""
        with self.db.begin() as s:
            version = s.scalar(select(func.max(DesignAcceptanceRow.version)).where(DesignAcceptanceRow.project_id == project_id))
            row = s.get(DesignRow, (project_id, version)) if version is not None else None
            return self._record(s, row) if row else None

    def accept(self, project_id: str, version: int, accepted_by: str = "api") -> DesignRecord:
        """Accept one saved version. Raises DesignNotAcceptableError, naming every failed check and flagged criterion.

        Accepting a version that is already accepted changes nothing (the first who and when stay).
        """
        with self.db.begin() as s:
            row = s.get(DesignRow, (project_id, version))
            if row is None:
                raise DesignNotFoundError(f"{project_id} version {version}")
            record = self._record(s, row)
            if record.accepted:
                return record
            if record.blockers:
                raise DesignNotAcceptableError(
                    f"Design version {version} can't be accepted yet. " + " ".join(f"({n}) {b}" for n, b in enumerate(record.blockers, start=1))
                    + " Write the design again for a new version.")
            s.add(DesignAcceptanceRow(project_id=project_id, version=version, accepted_at=utcnow(), accepted_by=accepted_by))
            touch_project(s, project_id)
            s.flush()
            return self._record(s, row)

    def history(self, project_id: str) -> list[DesignSummary]:
        """Every version, oldest first, one line each."""
        with self.db.begin() as s:
            rows = s.scalars(select(DesignRow).where(DesignRow.project_id == project_id).order_by(DesignRow.version))
            return [_summary(self._record(s, r)) for r in rows]


def write_and_save(prds: PrdStore, designs: DesignStore, project_id: str) -> DesignRecord:
    """What the API route and the MCP tool call. Raises NoAcceptedPrdError if no PRD version is accepted.

    Raises StructuredOutputError if the screens never come back valid. The checks, the fix loop and the critic never
    raise: a step that can't finish says so in the record.
    """
    accepted = prds.latest_accepted(project_id)
    if accepted is None:
        raise NoAcceptedPrdError(
            f"Project {project_id!r} has no accepted PRD. Write one (POST /projects/{project_id}/prd), "
            f"then accept a version (POST /projects/{project_id}/prd/{{version}}/accept).")
    budget = CostBudget(settings.critic_max_cost_usd)  # one cap for every review in the loop, not one per review
    # Failed code checks AND the critic's flags go back to the writer, up to two rounds. The report we save is the
    # critic's view of the design we save, never of a round that was thrown away.
    spec, review = run_fix_loop(write_design(accepted.prd), review=lambda s: review_design(s, budget))
    checks = run_code_checks(spec)  # on the design as it will be saved
    review.other_reviews_cost_usd = max(0.0, round(budget.spent_usd - review.cost_usd, 6))  # reviews of designs we didn't keep
    return designs.save(project_id, accepted.version, spec, checks, review)
