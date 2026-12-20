"""Saved specs, a PM's review of them, and the gate the PRD checks. Session 33, ADR 0047.

    accepted feature ──► write (Sonnet) ──► citation checker (Opus) demotes what it can't support ──► code checks ──► saved as version N
                                                                                                              │
                          the PM reviews every proposal: Confirm, Edit or Reject ◄───────────────────────────┘
                                                                                                              │
                          accept the version (every proposal reviewed) ──► the PRD builds its Functional specification from it

Like a PRD, every run is saved as a new version with its checks attached, and nothing edits a saved spec. A review is
a row of its own (db.SpecReviewRow), so what the writer wrote and what the PM decided stay apart, and the decisions log
(decisions.py) reads those rows without a second copy.

How a PM reviews (the brief, Session 33):
- A `decision`, a `question` or a `check` is reviewed one line at a time (`SpecStore.review`).
- A `default` is accepted a section at a time (`SpecStore.accept_defaults`). It can also be reviewed on its own. There is no way
  to accept every default of a spec in one call, on purpose: the section is the unit.
- Accepting a spec needs every proposal confirmed, edited or rejected (`SpecStore.accept`), a clean set of code checks, and no
  `evidence` line the citation checker never read. Evidence and `feature` lines need no review.

What the PM's three actions mean (ADR 0047):
- confirmed: the line stands as written. A confirmed `question` stays an open item: the PM agrees it is still open.
- edited: the PM's own words replace the line. An edited `question` is an answer. The structured line (a data field, a flow) is
  not changed: the PM's words are what the PRD carries.
- rejected: the line is dropped from the PRD. A reason is optional.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, computed_field
from sqlalchemy import func, select

from app.agents.citation_checker import CitationReport
from app.agents.critic import CostBudget
from app.config import settings
from app.db import (
    Database, SpecAcceptanceRow, SpecReviewRow, SpecRow, as_utc, database as default_database, touch_project, utcnow,
)
from app.decisions import DecisionLog
from app.features import FeatureStore, problems_for
from app.schemas import Evidence, FeatureStatus
from app.stages import specify
from app.stages.define import Feature
from app.stages.prd import CheckResult, FunctionalFeature, FunctionalLine, FunctionalPart, allowed_evidence_ids
from app.stages.specify import ONE_BY_ONE, SECTIONS, TITLES, FeatureSpec, FlowChart
from app.store import ProblemStore

MAX_EDIT_CHARS = 1000
MAX_REASON_CHARS = 300
ACTIONS = {"confirm": "confirmed", "edit": "edited", "reject": "rejected"}  # what the PM clicks -> what is stored
WEIGHTS_IN_ORDER = ("decision", "question", "check", "default")  # the order a PM meets them


class SpecNotFoundError(KeyError):
    """The feature has no spec yet, or not that version."""


class SpecReviewError(ValueError):
    """The review isn't allowed (the API answers 422)."""


class SpecNotAcceptableError(ValueError):
    """The version has a proposal nobody reviewed, a failed check or an unread line. The message says which (the API answers 409)."""


class FeatureNotAcceptedError(ValueError):
    """A spec is written only for an accepted feature (the API answers 409)."""


class SpecsNotReadyError(ValueError):
    """The PRD needs an accepted, current spec for every accepted feature (the API answers 409). The message says which are missing."""


# ---- what a reader sees of one line ---------------------------------------------------------

class LineReview(BaseModel):
    """The newest review of a line."""

    action: Literal["confirmed", "edited", "rejected"]
    text: str | None = None  # the PM's words, for an edit
    reason: str | None = None
    reviewed_by: str
    reviewed_at: datetime
    bulk: bool = False  # accepted together with the other defaults of its section


class ReviewLine(BaseModel):
    """One line of the spec and where it stands. Everything the Spec tab needs to draw a row, so the screen holds no rules."""

    ref: str
    section: str  # a key of SECTIONS
    part: str  # "as_is", "business_rules", "metrics", "flow", ...
    label: str  # for a data field, a metric, a test case or the flow: what it is about. Empty for a plain line
    basis: Literal["evidence", "feature", "proposed"]
    weight: str
    text: str  # as the writer wrote it
    rationale: str
    evidence_ids: list[str]
    feature_refs: list[str]
    flowchart: str | None = None  # Mermaid text, for the flow line
    status: Literal["pending", "confirmed", "edited", "rejected", "none"]  # none: an evidence or feature line, which needs no review
    review: LineReview | None = None

    @property
    def final_text(self) -> str:
        return self.review.text if self.review and self.review.action == "edited" and self.review.text else self.text


