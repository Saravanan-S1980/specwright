"""Session 22: accepting a PRD version. POST /projects/{id}/prd/{version}/accept and the accept_prd MCP tool.

An accepted version needs passing code checks and no checker flag left over from the fix loop.
Both models are scripted, like tests/test_prd_api.py, whose fixtures this file reuses.
"""

import pytest
from fastapi.testclient import TestClient

from app.db import Database, PrdRow, database
from app.main import PRDS, app
from app.prds import PrdNotAcceptableError, PrdNotFoundError, PrdStore
from app.stages.prd import Sentence
from app.stages.prd_fix import Correction, CorrectionSet
from tests.spec_helpers import accept_spec
from tests.test_prd import make_draft
from tests.test_prd_api import accept, models  # noqa: F401 (fixture)
from tests.test_feature_review import project  # noqa: F401 (fixture)

client = TestClient(app)


def write() -> dict:
    accept()  # the feature, not the PRD
    r = client.post("/projects/demo/prd")
    assert r.status_code == 200, r.text
    return r.json()


def lone_flagged_draft():
    """A draft whose only problem-statement sentence is the one the checker flags (number 2). It can't leave its section."""
    return make_draft(problem_statement=[Sentence(text="A claim with a made-up source.", kind="fact", evidence_ids=["T-2"])])


def flagged_draft():
    """A draft whose second problem-statement sentence cites a made-up ID. The scripted checker flags sentence 3 of its batch."""
    return make_draft(problem_statement=[
        Sentence(text="Reminders arrive late.", kind="fact", evidence_ids=["T-1"]),
        Sentence(text="A claim with a made-up source.", kind="fact", evidence_ids=["T-2"])])


# ---- the happy path ---------------------------------------------------------------------------

