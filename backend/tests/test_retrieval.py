"""Tests for app/retrieval. No Voyage key needed: a fake client stands in.

The fake embeds text as a bag of words hashed into 64 slots, so texts that
share words get similar vectors. That's crude, but it behaves like a real
embedding model in the one way these tests need: overlap means similarity.
"""

import zlib
from types import SimpleNamespace

import numpy as np
import pytest

from app.retrieval import embed as embed_module
from app.retrieval.embed import Embedder, batches
from app.retrieval.index import EvidenceIndex, Mode, reciprocal_rank_fusion
from app.retrieval.keyword import KeywordIndex, tokenize
from app.schemas import Evidence, SourceType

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


def ev(id_: str, text: str) -> Evidence:
    return Evidence(id=id_, source_type=SourceType.ticket, text=text)


EVIDENCE = [
    ev("T-0001", "The SMS reminder arrived after my appointment"),
    ev("T-0002", "I was charged twice for one visit"),
    ev("T-0042", "Promo code WELCOME10 was rejected at checkout"),
    ev("T-0003", "Font is too small for my father to read"),
    ev("T-0004", "Reminder text came at 2am, wrong time zone"),
]


@pytest.fixture
def fake():
    return FakeVoyage()


@pytest.fixture
def embedder(fake, tmp_path):
    return Embedder(model="test-embed", rerank_model="test-rerank", cache_dir=tmp_path, client=fake)


# ---- embed.py ----

def test_embed_returns_one_row_per_text_in_order(embedder):
    vecs = embedder.embed(["a b", "c d", "a b"])
    assert vecs.shape == (3, DIM)
    assert np.allclose(vecs[0], vecs[2])


def test_cache_means_second_call_skips_the_api(embedder, fake):
    embedder.embed(["late reminder", "double charge"])
    embedder.embed(["late reminder", "double charge", "small font"])
    # Second call only sends the one new text.
    assert fake.embed_calls == [["late reminder", "double charge"], ["small font"]]


def test_cache_key_includes_model_and_input_type(fake, tmp_path):
    a = Embedder(model="m1", cache_dir=tmp_path, client=fake)
    b = Embedder(model="m2", cache_dir=tmp_path, client=fake)
    a.embed(["same text"])
    b.embed(["same text"])
    a.embed(["same text"], input_type="query")
    assert len(fake.embed_calls) == 3


def test_no_cache_dir_always_calls(fake):
    e = Embedder(model="m", cache_dir=None, client=fake)
    e.embed(["x"])
    e.embed(["x"])
    assert len(fake.embed_calls) == 2


def test_batches_respect_count_and_token_caps(monkeypatch):
    monkeypatch.setattr(embed_module, "BATCH_SIZE", 2)
    texts = ["short"] * 5
    assert batches(list(range(5)), texts) == [[0, 1], [2, 3], [4]]
    monkeypatch.setattr(embed_module, "BATCH_SIZE", 100)
    monkeypatch.setattr(embed_module, "MAX_BATCH_TOKENS", 30)
    long_texts = ["x" * 80] * 3  # about 21 tokens each
    assert batches([0, 1, 2], long_texts) == [[0], [1], [2]]


def test_embed_sends_batches(embedder, fake, monkeypatch):
    monkeypatch.setattr(embed_module, "BATCH_SIZE", 2)
    embedder.embed([f"text {i}" for i in range(5)])
    assert [len(c) for c in fake.embed_calls] == [2, 2, 1]


def test_usage_counts_tokens(embedder):
    embedder.embed(["one two three"])
    embedder.rerank("q", ["a", "b"])
    assert embedder.usage.embed_tokens == 3
    assert embedder.usage.rerank_tokens == 20