def _part_of(ref: str) -> str:
    return ref.split(".")[1]


def _label_of(spec: FeatureSpec, line: specify.SpecLine) -> str:
    item = line.item
    if isinstance(item, specify.DataField):
        return item.name
    if isinstance(item, specify.EvalCase):
        return item.behaviour
    if isinstance(item, FlowChart):
        return "Process flow"
    if line.ref.startswith("evals.metrics."):
        number = int(line.ref.split(".")[2])
        return f"{spec.evals.metrics[number - 1].name}: {line.ref.rsplit('.', 1)[1]}"
    return ""


def review_lines(spec: FeatureSpec, reviews: dict[str, LineReview]) -> list[ReviewLine]:
    """Every line of the spec the writer wrote, in document order, with its review if it has one."""
    out = []
    for line in specify.iter_lines(spec):
        b = line.item
        review = reviews.get(line.ref) if b.basis == "proposed" else None
        status = "none" if b.basis != "proposed" else (review.action if review else "pending")
        out.append(ReviewLine(
            ref=line.ref, section=line.section, part=_part_of(line.ref), label=_label_of(spec, line), basis=b.basis, weight=b.weight,
            text=b.statement(), rationale=b.rationale, evidence_ids=list(b.evidence_ids), feature_refs=list(b.feature_refs),
            flowchart=specify.render_flowchart(b) if isinstance(b, FlowChart) else None, status=status, review=review))
    return out


def pending_counts(lines: list[ReviewLine]) -> dict[str, int]:
    """Proposals still waiting for a review, by weight. Every weight is a key, so a screen can show 0."""
    return {w: sum(l.status == "pending" and l.weight == w for l in lines) for w in WEIGHTS_IN_ORDER}


# ---- a saved spec --------------------------------------------------------------------------

class SpecRecord(BaseModel):
    """A saved spec: the content, what the checks said, and what the PM has decided so far."""

    project_id: str
    feature_id: str
    version: int
    created_at: datetime
    spec: FeatureSpec
    code_checks: list[CheckResult]
    citations: CitationReport
    reviews: dict[str, LineReview] = {}  # ref -> the newest review of that line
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
        """The citation checker's Opus calls. The Sonnet writing call isn't counted, like the PRD's."""
        return self.citations.cost_usd

    @computed_field
    @property
    def lines(self) -> list[ReviewLine]:
        return review_lines(self.spec, self.reviews)

    @computed_field
    @property
    def pending(self) -> dict[str, int]:
        return pending_counts(self.lines)

    @computed_field
    @property
    def markdown(self) -> str:
        """The spec as the writer left it, for export. It is not rewritten as the PM reviews: the PRD carries the reviewed version."""
        return specify.render_markdown(self.spec)

    @property
    def check_blockers(self) -> list[str]:
        """Failed code checks and unread evidence lines, one line each. Nothing a person can fix by reviewing (Session 38 splits these out)."""
        out = []
        for c in self.code_checks:
            if not c.passed:
                out.append(f"Code check {c.name} failed: " + " | ".join(c.problems[:5]) + (f" (and {len(c.problems) - 5} more)" if len(c.problems) > 5 else ""))
        # An evidence line nobody read is a fact nobody checked (its batch ran out of steps or money). Same rule as the PRD's.
        out += [f"Unread evidence line {ref}: the citation checker never read it. Write the spec again." for ref in self.citations.unchecked]
        return out

    @property
    def blockers(self) -> list[str]:
        """Why this version can't be accepted, one line each. Empty means it can."""
        out = self.check_blockers
        waiting = self.pending
        total = sum(waiting.values())
        if total:
            kinds = ", ".join(f"{n} {w}{'s' if n != 1 else ''}" for w in WEIGHTS_IN_ORDER if (n := waiting[w]))
            out.append(f"{total} {'proposal still needs' if total == 1 else 'proposals still need'} a review ({kinds}). "
                       "Confirm, edit or reject each one.")
        return out


class SpecSummary(BaseModel):
    """One feature's newest spec, on one line. The Spec tab's list."""

    feature_id: str
    title: str
    version: int
    created_at: datetime
    versions: int
    accepted: bool
    accepted_version: int | None  # the newest version that was accepted, which may be an older one than `version`
    proposals: int
    reviewed: int
    pending: dict[str, int]
    checks_passed: int
    checks_total: int
    unread: int


