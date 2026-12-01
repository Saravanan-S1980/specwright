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


class EvidenceIndex:
    def __init__(self, evidence: list[Evidence], embedder: Embedder,
                 chunking: Chunking = Chunking.qa, contextualizer: Contextualizer | None = None):
        self.evidence = list(evidence)
        self.embedder = embedder
        self.chunking = Chunking(chunking)
        # Every ranking below works on positions in self.chunks, and maps back
        # to self.evidence only at the end.
        self.chunks = make_chunks(self.evidence, self.chunking)
        if self.chunking is Chunking.contextual:
            # Created here (not as a default argument) so the plain and qa
            # modes never need an Anthropic key.
            self.contextualizer = contextualizer or Contextualizer()
            self.chunks = self._add_context(self.chunks)
        texts = [c.text for c in self.chunks]
        self.keyword = KeywordIndex(texts)
        vectors = embedder.embed(texts, input_type="document")
        # Normalise once, so cosine similarity is a plain dot product later.
        self.vectors = _normalise(vectors) if len(texts) else vectors

    def _add_context(self, chunks: list[Chunk]) -> list[Chunk]:
        contexts = self.contextualizer.contexts(self.evidence, chunks)
        return [Chunk(c.evidence_index, with_context(ctx, c.text)) for c, ctx in zip(chunks, contexts)]

    def _vector_ranking(self, query: str, k: int) -> list[tuple[int, float]]:
        if not self.chunks:
            return []
        q = _normalise(self.embedder.embed([query], input_type="query"))[0]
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


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1.0, norms)
