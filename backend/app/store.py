"""Saved evidence and problem lists, in the database (Session 20, ADR 0026).

Before Session 20 these lived in Python dicts and vanished on restart. The promises are the same:
IDs are unique, file numbers are never reused. The difference is that they now survive a restart,
and the database enforces them (the evidence table's key is project plus ID).

Why a class and not just queries in the routes? Citations point at evidence IDs. If two items
shared an ID, a PRD line could cite the wrong one and nobody would notice. So the store refuses
duplicates loudly. See docs/decisions/0011-unique-evidence-ids.md.

The read methods (`store[pid]`, `store.get(pid)`, `pid in store`) behave like the old dict, so code
that reads evidence didn't have to change.

When a file is deleted or re-typed, its evidence IDs stop existing. In the same transaction we
mark every problem and feature that cited one of them `stale`, instead of leaving a broken citation.
"""

from dataclasses import dataclass, field
from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import delete, func, select

from app.agents.critic import Critique
from app.db import (
    CritiqueRow, Database, DuplicatePairRow, EvidenceRow, FeatureHistoryRow, FeatureRow, FileRow, ProblemListRow,
    ProblemRow, ProblemSelectionRow, ProjectInfoRow, ProjectRow, as_utc, database as default_database, touch_project, utcnow,
)
from app.schemas import Evidence, Problem, SourceType


class DuplicateEvidenceError(ValueError):
    """An evidence ID is already in the project, or appears twice in one file."""


@dataclass
class StaleReport:
    """What a file change left with broken citations. Problem IDs are from the newest list."""

    problems: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)


def _to_evidence(row: EvidenceRow) -> Evidence:
    return Evidence(id=row.id, source_type=SourceType(row.source_type), text=row.text,
                    title=row.title, metadata=row.meta or {})


def _to_row(project_id: str, file_index: int, position: int, item: Evidence) -> EvidenceRow:
    return EvidenceRow(project_id=project_id, id=item.id, file_index=file_index, position=position,
                       source_type=item.source_type.value, text=item.text, title=item.title,
                       meta=dict(item.metadata))


def _active_file(session, project_id: str, file_index: int) -> FileRow:
    row = session.get(FileRow, (project_id, file_index))
    if row is None or row.status != "active":
        raise KeyError(file_index)
    return row


# ---- stale marking ------------------------------------------------------------------------

def _problem_citations(data: dict) -> set[str]:
    """Every evidence ID a stored Problem cites, including the ones inside its variants."""
    cited = set(data.get("evidence_ids", []))
    for variant in data.get("variants", []):
        cited |= set(variant.get("evidence_ids", []))
    return cited


def _feature_citations(data: dict) -> set[str]:
    """Every evidence ID a stored Feature cites. Features cite through their user stories."""
    return {i for story in data.get("user_stories", []) for i in story.get("evidence_ids", [])}


def _forget_duplicates(session, project_id: str, file_index: int) -> None:
    session.execute(delete(DuplicatePairRow).where(
        DuplicatePairRow.project_id == project_id, DuplicatePairRow.file_index == file_index))


def _latest_list(session, project_id: str) -> int:
    """The newest problem list's number for a project, 0 if synthesize never ran."""
    return session.scalar(select(func.max(ProblemListRow.list_version)).where(
        ProblemListRow.project_id == project_id)) or 0


def _mark_stale(session, project_id: str, gone: set[str], reason: str) -> StaleReport:
    """Mark every problem and feature that cites one of the `gone` IDs as stale, and say why.

    Runs inside the caller's transaction, so a file can't be deleted without its citations being flagged.
    Marking a feature is written to its history (by "system"), like any other change to it.
    """
    report = StaleReport()
    if not gone:
        return report

    latest = _latest_list(session, project_id)
    for row in session.scalars(select(ProblemRow).where(ProblemRow.project_id == project_id)):
        cited = gone & _problem_citations(row.data)
        if not cited:
            continue
        row.stale = True
        row.stale_reason = _join_reasons(row.stale_reason, reason)
        if row.list_version == latest:
            report.problems.append(row.id)

    for row in session.scalars(select(FeatureRow).where(FeatureRow.project_id == project_id)):
        cited = gone & _feature_citations(row.data)
        if not cited:
            continue
        new_reason = _join_reasons(row.stale_reason, reason)
        for name, old, new in (("stale", row.stale, True), ("stale_reason", row.stale_reason, new_reason)):
            if old != new:
                session.add(FeatureHistoryRow(project_id=project_id, feature_id=row.id, changed_at=utcnow(),
                                              changed_by="system", field=name, old_value=old, new_value=new))
        row.stale, row.stale_reason, row.updated_at = True, new_reason, utcnow()
        report.features.append(row.id)

    report.problems.sort(key=lambda pid: int(pid.split("-")[1]))
    return report