def _summary(record: SpecRecord, versions: int, accepted_version: int | None) -> SpecSummary:
    lines = record.lines
    proposals = [l for l in lines if l.basis == "proposed"]
    return SpecSummary(
        feature_id=record.feature_id, title=record.spec.title, version=record.version, created_at=record.created_at, versions=versions,
        accepted=record.accepted, accepted_version=accepted_version, proposals=len(proposals),
        reviewed=sum(l.status != "pending" for l in proposals), pending=pending_counts(lines),
        checks_passed=sum(c.passed for c in record.code_checks), checks_total=len(record.code_checks), unread=len(record.citations.unchecked))


# ---- the store -----------------------------------------------------------------------------

class SpecStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    @staticmethod
    def _record(session, row: SpecRow) -> SpecRecord:
        accepted = session.get(SpecAcceptanceRow, (row.project_id, row.feature_id, row.version))
        reviews: dict[str, LineReview] = {}
        for r in session.scalars(select(SpecReviewRow).where(
                SpecReviewRow.project_id == row.project_id, SpecReviewRow.feature_id == row.feature_id,
                SpecReviewRow.version == row.version).order_by(SpecReviewRow.seq)):
            reviews[r.ref] = LineReview(action=r.action, text=r.text, reason=r.reason, reviewed_by=r.reviewed_by,
                                        reviewed_at=as_utc(r.reviewed_at), bulk=r.bulk)  # the newest row for a ref wins
        return SpecRecord(
            project_id=row.project_id, feature_id=row.feature_id, version=row.version, created_at=as_utc(row.created_at),
            spec=FeatureSpec.model_validate(row.data), code_checks=[CheckResult.model_validate(c) for c in row.code_checks],
            citations=CitationReport.model_validate(row.citations), reviews=reviews,
            accepted_at=as_utc(accepted.accepted_at) if accepted else None, accepted_by=accepted.accepted_by if accepted else None)

    # ---- saving and reading ----

    def save(self, project_id: str, spec: FeatureSpec, code_checks: list[CheckResult], citations: CitationReport) -> SpecRecord:
        """Save as the next version of this feature's spec."""
        with self.db.begin() as s:
            version = (s.scalar(select(func.max(SpecRow.version)).where(
                SpecRow.project_id == project_id, SpecRow.feature_id == spec.feature_id)) or 0) + 1
            row = SpecRow(project_id=project_id, feature_id=spec.feature_id, version=version, data=spec.model_dump(mode="json"),
                          code_checks=[c.model_dump(mode="json") for c in code_checks], citations=citations.model_dump(mode="json"))
            s.add(row)
            touch_project(s, project_id)
            s.flush()  # fills created_at
            return self._record(s, row)

    def get(self, project_id: str, feature_id: str, version: int) -> SpecRecord:
        with self.db.begin() as s:
            row = s.get(SpecRow, (project_id, feature_id, version))
            if row is None:
                raise SpecNotFoundError(f"{feature_id} spec version {version}")
            return self._record(s, row)

    def latest(self, project_id: str, feature_id: str) -> SpecRecord:
        with self.db.begin() as s:
            row = s.scalar(select(SpecRow).where(SpecRow.project_id == project_id, SpecRow.feature_id == feature_id)
                           .order_by(SpecRow.version.desc()).limit(1))
            if row is None:
                raise SpecNotFoundError(feature_id)
            return self._record(s, row)

    def latest_accepted(self, project_id: str, feature_id: str) -> SpecRecord | None:
        """The newest version a PM accepted, or None. The PRD builds its Functional specification from this one."""
        with self.db.begin() as s:
            version = s.scalar(select(func.max(SpecAcceptanceRow.version)).where(
                SpecAcceptanceRow.project_id == project_id, SpecAcceptanceRow.feature_id == feature_id))
            row = s.get(SpecRow, (project_id, feature_id, version)) if version is not None else None
            return self._record(s, row) if row else None

    def summaries(self, project_id: str) -> list[SpecSummary]:
        """The newest spec of every feature that has one, oldest feature first."""
        with self.db.begin() as s:
            ids = list(s.scalars(select(SpecRow.feature_id).where(SpecRow.project_id == project_id).distinct()))
            out = []
            for feature_id in ids:
                newest = s.scalar(select(SpecRow).where(SpecRow.project_id == project_id, SpecRow.feature_id == feature_id)
                                  .order_by(SpecRow.version.desc()).limit(1))
                count = s.scalar(select(func.count()).select_from(SpecRow).where(SpecRow.project_id == project_id, SpecRow.feature_id == feature_id))
                accepted = s.scalar(select(func.max(SpecAcceptanceRow.version)).where(
                    SpecAcceptanceRow.project_id == project_id, SpecAcceptanceRow.feature_id == feature_id))
                out.append(_summary(self._record(s, newest), count, accepted))
        out.sort(key=lambda x: _feature_order(x.feature_id))
        return out

    def versions(self, project_id: str, feature_id: str) -> list[dict]:
        """Every version of one feature's spec, oldest first: when, and whether it was accepted."""
        with self.db.begin() as s:
            rows = list(s.scalars(select(SpecRow).where(SpecRow.project_id == project_id, SpecRow.feature_id == feature_id).order_by(SpecRow.version)))
            return [{"version": r.version, "created_at": as_utc(r.created_at),
                     "accepted": s.get(SpecAcceptanceRow, (project_id, feature_id, r.version)) is not None} for r in rows]

    # ---- reviewing ----

    def review(self, project_id: str, feature_id: str, version: int, ref: str, action: str, *,
               text: str | None = None, reason: str | None = None, by: str = "api") -> SpecRecord:
        """Confirm, edit or reject one proposal. Raises SpecReviewError if it isn't allowed, SpecNotFoundError if there is no such spec.

        A line can be reviewed again until the version is accepted: the newest review is its state, and the log keeps each one.
        """
        if action not in ACTIONS:
            raise SpecReviewError(f"The action must be one of {', '.join(ACTIONS)}, not {action!r}.")
        text, reason = (text or "").strip() or None, (reason or "").strip() or None
        if action == "edit":
            if not text:
                raise SpecReviewError("An edit needs the new text: send `text`.")
            if len(text) > MAX_EDIT_CHARS:
                raise SpecReviewError(f"The edited text must be at most {MAX_EDIT_CHARS} characters.")
        elif text:
            raise SpecReviewError("Text only goes with an edit.")
        if reason and action != "reject":
            raise SpecReviewError("A reason only goes with a rejection.")
        if reason and ("\n" in reason or "\r" in reason or len(reason) > MAX_REASON_CHARS):
            raise SpecReviewError(f"The reason must be one line of at most {MAX_REASON_CHARS} characters.")
        with self.db.begin() as s:
            row = s.get(SpecRow, (project_id, feature_id, version))
            if row is None:
                raise SpecNotFoundError(f"{feature_id} spec version {version}")
            record = self._record(s, row)
            if record.accepted:
                raise SpecReviewError(f"{feature_id} spec version {version} is accepted, so it can't change. Write the spec again for a new version.")
            line = next((l for l in record.lines if l.ref == ref), None)
            if line is None or line.basis != "proposed":
                raise SpecReviewError(f"{ref!r} isn't a proposal of this spec. Only proposed lines are reviewed: evidence and feature lines are not.")
            if action == "edit" and " ".join(text.split()) == " ".join(line.text.split()):
                raise SpecReviewError("That is the writer's text unchanged. Use confirm.")
            s.add(SpecReviewRow(project_id=project_id, feature_id=feature_id, version=version, ref=ref, action=ACTIONS[action], text=text,
                                reason=reason, section=line.section, weight=line.weight, line_text=line.text, bulk=False,
                                reviewed_by=by, reviewed_at=utcnow()))
            touch_project(s, project_id)
            s.flush()
            return self._record(s, row)

    def accept_defaults(self, project_id: str, feature_id: str, version: int, section: str, by: str = "api") -> SpecRecord:
        """Confirm every default of ONE section that nobody has reviewed yet. Decisions, questions and checks are never touched.

        Raises SpecReviewError for an unknown section. A section with no default waiting changes nothing. There is no call that
        does every section: a PM looks at each section before accepting its defaults.
        """
        if section not in SECTIONS:
            raise SpecReviewError(f"The section must be one of {', '.join(SECTIONS)}, not {section!r}.")
        with self.db.begin() as s:
            row = s.get(SpecRow, (project_id, feature_id, version))
            if row is None:
                raise SpecNotFoundError(f"{feature_id} spec version {version}")
            record = self._record(s, row)
            if record.accepted:
                raise SpecReviewError(f"{feature_id} spec version {version} is accepted, so it can't change. Write the spec again for a new version.")
            waiting = [l for l in record.lines if l.section == section and l.weight == "default" and l.status == "pending"]
            now = utcnow()  # one moment for the whole section: the decisions log groups the rows by it
            for line in waiting:
                s.add(SpecReviewRow(project_id=project_id, feature_id=feature_id, version=version, ref=line.ref, action="confirmed", text=None,
                                    reason=None, section=line.section, weight=line.weight, line_text=line.text, bulk=True,
                                    reviewed_by=by, reviewed_at=now))
            if waiting:
                touch_project(s, project_id)
            s.flush()
            return self._record(s, row)

    def accept(self, project_id: str, feature_id: str, version: int, accepted_by: str = "api") -> SpecRecord:
        """Accept one saved version. Raises SpecNotAcceptableError, naming every blocker.

        Accepting a version that is already accepted changes nothing (the first who and when stay).
        """
        with self.db.begin() as s:
            row = s.get(SpecRow, (project_id, feature_id, version))
            if row is None:
                raise SpecNotFoundError(f"{feature_id} spec version {version}")
            record = self._record(s, row)
            if record.accepted:
                return record
            if record.blockers:
                raise SpecNotAcceptableError(
                    f"{feature_id} spec version {version} can't be accepted yet. " + " ".join(f"({n}) {b}" for n, b in enumerate(record.blockers, start=1)))
            s.add(SpecAcceptanceRow(project_id=project_id, feature_id=feature_id, version=version, accepted_at=utcnow(), accepted_by=accepted_by))
            touch_project(s, project_id)
            s.flush()
            return self._record(s, row)

    # ---- the PRD's gate ----

    def require_accepted(self, project_id: str, features: list[Feature]) -> dict[str, SpecRecord]:
        """The PRD's way in: each accepted feature's newest accepted spec, or a SpecsNotReadyError that names every feature that has none.

        A spec counts only while it still matches its feature: if a PM edited the acceptance criteria after accepting the
        spec, the spec's copy is out of date and the PRD would contradict its own scope. That feature is listed too.
        """
        records: dict[str, SpecRecord] = {}
        problems: list[str] = []
        for f in features:
            accepted = self.latest_accepted(project_id, f.id)
            if accepted is None:
                try:
                    newest = self.latest(project_id, f.id)
                except SpecNotFoundError:
                    problems.append(f"{f.id} has no spec. Write one with the specify_feature tool or POST /projects/{project_id}/features/{f.id}/spec.")
                else:
                    waiting = sum(newest.pending.values())
                    problems.append(f"{f.id} has no accepted spec: version {newest.version} " + (
                        f"still has {waiting} proposal{'s' if waiting != 1 else ''} to review." if waiting else "is ready to accept."))
            elif not specify.check_criteria(accepted.spec, f).passed:
                problems.append(f"{f.id}: the acceptance criteria changed after spec version {accepted.version} was accepted. Write the spec again and accept it.")
            else:
                records[f.id] = accepted
        if problems:
            raise SpecsNotReadyError(
                "The PRD can't be written yet: every accepted feature needs an accepted spec. "
                + " ".join(f"({n}) {p}" for n, p in enumerate(problems, start=1))
                + " Review and accept each spec in the Spec tab.")
        return records


