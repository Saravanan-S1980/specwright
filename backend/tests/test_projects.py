"""ProjectSearch, EvidenceIndex.attach/remove, the duplicate finder and the upload helpers."""

import threading

import pytest

from app.ingest.intake import (
    NoEvidenceError, RepeatUploadError, commit_upload, parse_upload, reject_repeat,
)
from app.retrieval.chunks import Chunking
from app.retrieval.duplicates import find_near_duplicates
from app.retrieval.embed import Embedder
from app.retrieval.index import EvidenceIndex, Mode
from app.retrieval.projects import ProjectSearch, SearchUnavailableError, UnknownProjectError
from app.schemas import Evidence, SourceType
from app.store import EvidenceStore
from app.demo.fakes import FakeVoyage


def ticket(id_, text):
    return Evidence(id=id_, source_type=SourceType.ticket, text=text)


A = [ticket("T-1", "The SMS reminder arrived after my appointment"),
     ticket("T-2", "I was charged twice for one visit")]
B = [ticket("T-3", "Promo code WELCOME10 was rejected at checkout"),
     ticket("T-4", "Font is too small for my father to read")]


@pytest.fixture
def fake():
    return FakeVoyage()


@pytest.fixture
def embedder(fake, tmp_path):
    return Embedder(model="e", rerank_model="r", cache_dir=tmp_path, client=fake)


def add(store, project, evidence, n, name="f.csv"):
    store.add_file(project, evidence, file_index=n, filename=name, source_type=SourceType.ticket)


def make_search(store, embedder):
    return ProjectSearch(store, embedder_factory=lambda: embedder, chunking=Chunking.plain,
                         mode=Mode.hybrid, duplicate_threshold=0.9)


# ---- EvidenceIndex.attach / remove ----

def test_attaching_in_two_steps_ranks_like_building_in_one(embedder):
    whole = EvidenceIndex(A + B, embedder, chunking=Chunking.plain)
    parts = EvidenceIndex(A, embedder, chunking=Chunking.plain)
    parts.attach(parts.prepare(B))
    for q in ["charged twice", "reminder after appointment", "promo code"]:
        a = [(h.evidence.id, round(h.score, 6)) for h in whole.search(q, mode=Mode.hybrid)]
        b = [(h.evidence.id, round(h.score, 6)) for h in parts.search(q, mode=Mode.hybrid)]
        assert a == b


def test_removing_evidence_removes_it_from_every_mode(embedder):
    index = EvidenceIndex(A + B, embedder, chunking=Chunking.plain)
    index.remove({"T-2", "T-3"})
    for mode in Mode:
        ids = [h.evidence.id for h in index.search("charged twice promo reminder", mode=mode)]
        assert "T-2" not in ids and "T-3" not in ids
    assert [e.id for e in index.evidence] == ["T-1", "T-4"]


def test_an_index_can_be_emptied_and_filled_again(embedder):
    index = EvidenceIndex(A, embedder, chunking=Chunking.plain)
    index.remove({"T-1", "T-2"})
    assert index.search("charged", mode=Mode.hybrid) == []
    index.attach(index.prepare(B))
    assert index.search("promo", mode=Mode.hybrid)[0].evidence.id == "T-3"


def test_removing_keeps_chunks_pointing_at_the_right_evidence(embedder):
    index = EvidenceIndex(A + B, embedder, chunking=Chunking.plain)
    index.remove({"T-1"})  # shifts every later position by one
    assert index.search("font father", mode=Mode.vector)[0].evidence.id == "T-4"
    assert index.search("promo", mode=Mode.keyword)[0].evidence.id == "T-3"


# ---- ProjectSearch ----

def test_sync_indexes_each_file_once(embedder, fake):
    store = EvidenceStore()
    add(store, "p", A, 1)
    search = make_search(store, embedder)
    search.sync("p")
    search.sync("p")  # nothing changed
    assert len(fake.embed_calls) == 1
    add(store, "p", B, 2)
    search.sync("p")
    assert [len(c) for c in fake.embed_calls] == [2, 2]  # only the new file was embedded


def test_the_embedding_cache_means_a_deleted_file_can_come_back_for_free(embedder, fake):
    store = EvidenceStore()
    add(store, "p", A, 1)
    search = make_search(store, embedder)
    search.sync("p")
    store.delete_file("p", 1)
    search.drop_missing("p")
    add(store, "p", A, 2)  # same text, new file number
    search.sync("p")
    assert len(fake.embed_calls) == 1  # Voyage was not asked again


def test_search_before_any_evidence_is_unknown_project(embedder):
    with pytest.raises(UnknownProjectError):
        make_search(EvidenceStore(), embedder).search("nope", "anything")