def _join_reasons(existing: str | None, new: str) -> str:
    return new if not existing else existing if new in existing else f"{existing} {new}"


# ---- evidence -----------------------------------------------------------------------------

class EvidenceStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        # Looked up on each call, not saved at construction, so a test can swap the app's database.
        return self._database or default_database

    # -- reading it like the old dict --

    def __contains__(self, project_id: object) -> bool:
        with self.db.begin() as s:
            return s.get(ProjectRow, project_id) is not None

    def __getitem__(self, project_id: str) -> list[Evidence]:
        found = self.get(project_id)
        if found is None:
            raise KeyError(project_id)
        return found

    def get(self, project_id: str, default=None):
        """The project's evidence in file order, or `default` if nothing was ever stored for it."""
        with self.db.begin() as s:
            if s.get(ProjectRow, project_id) is None:
                return default
            rows = s.scalars(select(EvidenceRow).where(EvidenceRow.project_id == project_id)
                             .order_by(EvidenceRow.file_index, EvidenceRow.position))
            return [_to_evidence(r) for r in rows]

    def clear(self) -> None:
        """Empty the whole database. For tests: nothing in the app calls it."""
        with self.db.begin() as s:
            for table in (FeatureHistoryRow, FeatureRow, CritiqueRow, ProblemRow, ProblemListRow, DuplicatePairRow, ProblemSelectionRow,
                          EvidenceRow, FileRow, ProjectRow, ProjectInfoRow):
                s.execute(delete(table))

    def project_ids(self) -> list[str]:
        """Projects that have at least one file, so something to index."""
        with self.db.begin() as s:
            return sorted(set(s.scalars(select(FileRow.project_id).where(FileRow.status == "active"))))

    def next_file_index(self, project_id: str) -> int:
        """The number the next file will get. A peek: it doesn't use the number up.

        The route peeks, parses, and only commits in add_file. A file that fails to
        parse therefore doesn't burn a number.
        """
        with self.db.begin() as s:
            project = s.get(ProjectRow, project_id)
            return (project.last_file_index if project else 0) + 1

    def find_by_hash(self, project_id: str, sha256: str) -> int | None:
        """File number of an earlier upload with exactly the same bytes, or None. Deleted files don't count."""
        with self.db.begin() as s:
            return s.scalar(select(FileRow.file_index).where(
                FileRow.project_id == project_id, FileRow.sha256 == sha256, FileRow.status == "active"
            ).order_by(FileRow.file_index))

    def ids(self, project_id: str) -> set[str]:
        with self.db.begin() as s:
            return set(s.scalars(select(EvidenceRow.id).where(EvidenceRow.project_id == project_id)))

    # -- changing it --

    def add_file(
        self,
        project_id: str,
        evidence: list[Evidence],
        *,
        file_index: int,
        filename: str,
        source_type: SourceType,
        sha256: str | None = None,
        raw: bytes | None = None,
    ) -> None:
        """Store one parsed file, or raise DuplicateEvidenceError and store nothing."""
        with self.db.begin() as s:
            seen = set(s.scalars(select(EvidenceRow.id).where(EvidenceRow.project_id == project_id)))
            for item in evidence:
                if item.id in seen:
                    raise DuplicateEvidenceError(
                        f"Evidence ID {item.id!r} is already used in project {project_id!r} "
                        f"(while adding {filename!r}). IDs must be unique so citations point to one item."
                    )
                seen.add(item.id)  # catches a repeat inside this one file too

            if s.get(FileRow, (project_id, file_index)) is not None:
                raise ValueError(f"File number {file_index} is already used in project {project_id!r}.")
            project = s.get(ProjectRow, project_id)
            if project is None:
                project = ProjectRow(id=project_id, last_file_index=0)
                s.add(project)
            project.last_file_index = max(project.last_file_index, file_index)
            s.add(FileRow(project_id=project_id, file_index=file_index, filename=filename,
                          source_type=source_type.value, sha256=sha256, raw=raw, status="active"))
            s.flush()  # the file row must exist before the evidence rows that point at it
            s.add_all(_to_row(project_id, file_index, n, item) for n, item in enumerate(evidence))
            touch_project(s, project_id)

    def files(self, project_id: str) -> list[dict]:
        with self.db.begin() as s:
            counts = dict(s.execute(
                select(EvidenceRow.file_index, func.count()).where(EvidenceRow.project_id == project_id)
                .group_by(EvidenceRow.file_index)).all())
            rows = s.scalars(select(FileRow).where(FileRow.project_id == project_id, FileRow.status == "active")
                             .order_by(FileRow.file_index))
            return [{"file_index": f.file_index, "filename": f.filename, "source_type": f.source_type,
                     "evidence": counts.get(f.file_index, 0)} for f in rows]

    def file_record(self, project_id: str, file_index: int) -> dict:
        """What we kept about one file (filename, source_type, raw bytes, ids). Raises KeyError if unknown."""
        with self.db.begin() as s:
            row = _active_file(s, project_id, file_index)
            ids = list(s.scalars(select(EvidenceRow.id).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index
            ).order_by(EvidenceRow.position)))
            return {"filename": row.filename, "source_type": SourceType(row.source_type),
                    "sha256": row.sha256, "raw": row.raw, "ids": ids}

    def replace_file(self, project_id: str, file_index: int, evidence: list[Evidence],
                     source_type: SourceType) -> StaleReport:
        """Swap one file's evidence for a re-parse of the same bytes. Keeps the file number.

        Raises DuplicateEvidenceError (and changes nothing) if a new ID clashes with another file's.
        The new items take the old items' place in the list. Any problem or feature that cited an
        ID that no longer exists is marked stale, and the report says which.
        """
        with self.db.begin() as s:
            file = _active_file(s, project_id, file_index)
            old = list(s.scalars(select(EvidenceRow.id).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index)))
            taken = set(s.scalars(select(EvidenceRow.id).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index != file_index)))
            for item in evidence:
                if item.id in taken:
                    raise DuplicateEvidenceError(
                        f"Evidence ID {item.id!r} is already used in project {project_id!r} "
                        f"(while re-parsing {file.filename!r}). IDs must be unique."
                    )
                taken.add(item.id)

            s.execute(delete(EvidenceRow).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index))
            _forget_duplicates(s, project_id, file_index)  # they named the old IDs
            s.add_all(_to_row(project_id, file_index, n, item) for n, item in enumerate(evidence))
            touch_project(s, project_id)
            before = file.source_type
            file.source_type = source_type.value
            gone = set(old) - {e.id for e in evidence}
            reason = (f"File {file_index} ({file.filename}) was re-typed from {before} to {source_type.value}, "
                      f"so {', '.join(sorted(gone)[:5])}{' and more' if len(gone) > 5 else ''} no longer exist.")
            return _mark_stale(s, project_id, gone, reason)

    def file_ids(self, project_id: str) -> dict[int, tuple[str, ...]]:
        """File number -> the evidence IDs it holds. The search index syncs against this."""
        with self.db.begin() as s:
            out: dict[int, list[str]] = {
                n: [] for n in s.scalars(select(FileRow.file_index).where(
                    FileRow.project_id == project_id, FileRow.status == "active"))}
            for n, item_id in s.execute(select(EvidenceRow.file_index, EvidenceRow.id).where(
                    EvidenceRow.project_id == project_id).order_by(EvidenceRow.file_index, EvidenceRow.position)):
                out.setdefault(n, []).append(item_id)
            return {n: tuple(ids) for n, ids in out.items()}

    def file_evidence(self, project_id: str, file_index: int) -> list[Evidence]:
        """One file's evidence, in file order. Raises KeyError if the file is unknown or deleted."""
        with self.db.begin() as s:
            _active_file(s, project_id, file_index)
            rows = s.scalars(select(EvidenceRow).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index
            ).order_by(EvidenceRow.position))
            return [_to_evidence(r) for r in rows]

    def delete_file(self, project_id: str, file_index: int) -> tuple[int, StaleReport]:
        """Remove a file's evidence. The file number stays used. Raises KeyError if unknown.

        Returns how many items went, and which problems and features now have broken citations
        (they are marked stale, not deleted: the PM decides what to do with them).
        """
        with self.db.begin() as s:
            file = _active_file(s, project_id, file_index)
            gone = set(s.scalars(select(EvidenceRow.id).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index)))
            s.execute(delete(EvidenceRow).where(
                EvidenceRow.project_id == project_id, EvidenceRow.file_index == file_index))
            _forget_duplicates(s, project_id, file_index)
            touch_project(s, project_id)
            file.status, file.raw = "deleted", None  # keep the row so the number stays used
            reason = (f"File {file_index} ({file.filename}) was deleted, so "
                      f"{', '.join(sorted(gone)[:5])}{' and more' if len(gone) > 5 else ''} no longer exist.")
            return len(gone), _mark_stale(s, project_id, gone, reason)

    def save_duplicates(self, project_id: str, file_index: int, pairs: list[tuple[str, str, float]]) -> None:
        """Keep what the upload's duplicate check found: (new item ID, the item it matches, similarity).

        GET /files shows them on every visit, not only in the upload response. Replaces any earlier pairs for the file.
        """
        with self.db.begin() as s:
            _forget_duplicates(s, project_id, file_index)
            s.add_all(DuplicatePairRow(project_id=project_id, file_index=file_index, new_id=new, existing_id=old,
                                       similarity=score) for new, old, score in pairs)

    def duplicates(self, project_id: str) -> dict[int, list[dict]]:
        """File number -> its saved near-duplicate pairs, most similar first.

        A pair is left out once either item is gone (its file was deleted or re-typed), so the list never
        points at nothing.
        """
        with self.db.begin() as s:
            alive = set(s.scalars(select(EvidenceRow.id).where(EvidenceRow.project_id == project_id)))
            rows = s.scalars(select(DuplicatePairRow).where(DuplicatePairRow.project_id == project_id)
                             .order_by(DuplicatePairRow.similarity.desc(), DuplicatePairRow.seq))
            out: dict[int, list[dict]] = {}
            for r in rows:
                if r.new_id in alive and r.existing_id in alive:
                    out.setdefault(r.file_index, []).append(
                        {"id": r.new_id, "duplicate_of": r.existing_id, "similarity": round(r.similarity, 4)})
            return out


