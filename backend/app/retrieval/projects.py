"""One search index per project, kept in step with the evidence store.

The store is the source of truth. The index is a copy we can always rebuild, so
the rule is simple: sync makes the index match the store. It adds files the
index lacks, and drops files that are gone or whose contents changed.

Two passes (Session 17). Contextual chunking costs one Haiku call per chunk, about
4 minutes for 350 items, and the first search used to wait for all of it. Now:

1. The fast pass (`sync_fast`) builds every new file with plain `qa` chunks. That
   is one Voyage call, seconds. Search only ever waits for this pass.
2. The upgrade pass (`upgrade`) rebuilds each file with `contextual` chunks in the
   background and swaps it in under the lock when it's ready. Until then the file
   is searchable as `qa` (about 8 points of precision lower, ADR 0019).

Each file carries its own state, shown by GET /projects/{id}/files: its chunking
now, and `indexing`, `ready` or `failed` with the error. A failed upgrade leaves
the file searchable as `qa`; the next upload's background run tries again.

Locks, because uploads build in the background while searches and deletes run:
- `build_lock`: one fast pass at a time per project, so two syncs never embed the
  same file twice. Short, so a search waiting on it isn't waiting long.
- `upgrade_lock`: one upgrade at a time. Held for minutes, but search never takes it.
- `lock`: held only for quick changes to the index (attach, swap, remove) and for
  searching. A slow build never holds it.

See docs/decisions/0020-search-in-the-product.md and
docs/decisions/0022-two-pass-indexing.md.
"""

import threading
from dataclasses import dataclass, field
from typing import Callable

from app.config import settings
from app.retrieval.chunks import Chunking
from app.retrieval.contextualize import Contextualizer
from app.retrieval.duplicates import NearDuplicate, find_near_duplicates
from app.retrieval.embed import Embedder
from app.retrieval.index import EvidenceIndex, Hit, Mode
from app.store import EvidenceStore


class SearchUnavailableError(RuntimeError):
    """Search couldn't run: Voyage or the model call failed, or a key is missing."""


class UnknownProjectError(KeyError):
    """The project has no evidence."""


@dataclass
class _File:
    """What the index holds for one file."""

    ids: tuple[str, ...]  # the evidence IDs we indexed. A different set in the store means rebuild.
    chunking: Chunking  # how its chunks were built right now: qa until the upgrade lands


@dataclass
class _Project:
    index: EvidenceIndex
    files: dict[int, _File] = field(default_factory=dict)
    # file number -> (evidence IDs, error text) for builds that failed. Cleared when
    # the file builds, changes or goes away.
    failed: dict[int, tuple[tuple[str, ...], str]] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)
    build_lock: threading.Lock = field(default_factory=threading.Lock)
    upgrade_lock: threading.Lock = field(default_factory=threading.Lock)