def test_drop_missing_needs_no_api_call(embedder, fake):
    store = EvidenceStore()
    add(store, "p", A, 1)
    add(store, "p", B, 2)
    search = make_search(store, embedder)
    search.sync("p")
    calls = len(fake.embed_calls)
    store.delete_file("p", 1)
    search.drop_missing("p")
    assert len(fake.embed_calls) == calls
    ids = {h.evidence.id for h in search.search("p", "charged promo", 5)}
    assert ids == {"T-3", "T-4"}  # file 2 only; T-1 and T-2 are gone


def test_a_file_deleted_while_it_is_being_built_is_not_attached(fake, tmp_path):
    store = EvidenceStore()
    add(store, "p", A, 1)
    deleted = threading.Event()

    class DeletingEmbedder(Embedder):
        def embed(self, texts, input_type="document"):
            if not deleted.is_set():
                deleted.set()
                store.delete_file("p", 1)  # the user deletes the file mid-build
            return super().embed(texts, input_type)

    search = make_search(store, DeletingEmbedder(model="e", cache_dir=tmp_path, client=fake))
    search.sync("p")
    assert search._projects["p"].index.evidence == []  # the half-built file was discarded


def test_a_failed_build_raises_and_the_next_sync_retries(embedder, fake):
    store = EvidenceStore()
    add(store, "p", A, 1)
    search = make_search(store, embedder)
    good = fake.embed
    fake.embed = lambda *a, **k: (_ for _ in ()).throw(ConnectionError("down"))
    with pytest.raises(SearchUnavailableError, match="down"):
        search.sync("p")
    search.sync_quietly("p")  # swallows the same error
    fake.embed = good
    search.sync("p")
    assert search.search("p", "charged", 3)[0].evidence.id == "T-2"


def test_a_store_that_was_cleared_and_refilled_is_rebuilt(embedder):
    store = EvidenceStore()
    add(store, "p", A, 1)
    search = make_search(store, embedder)
    search.sync("p")
    store.clear()
    add(store, "p", B, 1)  # same file number, different contents
    assert {h.evidence.id for h in search.search("p", "promo font", 5)} == {"T-3", "T-4"}


def test_two_searches_at_once_build_a_file_only_once(embedder, fake):
    store = EvidenceStore()
    add(store, "p", A, 1)
    search = make_search(store, embedder)
    threads = [threading.Thread(target=search.sync, args=("p",)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(fake.embed_calls) == 1


def test_contextual_chunking_is_the_product_default(embedder):
    assert ProjectSearch(EvidenceStore()).chunking is Chunking.contextual
    assert ProjectSearch(EvidenceStore()).mode is Mode.hybrid_rerank


# ---- duplicates ----

def test_find_near_duplicates_reports_the_best_match(embedder):
    new = [ticket("N-1", "charged TWICE for one visit"), ticket("N-2", "Totally unrelated words here")]
    found = find_near_duplicates(embedder, new, A + B, threshold=0.8)
    assert [(d.id, d.duplicate_of) for d in found] == [("N-1", "T-2")]
    assert 0.8 <= found[0].similarity <= 1.0


def test_a_higher_threshold_flags_fewer(embedder):
    new = [ticket("N-1", "charged TWICE for one visit and then some more words")]
    assert find_near_duplicates(embedder, new, A, threshold=0.5)
    assert not find_near_duplicates(embedder, new, A, threshold=0.99)


def test_nothing_to_compare_means_nothing_flagged(embedder):
    assert find_near_duplicates(embedder, A, [], threshold=0.5) == []
    assert find_near_duplicates(embedder, [], A, threshold=0.5) == []


# ---- the shared upload helpers ----

CSV = b"ticket_id,body\nT-1,Reminder came late\n"


def test_parse_upload_changes_nothing_until_commit():
    store = EvidenceStore()
    digest, n, evidence = parse_upload(store, "p", "t.csv", CSV, SourceType.ticket)
    assert n == 1 and store.get("p") is None
    assert evidence[0].metadata["source"] == "t.csv" and evidence[0].metadata["file_index"] == "1"
    commit_upload(store, "p", "t.csv", SourceType.ticket, digest, n, evidence)
    assert [e.id for e in store["p"]] == ["T-1"]
    with pytest.raises(RepeatUploadError, match="file 1"):
        reject_repeat(store, "p", CSV)


def test_parse_upload_prefixes_clashing_ticket_ids():
    store = EvidenceStore()
    d, n, ev = parse_upload(store, "p", "a.csv", CSV, SourceType.ticket)
    commit_upload(store, "p", "a.csv", SourceType.ticket, d, n, ev)
    _, n2, second = parse_upload(store, "p", "b.csv", CSV + b"T-2,More\n", SourceType.ticket)
    assert n2 == 2 and second[0].id == "F02:T-1"


def test_an_empty_file_is_no_evidence():
    with pytest.raises(NoEvidenceError):
        parse_upload(EvidenceStore(), "p", "e.csv", b"ticket_id,body\n", SourceType.ticket)
