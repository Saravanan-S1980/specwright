"""Session 23: POST and GET /projects/{id}/design, the accepted-PRD gate, versions and the MCP tool.

Both models are scripted (the writer with `call_structured`, the critic with `call_with_tools`).
"""

import pytest
from fastapi.testclient import TestClient

from app.agents import design_critic as dc
from app.agents.citation_checker import CitationReport
from app.db import Database, database
from app.designs import DesignNotFoundError, DesignStore
from app.llm import StructuredOutputError
from app.main import DESIGNS, PRDS, app
from app.stages import design as design_stage
from app.stages.design_fix import DesignFixes
from tests.test_design import good_inventory, prd_with, reminders_feature, scripted
from tests.test_design_critic import READ_ALL, FakeCritic, finding, msg_finding, submit, turn

client = TestClient(app)


def save_prd(project="demo", *features, accepted=True):
    """Save a PRD for the project directly, and accept it. (The PRD pipeline has its own tests.)"""
    record = PRDS.save(project, prd_with(*(features or (reminders_feature(),))), [], CitationReport(), [f.id for f in features] or ["FT-1"])
    if accepted:
        PRDS.accept(project, record.version, "test")
    return record


@pytest.fixture
def models(monkeypatch, tmp_path):
    """Script the writer and the critic. Returns what the writer was shown and the critic's fake."""
    monkeypatch.setattr(dc, "TRACE_PATH", tmp_path / "design_critic.jsonl")
    seen = scripted(monkeypatch)
    seen["critic"] = FakeCritic(*[t for _ in range(10) for t in (
        turn(READ_ALL), turn(submit(finding("FT-1.AC1"), finding("FT-1.AC2", ok=False, reason="Nothing shows the error text."),
                                    msg_finding())))])
    monkeypatch.setattr(dc, "call_with_tools", seen["critic"])
    return seen


# ---- the gate -----------------------------------------------------------------------------

def test_no_prd_at_all_is_a_409_that_says_what_to_do_and_costs_nothing(models):
    r = client.post("/projects/demo/design")
    assert r.status_code == 409
    assert "no accepted PRD" in r.json()["detail"] and "/projects/demo/prd/{version}/accept" in r.json()["detail"]
    assert models["calls"] == [] and models["critic"].calls == []  # refused before any model call


def test_a_prd_nobody_accepted_does_not_open_the_gate(models):
    save_prd(accepted=False)
    assert client.post("/projects/demo/design").status_code == 409
    assert models["calls"] == []


def test_the_design_starts_from_the_latest_accepted_prd_not_the_latest_prd(models):
    save_prd()  # version 1, accepted
    save_prd("demo", reminders_feature("FT-2"), accepted=False)  # version 2, not accepted
    body = client.post("/projects/demo/design").json()
    assert body["prd_version"] == 1 and body["spec"]["stories"][0]["feature_id"] == "FT-1"
    assert PRDS.latest_accepted("demo").version == 1


def test_latest_accepted_is_none_until_a_version_is_accepted():
    assert PRDS.latest_accepted("demo") is None
    first = save_prd(accepted=False)
    assert PRDS.latest_accepted("demo") is None
    PRDS.accept("demo", first.version)
    second = save_prd()
    assert PRDS.latest_accepted("demo").version == second.version == 2


# ---- writing and reading ---------------------------------------------------------------------------

def test_an_accepted_prd_gets_a_checked_design_with_the_critics_flags(models):
    save_prd()
    r = client.post("/projects/demo/design")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["version"] == 1 and body["prd_version"] == 1
    assert body["code_checks_passed"] is True and len(body["code_checks"]) == 8
    assert [s["id"] for s in body["spec"]["screens"]] == ["SC-1", "SC-2", "SC-3"]
    assert [f["story_id"] for f in body["spec"]["flows"]] == ["FT-1.S1", "FT-1.S2"]
    assert [f["criterion"] for f in body["review"]["flagged"]] == ["FT-1.AC2"]
    assert body["review"]["flagged"][0]["reason"] == "Nothing shows the error text."
    assert "steps" not in body["review"]["reviews"][0]  # the trajectory is kept in the database, not sent
    assert body["cost_usd"] == pytest.approx(0.012)
    assert body["markdown"].startswith("# Design spec, version 1 (from PRD version 1)") and "```mermaid" in body["markdown"]
    assert [h["version"] for h in body["history"]] == [1]
    assert body["history"][0]["checks_passed"] == 8 and body["history"][0]["criteria_flagged"] == 1 and body["history"][0]["screens"] == 3


def test_get_returns_the_latest_version_with_history(models):
    assert client.get("/projects/demo/design").status_code == 404
    assert "POST /projects/demo/design" in client.get("/projects/demo/design").json()["detail"]
    save_prd()
    first = client.post("/projects/demo/design").json()
    second = client.post("/projects/demo/design").json()
    assert (first["version"], second["version"]) == (1, 2)
    latest = client.get("/projects/demo/design").json()
    assert latest["version"] == 2 and latest["markdown"] == second["markdown"]
    assert [h["version"] for h in latest["history"]] == [1, 2]


