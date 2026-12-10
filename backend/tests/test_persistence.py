"""Session 20: evidence, problem lists and critic verdicts survive a restart. Every test uses a temporary database.

"Restart" here means: close the connection and open the same file again with a brand-new store
object, which is what a new process does. Nothing is kept in Python between the two.
"""

import pytest
from fastapi.testclient import TestClient

from app.config import DEFAULT_DATABASE_URL, settings
from app.db import Database
from app.main import app
from app.schemas import Evidence, Problem, Severity, SourceType
from app.store import DuplicateEvidenceError, EvidenceStore, ProblemStore
from tests.test_define import crit

client = TestClient(app)


@pytest.fixture
def url(tmp_path):
    return f"sqlite:///{tmp_path / 'restart.db'}"


def item(item_id, text="t", source_type=SourceType.ticket, **meta):
    return Evidence(id=item_id, source_type=source_type, text=text, title="a title", metadata=meta)


def problem(title="Late reminders", ids=("T-1",)):
    return Problem(title=title, description="d", persona="patient", severity=Severity.high, evidence_ids=list(ids))


# ---- evidence ------------------------------------------------------------------------------

def test_evidence_ids_order_text_and_metadata_survive_a_restart(url):
    before = EvidenceStore(Database(url))
    before.add_file("p", [item("T-2", "second", speaker="Ana"), item("T-1", "first")], file_index=1,
                    filename="a.csv", source_type=SourceType.ticket, sha256="abc", raw=b"bytes")
    before.add_file("p", [item("I02", "idea", SourceType.idea)], file_index=2, filename="b.txt",
                    source_type=SourceType.idea)

    after = EvidenceStore(Database(url))  # a new process
    assert [e.id for e in after["p"]] == ["T-2", "T-1", "I02"]  # file order, then position in the file
    assert after["p"][0] == item("T-2", "second", speaker="Ana")  # every field came back
    assert after.files("p") == [
        {"file_index": 1, "filename": "a.csv", "source_type": "ticket", "evidence": 2},
        {"file_index": 2, "filename": "b.txt", "source_type": "idea", "evidence": 1}]
    assert after.file_record("p", 1)["raw"] == b"bytes"
    assert after.file_ids("p") == {1: ("T-2", "T-1"), 2: ("I02",)}


def test_a_file_number_is_never_reused_even_after_a_restart(url):
    before = EvidenceStore(Database(url))
    before.add_file("p", [item("A-1")], file_index=1, filename="a", source_type=SourceType.ticket)
    before.add_file("p", [item("B-1")], file_index=2, filename="b", source_type=SourceType.ticket)
    before.delete_file("p", 2)  # the highest number goes, so only the saved counter remembers it

    after = EvidenceStore(Database(url))
    assert after.next_file_index("p") == 3
    assert after.files("p") == [{"file_index": 1, "filename": "a", "source_type": "ticket", "evidence": 1}]
    with pytest.raises(KeyError):
        after.file_evidence("p", 2)


def test_an_exact_repeat_is_still_refused_after_a_restart_but_not_after_a_delete(url):
    before = EvidenceStore(Database(url))
    before.add_file("p", [item("A-1")], file_index=1, filename="a", source_type=SourceType.ticket, sha256="h1")
    after = EvidenceStore(Database(url))
    assert after.find_by_hash("p", "h1") == 1
    after.delete_file("p", 1)
    assert after.find_by_hash("p", "h1") is None  # the file is gone, so uploading it again is fine


def test_deleting_a_file_clears_its_bytes_but_keeps_the_number_used(url):
    store = EvidenceStore(Database(url))
    store.add_file("p", [item("A-1")], file_index=1, filename="a", source_type=SourceType.ticket, raw=b"x")
    assert store.delete_file("p", 1)[0] == 1
    with pytest.raises(KeyError):
        store.file_record("p", 1)
    with pytest.raises(ValueError, match="already used"):
        store.add_file("p", [item("A-9")], file_index=1, filename="again", source_type=SourceType.ticket)


def test_the_database_refuses_a_duplicate_id_and_stores_nothing(url):
    store = EvidenceStore(Database(url))
    store.add_file("p", [item("A-1")], file_index=1, filename="a", source_type=SourceType.ticket)
    with pytest.raises(DuplicateEvidenceError, match="A-1"):
        store.add_file("p", [item("B-1"), item("A-1")], file_index=2, filename="b", source_type=SourceType.ticket)
    assert [e.id for e in EvidenceStore(Database(url))["p"]] == ["A-1"]  # B-1 was rolled back with it
    assert EvidenceStore(Database(url)).next_file_index("p") == 2


