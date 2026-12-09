"""Session 17: qa chunks first, contextual chunks swapped in later, status per file."""

import asyncio
import threading

from fastapi.testclient import TestClient

from app.main import EVIDENCE, app
from app.retrieval.chunks import Chunking
from app.retrieval.contextualize import Contextualizer
from app.retrieval.embed import Embedder
from app.retrieval.index import Mode
from app.retrieval.projects import ProjectSearch
from app.schemas import Evidence, SourceType
from app.store import EvidenceStore
from app.demo.fakes import FakeVoyage, fake_context_call

client = TestClient(app)

TICKETS = (b"ticket_id,subject,body\n"
           b"T-1,Late reminder,The SMS reminder arrived after my appointment\n"
           b"T-2,Charged twice,I was charged twice for one visit\n")


def setup_function():
    EVIDENCE.clear()


def tickets():
    return [Evidence(id="T-1", source_type=SourceType.ticket, text="The SMS reminder arrived late"),
            Evidence(id="T-2", source_type=SourceType.ticket, text="I was charged twice for one visit")]


def make(call=fake_context_call):
    store = EvidenceStore()
    store.add_file("p", tickets(), file_index=1, filename="t.csv", source_type=SourceType.ticket)
    voyage = FakeVoyage()
    search = ProjectSearch(
        store,
        embedder_factory=lambda: Embedder(model="e", rerank_model="r", cache_dir=None, client=voyage),
        contextualizer_factory=lambda: Contextualizer(model="t", cache_dir=None, call=call),
        chunking=Chunking.contextual, mode=Mode.hybrid,
    )
    return search


def boom(*args):
    raise ConnectionError("haiku is down")


# ---- ProjectSearch ----

def test_the_fast_pass_makes_search_work_with_qa_chunks_and_no_model_calls():
    calls = []
    search = make(lambda *a: calls.append(a) or fake_context_call(*a))
    search.sync_fast("p")
    assert calls == []  # no Haiku call yet
    assert search.search("p", "charged twice", 1)[0].evidence.id == "T-2"
    assert search.file_status("p")[1] == {"status": "indexing", "chunking": "qa", "error": None}
    assert search.file_chunking("p") == {1: "qa"}


def test_the_upgrade_swaps_in_contextual_chunks():
    search = make()
    search.sync_fast("p")
    search.upgrade("p")
    assert search.file_status("p")[1] == {"status": "ready", "chunking": "contextual", "error": None}
    index = search._projects["p"].index
    assert all(c.text.startswith("From the source document.") for c in index.chunks)
    assert len(index.evidence) == 2  # swapped, not doubled
    assert search.search("p", "charged twice", 1)[0].evidence.id == "T-2"


def test_a_search_never_waits_for_the_upgrade():
    started, release = threading.Event(), threading.Event()

    def slow(*args):
        started.set()
        release.wait(5)
        return fake_context_call(*args)

    search = make(slow)
    search.sync_fast("p")
    worker = threading.Thread(target=search.upgrade, args=("p",))
    worker.start()
    assert started.wait(5)  # the upgrade is now stuck inside the model call
    hits = search.search("p", "charged twice", 1)  # must return anyway
    assert hits[0].evidence.id == "T-2"
    assert search.file_status("p")[1]["status"] == "indexing"
    release.set()
    worker.join(5)
    assert search.file_status("p")[1]["status"] == "ready"


def test_a_failed_upgrade_is_reported_and_the_file_stays_searchable_as_qa():
    search = make(boom)
    search.sync_fast("p")
    search.sync_quietly("p")  # runs the upgrade, swallows the error
    status = search.file_status("p")[1]
    assert status["status"] == "failed" and "haiku is down" in status["error"]
    assert status["chunking"] == "qa"
    assert search.search("p", "charged twice", 1)[0].evidence.id == "T-2"


def test_the_next_background_run_retries_a_failed_upgrade():
    search = make(boom)
    search.sync_quietly("p")
    search._projects["p"].index.contextualizer.call = fake_context_call  # Haiku is back
    search.sync_quietly("p")
    assert search.file_status("p")[1]["status"] == "ready"


def test_a_failed_fast_pass_shows_as_failed_with_no_chunking():
    search = make()
    search.embedder.client.embed = lambda *a, **k: (_ for _ in ()).throw(ConnectionError("voyage down"))
    search.sync_quietly("p")
    status = search.file_status("p")[1]
    assert status["status"] == "failed" and "voyage down" in status["error"]
    assert status["chunking"] is None


def test_a_file_not_indexed_yet_is_indexing_with_no_chunking():
    assert make().file_status("p")[1] == {"status": "indexing", "chunking": None, "error": None}


def test_a_qa_project_is_ready_after_the_fast_pass():
    search = make()
    search.chunking = Chunking.qa
    search.sync_fast("p")
    assert search.file_status("p")[1]["status"] == "ready"


# ---- API ----

def upload(name="t.csv", raw=TICKETS, **data):
    r = client.post("/projects/p/documents", data={"source_type": "ticket", **data},
                    files={"file": (name, raw, "text/plain")})
    assert r.status_code == 200, r.text
    return r.json()


def test_files_list_shows_status_and_chunking_once_built():
    upload()
    (f,) = client.get("/projects/p/files").json()
    assert f["status"] == "ready" and f["chunking"] == "contextual" and f["error"] is None
    assert f["filename"] == "t.csv"


def test_files_list_shows_a_failed_background_upgrade(offline_search):
    offline_search._contextualizer_factory = lambda: Contextualizer(
        model="t", cache_dir=None, call=boom)
    upload()
    (f,) = client.get("/projects/p/files").json()
    assert f["status"] == "failed" and "haiku is down" in f["error"] and f["chunking"] == "qa"
    r = client.get("/projects/p/search", params={"q": "charged twice"})  # still works
    assert r.status_code == 200
    assert r.json()["file_chunking"] == {"1": "qa"}


def test_search_reports_the_chunking_each_file_uses():
    upload()
    body = client.get("/projects/p/search", params={"q": "charged twice"}).json()
    assert body["file_chunking"] == {"1": "contextual"} and body["chunking"] == "contextual"


def test_classify_and_the_duplicate_check_run_off_the_event_loop(monkeypatch, offline_search):
    seen = {}

    def on_loop() -> bool:
        try:
            asyncio.get_running_loop()
            return True
        except RuntimeError:
            return False

    import app.main as main
    monkeypatch.setattr(main, "classify", lambda *a, **k: (
        seen.setdefault("classify", on_loop()),
        type("C", (), {"source_type": SourceType.ticket, "reason": "r"})())[1])
    real = offline_search.near_duplicates
    monkeypatch.setattr(offline_search, "near_duplicates",
                        lambda *a, **k: (seen.setdefault("duplicates", on_loop()), real(*a, **k))[1])
    upload()  # first file, so the duplicate check has nothing to compare, but it's called
    client.post("/projects/p/documents", files={"file": ("u.csv", TICKETS + b"T-3,x,Another body here\n")})
    assert seen == {"classify": False, "duplicates": False}
