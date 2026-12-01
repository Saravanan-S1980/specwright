"""The only module that calls the Voyage API.

Two jobs:
- embed: turn text into vectors (lists of numbers). Texts with similar meaning
  get vectors that point in similar directions, even when they share no words.
- rerank: score a short list of texts against a query. A reranker reads the
  query and each text together, so it judges relevance better than comparing
  two vectors made separately. It's slower and costs per call, so it only sees
  a shortlist.

Both are cached on disk: one small file per embedded text, and one per rerank
request (query + shortlist). Re-running an eval reads them back instead of
paying Voyage again, or waiting out its rate limit.
"""

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import numpy as np

from app.config import settings, voyage_cost_usd

InputType = Literal["document", "query"]

# Voyage allows up to 1,000 texts per request, with a token cap per request too.
# Our evidence items are short, so 128 keeps each request well under both.
BATCH_SIZE = 128
# A second cap per batch, in estimated tokens. Voyage's free tier (no payment
# method) allows only 10K tokens a minute, so one batch must fit well inside it.
MAX_BATCH_TOKENS = 6000

# On a rate-limit error, wait and try again. 21s spaces calls out to fit the
# free tier's 3 requests a minute; paid limits rarely trigger this at all.
RATE_LIMIT_WAIT_SECONDS = 21
MAX_RATE_LIMIT_RETRIES = 8


def estimate_tokens(text: str) -> int:
    """Rough token count: about 4 characters per token for English. Good enough for batching."""
    return len(text) // 4 + 1


def batches(indexes: list[int], texts: list[str]) -> list[list[int]]:
    """Group indexes into batches under both the count cap and the token cap."""
    out: list[list[int]] = []
    current: list[int] = []
    tokens = 0
    for i in indexes:
        t = estimate_tokens(texts[i])
        if current and (len(current) >= BATCH_SIZE or tokens + t > MAX_BATCH_TOKENS):
            out.append(current)
            current, tokens = [], 0
        current.append(i)
        tokens += t
    if current:
        out.append(current)
    return out


def _get_client() -> Any:
    # Imported here so tests (and the rest of the app) don't need voyageai at
    # import time. Pass the key explicitly, never rely on the SDK's lookup.
    import voyageai

    return voyageai.Client(api_key=settings.voyage_api_key)


@dataclass
class Usage:
    """Tokens Voyage billed, so evals can report cost."""

    embed_tokens: int = 0
    rerank_tokens: int = 0
    embed_calls: int = 0
    rerank_calls: int = 0
    # Time spent waiting out rate limits. Evals subtract it from latency, since
    # it measures our plan's limits, not how fast search is.
    wait_seconds: float = 0.0
    # Rerank answers read from the disk cache, with the tokens and seconds the
    # original live call took. Evals add these back so a cached re-run still
    # reports what a real query costs and how long it takes.
    rerank_cache_hits: int = 0
    rerank_tokens_cached: int = 0
    rerank_seconds_cached: float = 0.0

    def cost_usd(self, embed_model: str, rerank_model: str) -> float:
        return voyage_cost_usd(embed_model, self.embed_tokens) + voyage_cost_usd(
            rerank_model, self.rerank_tokens
        )


@dataclass
class Embedder:
    """Wraps the Voyage client with batching, a disk cache and usage counts.

    `client` is injectable so tests pass a fake and never touch the network.
    """

    model: str = settings.embed_model
    rerank_model: str = settings.rerank_model
    cache_dir: Path | None = field(default_factory=lambda: Path(settings.embed_cache_dir))
    client: Any = None
    usage: Usage = field(default_factory=Usage)

    def _client(self) -> Any:
        if self.client is None:
            self.client = _get_client()
        return self.client

    def _call(self, fn, *args, **kwargs) -> Any:
        """Call Voyage, waiting and retrying when we hit the rate limit."""
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            try:
                return fn(*args, **kwargs)
            except Exception as exc:
                # Match by name so this module doesn't import voyageai at load time.
                if type(exc).__name__ != "RateLimitError" or attempt == MAX_RATE_LIMIT_RETRIES:
                    raise
                time.sleep(RATE_LIMIT_WAIT_SECONDS)
                self.usage.wait_seconds += RATE_LIMIT_WAIT_SECONDS

    def _cache_path(self, text: str, input_type: InputType) -> Path | None:
        if self.cache_dir is None:
            return None
        # Why include input_type? Voyage embeds a question and a document
        # slightly differently, so the same text gives two different vectors.
        key = hashlib.sha256(f"{self.model}\n{input_type}\n{text}".encode()).hexdigest()
        return self.cache_dir / self.model / f"{key}.npy"

    def embed(self, texts: list[str], input_type: InputType = "document") -> np.ndarray:
        """Return one row per text, in the same order. Shape (len(texts), dim)."""
        vectors: list[np.ndarray | None] = [None] * len(texts)
        missing: list[int] = []
        for i, text in enumerate(texts):
            path = self._cache_path(text, input_type)
            if path is not None and path.exists():
                vectors[i] = np.load(path)
            else:
                missing.append(i)

        # Only the texts we haven't seen go to Voyage, in batches.
        for batch in batches(missing, texts):
            result = self._call(
                self._client().embed, [texts[i] for i in batch], model=self.model, input_type=input_type
            )
            self.usage.embed_tokens += result.total_tokens
            self.usage.embed_calls += 1
            for i, vec in zip(batch, result.embeddings):
                arr = np.asarray(vec, dtype=np.float32)
                vectors[i] = arr
                path = self._cache_path(texts[i], input_type)
                if path is not None:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    np.save(path, arr)

        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        return np.vstack(vectors)

    def rerank(self, query: str, documents: list[str], top_k: int | None = None) -> list[tuple[int, float]]:
        """Return (index into documents, relevance score) pairs, best first.

        Cached on the whole request: same model, query, shortlist (in order)
        and top_k give the same answer, so we only ever pay for it once.
        """
        if not documents:
            return []
        path = self._rerank_cache_path(query, documents, top_k)
        if path is not None and path.exists():
            cached = json.loads(path.read_text(encoding="utf-8"))
            self.usage.rerank_cache_hits += 1
            self.usage.rerank_tokens_cached += cached["total_tokens"]
            self.usage.rerank_seconds_cached += cached["seconds"]
            return [(i, s) for i, s in cached["ranked"]]
        wait_before = self.usage.wait_seconds
        start = time.perf_counter()
        result = self._call(self._client().rerank, query, documents, model=self.rerank_model, top_k=top_k)
        seconds = time.perf_counter() - start - (self.usage.wait_seconds - wait_before)
        self.usage.rerank_tokens += result.total_tokens
        self.usage.rerank_calls += 1
        ranked = [(r.index, float(r.relevance_score)) for r in result.results]
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"ranked": ranked, "total_tokens": result.total_tokens,
                                        "seconds": round(seconds, 4)}), encoding="utf-8")
        return ranked

    def _rerank_cache_path(self, query: str, documents: list[str], top_k: int | None) -> Path | None:
        if self.cache_dir is None:
            return None
        # json.dumps of the list keeps document boundaries unambiguous in the hash.
        payload = json.dumps([self.rerank_model, query, documents, top_k])
        key = hashlib.sha256(payload.encode()).hexdigest()
        return self.cache_dir / "rerank" / self.rerank_model / f"{key}.json"
