"""Features as records a PM can edit and approve. Session 20, ADR 0026.

Define (stages/define.py) writes features. Until now they were handed back and forgotten. Here they
are saved, each with a review status, and every change a person makes is kept:

    draft ──► accepted
      │   ◄──
      └────► rejected (needs a one-line reason)

Only `accepted` features go on to the PRD (`FeatureStore.require_accepted`, which Session 21 calls).
The model never changes a saved feature. Only PATCH does, and every PATCH writes history rows:
who, when, the old value and the new value, one row per field that changed.

`stale` is a flag next to the status, not a fourth status, so a feature can be "accepted and stale".
It is set by the evidence store when a file a feature cited is deleted or re-typed (store.py).
"""

import re
from datetime import datetime
from typing import Any, get_args

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.decisions import DecisionLog
from app.db import Database, FeatureHistoryRow, FeatureRow, as_utc, database as default_database, touch_project, utcnow
from app.schemas import AcceptanceCriterion, FeatureStatus, Surface, UserStory
from app.stages.define import Feature, FeatureResult, define_for_project
from app.store import ProblemStore, StoredProblem

MAX_REASON_CHARS = 300
SURFACES = get_args(Surface)  # ("screen", "message", "system")


class FeatureNotFoundError(KeyError):
    """No feature with that ID in the project."""


class FeatureEditError(ValueError):
    """The edit isn't allowed (the API answers 422)."""


class NoAcceptedFeaturesError(ValueError):
    """The PRD needs at least one accepted feature, and the project has none (the API answers 409)."""


class FeaturePatch(BaseModel):
    """What a PM may change. Send only the fields you want to change.

    Reach, Impact and Confidence aren't here on purpose: they are computed from the evidence.
    Effort is the PM's number, and the RICE score follows from it.
    """

    model_config = ConfigDict(extra="forbid")  # a typo like "stories" is a 422, not a silent no-op

    title: str | None = Field(default=None, max_length=200)
    user_stories: list[UserStory] | None = Field(default=None, min_length=1)
    acceptance_criteria: list[AcceptanceCriterion] | None = Field(default=None, min_length=1)
    effort: float | None = Field(default=None, gt=0, description="Person-months. The RICE score is computed from it")
    status: FeatureStatus | None = None
    reason: str | None = Field(default=None, description="One line. Required with status rejected, refused otherwise")
    # There are no logins yet, so this is whatever the caller says. The MCP tools record "mcp".
    changed_by: str = Field(default="api", min_length=1, max_length=80)

    def has_changes(self) -> bool:
        return any(v is not None for v in (self.title, self.user_stories, self.acceptance_criteria,
                                           self.effort, self.status, self.reason))


class HistoryEntry(BaseModel):
    seq: int
    feature_id: str
    changed_at: datetime
    changed_by: str
    field: str
    old_value: Any
    new_value: Any


def feature_id_for(problem_id: str, list_version: int) -> str:
    """FT-3 for problem PR-3 of the first problem list, FT-3-r2 for PR-3 of the second.

    Each synthesize run numbers its problems from PR-1 again, so FT-3 alone would be ambiguous (ADR 0026).
    """
    n = int(problem_id.split("-")[1])
    return f"FT-{n}" if list_version <= 1 else f"FT-{n}-r{list_version}"


def list_version_of(feature_id: str) -> int:
    """The problem list a feature came from: 2 for FT-3-r2, 1 for FT-3. The inverse of feature_id_for."""
    match = re.fullmatch(r"FT-\d+-r(\d+)", feature_id)
    return int(match.group(1)) if match else 1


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


def _to_feature(row: FeatureRow) -> Feature:
    # The review columns are the truth. The same fields inside `data` are only a copy from the last save.
    return Feature.model_validate({**row.data, "status": row.status, "reject_reason": row.reject_reason,
                                   "stale": bool(row.stale), "stale_reason": row.stale_reason})


def _dump(items: list[BaseModel]) -> list[dict]:
    return [i.model_dump(mode="json") for i in items]


class FeatureStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    # ---- reading ----

    def get(self, project_id: str, feature_id: str) -> Feature:
        with self.db.begin() as s:
            row = s.get(FeatureRow, (project_id, feature_id))
            if row is None:
                raise FeatureNotFoundError(feature_id)
            return _to_feature(row)

    def list_features(self, project_id: str) -> list[Feature]:
        """Every feature in the project: oldest problem list first, then by problem number."""
        with self.db.begin() as s:
            rows = list(s.scalars(select(FeatureRow).where(FeatureRow.project_id == project_id)))
            rows.sort(key=lambda r: (r.list_version, int(re.match(r"FT-(\d+)", r.id).group(1))))
            return [_to_feature(r) for r in rows]

    def history(self, project_id: str, feature_id: str) -> list[HistoryEntry]:
        """Every change to one feature, oldest first."""
        with self.db.begin() as s:
            if s.get(FeatureRow, (project_id, feature_id)) is None:
                raise FeatureNotFoundError(feature_id)
            rows = s.scalars(select(FeatureHistoryRow).where(
                FeatureHistoryRow.project_id == project_id, FeatureHistoryRow.feature_id == feature_id
            ).order_by(FeatureHistoryRow.seq))
            return [HistoryEntry(seq=r.seq, feature_id=r.feature_id, changed_at=as_utc(r.changed_at),
                                 changed_by=r.changed_by, field=r.field, old_value=r.old_value,
                                 new_value=r.new_value) for r in rows]

    # ---- the approval gate ----

    def accepted(self, project_id: str) -> list[Feature]:
        """The features a PM accepted. A stale one is still listed: its `stale` flag is the caller's to check."""
        return [f for f in self.list_features(project_id) if f.status is FeatureStatus.accepted]

    def require_accepted(self, project_id: str) -> list[Feature]:
        """The PRD stage's way in: the accepted features, or a NoAcceptedFeaturesError that says what to do."""
        everything = self.list_features(project_id)
        accepted = [f for f in everything if f.status is FeatureStatus.accepted]
        if accepted:
            return accepted
        counts = {s.value: sum(f.status is s for f in everything) for s in FeatureStatus}
        have = (f"The project has {counts['draft']} draft and {counts['rejected']} rejected feature(s)."
                if everything else "The project has no features yet. Run define first.")
        raise NoAcceptedFeaturesError(
            "No accepted features, so there is nothing to write a PRD from. " + have +
            f" Accept at least one: PATCH /projects/{project_id}/features/<id> with status \"accepted\", "
            "or the review_feature tool.")

    # ---- saving what define wrote ----

    @staticmethod
    def _replaceable(session, row: FeatureRow) -> bool:
        """A feature nobody has touched can be rewritten by a second define. One a person reviewed or edited can't."""
        if row.status != FeatureStatus.draft.value:
            return False
        touched = session.scalar(select(FeatureHistoryRow.seq).where(
            FeatureHistoryRow.project_id == row.project_id, FeatureHistoryRow.feature_id == row.id,
            FeatureHistoryRow.changed_by != "system").limit(1))  # "system" rows are only stale marks
        return touched is None

    def protected(self, project_id: str, list_version: int, problem_ids: list[str]) -> dict[str, str]:
        """Problem ID -> why define must not rewrite its feature. Empty when every feature is untouched or new."""
        out: dict[str, str] = {}
        with self.db.begin() as s:
            for problem_id in problem_ids:
                if not re.fullmatch(r"PR-\d+", problem_id):
                    continue  # define_for_project reports unknown IDs
                feature_id = feature_id_for(problem_id, list_version)
                row = s.get(FeatureRow, (project_id, feature_id))
                if row is not None and not self._replaceable(s, row):
                    out[problem_id] = (
                        f"{feature_id} already exists (status {row.status}) and a person has reviewed or edited it, "
                        f"so it was not rewritten. Change it with PATCH /projects/{project_id}/features/{feature_id}, "
                        "or the review_feature tool.")
        return out

    def save_defined(self, project_id: str, features: list[Feature], list_version: int) -> list[Feature]:
        """Save fresh drafts under their final IDs. Returns the ones saved, with those IDs.

        A draft nobody touched is overwritten. Anything else is kept as it is (the caller already
        filtered those out with `protected`, so skipping here only matters if two runs race).
        """
        saved = []
        with self.db.begin() as s:
            for feature in features:
                feature_id = feature_id_for(feature.problem_ids[0], list_version)
                fresh = feature.model_copy(update={
                    "id": feature_id, "status": FeatureStatus.draft, "reject_reason": None,
                    "stale": False, "stale_reason": None})
                row = s.get(FeatureRow, (project_id, feature_id))
                if row is not None and not self._replaceable(s, row):
                    continue
                if row is None:
                    s.add(FeatureRow(project_id=project_id, id=feature_id, list_version=list_version,
                                     status="draft", stale=False, data=fresh.model_dump(mode="json")))
                else:
                    row.data, row.status, row.reject_reason = fresh.model_dump(mode="json"), "draft", None
                    row.stale, row.stale_reason, row.updated_at = False, None, utcnow()
                saved.append(fresh)
            touch_project(s, project_id)
        return saved

    # ---- editing ----

    def edit(self, project_id: str, feature_id: str, patch: FeaturePatch,
             known_evidence_ids: set[str] | None = None) -> Feature:
        """Apply a PATCH. Every field that really changes gets a history row. Raises FeatureEditError if not allowed.

        `known_evidence_ids` is every evidence ID in the project. Pass it whenever stories may be edited:
        a story that cites an ID nobody has is refused, so a person can't add a citation to nothing.
        """
        if not patch.has_changes():
            raise FeatureEditError("Nothing to change. Send at least one of: title, user_stories, "
                                   "acceptance_criteria, effort, status (with reason if rejecting).")
        with self.db.begin() as s:
            row = s.get(FeatureRow, (project_id, feature_id))
            if row is None:
                raise FeatureNotFoundError(feature_id)
            old = _to_feature(row)
            new = old.model_copy(deep=True)
            changes: list[tuple[str, Any, Any]] = []  # (field, old value, new value), all JSON-able

            def change(name: str, before: Any, after: Any) -> None:
                if before != after:
                    changes.append((name, before, after))

            if patch.title is not None:
                title = patch.title.strip()
                if not title:
                    raise FeatureEditError("The title can't be empty.")
                change("title", old.title, title)
                new.title = title

            if patch.user_stories is not None:
                if known_evidence_ids is not None:
                    unknown = sorted({i for st in patch.user_stories for i in st.evidence_ids} - known_evidence_ids)
                    if unknown:
                        raise FeatureEditError(
                            f"These evidence IDs aren't in the project: {', '.join(unknown)}. "
                            "A story can only cite evidence that exists.")
                    # Every citation was just checked, so none can be broken any more.
                    new.stale, new.stale_reason = False, None
                change("user_stories", _dump(old.user_stories), _dump(patch.user_stories))
                new.user_stories = patch.user_stories

            if patch.acceptance_criteria is not None:
                change("acceptance_criteria", _dump(old.acceptance_criteria), _dump(patch.acceptance_criteria))
                new.acceptance_criteria = patch.acceptance_criteria

            if patch.effort is not None and patch.effort != old.rice.effort:
                change("effort", old.rice.effort, patch.effort)
                # The score isn't stored: Rice.score is worked out from these fields each time it is read.
                notes = [n for n in old.rice.notes if not n.startswith("Effort ")]
                notes.append(f"Effort {patch.effort:g} person-months, set by {patch.changed_by}.")
                new.rice = old.rice.model_copy(update={"effort": patch.effort, "notes": notes})

            target = patch.status or old.status
            reason = (patch.reason or "").strip() or None
            if reason and target is not FeatureStatus.rejected:
                raise FeatureEditError("A reason only goes with status rejected.")
            if target is FeatureStatus.rejected:
                # Keep the earlier reason if this edit is only about something else.
                reason = reason or (old.reject_reason if old.status is FeatureStatus.rejected else None)
                if not reason:
                    raise FeatureEditError("A rejected feature needs a one-line reason: send `reason` with status rejected.")
                if "\n" in reason or "\r" in reason or len(reason) > MAX_REASON_CHARS:
                    raise FeatureEditError(f"The reason must be one line of at most {MAX_REASON_CHARS} characters.")
            change("status", old.status.value, target.value)
            change("reject_reason", old.reject_reason, reason)
            new.status, new.reject_reason = target, reason

            change("stale", old.stale, new.stale)
            change("stale_reason", old.stale_reason, new.stale_reason)

            if not changes:
                return old  # the PATCH asked for what is already true
            row.data = new.model_dump(mode="json")
            row.status, row.reject_reason = new.status.value, new.reject_reason
            row.stale, row.stale_reason, row.updated_at = new.stale, new.stale_reason, utcnow()
            now = utcnow()
            for name, before, after in changes:
                s.add(FeatureHistoryRow(project_id=project_id, feature_id=feature_id, changed_at=now,
                                        changed_by=patch.changed_by, field=name, old_value=before, new_value=after))
            touch_project(s, project_id)
            return new

    def set_surfaces(self, project_id: str, rulings: dict[str, str], changed_by: str,
                     known_evidence_ids: set[str] | None = None) -> list[Feature]:
        """Save a person's rulings on where criteria happen. `rulings` maps a criterion ID like FT-4.AC6 to a surface.

        This is a PATCH of `acceptance_criteria` made for you: it changes only the surface of the criteria you name
        and goes through `edit`, so each feature gets a history row with who, when, the old list and the new one.
        A criterion with a saved surface is never classified again by the design stage (stages/design.py).
        Raises FeatureEditError for an ID that isn't a criterion of a feature in the project or a surface that isn't one of the three.
        """
        by_feature: dict[str, dict[int, str]] = {}
        for criterion_id, surface in rulings.items():
            match = re.fullmatch(r"(FT-\d+(?:-r\d+)?)\.AC(\d+)", criterion_id)
            if match is None:
                raise FeatureEditError(f"{criterion_id!r} isn't a criterion ID. Use the form FT-4.AC6.")
            if surface not in SURFACES:
                raise FeatureEditError(f"{criterion_id}: surface must be one of {', '.join(SURFACES)}, not {surface!r}.")
            by_feature.setdefault(match.group(1), {})[int(match.group(2))] = surface
        # Check every ID before changing anything, so a typo in the last ruling doesn't leave half of them saved.
        features = {fid: self.get(project_id, fid) for fid in by_feature}
        for fid, numbers in by_feature.items():
            missing = [n for n in numbers if not 1 <= n <= len(features[fid].acceptance_criteria)]
            if missing:
                raise FeatureEditError(f"{fid} has {len(features[fid].acceptance_criteria)} criteria, so there is no "
                                       + ", ".join(f"{fid}.AC{n}" for n in missing) + ".")
        saved = []
        for fid, numbers in by_feature.items():
            criteria = [c.model_copy(update={"surface": numbers[n]}) if n in numbers else c
                        for n, c in enumerate(features[fid].acceptance_criteria, start=1)]
            saved.append(self.edit(project_id, fid, FeaturePatch(acceptance_criteria=criteria, changed_by=changed_by), known_evidence_ids))
        return saved


def define_and_save(
    problems: ProblemStore, features: FeatureStore, project_id: str, problem_ids: list[str],
    evidence: list, search,
) -> FeatureResult:
    """What the API route and the MCP tool call: define features, then save them as drafts.

    A problem whose feature a person already reviewed or edited is not defined again (it would cost
    two Opus reviews to produce something we'd refuse to save). It comes back in `skipped` with the reason.
    """
    version = problems.version(project_id)
    exclude = features.protected(project_id, version, problem_ids)
    past = DecisionLog(features.db).past(project_id)  # the PM's rejections and hand edits (ADR 0029)
    result = define_for_project(problems, project_id, problem_ids, evidence, search, exclude=exclude, decisions=past)
    result.features = features.save_defined(project_id, result.features, version)
    return result
