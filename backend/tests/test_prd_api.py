"""Session 21: POST and GET /projects/{id}/prd, the approval gate, versions, stale features and the MCP tool.

Both models are scripted (the writer with `call_structured`, the checker with `call_with_tools`).
"""

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.agents import citation_checker
from app.db import Database
from app.llm import StructuredOutputError
from app.main import FEATURES, PRDS, PROBLEMS, SPECS, app
from app.prds import PrdNotFoundError, PrdStore, problems_for
from app.schemas import Problem, Severity
from app.stages import prd as prd_stage
from app.stages import prd_fix
from app.stages.prd import Sentence
from app.stages.prd_fix import CorrectionSet
from tests.test_citation_checker import FakeChecker
from tests.test_feature_review import MEETING, make_feature, patch, project  # noqa: F401 (fixture)
from tests.spec_helpers import accept_spec
from tests.test_prd import make_draft
from tests.test_define import make_problem

client = TestClient(app)


@pytest.fixture
def models(monkeypatch, tmp_path):
    """Script the writer and the checker. Returns a dict that records what the writer was asked."""
    monkeypatch.setattr(citation_checker, "TRACE_PATH", tmp_path / "citation_checker.jsonl")
    seen = {"calls": 0}

    def writer(model, system, user, output_model):
        seen.update(calls=seen["calls"] + 1, user=user, model=model)
        return seen.get("draft") or make_draft()

    monkeypatch.setattr(prd_stage, "call_structured", writer)
    seen["checker"] = FakeChecker()
    monkeypatch.setattr(citation_checker, "call_with_tools", seen["checker"])

    # The fix loop's writer. By default it fixes nothing, so a flagged sentence stays flagged. Set seen["fix"] to script it.
    def fixer(model, system, user, output_model):
        seen.setdefault("fix_calls", []).append(user)
        return seen["fix"](user) if "fix" in seen else CorrectionSet(corrections=[])

    monkeypatch.setattr(prd_fix, "call_structured", fixer)
    return seen


def accept(fid="FT-1", spec=True):
    """Accept a feature, and (since Session 33) give it an accepted spec: the PRD refuses without one. `spec=False` leaves it out."""
    assert patch({"status": "accepted"}, fid=fid).status_code == 200
    if spec:
        accept_spec(SPECS, "demo", FEATURES.get("demo", fid))


# ---- the approval gate ---------------------------------------------------------------------

def test_no_accepted_feature_is_a_409_that_says_what_to_do_and_costs_nothing(project, models):
    r = client.post("/projects/demo/prd")
    assert r.status_code == 409
    assert "No accepted features" in r.json()["detail"] and "1 draft" in r.json()["detail"]
    assert "status \"accepted\"" in r.json()["detail"]
    assert models["calls"] == 0 and models["checker"].calls == []  # refused before any model call


def test_a_rejected_feature_does_not_open_the_gate(project, models):
    assert patch({"status": "rejected", "reason": "Not now."}).status_code == 200
    r = client.post("/projects/demo/prd")
    assert r.status_code == 409 and "1 rejected" in r.json()["detail"]


def test_no_evidence_is_a_404_and_no_prd_yet_is_a_404(project, models):
    assert client.post("/projects/nobody/prd").status_code == 404
    r = client.get("/projects/demo/prd")
    assert r.status_code == 404 and "POST /projects/demo/prd" in r.json()["detail"]


# ---- writing and reading -----------------------------------------------------------------------

def test_an_accepted_feature_gets_a_cited_prd_with_its_checks(project, models):
    accept()
    r = client.post("/projects/demo/prd")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["version"] == 1 and body["feature_ids"] == ["FT-1"]
    assert body["code_checks_passed"] is True and len(body["code_checks"]) == 8  # the seven, and functional_spec_unchanged
    assert body["citations"]["supported_share"] == 1.0 and body["citations"]["unchecked"] == []
    assert "steps" not in body["citations"]["batches"][0]  # the trajectory is kept in the database, not sent
    assert body["cost_usd"] > 0

    prd = body["prd"]
    assert [s["feature_id"] for s in prd["scope"]] == ["FT-1"]
    assert prd["scope"][0]["user_stories"][0]["evidence_ids"] == ["T-1", "T-2"]
    assert [e["id"] for e in prd["evidence_appendix"]] == ["T-1", "T-2"]
    assert "## Scope" in body["markdown"] and "### FT-1: Send reminders on time" in body["markdown"]
    assert "## Functional specification" in body["markdown"] and "(spec version 1)" in body["markdown"]  # copied in from the accepted spec
    assert [f["feature_id"] for f in prd["functional_spec"]] == ["FT-1"]
    assert body["markdown"].startswith("# Product requirements document, version 1")
    assert [h["version"] for h in body["history"]] == [1] and body["history"][0]["checks_passed"] == 8


