"""An in-memory search index over a project's evidence.

Four ways to search, so the eval can compare them:
- keyword:        BM25 only (exact words)
- vector:         cosine similarity between the query's embedding and each item's
- hybrid:         both lists merged with reciprocal rank fusion
- hybrid_rerank:  hybrid's top 30 re-scored by the Voyage reranker

Everything lives in memory. A few thousand evidence items is a few MB of
vectors, and numpy compares a query against all of them in well under a
millisecond. A vector database earns its keep at millions of items, not here.

What gets indexed for each item is decided in chunks.py. With the default
`qa` chunking, transcript answers carry their question and noise turns aren't
searchable. With `contextual` chunking, each chunk also gets a model-written
note on where it sits in its document (contextualize.py), and that note goes
into both the embedding and the BM25 index. Results always point back to the
stored Evidence.
"""

from dataclasses import dataclass
from enum import Enum

import numpy as np

from app.retrieval.chunks import Chunk, Chunking, make_chunks
from app.retrieval.contextualize import Contextualizer, with_context
from app.retrieval.embed import Embedder
from app.retrieval.keyword import KeywordIndex
from app.schemas import Evidence

# Standard constant from the original RRF paper (Cormack et al., 2009). It
# flattens the gap between rank 1 and rank 2 so one list can't dominate.
RRF_K = 60

# How many hybrid results the reranker sees. More finds more, but costs more
# tokens and time on every query.
RERANK_POOL = 30

# How deep each list goes before fusion. Deeper than any k we return, so an
# item ranked 40th by keywords but 3rd by vectors still gets its fused score.
FUSION_DEPTH = 100


class Mode(str, Enum):
    keyword = "keyword"
    vector = "vector"
    hybrid = "hybrid"
    hybrid_rerank = "hybrid_rerank"


@dataclass
class Hit:
    evidence: Evidence
    # What the score means depends on the mode: BM25 score, cosine similarity,
    # RRF score, or reranker relevance (0 to 1). Only compare scores within a mode.
    score: float


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = RRF_K) -> list[tuple[int, float]]:
    """Merge ranked lists of item indexes into one, best first.

    Each item scores sum(1 / (k + rank)) over the lists it appears in. Only
    ranks count, never raw scores, so we never have to compare a BM25 score of
    12.3 with a cosine of 0.61.
    """
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            fused[item] = fused.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda pair: -pair[1])


@dataclass
class Segment:
    """A batch of evidence that has been chunked, contextualized and embedded.

    Building one is the slow part (model calls, Voyage). Attaching it to an index
    is fast. Keeping the two apart lets the product build a new file's segment
    without holding up searches or deletes. See docs/decisions/0020-search-in-the-product.md.
    """

    evidence: list[Evidence]
    chunks: list[Chunk]  # evidence_index counts from the start of `evidence`
    vectors: np.ndarray  # one normalised row per chunk