class ProjectSearch:
    def __init__(
        self,
        store: EvidenceStore,
        *,
        embedder_factory: Callable[[], Embedder] = Embedder,
        contextualizer_factory: Callable[[], Contextualizer] = Contextualizer,
        chunking: str | Chunking | None = None,
        mode: str | Mode | None = None,
        duplicate_threshold: float | None = None,
    ):
        self.store = store
        # Factories, not instances: nothing touches Voyage or Anthropic until the
        # first upload, so importing the app never needs a key.
        self._embedder_factory = embedder_factory
        self._contextualizer_factory = contextualizer_factory
        self.chunking = Chunking(chunking or settings.search_chunking)
        self.mode = Mode(mode or settings.search_mode)
        self.duplicate_threshold = (
            settings.duplicate_threshold if duplicate_threshold is None else duplicate_threshold
        )
        self._embedder: Embedder | None = None
        self._projects: dict[str, _Project] = {}
        self._guard = threading.Lock()  # held briefly, while creating the embedder or a project

    # ---- plumbing ----

    @property
    def first_pass_chunking(self) -> Chunking:
        """What the fast pass builds: the configured chunking, except contextual starts as qa."""
        return Chunking.qa if self.chunking is Chunking.contextual else self.chunking

    @property
    def embedder(self) -> Embedder:
        with self._guard:
            if self._embedder is None:
                self._embedder = self._embedder_factory()
            return self._embedder

    def _project(self, project_id: str) -> _Project:
        embedder = self.embedder  # takes _guard itself, so get it before we hold it
        with self._guard:
            if project_id not in self._projects:
                contextualizer = (self._contextualizer_factory()
                                  if self.chunking is Chunking.contextual else None)
                # A contextual project starts every file as qa and upgrades it later.
                index = EvidenceIndex([], embedder, chunking=self.first_pass_chunking,
                                      contextualizer=contextualizer)
                self._projects[project_id] = _Project(index)
            return self._projects[project_id]

    # ---- keeping the index in step ----

    def drop_missing(self, project_id: str) -> None:
        """Remove indexed files the store no longer has. Fast, never calls an API.

        The delete route calls this, so a deleted file stops showing up in
        results at once, even while a build is running.
        """
        state = self._projects.get(project_id)
        if state is None:
            return
        wanted = self.store.file_ids(project_id)
        with state.lock:
            self._drop_stale(state, wanted)

    @staticmethod
    def _drop_stale(state: _Project, wanted: dict[int, tuple[str, ...]]) -> None:
        for n in [n for n, f in state.files.items() if wanted.get(n) != f.ids]:
            state.index.remove(set(state.files.pop(n).ids))
        for n in [n for n, (ids, _) in state.failed.items() if wanted.get(n) != ids]:
            del state.failed[n]

    def sync_fast(self, project_id: str) -> None:
        """Pass 1: make every file searchable. Seconds. Raises SearchUnavailableError on failure."""
        state = self._project(project_id)
        with state.build_lock:
            wanted = self.store.file_ids(project_id)
            with state.lock:
                self._drop_stale(state, wanted)
            for n, ids in sorted(wanted.items()):
                if n in state.files:
                    continue
                try:
                    # The slow part, done without holding state.lock.
                    segment = state.index.prepare(self.store.file_evidence(project_id, n),
                                                  self.first_pass_chunking)
                except Exception as exc:  # Voyage, or a missing key
                    message = f"{type(exc).__name__}: {exc}"
                    with state.lock:
                        if self.store.file_ids(project_id).get(n) == ids:
                            state.failed[n] = (ids, message)
                    raise SearchUnavailableError(
                        f"Couldn't index file {n} of project {project_id!r} ({message})"
                    ) from exc
                with state.lock:
                    # The file may have been deleted while we were building it.
                    if self.store.file_ids(project_id).get(n) == ids:
                        state.index.attach(segment)
                        state.files[n] = _File(ids, self.first_pass_chunking)
                        state.failed.pop(n, None)

    def upgrade(self, project_id: str) -> None:
        """Pass 2: rebuild files with the configured chunking and swap them in.

        Does nothing unless the configured chunking is contextual. A file that
        fails keeps its qa chunks; its error is recorded and raised at the end.
        """
        if self.chunking is self.first_pass_chunking:
            return
        state = self._project(project_id)
        errors = []
        with state.upgrade_lock:
            with state.lock:
                todo = [(n, f.ids) for n, f in sorted(state.files.items())
                        if f.chunking is not self.chunking]
            for n, ids in todo:
                try:
                    evidence = self.store.file_evidence(project_id, n)
                    segment = state.index.prepare(evidence, self.chunking)  # slow, no lock held
                except KeyError:
                    continue  # the file was deleted since we listed it
                except Exception as exc:  # Haiku or Voyage
                    message = f"{type(exc).__name__}: {exc}"
                    with state.lock:
                        if n in state.files and state.files[n].ids == ids:
                            state.failed[n] = (ids, message)
                    errors.append(f"file {n} ({message})")
                    continue
                with state.lock:
                    current = state.files.get(n)
                    if current is not None and current.ids == ids:
                        # Remove and attach under one lock hold, so a search sees
                        # either the old chunks or the new ones, never neither.
                        state.index.remove(set(ids))
                        state.index.attach(segment)
                        state.files[n] = _File(ids, self.chunking)
                        state.failed.pop(n, None)
        if errors:
            raise SearchUnavailableError(
                f"Couldn't upgrade {', '.join(errors)} in project {project_id!r}. "
                "Those files stay searchable with qa chunks."
            )

    def sync(self, project_id: str) -> None:
        """Both passes, one after the other. Evals and tests use this; the app doesn't wait on it."""
        self.sync_fast(project_id)
        self.upgrade(project_id)

    def sync_quietly(self, project_id: str) -> None:
        """Background version of sync. A failure is recorded in the file's status (see
        file_status) and dropped here. The next search retries the fast pass; the next
        upload retries the upgrade."""
        try:
            self.sync(project_id)
        except SearchUnavailableError:
            pass

    def sync_all_quietly(self) -> None:
        """Rebuild the index for every saved project. The app runs this once when it starts.

        The index lives in memory, so after a restart it is empty even though the evidence is saved.
        Embeddings and context lines are cached on disk, so when nothing changed this makes no
        Voyage or Haiku calls and needs no key. Projects go one after another (Voyage's free tier
        allows 3 requests a minute). A project that fails is recorded in its files' status, and
        the next one still runs.
        """
        for project_id in self.store.project_ids():
            try:
                self.sync(project_id)
            except Exception:  # SearchUnavailableError is in the file status; anything else must not stop the rest
                continue

    def file_status(self, project_id: str) -> dict[int, dict]:
        """File number -> {status, chunking, error} for every file in the store.

        status is "indexing" (not searchable yet, or searchable and still being upgraded),
        "ready" (built with the configured chunking), or "failed" (see error).
        chunking is what search is using for the file right now, or None if it
        isn't searchable yet. A failed upgrade is still searchable as qa.
        """
        state = self._projects.get(project_id)
        out = {}
        with state.lock if state else threading.Lock():
            for n, ids in self.store.file_ids(project_id).items():
                built = state.files.get(n) if state else None
                failed = state.failed.get(n) if state else None
                if built is not None and built.ids != ids:
                    built = None  # stale: the file changed since we built it
                if failed is not None and failed[0] != ids:
                    failed = None
                chunking = built.chunking.value if built else None
                if failed:
                    status, error = "failed", failed[1]
                elif built is not None and built.chunking is self.chunking:
                    status, error = "ready", None
                else:
                    status, error = "indexing", None
                out[n] = {"status": status, "chunking": chunking, "error": error}
        return out

    def file_chunking(self, project_id: str) -> dict[int, str]:
        """File number -> the chunking search is using for it now (only files that are searchable)."""
        return {n: s["chunking"] for n, s in self.file_status(project_id).items() if s["chunking"]}

    # ---- using the index ----

    def search(self, project_id: str, query: str, k: int = 10) -> list[Hit]:
        """Ranked evidence for a question, using the configured mode."""
        if not self.store.get(project_id):
            raise UnknownProjectError(project_id)
        self.sync_fast(project_id)  # waits for qa chunks at most, never for the upgrade
        state = self._project(project_id)
        with state.lock:
            try:
                return state.index.search(query, k=k, mode=self.mode)
            except Exception as exc:  # Voyage (query embedding, rerank)
                raise SearchUnavailableError(f"Search failed ({type(exc).__name__}: {exc})") from exc

    def near_duplicates(self, project_id: str, new) -> list[NearDuplicate]:
        """Which of `new` (not yet stored) are near-copies of items already in the project?"""
        existing = self.store.get(project_id, [])
        if not existing:
            return []
        return find_near_duplicates(self.embedder, new, existing, self.duplicate_threshold)