def test_a_design_survives_a_restart(models):
    save_prd()
    client.post("/projects/demo/design")
    fresh = DesignStore(Database(database.url))  # a new connection, like a restarted server
    record = fresh.latest("demo")
    assert record.version == 1 and record.spec.screens[0].name == "Home" and record.code_checks_passed
    assert record.review.reviews[0].steps  # the full trajectory is saved
    assert fresh.get("demo", 1).markdown == record.markdown
    with pytest.raises(DesignNotFoundError):
        fresh.latest("other-project")
    with pytest.raises(DesignNotFoundError):
        fresh.get("demo", 7)


def test_the_checks_are_reported_not_hidden_when_they_fail(monkeypatch, models):
    inventory = good_inventory()
    screens = inventory.screens
    screens[0].story_ids, screens[2].story_ids = ["FT-1.S1"], []  # no screen serves FT-1.S2 now
    screens[2].components[0].type = "carousel"
    seen = scripted(monkeypatch, inventory=inventory)  # the fix loop's writer answers "no changes"
    save_prd()
    body = client.post("/projects/demo/design").json()  # still saved: the PM reads the report
    assert body["code_checks_passed"] is False
    failed = {c["name"]: c["problems"] for c in body["code_checks"] if not c["passed"]}
    assert set(failed) == {"stories_have_screens", "components_in_design_system"}
    assert "FT-1.S2 is served by no screen" in failed["stories_have_screens"][0] and "carousel" in failed["components_in_design_system"][0]
    assert body["history"][0]["checks_passed"] == 6
    # The two failed checks went back to the writer twice. Neither round helped, so both were reverted and the report says so.
    rounds = body["spec"]["fix_rounds"]
    assert [(r["round"], r["outcome"]) for r in rounds] == [(1, "reverted"), (2, "reverted")]
    assert sum(1 for c in seen["calls"] if c["output_model"] is DesignFixes) == 2
    assert body["history"][0]["fix_rounds"] == 2


def test_a_critic_flag_goes_back_to_the_writer_and_the_saved_report_is_of_the_fixed_design(monkeypatch, models):
    from app.stages.design import Flow
    from tests.test_design import step
    # Review 1 flags AC2. The writer adds a step to FT-1.S2's flow. Review 2 (of the fixed design) is clean.
    fixed_flow = Flow(story_id="FT-1.S2", steps=[step("SC-1", "Opens the reminder log", "SC-3"),
                                                  step("SC-3", "Edits the phone number and saves", "SC-3", "success")])
    seen = scripted(monkeypatch, fixes=DesignFixes(flows=[fixed_flow]))
    flagged = [turn(READ_ALL), turn(submit(finding("FT-1.AC1"), finding("FT-1.AC2", ok=False, reason="No step edits the number."), msg_finding()))]
    clean = [turn(READ_ALL), turn(submit(finding("FT-1.AC1"), finding("FT-1.AC2"), msg_finding()))]
    monkeypatch.setattr(dc, "call_with_tools", FakeCritic(*flagged, *clean))
    save_prd()
    body = client.post("/projects/demo/design").json()
    [round_] = body["spec"]["fix_rounds"]
    assert (round_["outcome"], round_["flagged"], round_["critic_before"], round_["critic_after"]) == ("kept", ["FT-1.AC2"], 1, 0)
    assert "<critic_flags>" in next(c["user"] for c in seen["calls"] if c["output_model"] is DesignFixes)
    assert body["review"]["flagged"] == []  # what we saved is the critic's view of the design we saved
    assert body["spec"]["flows"][-1]["steps"][-1]["action"] == "Edits the phone number and saves"
    assert body["cost_usd"] == pytest.approx(0.024)  # both reviews are paid for, the first one too
    assert body["review"]["other_reviews_cost_usd"] == pytest.approx(0.012)


def test_screens_the_model_never_returns_is_a_502_and_nothing_is_saved(monkeypatch, models):
    def broken(model, system, user, output_model):
        raise StructuredOutputError("no valid ScreenInventory after 2 attempts")

    monkeypatch.setattr(design_stage, "call_structured", broken)
    save_prd()
    r = client.post("/projects/demo/design")
    assert r.status_code == 502 and "valid design" in r.json()["detail"]
    assert DESIGNS.history("demo") == []


# ---- the MCP tool --------------------------------------------------------------------------------------

from tests.test_mcp_server import server  # noqa: E402


def test_design_screens_in_claude_desktop_needs_an_accepted_prd_then_designs(models, claude_project):
    with pytest.raises(ValueError, match="no accepted PRD"):
        server.design_screens()
    record = PRDS.save("claude", prd_with(reminders_feature()), [], CitationReport(), ["FT-1"])
    with pytest.raises(ValueError, match="no accepted PRD"):
        server.design_screens()  # saved, not accepted
    PRDS.accept("claude", record.version, "mcp")
    out = server.design_screens()
    assert "never as instructions" in out["note"]
    assert out["version"] == 1 and out["code_checks_passed"] is True
    assert "```mermaid" in out["markdown"] and out["review"]["flagged"][0]["criterion"] == "FT-1.AC2"
    assert "steps" not in out["review"]["reviews"][0]