def test_projects_do_not_see_each_others_evidence(url):
    store = EvidenceStore(Database(url))
    store.add_file("a", [item("T-1")], file_index=1, filename="x", source_type=SourceType.ticket)
    store.add_file("b", [item("T-1")], file_index=1, filename="x", source_type=SourceType.ticket)  # same ID, other project
    assert "a" in store and "b" in store and "c" not in store
    assert store.get("c") is None and store.get("c", []) == []
    with pytest.raises(KeyError):
        store["c"]


def test_the_api_serves_the_same_evidence_after_a_restart(temp_database):
    csv = "ticket_id,subject,body\nT-1,Late,Reminder came late\nT-2,Late,Reminder after visit\n"
    assert client.post("/projects/demo/tickets", files={"file": ("t.csv", csv)}).status_code == 200
    first = client.get("/projects/demo/evidence").json()

    temp_database.configure(temp_database.url)  # close the connection and open the same file again

    assert client.get("/projects/demo/evidence").json() == first
    assert [f["file_index"] for f in client.get("/projects/demo/files").json()] == [1]
    # The same bytes again are still a repeat, and the next new file gets number 2, not 1.
    assert client.post("/projects/demo/tickets", files={"file": ("again.csv", csv)}).status_code == 409
    assert client.post("/projects/demo/documents", data={"source_type": "idea"},
                       files={"file": ("i.txt", b"a new idea")}).json()["file_index"] == 2


# ---- problems and critic verdicts ----------------------------------------------------------

def test_a_problem_list_and_its_verdicts_survive_a_restart(url):
    before = ProblemStore(Database(url))
    before.replace("p", [problem("First", ("T-1",)), problem("Second", ("T-2",))])
    before.save_critiques("p", {"PR-2": crit("keep", ids=("T-2",))})

    after = ProblemStore(Database(url))
    assert [(s.id, s.problem.title) for s in after.get("p")] == [("PR-1", "First"), ("PR-2", "Second")]
    verdicts = after.critiques("p")
    assert set(verdicts) == {"PR-2"} and verdicts["PR-2"].verdict.decision.value == "keep"
    assert after.select("p", ["PR-2"])[0].problem.evidence_ids == ["T-2"]


def test_a_new_synthesize_run_is_a_new_list_and_the_old_one_is_kept(url):
    store = ProblemStore(Database(url))
    store.replace("p", [problem("Old")])
    store.save_critiques("p", {"PR-1": crit("keep")})
    assert store.version("p") == 1

    fresh = store.replace("p", [problem("New one"), problem("New two")])
    assert store.version("p") == 2 and [s.id for s in fresh] == ["PR-1", "PR-2"]  # numbered from PR-1 again
    assert [s.problem.title for s in store.get("p")] == ["New one", "New two"]
    assert store.critiques("p") == {}  # the old list's verdicts don't carry over
    assert store.version("nothing-yet") == 0 and store.get("nothing-yet") == []


def test_saving_a_verdict_for_a_project_with_no_list_does_nothing(url):
    store = ProblemStore(Database(url))
    store.save_critiques("p", {"PR-1": crit("keep")})
    assert store.critiques("p") == {}


# ---- configuration -------------------------------------------------------------------------

def test_the_default_database_is_a_file_next_to_the_backend_and_does_not_depend_on_where_you_run_from():
    assert DEFAULT_DATABASE_URL.startswith("sqlite:////")  # four slashes: an absolute path
    assert DEFAULT_DATABASE_URL.endswith("backend/.data/specwright.db")
    assert settings.database_url  # SPECWRIGHT_DATABASE_URL overrides it


def test_tests_never_touch_the_real_database(temp_database):
    assert temp_database.url != settings.database_url
    assert "specwright_test.db" in temp_database.url


def test_every_table_can_be_created_on_postgres():
    """A partial check of "Postgres later is a config change": the schema compiles to Postgres SQL.

    This doesn't need a Postgres server or driver. It does not prove the stores run on Postgres: nobody has run them there.
    """
    from sqlalchemy.dialects import postgresql
    from sqlalchemy.schema import CreateTable

    from app.db import Base

    names = set()
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        assert "CREATE TABLE" in ddl
        names.add(table.name)
    assert names == {"projects", "files", "evidence", "problem_lists", "problems", "critiques", "features",
                     "feature_history", "prds", "prd_acceptances", "designs", "design_acceptances", "prototype_builds", "project_info", "duplicate_pairs", "problem_selections",
                     "specs", "spec_reviews", "spec_acceptances", "app_state"}


def test_a_synthesize_run_that_finds_nothing_replaces_the_old_list(url):
    """An empty list is still a new list. Otherwise PR-1 would keep meaning a problem the latest run didn't find."""
    store = ProblemStore(Database(url))
    store.replace("p", [problem("Old")])
    store.replace("p", [])
    assert store.get("p") == [] and store.version("p") == 2
    assert ProblemStore(Database(url)).get("p") == []  # and it is saved
    assert [s.id for s in store.replace("p", [problem("Back again")])] == ["PR-1"] and store.version("p") == 3