class EvidenceIndex:
    def __init__(self, evidence: list[Evidence], embedder: Embedder,
                 chunking: Chunking = Chunking.qa, contextualizer: Contextualizer | None = None):
        self.embedder = embedder
        self.chunking = Chunking(chunking)
        # Created here (not as a default argument) so the plain and qa modes never
        # need an Anthropic key. A qa index may still be handed a contextualizer: it
        # builds contextual segments for files being upgraded (see projects.py).
        if contextualizer is not None or self.chunking is Chunking.contextual:
            self.contextualizer = contextualizer or Contextualizer()
        # Every ranking below works on positions in self.chunks, and maps back
        # to self.evidence only at the end.
        self.evidence: list[Evidence] = []
        self.chunks: list[Chunk] = []
        self.vectors = np.zeros((0, 0), dtype=np.float32)
        self.keyword = KeywordIndex([])
        if evidence:
            self.attach(self.prepare(evidence))

    def prepare(self, evidence: list[Evidence], chunking: Chunking | None = None) -> Segment:
        """Chunk, contextualize and embed some evidence. Slow, and changes nothing here.

        `chunking` overrides the index's own for this one segment. That is how a
        file is first built as `qa` (seconds) and later rebuilt as `contextual`.
        """
        evidence = list(evidence)
        chunking = Chunking(chunking or self.chunking)
        chunks = make_chunks(evidence, chunking)
        if chunking is Chunking.contextual:
            if not hasattr(self, "contextualizer"):
                self.contextualizer = Contextualizer()
            contexts = self.contextualizer.contexts(evidence, chunks)
            chunks = [Chunk(c.evidence_index, with_context(ctx, c.text)) for c, ctx in zip(chunks, contexts)]
        vectors = self.embedder.embed([c.text for c in chunks], input_type="document")
        # Normalise once, so cosine similarity is a plain dot product later.
        return Segment(evidence, chunks, normalise(vectors) if len(chunks) else vectors)

    def attach(self, segment: Segment) -> None:
        """Add a prepared segment to the index. Fast: no model or network calls."""
        offset = len(self.evidence)
        self.evidence += segment.evidence
        self.chunks += [Chunk(c.evidence_index + offset, c.text) for c in segment.chunks]
        if len(segment.chunks):
            self.vectors = (segment.vectors if self.vectors.size == 0
                            else np.vstack([self.vectors, segment.vectors]))
        self._rebuild_keyword()

    def remove(self, ids: set[str]) -> None:
        """Drop evidence by ID, with its chunks and vectors. Fast."""
        keep = [i for i, e in enumerate(self.evidence) if e.id not in ids]
        if len(keep) == len(self.evidence):
            return
        new_position = {old: new for new, old in enumerate(keep)}
        kept_chunks = [n for n, c in enumerate(self.chunks) if c.evidence_index in new_position]
        self.vectors = self.vectors[kept_chunks] if kept_chunks else np.zeros((0, 0), dtype=np.float32)
        self.chunks = [Chunk(new_position[self.chunks[n].evidence_index], self.chunks[n].text)
                       for n in kept_chunks]
        self.evidence = [self.evidence[i] for i in keep]
        self._rebuild_keyword()

    def _rebuild_keyword(self) -> None:
        # BM25 scores depend on the whole corpus (how rare a word is), so it is
        # rebuilt from all chunk texts. In-memory and fast at this size.
        self.keyword = KeywordIndex([c.text for c in self.chunks])

    def _vector_ranking(self, query: str, k: int) -> list[tuple[int, float]]:
        if not self.chunks:
            return []
        q = normalise(self.embedder.embed([query], input_type="query"))[0]
        sims = self.vectors @ q
        top = np.argsort(-sims)[:k]
        return [(int(i), float(sims[i])) for i in top]

    def search(self, query: str, k: int = 10, mode: Mode = Mode.hybrid_rerank) -> list[Hit]:
        mode = Mode(mode)
        if mode is Mode.keyword:
            ranked = self.keyword.search(query, k)
        elif mode is Mode.vector:
            ranked = self._vector_ranking(query, k)
        else:
            fused = reciprocal_rank_fusion([
                [i for i, _ in self.keyword.search(query, FUSION_DEPTH)],
                [i for i, _ in self._vector_ranking(query, FUSION_DEPTH)],
            ])
            if mode is Mode.hybrid:
                ranked = fused[:k]
            else:
                pool = [i for i, _ in fused[:RERANK_POOL]]
                # The reranker reads the chunk text, so it sees the Q+A context too.
                reranked = self.embedder.rerank(query, [self.chunks[i].text for i in pool])
                # The reranker returns positions in `pool`; map back to chunks.
                ranked = [(pool[j], score) for j, score in reranked][:k]
        return [Hit(self.evidence[self.chunks[i].evidence_index], score) for i, score in ranked]


def normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1.0, norms)
