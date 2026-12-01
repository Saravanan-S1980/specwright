"""In-memory evidence store with two promises: IDs are unique, file numbers are never reused.

Why a class and not a plain dict? Citations point at evidence IDs. If two items
shared an ID, a PRD line could cite the wrong one and nobody would notice. So the
store refuses duplicates loudly. See docs/decisions/0011-unique-evidence-ids.md.

It subclasses dict (project_id -> list of Evidence) so code that reads
`EVIDENCE[project_id]` keeps working. Postgres replaces this later.
"""

import threading

from pydantic import BaseModel

from app.agents.critic import Critique
from app.schemas import Evidence, Problem, SourceType


class DuplicateEvidenceError(ValueError):
    """An evidence ID is already in the project, or appears twice in one file."""


class EvidenceStore(dict):
    def __init__(self) -> None:
        super().__init__()
        # Highest file number ever handed out per project. It only goes up, so a
        # number is never reused, even after the file that had it is deleted.
        self._last_file: dict[str, int] = {}
        # project -> file number -> what we need to delete the file later
        self._files: dict[str, dict[int, dict]] = {}

    def clear(self) -> None:
        super().clear()
        self._last_file.clear()
        self._files.clear()

    def next_file_index(self, project_id: str) -> int:
        """The number the next file will get. A peek: it doesn't use the number up.

        The route peeks, parses, and only commits in add_file. A file that fails to
        parse therefore doesn't burn a number.
        """
        return self._last_file.get(project_id, 0) + 1

    def find_by_hash(self, project_id: str, sha256: str) -> int | None:
        """File number of an earlier upload with exactly the same bytes, or None."""
        for n, record in self._files.get(project_id, {}).items():
            if record.get("sha256") == sha256:
                return n
        return None

    def ids(self, project_id: str) -> set[str]:
        # Computed from the list each time, so code that assigns the list
        # directly can't put the id set out of sync.
        return {e.id for e in self.get(project_id, [])}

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
        seen = self.ids(project_id)
        for item in evidence:
            if item.id in seen:
                raise DuplicateEvidenceError(
                    f"Evidence ID {item.id!r} is already used in project {project_id!r} "
                    f"(while adding {filename!r}). IDs must be unique so citations point to one item."
                )
            seen.add(item.id)  # catches a repeat inside this one file too

        self.setdefault(project_id, []).extend(evidence)
        self._last_file[project_id] = max(self._last_file.get(project_id, 0), file_index)
        self._files.setdefault(project_id, {})[file_index] = {
            "filename": filename,
            "source_type": source_type,
            "sha256": sha256,  # lets the route spot an exact re-upload
            "raw": raw,  # the uploaded bytes, so a wrong detected type can be corrected and re-parsed
            "ids": [e.id for e in evidence],
        }

    def files(self, project_id: str) -> list[dict]:
        return [
            {"file_index": n, "filename": f["filename"], "source_type": f["source_type"].value,
             "evidence": len(f["ids"])}
            for n, f in sorted(self._files.get(project_id, {}).items())
        ]

    def file_record(self, project_id: str, file_index: int) -> dict:
        """What we kept about one file (filename, source_type, raw bytes, ids). Raises KeyError if unknown."""
        return self._files[project_id][file_index]

    def replace_file(self, project_id: str, file_index: int, evidence: list[Evidence],
                     source_type: SourceType) -> None:
        """Swap one file's evidence for a re-parse of the same bytes. Keeps the file number.

        Raises DuplicateEvidenceError (and changes nothing) if a new ID clashes with
        another file's. The new items take the old items' place in the list.
        """
        record = self._files[project_id][file_index]
        old = set(record["ids"])
        taken = {e.id for e in self.get(project_id, []) if e.id not in old}
        seen = set(taken)
        for item in evidence:
            if item.id in seen:
                raise DuplicateEvidenceError(
                    f"Evidence ID {item.id!r} is already used in project {project_id!r} "
                    f"(while re-parsing {record['filename']!r}). IDs must be unique."
                )
            seen.add(item.id)
        items = self[project_id]
        position = next((i for i, e in enumerate(items) if e.id in old), len(items))
        kept_before = [e for e in items[:position] if e.id not in old]
        kept_after = [e for e in items[position:] if e.id not in old]
        self[project_id] = kept_before + list(evidence) + kept_after
        record["source_type"] = source_type
        record["ids"] = [e.id for e in evidence]

    def file_ids(self, project_id: str) -> dict[int, tuple[str, ...]]:
        """File number -> the evidence IDs it holds. The search index syncs against this."""
        return {n: tuple(f["ids"]) for n, f in self._files.get(project_id, {}).items()}

    def file_evidence(self, project_id: str, file_index: int) -> list[Evidence]:
        """One file's evidence, in file order."""
        wanted = set(self._files[project_id][file_index]["ids"])
        return [e for e in self.get(project_id, []) if e.id in wanted]

    def delete_file(self, project_id: str, file_index: int) -> int:
        """Remove a file's evidence. The file number stays used. Raises KeyError if unknown."""
        record = self._files.get(project_id, {}).pop(file_index)
        gone = set(record["ids"])
        self[project_id] = [e for e in self[project_id] if e.id not in gone]
        return len(gone)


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


class StoredProblem(BaseModel):
    """A problem with a stable ID, so a person (or Claude) can say "define PR-3"."""

    id: str
    problem: Problem


class ProblemStore:
    """The latest problem list per project, with IDs PR-1, PR-2, ... in list order.

    Why store it? `/synthesize` used to hand the list back and forget it. Features
    point at problems by ID, so something has to remember which list those IDs
    belong to. Running synthesize again replaces the list and starts the numbers
    over, so IDs from an older list must not be reused (ADR 0024).

    The critic's verdict for a problem is kept too. Define needs it for the RICE
    confidence, and a second define call shouldn't pay for the same review twice.
    """

    def __init__(self) -> None:
        self._lists: dict[str, list[StoredProblem]] = {}
        self._critiques: dict[str, dict[str, Critique]] = {}
        self._lock = threading.Lock()

    def replace(self, project_id: str, problems: list[Problem]) -> list[StoredProblem]:
        stored = [StoredProblem(id=f"PR-{n}", problem=p) for n, p in enumerate(problems, start=1)]
        with self._lock:
            self._lists[project_id] = stored
            self._critiques[project_id] = {}  # verdicts belonged to the old list
        return stored

    def get(self, project_id: str) -> list[StoredProblem]:
        with self._lock:
            return list(self._lists.get(project_id, []))

    def select(self, project_id: str, ids: list[str]) -> list[StoredProblem]:
        """The stored problems named by `ids`, in list order. Raises KeyError naming the unknown ones."""
        stored = self.get(project_id)
        known = {s.id for s in stored}
        unknown = [i for i in dict.fromkeys(ids) if i not in known]
        if unknown:
            raise KeyError(unknown)
        wanted = set(ids)
        return [s for s in stored if s.id in wanted]

    def critiques(self, project_id: str) -> dict[str, Critique]:
        with self._lock:
            return dict(self._critiques.get(project_id, {}))

    def save_critiques(self, project_id: str, critiques: dict[str, Critique]) -> None:
        with self._lock:
            self._critiques.setdefault(project_id, {}).update(critiques)
