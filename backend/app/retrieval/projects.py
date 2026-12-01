"""One search index per project, kept in step with the evidence store.

The store is the source of truth. The index is a copy we can always rebuild, so
the rule is simple: `sync` makes the index match the store. It adds files the
index lacks, and drops files that are gone or whose contents changed.

Why sync instead of "add on upload, remove on delete" alone? Because the slow
part of indexing (a Haiku call per chunk, then Voyage) can fail or still be
running when someone searches. With sync, a failed build just means the next
search tries again, and a search never returns results for a deleted file.

Locks, because uploads build in the background while searches and deletes run:
- `build_lock`: one build at a time per project, so two syncs never embed the
  same file twice.
- `lock`: held only for quick changes to the index (attach, remove) and for
  searching. A slow build never holds it, so a delete or search isn't stuck
  behind a 90-second contextualizing run.

See docs/decisions/0020-search-in-the-product.md.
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
class _Project:
    index: EvidenceIndex
    # file number -> the evidence IDs we indexed for it. If the store's IDs for
    # that number differ (the store was cleared, say), the file is rebuilt.
    files: dict[int, tuple[str, ...]] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)
    build_lock: threading.Lock = field(default_factory=threading.Lock)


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
                index = EvidenceIndex([], embedder, chunking=self.chunking,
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
        for n in [n for n, ids in state.files.items() if wanted.get(n) != ids]:
            state.index.remove(set(state.files.pop(n)))

    def sync(self, project_id: str) -> None:
        """Make the index match the store. Raises SearchUnavailableError if a build fails."""
        state = self._project(project_id)
        with state.build_lock:
            wanted = self.store.file_ids(project_id)
            with state.lock:
                self._drop_stale(state, wanted)
            for n, ids in sorted(wanted.items()):
                if state.files.get(n) == ids:
                    continue
                try:
                    # The slow part, done without holding state.lock.
                    segment = state.index.prepare(self.store.file_evidence(project_id, n))
                except Exception as exc:  # Voyage, Anthropic, or a missing key
                    raise SearchUnavailableError(
                        f"Couldn't index file {n} of project {project_id!r} "
                        f"({type(exc).__name__}: {exc})"
                    ) from exc
                with state.lock:
                    # The file may have been deleted while we were building it.
                    if self.store.file_ids(project_id).get(n) == ids:
                        state.index.attach(segment)
                        state.files[n] = ids

    def sync_quietly(self, project_id: str) -> None:
        """Background version of sync. A failure is dropped here: the file stays unindexed,
        and the next search runs sync again and raises the error to its caller."""
        try:
            self.sync(project_id)
        except SearchUnavailableError:
            pass

    # ---- using the index ----

    def search(self, project_id: str, query: str, k: int = 10) -> list[Hit]:
        """Ranked evidence for a question, using the configured mode."""
        if not self.store.get(project_id):
            raise UnknownProjectError(project_id)
        self.sync(project_id)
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