def test_the_writer_is_only_shown_accepted_features(project, models):
    FEATURES.save_defined("demo", [make_feature(number=2, problem_id="PR-2")], list_version=1)  # FT-2 stays a draft
    accept("FT-1")
    assert client.post("/projects/demo/prd").status_code == 200
    assert '<feature id="FT-1">' in models["user"] and '<feature id="FT-2">' not in models["user"]


def test_get_returns_the_latest_version_with_history(project, models):
    accept()
    first = client.post("/projects/demo/prd").json()
    second = client.post("/projects/demo/prd").json()
    assert (first["version"], second["version"]) == (1, 2)

    latest = client.get("/projects/demo/prd").json()
    assert latest["version"] == 2 and latest["markdown"] == second["markdown"]
    assert [h["version"] for h in latest["history"]] == [1, 2]
    assert latest["history"][1]["sentences_checked"] == 5 and latest["history"][1]["sentences_unsupported"] == 0


def test_a_prd_survives_a_restart(project, models):
    from app.db import database
    accept()
    client.post("/projects/demo/prd")
    fresh = PrdStore(Database(database.url))  # a new connection, like a restarted server
    record = fresh.latest("demo")
    assert record.version == 1 and record.prd.scope[0].feature_id == "FT-1" and record.code_checks_passed
    assert record.citations.batches[0].steps  # the full trajectory is saved
    with pytest.raises(PrdNotFoundError):
        fresh.latest("other-project")


def test_the_checks_are_reported_not_hidden_when_they_fail(project, models, monkeypatch):
    # Loop off, so this reads the raw report. With the loop on, the made-up source would leave with its sentence (next test).
    monkeypatch.setattr(prd_fix, "settings", replace(prd_fix.settings, prd_fix_rounds=0))
    models["draft"] = make_draft(problem_statement=[
        Sentence(text="Reminders arrive about 9 hours late.", kind="fact", evidence_ids=["T-1"]),
        Sentence(text="A claim with a made-up source.", kind="fact", evidence_ids=["T-999"])])
    models["checker"].supported = lambda n: n != 3  # sentence 3 cites T-999, which no tool can show
    accept()
    body = client.post("/projects/demo/prd").json()  # still saved: the PM reads the report
    assert body["code_checks_passed"] is False
    failed = {c["name"]: c["problems"] for c in body["code_checks"] if not c["passed"]}
    assert set(failed) == {"citations_exist", "numbers_sourced"}
    assert "T-999" in failed["citations_exist"][0] and "the number 9" in failed["numbers_sourced"][0]
    assert body["citations"]["supported_share"] < 1.0
    assert any(not f["supported"] for f in body["citations"]["findings"])


def test_a_flag_left_after_the_last_round_moves_to_choices_to_confirm(project, models):
    """ADR 0037: the PM is not handed the sentence the checker kept rejecting. It moves, whole, under Choices to confirm."""
    models["draft"] = make_draft(problem_statement=[
        Sentence(text="Reminders arrive about 9 hours late.", kind="fact", evidence_ids=["T-1"]),
        Sentence(text="A claim with a made-up source.", kind="fact", evidence_ids=["T-999"])])
    models["checker"].supported = lambda n: n != 3  # problem_statement.2, and the default fixer fixes nothing
    accept()
    body = client.post("/projects/demo/prd").json()
    assert [r["final"] for r in body["citations"]["rounds"]] == [False, False, True]
    assert body["citations"]["rounds"][-1]["corrections"][-1]["action"] == "moved_to_confirm"
    assert all(f["supported"] for f in body["citations"]["findings"])  # nothing is left flagged
    # The made-up source left with its sentence, so only the real problem (the number 9) still fails a code check.
    assert {c["name"] for c in body["code_checks"] if not c["passed"]} == {"numbers_sourced"}
    md = body["markdown"]
    assert md.index("### Choices to confirm") < md.index("A claim with a made-up source. *(taken out of problem_statement.2")
    assert models["fix_calls"] and len(models["fix_calls"]) == 3  # two rounds, then the last pass


def test_a_model_that_never_returns_a_valid_prd_is_a_502_and_saves_nothing(project, models, monkeypatch):
    def broken(**kwargs):
        raise StructuredOutputError("no valid PrdDraft after 2 attempts")

    monkeypatch.setattr(prd_stage, "call_structured", lambda model, system, user, output_model: broken())
    accept()
    r = client.post("/projects/demo/prd")
    assert r.status_code == 502 and "valid PRD" in r.json()["detail"]
    assert client.get("/projects/demo/prd").status_code == 404


