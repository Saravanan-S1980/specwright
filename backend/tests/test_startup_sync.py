"""Session 20 follow-up: the search index is rebuilt from the saved evidence when the app starts.

The index lives in memory, so a restart empties it. These tests use the real disk caches (in a temporary
folder) with fakes behind them, and count the calls the fakes receive.
"""

from fastapi.testclient import TestClient

from app.main import EVIDENCE, app
from app.retrieval.contextualize import Contextualizer
from app.retrieval.embed import Embedder
from app.retrieval.projects import ProjectSearch
from app.schemas import Evidence, SourceType
from app.store import EvidenceStore
from app.demo.fakes import FakeVoyage, fake_context_call


def item(item_id, text):
    return Evidence(id=item_id, source_type=SourceType.ticket, text=text)


def add(store, project, file_index, items):
    store.add_file(project, items, file_index=file_index, filename=f"f{file_index}.csv", source_type=SourceType.ticket)


def make_search(store, tmp_path, voyage, context_calls):
    """A search index whose Voyage and Haiku calls are fakes, but whose caches are real folders on disk."""
    def counted(model, system, document, question):
        context_calls.append(question)
        return fake_context_call(model, system, document, question)

    return ProjectSearch(
        store,
        embedder_factory=lambda: Embedder(model="e", rerank_model="r", cache_dir=tmp_path / "embed", client=voyage),
        contextualizer_factory=lambda: Contextualizer(model="m", cache_dir=tmp_path / "context", call=counted),
        chunking="contextual", mode="hybrid_rerank",
    )


def statuses(search, project):
    return {n: s["status"] for n, s in search.file_status(project).items()}


def test_after_a_restart_the_sync_rebuilds_the_index_from_the_disk_caches_without_calling_anything(tmp_path):
    store = EvidenceStore()
    add(store, "p", 1, [item("T-1", "reminder came late"), item("T-2", "charged twice for one visit")])
    add(store, "q", 1, [item("T-1", "parking is expensive")])

    # The first run: nothing is cached, so it calls the fakes. This is the upload before the restart.
    first_voyage, first_context = FakeVoyage(), []
    first = make_search(store, tmp_path, first_voyage, first_context)
    first.sync_all_quietly()
    assert first_voyage.embed_calls and first_context  # it did real (fake) work
    assert statuses(first, "p") == {1: "ready"}

    # The restart: a new index object, empty, over the same saved evidence and the same cache folders.
    voyage, context_calls = FakeVoyage(), []
    after = make_search(EvidenceStore(), tmp_path, voyage, context_calls)
    assert statuses(after, "p") == {1: "indexing"}  # what the PM saw before this change

    after.sync_all_quietly()
    assert statuses(after, "p") == {1: "ready"} and statuses(after, "q") == {1: "ready"}
    assert voyage.embed_calls == [] and context_calls == []  # no Voyage, no Haiku: everything came from disk
    assert after.file_chunking("p") == {1: "contextual"}  # the upgraded chunks, not the cheaper qa ones
    assert [h.evidence.id for h in after.search("p", "reminder late", 1)] == ["T-1"]


def test_one_project_that_fails_does_not_stop_the_others(tmp_path):
    class BrokenForOne(FakeVoyage):
        def embed(self, texts, model, input_type):
            if any("BOOM" in t for t in texts):
                raise RuntimeError("voyage is down")
            return super().embed(texts, model, input_type)

    store = EvidenceStore()
    add(store, "a", 1, [item("T-1", "BOOM")])
    add(store, "b", 1, [item("T-1", "fine text")])
    search = make_search(store, tmp_path, BrokenForOne(), [])

    search.sync_all_quietly()  # must not raise

    assert statuses(search, "a") == {1: "failed"} and "voyage is down" in search.file_status("a")[1]["error"]
    assert statuses(search, "b") == {1: "ready"}


def test_a_project_whose_files_were_all_deleted_is_not_indexed(tmp_path):
    store = EvidenceStore()
    add(store, "gone", 1, [item("T-1", "x")])
    add(store, "kept", 1, [item("T-1", "y")])
    store.delete_file("gone", 1)
    assert store.project_ids() == ["kept"]
    assert EvidenceStore().project_ids() == ["kept"]


def test_the_server_rebuilds_the_index_in_the_background_when_it_starts():
    EVIDENCE.add_file("p", [item("T-1", "reminder came late")], file_index=1, filename="t.csv",
                      source_type=SourceType.ticket)
    with TestClient(app) as client:  # entering the block is what starts the server
        app.state.startup_sync.join(timeout=10)
        files = client.get("/projects/p/files").json()
        assert [(f["file_index"], f["status"], f["chunking"]) for f in files] == [(1, "ready", "contextual")]
        assert client.get("/health").json() == {"status": "ok"}


def test_the_server_starts_with_an_empty_database():
    with TestClient(app) as client:
        app.state.startup_sync.join(timeout=10)
        assert client.get("/health").status_code == 200