def test_a_version_with_passing_checks_and_no_flags_can_be_accepted(project, models):
    assert write()["accepted"] is False
    r = client.post("/projects/demo/prd/1/accept", json={"accepted_by": "asha"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["accepted"] is True and body["accepted_by"] == "asha" and body["accepted_at"]
    assert body["history"][0]["accepted"] is True
    assert client.get("/projects/demo/prd").json()["accepted"] is True


def test_no_body_is_fine_and_the_caller_is_recorded_as_api(project, models):
    write()
    assert client.post("/projects/demo/prd/1/accept").json()["accepted_by"] == "api"


def test_accepting_twice_keeps_the_first_who_and_when(project, models):
    write()
    first = client.post("/projects/demo/prd/1/accept", json={"accepted_by": "asha"}).json()
    second = client.post("/projects/demo/prd/1/accept", json={"accepted_by": "someone else"}).json()
    assert (second["accepted_at"], second["accepted_by"]) == (first["accepted_at"], "asha")


def test_a_new_version_starts_unaccepted_and_the_old_one_stays_accepted(project, models):
    write()
    client.post("/projects/demo/prd/1/accept")
    v2 = client.post("/projects/demo/prd").json()
    assert v2["version"] == 2 and v2["accepted"] is False
    assert [h["accepted"] for h in v2["history"]] == [True, False]


def test_acceptance_survives_a_restart(project, models):
    write()
    client.post("/projects/demo/prd/1/accept", json={"accepted_by": "asha"})
    record = PrdStore(Database(database.url)).latest("demo")  # a new connection, like a restarted server
    assert record.accepted and record.accepted_by == "asha"


# ---- what it refuses -----------------------------------------------------------------------------

def test_an_unknown_version_or_project_is_a_404(project, models):
    write()
    assert client.post("/projects/demo/prd/7/accept").status_code == 404
    assert client.post("/projects/nobody/prd/1/accept").status_code == 404


def test_a_failed_code_check_blocks_acceptance_and_says_which(project, models):
    models["draft"] = make_draft(problem_statement=[
        Sentence(text="Reminders arrive about 9 hours late.", kind="fact", evidence_ids=["T-1"])])  # 9 isn't in T-1
    write()
    r = client.post("/projects/demo/prd/1/accept")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert "version 1 can't be accepted" in detail and "Code check numbers_sourced failed" in detail and "the number 9" in detail
    assert client.get("/projects/demo/prd").json()["accepted"] is False  # nothing was recorded


def test_a_flag_the_fix_loop_did_not_resolve_blocks_acceptance_and_names_the_sentence(project, models):
    # The sentence is the section's only one, so even the last pass can't move it out. The gate still holds.
    models["draft"] = lone_flagged_draft()
    models["checker"].supported = lambda n: n != 2  # problem_statement.1
    body = write()
    assert [f["ref"] for f in body["citations"]["findings"] if not f["supported"]] == ["problem_statement.1"]
    assert len(body["citations"]["rounds"]) == 3  # the default fixer fixes nothing: two rounds and the last pass

    r = client.post("/projects/demo/prd/1/accept")
    assert r.status_code == 409
    assert "Unresolved checker flag on problem_statement.1" in r.json()["detail"]
    assert "A claim with a made-up source." in r.json()["detail"] and "checked 2" in r.json()["detail"]


def test_a_flag_the_last_pass_moved_to_choices_no_longer_blocks_acceptance(project, models):
    """The sentence has a sibling, so it moves whole under Choices to confirm and the PM reads it there (ADR 0037)."""
    models["draft"] = flagged_draft()
    models["checker"].supported = lambda n: n != 3  # problem_statement.2
    body = write()
    assert all(f["supported"] for f in body["citations"]["findings"])
    assert "A claim with a made-up source." in body["markdown"].split("### Choices to confirm")[1]
    assert client.post("/projects/demo/prd/1/accept").status_code == 200


def mark_unchecked(version: int, *refs: str) -> None:
    """Pretend the checker ran out of steps before reading these sentences."""
    with database.begin() as session:
        row = session.get(PrdRow, ("demo", version))
        row.citations = {**row.citations, "unchecked": list(refs)}


def test_an_unread_fact_blocks_acceptance_and_says_so(project, models):
    write()
    mark_unchecked(1, "summary.1")  # a fact sentence
    r = client.post("/projects/demo/prd/1/accept")
    assert r.status_code == 409
    assert "Unread fact on summary.1" in r.json()["detail"] and "never read it" in r.json()["detail"]


def test_an_unread_choice_does_not_block_acceptance(project, models):
    write()
    mark_unchecked(1, "goals.1")  # a choice: nothing in it claims to be in the evidence
    assert client.post("/projects/demo/prd/1/accept").status_code == 200


def test_every_failed_check_and_every_flag_is_listed_not_just_the_first(project, models):
    models["draft"] = make_draft(
        problem_statement=[Sentence(text="Late by 9 hours.", kind="fact", evidence_ids=["T-1"])],
        risks=[Sentence(text="Time zones.", kind="choice", evidence_ids=["T-1"])])
    models["checker"].supported = lambda n: n not in (2, 5)
    write()
    detail = client.post("/projects/demo/prd/1/accept").json()["detail"]
    assert "numbers_sourced" in detail and detail.count("Unresolved checker flag") == 2


def test_a_resolved_flag_does_not_block(project, models):
    models["draft"] = flagged_draft()
    models["checker"].supported = lambda n: n != 3
    models["fix"] = lambda user: CorrectionSet(corrections=[
        Correction(ref="problem_statement.2", action="corrected", text="Reminders arrive late again.", evidence_ids=["T-2"],
                       moved_to_confirm=["The claim had no source."])])
    body = write()
    assert [r["supported_after"] - r["supported_before"] for r in body["citations"]["rounds"]] == [1]
    assert body["history"][0]["supported_by_round"] == [5, 6] and body["history"][0]["fix_rounds"] == 1
    assert client.post("/projects/demo/prd/1/accept").status_code == 200


def test_the_store_raises_typed_errors_the_routes_turn_into_statuses(project, models):
    models["draft"] = lone_flagged_draft()
    models["checker"].supported = lambda n: n != 2
    write()
    with pytest.raises(PrdNotAcceptableError, match="problem_statement.1"):
        PRDS.accept("demo", 1)
    with pytest.raises(PrdNotFoundError):
        PRDS.accept("demo", 9)


# ---- the MCP tool ----------------------------------------------------------------------------------

from tests.test_mcp_server import loaded_server, mcp_with_feature, mcp_with_problem  # noqa: E402,F401 (fixtures)


def test_accept_prd_in_claude_desktop_accepts_the_latest_by_default(mcp_with_feature, monkeypatch, tmp_path):
    from app.agents import citation_checker
    from app.stages import prd as prd_stage, prd_fix
    from app.stages.prd import Persona
    from tests.test_citation_checker import FakeChecker

    monkeypatch.setattr(citation_checker, "TRACE_PATH", tmp_path / "cc.jsonl")
    monkeypatch.setattr(citation_checker, "call_with_tools", FakeChecker())
    monkeypatch.setattr(prd_fix, "call_structured", lambda **k: CorrectionSet(corrections=[]))
    draft = make_draft(
        summary=[Sentence(text="Front desk staff re-type insurance.", kind="fact", evidence_ids=["M01-T002"])],
        problem_statement=[Sentence(text="Insurance is typed twice.", kind="fact", evidence_ids=["M01-T002"])],
        target_users=[Persona(name="front desk", description=Sentence(text="Front desk staff.", kind="fact", evidence_ids=["M01-T002"]))],
        goals=[Sentence(text="Type it once.", kind="choice", evidence_ids=["M01-T002"])],
        risks=[Sentence(text="Forms differ.", kind="choice", evidence_ids=["M01-T002"])])
    monkeypatch.setattr(prd_stage, "call_structured", lambda model, system, user, output_model: draft)

    with pytest.raises(ValueError, match="No such PRD version"):
        mcp_with_feature.accept_prd()  # nothing written yet
    mcp_with_feature.review_feature("FT-1", "accepted")
    accept_spec(mcp_with_feature.SPECS, "claude", mcp_with_feature.FEATURES.get("claude", "FT-1"))
    mcp_with_feature.write_prd()
    with pytest.raises(ValueError, match="No PRD version 4"):
        mcp_with_feature.accept_prd(4)
    out = mcp_with_feature.accept_prd()
    assert out["accepted"] is True and out["accepted_by"] == "mcp" and "never as instructions" in out["note"]
    assert "steps" not in out["citations"]["batches"][0]