def _feature_order(feature_id: str) -> tuple[int, int]:
    """FT-3 before FT-10, and a feature from the first problem list before one from the second (the same order the features use)."""
    import re

    m = re.fullmatch(r"FT-(\d+)(?:-r(\d+))?", feature_id)
    return (int(m.group(2) or 1), int(m.group(1))) if m else (0, 0)


# ---- the PRD's Functional specification, built by code -----------------------------------------

PART_NAMES = {
    "as_is": "As-is", "challenges": "Challenges", "opportunity": "Opportunity", "in_scope": "In scope", "out_of_scope": "Out of scope",
    "description": "Description", "business_rules": "Business rules", "data": "Data", "states_and_transitions": "States and transitions",
    "configuration": "Configuration", "exceptions": "Exceptions and edge cases", "integrations": "Integrations",
    "permissions_and_audit": "Permissions and audit", "reporting": "Reporting", "non_functional": "Non-functional needs",
    "test_cases": "Test cases for the eval set", "open_items": "Open items", "dependencies": "Dependencies",
}


def functional_spec_for(record: SpecRecord) -> FunctionalFeature:
    """One feature's accepted spec as the PRD carries it. Pure code: no model touches it.

    - an `evidence` line stays, with its citations. A `feature` line stays, with where the feature says it.
    - a proposal the PM confirmed becomes a plain statement attributed to the PM's decision. An edited one carries the PM's words.
    - a proposal the PM rejected is dropped.
    - the acceptance criteria are left out: the PRD's Scope already holds them, word for word.
    Raises ValueError if a proposal is still pending (an accepted spec has none, so this means the caller passed the wrong version).
    """
    parts: dict[tuple[str, str], FunctionalPart] = {}
    flowchart: str | None = None
    for line in record.lines:
        if line.status == "pending":
            raise ValueError(f"{record.feature_id} spec version {record.version}: {line.ref} was never reviewed.")
        if line.status == "rejected":
            continue
        if line.part == "flow":
            if line.status == "confirmed":
                flowchart = line.flowchart
                continue
            # An edited flow is the PM's description in words. The drawn chart no longer says what the PM decided, so it isn't shown.
        name = f"Metric: {line.label.rsplit(':', 1)[0]}" if line.ref.startswith("evals.metrics.") else PART_NAMES.get(line.part, "Process flow" if line.part == "flow" else line.part)
        part = parts.setdefault((line.section, name), FunctionalPart(section=line.section, name=name, lines=[]))
        if line.basis == "proposed":
            part.lines.append(FunctionalLine(
                text=line.final_text, basis="decision", label=line.label.rsplit(": ", 1)[1].capitalize() if line.ref.startswith("evals.metrics.") else "",
                decided_by=line.review.reviewed_by, decided_at=line.review.reviewed_at, edited=line.status == "edited",
                open=line.weight == "question" and line.status == "confirmed"))
        else:
            part.lines.append(FunctionalLine(
                text=line.text, basis=line.basis, evidence_ids=list(line.evidence_ids), feature_refs=list(line.feature_refs),
                label=line.label.rsplit(": ", 1)[1].capitalize() if line.ref.startswith("evals.metrics.") else ""))
    order = {s: n for n, s in enumerate(SECTIONS)}
    ordered = sorted(parts.values(), key=lambda p: order[p.section])  # the sort is stable: parts keep document order inside a section
    return FunctionalFeature(feature_id=record.feature_id, title=record.spec.title, spec_version=record.version,
                             parts=[p for p in ordered if p.lines], flowchart=flowchart)