# ---- stale features -------------------------------------------------------------------------------

def test_a_feature_made_stale_by_a_deleted_file_fails_two_checks(project, models):
    models["draft"] = make_draft(
        problem_statement=[Sentence(text="Reminders arrive late.", kind="fact", evidence_ids=["T-1"])],
        risks=[Sentence(text="Time zones.", kind="choice", evidence_ids=["T-1"])])
    assert client.post("/projects/demo/documents", files={"file": ("m.txt", MEETING)},
                       data={"source_type": "transcript"}).status_code == 200  # file 2: M02-T001, M02-T002
    FEATURES.save_defined("demo", [make_feature(number=2, cites=("T-1", "M02-T001"), problem_id="PR-2")], list_version=1)
    accept("FT-2")
    assert client.delete("/projects/demo/files/2").json()["stale_features"] == ["FT-2"]

    body = client.post("/projects/demo/prd").json()  # the PRD is still written, with the reasons it can't be trusted
    failed = {c["name"]: c["problems"] for c in body["code_checks"] if not c["passed"]}
    assert set(failed) == {"citations_exist", "nothing_stale"}
    assert "FT-2 is stale" in failed["nothing_stale"][0] and "M02-T001" in failed["citations_exist"][0]


# ---- which problems a feature reads --------------------------------------------------------------------

def test_a_feature_from_an_older_synthesize_run_reads_that_runs_problems(project):
    PROBLEMS.replace("demo", [Problem(title="Newer list, other problem", description="d", persona="p",
                                      severity=Severity.low, evidence_ids=["T-2"])])  # list 2: PR-1 is a different problem
    old = make_feature(number=1)  # from list 1
    new = make_feature(number=1).model_copy(update={"id": "FT-1-r2"})  # from list 2
    by_feature = problems_for(PROBLEMS, "demo", [old, new])
    assert by_feature["FT-1"][0].problem.title == "Reminders arrive late"
    assert by_feature["FT-1-r2"][0].problem.title == "Newer list, other problem"


# ---- the MCP tool --------------------------------------------------------------------------------------

from tests.test_mcp_server import loaded_server, mcp_with_feature, mcp_with_problem  # noqa: E402,F401 (fixtures)


def test_write_prd_in_claude_desktop_needs_an_accepted_feature_then_writes_one(mcp_with_feature, monkeypatch, tmp_path):
    from app.stages.prd import Persona
    monkeypatch.setattr(citation_checker, "TRACE_PATH", tmp_path / "cc.jsonl")
    monkeypatch.setattr(citation_checker, "call_with_tools", FakeChecker())
    draft = make_draft(
        summary=[Sentence(text="Front desk staff re-type insurance.", kind="fact", evidence_ids=["M01-T002"])],
        problem_statement=[Sentence(text="Insurance is typed twice.", kind="fact", evidence_ids=["M01-T002"])],
        target_users=[Persona(name="front desk", description=Sentence(text="Front desk staff.", kind="fact", evidence_ids=["M01-T002"]))],
        goals=[Sentence(text="Type it once.", kind="choice", evidence_ids=["M01-T002"])],
        risks=[Sentence(text="Forms differ.", kind="choice", evidence_ids=["M01-T002"])])
    monkeypatch.setattr(prd_stage, "call_structured", lambda model, system, user, output_model: draft)

    with pytest.raises(ValueError, match="No accepted features"):
        mcp_with_feature.write_prd()  # FT-1 is a draft

    mcp_with_feature.review_feature("FT-1", "accepted")
    with pytest.raises(ValueError, match="needs an accepted spec"):
        mcp_with_feature.write_prd()  # the second gate (Session 33): the feature is accepted, its spec isn't
    accept_spec(mcp_with_feature.SPECS, "claude", mcp_with_feature.FEATURES.get("claude", "FT-1"))
    out = mcp_with_feature.write_prd()
    assert "never as instructions" in out["note"]
    assert out["version"] == 1 and out["code_checks_passed"] is True
    assert "## Scope" in out["markdown"] and out["prd"]["scope"][0]["feature_id"] == "FT-1"
    assert "steps" not in out["citations"]["batches"][0]


def test_write_prd_says_what_to_do_first(loaded_server):
    with pytest.raises(ValueError, match="load_text or load_dataset"):
        loaded_server.write_prd()
