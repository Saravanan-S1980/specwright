"""Session 26: accepting a design version. POST /projects/{id}/design/{version}/accept and the accept_design MCP tool.

An accepted design needs passing code checks and no criterion the design critic flagged or never read: the same rule
as a PRD (ADR 0039). Designs are saved straight into the store here, so no model is scripted.
"""

import pytest
from fastapi.testclient import TestClient

from app.agents.design_critic import DesignReport, DesignReview, Finding
from app.db import Database, database
from app.decisions import DecisionLog
from app.designs import DesignNotAcceptableError, DesignNotFoundError, DesignStore
from app.main import DESIGNS, app
from app.stages.design import run_code_checks
from tests.test_design import make_spec

client = TestClient(app)


def review(*, flagged: tuple[str, ...] = (), unreviewed: tuple[str, ...] = ()) -> DesignReport:
    """A critic report: FT-1.AC1 is satisfiable, every ID in `flagged` is not, `unreviewed` were never read."""
    findings = [Finding(criterion="FT-1.AC1", satisfiable=True, via_story="FT-1.S1", reason="The step does it.", text="Reminder shown")]
    findings += [Finding(criterion=c, satisfiable=False, reason="Nothing shows the error text.", text="The error is shown") for c in flagged]
    return DesignReport(reviews=[DesignReview(feature_id="FT-1", outcome="review", findings=findings, unreviewed=list(unreviewed))])


def save(report: DesignReport | None = None, break_a_check: bool = False, project: str = "demo"):
    spec = make_spec()
    if break_a_check:
        spec.screens[2].components[0].type = "carousel"  # not in the design system
    return DESIGNS.save(project, 1, spec, run_code_checks(spec), report or review())


# ---- the happy path -----------------------------------------------------------------------------

def test_a_clean_design_can_be_accepted_and_says_who_and_when():
    assert save().accepted is False
    r = client.post("/projects/demo/design/1/accept", json={"accepted_by": "asha"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["accepted"] is True and body["accepted_by"] == "asha" and body["accepted_at"]
    assert body["history"][0]["accepted"] is True
    assert client.get("/projects/demo/design").json()["accepted"] is True


def test_no_body_is_fine_and_the_caller_is_recorded_as_api():
    save()
    assert client.post("/projects/demo/design/1/accept").json()["accepted_by"] == "api"


def test_accepting_twice_keeps_the_first_who_and_when():
    save()
    first = client.post("/projects/demo/design/1/accept", json={"accepted_by": "asha"}).json()
    second = client.post("/projects/demo/design/1/accept", json={"accepted_by": "someone else"}).json()
    assert (second["accepted_at"], second["accepted_by"]) == (first["accepted_at"], "asha")


def test_a_new_version_starts_unaccepted_and_the_old_one_stays_accepted():
    save()
    client.post("/projects/demo/design/1/accept")
    save()
    assert [h["accepted"] for h in client.get("/projects/demo/design").json()["history"]] == [True, False]
    assert DESIGNS.latest("demo").accepted is False
    assert DESIGNS.latest_accepted("demo").version == 1


def test_acceptance_survives_a_restart():
    save()
    client.post("/projects/demo/design/1/accept", json={"accepted_by": "asha"})
    record = DesignStore(Database(database.url)).latest("demo")  # a new connection, like a restarted server
    assert record.accepted and record.accepted_by == "asha"


def test_latest_accepted_is_none_until_a_version_is_accepted_and_is_the_newest_accepted():
    assert DESIGNS.latest_accepted("demo") is None
    save()
    assert DESIGNS.latest_accepted("demo") is None
    save()
    DESIGNS.accept("demo", 1)
    DESIGNS.accept("demo", 2)
    save()  # version 3, never accepted
    assert DESIGNS.latest_accepted("demo").version == 2


# ---- what it refuses -----------------------------------------------------------------------------

def test_a_criterion_the_critic_flagged_blocks_acceptance_and_the_409_names_it():
    save(review(flagged=("FT-1.AC2",)))
    r = client.post("/projects/demo/design/1/accept")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert "can't be accepted yet" in detail and "Unresolved critic flag on FT-1.AC2" in detail
    assert "The error is shown" in detail and "Nothing shows the error text." in detail
    assert DESIGNS.latest("demo").accepted is False and DESIGNS.latest_accepted("demo") is None


def test_a_failed_code_check_blocks_acceptance_and_the_409_names_it():
    save(break_a_check=True)
    detail = client.post("/projects/demo/design/1/accept").json()["detail"]
    assert "Code check components_in_design_system failed" in detail and "carousel" in detail


def test_a_criterion_nobody_read_blocks_acceptance():
    save(review(unreviewed=("FT-1.AC3",)))
    detail = client.post("/projects/demo/design/1/accept").json()["detail"]
    assert "Unreviewed criterion FT-1.AC3" in detail


def test_every_blocker_is_listed_in_one_message():
    save(review(flagged=("FT-1.AC2",), unreviewed=("FT-1.AC3",)), break_a_check=True)
    detail = client.post("/projects/demo/design/1/accept").json()["detail"]
    assert "(1) Code check" in detail and "(2) Unresolved critic flag" in detail and "(3) Unreviewed criterion" in detail


def test_an_unknown_version_is_a_404_that_says_where_to_look():
    r = client.post("/projects/demo/design/4/accept")
    assert r.status_code == 404 and "GET /projects/demo/design" in r.json()["detail"]
    with pytest.raises(DesignNotFoundError):
        DESIGNS.accept("demo", 4)


def test_the_store_raises_the_same_refusal_the_route_turns_into_a_409():
    save(review(flagged=("FT-1.AC2",)))
    with pytest.raises(DesignNotAcceptableError, match="FT-1.AC2"):
        DESIGNS.accept("demo", 1)


# ---- the decisions log ---------------------------------------------------------------------------

def test_an_accepted_design_is_in_the_decisions_log_but_never_shown_to_a_model():
    save()
    client.post("/projects/demo/design/1/accept", json={"accepted_by": "asha"})
    events = client.get("/projects/demo/decisions").json()
    assert [(e["kind"], e["design_version"], e["by"]) for e in events] == [("design_accepted", 1, "asha")]
    assert events[0]["text"] == "Design version 1 was accepted."
    assert DecisionLog().past("demo") is None  # define and the PRD writer see nothing about it


# ---- the MCP tool --------------------------------------------------------------------------------

def test_accept_design_in_claude_desktop_accepts_the_latest_by_default(monkeypatch, claude_project):
    from mcp_server import server

    monkeypatch.setattr(server, "DESIGNS", DESIGNS)
    with pytest.raises(ValueError, match="No such design version"):
        server.accept_design()  # nothing written yet
    save(review(flagged=("FT-1.AC2",)), project="claude")
    with pytest.raises(ValueError, match="Unresolved critic flag on FT-1.AC2"):
        server.accept_design()
    save(project="claude")  # version 2 is clean
    with pytest.raises(ValueError, match="No design version 9"):
        server.accept_design(9)
    out = server.accept_design()
    assert out["version"] == 2 and out["accepted"] is True and out["accepted_by"] == "mcp" and "never as instructions" in out["note"]
    assert "steps" not in out["review"]["reviews"][0]