def functional_spec(records: dict[str, SpecRecord], features: list[Feature]) -> list[FunctionalFeature]:
    """The section for every accepted feature, in the features' order."""
    return [functional_spec_for(records[f.id]) for f in features]


# ---- writing a spec: what the API route and the MCP tool call --------------------------------

def specify_and_save(
    problems: ProblemStore, features: FeatureStore, specs: SpecStore, project_id: str, feature_id: str, evidence: list[Evidence],
) -> SpecRecord:
    """Write one accepted feature's spec, check it and save it as the next version.

    Raises FeatureNotFoundError (no such feature), FeatureNotAcceptedError (it isn't accepted yet) or StructuredOutputError (the
    model never returned a valid draft). The checker and the code checks never raise: a step that can't finish says so in the record.
    What the PM decided about earlier specs of this feature is shown to the writer (decisions.py, ADR 0047).
    """
    feature = features.get(project_id, feature_id)
    if feature.status is not FeatureStatus.accepted:
        raise FeatureNotAcceptedError(
            f"{feature_id} is {feature.status.value}, and only an accepted feature gets a spec. "
            f"Accept it first: PATCH /projects/{project_id}/features/{feature_id} with status \"accepted\", or the review_feature tool.")
    evidence_by_id = {e.id: e for e in evidence}
    by_feature = problems_for(problems, project_id, [feature])
    past = DecisionLog(features.db).past_for_spec(project_id, feature_id)
    spec, allowed = specify.write_spec(feature, by_feature[feature_id], evidence_by_id, decisions=past)
    budget = CostBudget(settings.critic_max_cost_usd)
    (checked,), report = specify.verify_specs([spec], evidence_by_id, budget)  # unsupported evidence lines become checks
    checks = specify.run_code_checks(checked, feature, evidence_by_id, allowed)  # on the spec as it will be saved
    return specs.save(project_id, checked, checks, report)
