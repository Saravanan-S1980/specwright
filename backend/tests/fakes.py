"""Stand-ins for Voyage and the model, shared by tests. No network, no keys.

The fake embeds text as a bag of words hashed into 64 slots, so texts that
share words get similar vectors. That's crude, but it behaves like a real
embedding model in the one way these tests need: overlap means similarity.
"""

import zlib
from types import SimpleNamespace

import numpy as np

from app.llm import TextResult
from app.retrieval.keyword import tokenize

DIM = 64


class FakeVoyage:
    def __init__(self):
        self.embed_calls: list[list[str]] = []
        self.rerank_calls: list[tuple[str, list[str]]] = []

    def embed(self, texts, model, input_type):
        self.embed_calls.append(list(texts))
        vectors = []
        for t in texts:
            v = np.zeros(DIM)
            for word in tokenize(t):
                # crc32, not hash(): hash() changes every run, and a rare word collision made one test flaky
                v[zlib.crc32(word.encode()) % DIM] += 1.0
            vectors.append(v.tolist())
        return SimpleNamespace(embeddings=vectors, total_tokens=sum(len(t.split()) for t in texts))

    def rerank(self, query, documents, model, top_k=None):
        # Score = share of query words found in the document. Best first.
        self.rerank_calls.append((query, list(documents)))
        q = set(tokenize(query))
        scored = [(i, len(q & set(tokenize(d))) / max(len(q), 1)) for i, d in enumerate(documents)]
        scored.sort(key=lambda p: -p[1])
        results = [SimpleNamespace(index=i, relevance_score=s) for i, s in scored[:top_k]]
        return SimpleNamespace(results=results, total_tokens=10 * len(documents))


def fake_context_call(model, system, document, question):
    """Stands in for the Haiku call that writes a chunk's context line."""
    return TextResult(text="From the source document.", input_tokens=10, output_tokens=5,
                      cache_read_tokens=0, cache_write_tokens=0)