def disambiguate_tickets(
    evidence: list[Evidence], existing_ids: set[str], file_index: int
) -> list[Evidence]:
    """Prefix ticket IDs with the file number when any of them would collide.

    Two exports from different help desks can both contain T-0001. We prefix the
    whole file (F03:T-0001) and not just the clashing rows, so one file never
    mixes two ID styles. Files that don't collide keep their original IDs.
    """
    if not any(e.id in existing_ids for e in evidence):
        return evidence
    return [e.model_copy(update={"id": f"F{file_index:02d}:{e.id}"}) for e in evidence]


# ---- problems -----------------------------------------------------------------------------

class Selection(BaseModel):
    """Which problems are ticked for features, and who ticked them last."""

    problem_ids: list[str]
    list_version: int  # the problem list these IDs belong to (0 if there is none yet)
    changed_by: str | None = None
    changed_at: datetime | None = None


class UnknownSelectionError(ValueError):
    """The selection names a problem the current list doesn't have."""


class StoredProblem(BaseModel):
    """A problem with a stable ID, so a person (or Claude) can say "define PR-3"."""

    id: str
    problem: Problem
    # Set when a file it cited was deleted or re-typed. The citations may point at nothing now.
    stale: bool = False
    stale_reason: str | None = None


class ProblemStore:
    """Every problem list per project, saved. The newest one is the one the API shows.

    Why store it? `/synthesize` used to hand the list back and forget it. Features
    point at problems by ID, so something has to remember which list those IDs
    belong to. Running synthesize again makes a new list that starts at PR-1 again, so
    older lists are kept and numbered (`version`): a saved feature can say "PR-3 of list 2" (ADR 0026).

    The critic's verdict for a problem is kept too. Define needs it for the RICE
    confidence, and a second define call shouldn't pay for the same review twice.
    """

    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    def version(self, project_id: str) -> int:
        """The newest list's number, 1 for the first synthesize run. 0 if there is no list yet."""
        with self.db.begin() as s:
            return _latest_list(s, project_id)

    def replace(self, project_id: str, problems: list[Problem]) -> list[StoredProblem]:
        """Save a new list as the newest. Its problems are numbered PR-1, PR-2, ... in list order."""
        with self.db.begin() as s:
            version = _latest_list(s, project_id) + 1
            s.add(ProblemListRow(project_id=project_id, list_version=version))
            rows = [ProblemRow(project_id=project_id, list_version=version, id=f"PR-{n}", position=n,
                               data=p.model_dump(mode="json")) for n, p in enumerate(problems, start=1)]
            s.add_all(rows)
            touch_project(s, project_id)
            return [self._stored(r) for r in rows]

    @staticmethod
    def _stored(row: ProblemRow) -> StoredProblem:
        return StoredProblem(id=row.id, problem=Problem.model_validate(row.data),
                             stale=bool(row.stale), stale_reason=row.stale_reason)

    def get(self, project_id: str, version: int | None = None) -> list[StoredProblem]:
        """The newest list's problems, or the list numbered `version` (a feature from an older run needs its own)."""
        with self.db.begin() as s:
            version = _latest_list(s, project_id) if version is None else version
            rows = s.scalars(select(ProblemRow).where(
                ProblemRow.project_id == project_id, ProblemRow.list_version == version
            ).order_by(ProblemRow.position))
            return [self._stored(r) for r in rows]

    def select(self, project_id: str, ids: list[str]) -> list[StoredProblem]:
        """The stored problems named by `ids`, in list order. Raises KeyError naming the unknown ones."""
        stored = self.get(project_id)
        known = {s.id for s in stored}
        unknown = [i for i in dict.fromkeys(ids) if i not in known]
        if unknown:
            raise KeyError(unknown)
        wanted = set(ids)
        return [s for s in stored if s.id in wanted]

    def selection(self, project_id: str) -> Selection:
        """The problems ticked for features. Empty after a new synthesize run, because its IDs are different problems."""
        with self.db.begin() as s:
            version = _latest_list(s, project_id)
            row = s.scalar(select(ProblemSelectionRow).where(ProblemSelectionRow.project_id == project_id)
                           .order_by(ProblemSelectionRow.seq.desc()).limit(1))
            if row is None or row.list_version != version:
                return Selection(problem_ids=[], list_version=version)
            return Selection(problem_ids=list(row.problem_ids), list_version=version,
                             changed_by=row.changed_by, changed_at=as_utc(row.changed_at))

    def set_selection(self, project_id: str, problem_ids: list[str], changed_by: str) -> Selection:
        """Save the new selection. Raises UnknownSelectionError if an ID isn't in the current list.

        Saving what is already selected changes nothing and adds no history row.
        """
        with self.db.begin() as s:
            version = _latest_list(s, project_id)
            known = list(s.scalars(select(ProblemRow.id).where(
                ProblemRow.project_id == project_id, ProblemRow.list_version == version).order_by(ProblemRow.position)))
            wanted = set(problem_ids)
            unknown = sorted(wanted - set(known))
            if unknown:
                raise UnknownSelectionError(f"Unknown problem ID(s): {', '.join(unknown)}. Known: {', '.join(known) or 'none yet'}.")
            ordered = [pid for pid in known if pid in wanted]  # list order, no repeats
        if ordered == self.selection(project_id).problem_ids:
            return self.selection(project_id)
        with self.db.begin() as s:
            s.add(ProblemSelectionRow(project_id=project_id, list_version=version, problem_ids=ordered, changed_by=changed_by))
            touch_project(s, project_id)
        return self.selection(project_id)

    def critiques(self, project_id: str) -> dict[str, Critique]:
        """The newest list's saved verdicts, by problem ID."""
        with self.db.begin() as s:
            version = _latest_list(s, project_id)
            rows = s.scalars(select(CritiqueRow).where(
                CritiqueRow.project_id == project_id, CritiqueRow.list_version == version))
            return {r.problem_id: Critique.model_validate(r.data) for r in rows}

    def save_critiques(self, project_id: str, critiques: dict[str, Critique]) -> None:
        with self.db.begin() as s:
            version = _latest_list(s, project_id)
            if not version:
                return  # no list to attach a verdict to
            for problem_id, critique in critiques.items():
                # merge = insert, or overwrite the row with the same key
                s.merge(CritiqueRow(project_id=project_id, list_version=version, problem_id=problem_id,
                                    data=critique.model_dump(mode="json")))
            touch_project(s, project_id)