def test_rate_limit_is_retried(embedder, fake, monkeypatch):
    class RateLimitError(Exception):
        pass

    monkeypatch.setattr(embed_module.time, "sleep", lambda s: None)
    real = fake.embed
    calls = {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RateLimitError("slow down")
        return real(*args, **kwargs)

    fake.embed = flaky
    assert embedder.embed(["hello"]).shape == (1, DIM)
    assert embedder.usage.wait_seconds == embed_module.RATE_LIMIT_WAIT_SECONDS


def test_other_errors_are_not_retried(embedder, fake):
    def broken(*args, **kwargs):
        raise ValueError("bad request")

    fake.embed = broken
    with pytest.raises(ValueError):
        embedder.embed(["hello"])


# ---- keyword.py ----

def test_tokenize_keeps_codes_whole_and_drops_stopwords():
    assert tokenize("Why is T-0042 using WELCOME10?") == ["t-0042", "using", "welcome10"]


def test_keyword_finds_exact_code():
    idx = KeywordIndex([e.text for e in EVIDENCE])
    assert idx.search("WELCOME10", k=3)[0][0] == 2


def test_keyword_leaves_out_items_with_no_matching_word():
    idx = KeywordIndex([e.text for e in EVIDENCE])
    assert all(i in (0, 4) for i, _ in idx.search("reminder", k=10))


def test_keyword_empty_corpus_and_stopword_query():
    assert KeywordIndex([]).search("anything", k=5) == []
    assert KeywordIndex(["some text"]).search("the and of", k=5) == []


# ---- index.py ----

def test_rrf_rewards_items_high_in_both_lists():
    fused = reciprocal_rank_fusion([[1, 2, 3], [3, 1, 4]])
    assert [i for i, _ in fused][:2] == [1, 3]
    assert dict(fused)[1] == pytest.approx(1 / 61 + 1 / 62)


def test_rrf_with_an_empty_list():
    assert [i for i, _ in reciprocal_rank_fusion([[], [5, 6]])] == [5, 6]


@pytest.mark.parametrize("mode", list(Mode))
def test_every_mode_finds_the_obvious_item(embedder, mode):
    idx = EvidenceIndex(EVIDENCE, embedder)
    hits = idx.search("charged twice", k=3, mode=mode)
    assert hits[0].evidence.id == "T-0002"
    assert len(hits) <= 3


def test_vector_scores_are_cosine(embedder):
    idx = EvidenceIndex(EVIDENCE, embedder)
    hits = idx.search(EVIDENCE[0].text, k=1, mode=Mode.vector)
    assert hits[0].score == pytest.approx(1.0)


def test_rerank_sees_a_pool_and_reorders(embedder, fake):
    idx = EvidenceIndex(EVIDENCE, embedder)
    hits = idx.search("reminder wrong time zone", k=2, mode=Mode.hybrid_rerank)
    assert len(fake.rerank_calls) == 1
    assert len(fake.rerank_calls[0][1]) <= 30
    assert hits[0].evidence.id == "T-0004"
    assert hits[0].score == pytest.approx(1.0)


def test_hybrid_does_not_call_the_reranker(embedder, fake):
    EvidenceIndex(EVIDENCE, embedder).search("reminder", mode=Mode.hybrid)
    assert fake.rerank_calls == []


def test_empty_index(embedder):
    idx = EvidenceIndex([], embedder)
    assert idx.search("anything", mode=Mode.hybrid_rerank) == []


# ---- rerank cache (Session 15b) ----

def test_rerank_cache_skips_the_api_and_keeps_live_cost(embedder, fake):
    first = embedder.rerank("late reminder", ["late reminder sms", "double charge"])
    second = embedder.rerank("late reminder", ["late reminder sms", "double charge"])
    assert first == second
    assert len(fake.rerank_calls) == 1
    # The cached answer still reports what the live call billed, for eval cost.
    assert embedder.usage.rerank_cache_hits == 1
    assert embedder.usage.rerank_tokens_cached == embedder.usage.rerank_tokens == 20


def test_rerank_cache_key_includes_shortlist_and_model(fake, tmp_path):
    a = Embedder(rerank_model="r1", cache_dir=tmp_path, client=fake)
    b = Embedder(rerank_model="r2", cache_dir=tmp_path, client=fake)
    a.rerank("q", ["one", "two"])
    a.rerank("q", ["two", "one"])  # same texts, different order: new request
    b.rerank("q", ["one", "two"])  # different model
    assert len(fake.rerank_calls) == 3


# ---- chunking in the index (Session 15b) ----

TRANSCRIPT = [
    Evidence(id="M01-T001", source_type=SourceType.interview, text="What about appointment reminders?",
             metadata={"source": "i.txt", "speaker": "Interviewer"}),
    Evidence(id="M01-T002", source_type=SourceType.interview, text="They arrive after the visit, every time.",
             metadata={"source": "i.txt", "speaker": "Priya"}),
    Evidence(id="M01-T003", source_type=SourceType.interview, text="Yes.",
             metadata={"source": "i.txt", "speaker": "Priya"}),
]
# BM25 scores a word that's in every document as negative, so a one-chunk index
# finds nothing by keyword. Unrelated tickets give it a realistic corpus.
CORPUS = TRANSCRIPT + EVIDENCE[1:4]


@pytest.mark.parametrize("mode", list(Mode))
def test_qa_index_never_returns_interviewer_or_short_turns(embedder, mode):
    idx = EvidenceIndex(CORPUS, embedder)
    ids = [h.evidence.id for h in idx.search("appointment reminders", k=10, mode=mode)]
    assert ids[0] == "M01-T002"
    assert "M01-T001" not in ids and "M01-T003" not in ids


def test_qa_answer_is_found_by_the_words_of_its_question(embedder):
    # "appointment" only appears in the question; the Q+A chunk still matches it.
    idx = EvidenceIndex(CORPUS, embedder)
    assert idx.search("appointment", k=1, mode=Mode.keyword)[0].evidence.id == "M01-T002"
    plain = EvidenceIndex(CORPUS, embedder, chunking="plain")
    assert plain.search("appointment", k=1, mode=Mode.keyword)[0].evidence.id == "M01-T001"


def test_rerank_reads_the_chunk_text(embedder, fake):
    EvidenceIndex(TRANSCRIPT, embedder).search("reminders", mode=Mode.hybrid_rerank)
    assert fake.rerank_calls[0][1] == ["Q: What about appointment reminders?\n"
                                       "A: They arrive after the visit, every time."]


def test_index_keeps_every_item_citable(embedder):
    idx = EvidenceIndex(TRANSCRIPT, embedder)
    assert [e.id for e in idx.evidence] == ["M01-T001", "M01-T002", "M01-T003"]
    assert len(idx.chunks) == 1
