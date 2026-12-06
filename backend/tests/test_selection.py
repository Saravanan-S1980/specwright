"""Session 24: which problems are ticked for features is saved by the API, and the decisions log records it."""

import time

from fastapi.testclient import TestClient

from app.main import DECISIONS, FEATURES, PROBLEMS, app
from app.schemas import Kind, Problem, Severity

from tests.test_feature_review import make_feature

client = TestClient(app)


def problem(title):
    return Problem(title=title, description="d", persona="p", severity=Severity.medium, evidence_ids=["T-1"], kind=Kind.voiced)


def seed(project="p", n=4):
    PROBLEMS.replace(project, [problem(f"Problem {i}") for i in range(1, n + 1)])


def put(ids, project="p", by="web"):
    return client.put(f"/projects/{project}/selection", json={"problem_ids": ids, "changed_by": by})


def selections(project="p"):
    return [d for d in client.get(f"/projects/{project}/decisions").json() if d["kind"] == "problems_selected"]


def test_nothing_is_selected_until_someone_selects():
    seed()
    assert client.get("/projects/p/selection").json() == {"problem_ids": [], "list_version": 1, "changed_by": None, "changed_at": None}


def test_a_selection_is_saved_in_list_order_without_repeats_and_survives_a_restart():
    seed()
    body = put(["PR-3", "PR-1", "PR-3"]).json()
    assert body["problem_ids"] == ["PR-1", "PR-3"] and body["changed_by"] == "web"
    from app.db import Database, database
    from app.store import ProblemStore
    assert ProblemStore(Database(database.url)).selection("p").problem_ids == ["PR-1", "PR-3"]  # a new connection, like a restart


def test_an_unknown_id_is_refused_and_names_the_known_ones():
    seed(n=2)
    r = put(["PR-9"])
    assert r.status_code == 422 and "PR-9" in r.json()["detail"] and "PR-1, PR-2" in r.json()["detail"]
    assert client.get("/projects/p/selection").json()["problem_ids"] == []


def test_a_new_synthesize_run_empties_the_selection_because_its_ids_are_other_problems():
    seed()
    put(["PR-1"])
    seed()  # the second list
    assert client.get("/projects/p/selection").json() == {"problem_ids": [], "list_version": 2, "changed_by": None, "changed_at": None}
    assert selections()[0]["in_force"] is False  # the log keeps it, marked as no longer holding


def test_saving_the_same_selection_again_adds_nothing_to_the_history():
    seed()
    put(["PR-1"])
    first = client.get("/projects/p/selection").json()
    time.sleep(0.01)
    assert put(["PR-1"]).json() == first


def test_a_run_of_ticks_is_one_decision_and_the_latest_one_holds():
    seed()
    for ids in (["PR-1"], ["PR-1", "PR-2"], ["PR-1", "PR-2", "PR-4"]):
        time.sleep(0.01)
        put(ids)
    [one] = selections()
    assert one["problem_ids"] == ["PR-1", "PR-2", "PR-4"] and one["by"] == "web" and one["in_force"] is True
    assert one["text"].startswith('3 problems selected for features: PR-1 "Problem 1"; PR-2 "Problem 2"; PR-4 "Problem 4"')


def test_a_selection_after_another_decision_is_a_new_decision():
    seed()
    put(["PR-1"])
    time.sleep(0.01)
    # Another decision in between: a feature rejection.
    FEATURES.save_defined("p", [make_feature(number=1, problem_id="PR-1")], list_version=1)
    client.patch("/projects/p/features/FT-1", json={"status": "rejected", "reason": "Not now"})
    time.sleep(0.01)
    put(["PR-2"])
    kinds = [d["kind"] for d in client.get("/projects/p/decisions").json()]
    assert kinds == ["problems_selected", "feature_rejected", "problems_selected"]
    first, _, last = client.get("/projects/p/decisions").json()
    assert first["in_force"] is False and last["in_force"] is True


def test_a_selection_is_never_shown_to_a_model():
    seed()
    put(["PR-1"])
    assert DECISIONS.past("p") is None  # the only event is a selection, so there is nothing to tell the writer
