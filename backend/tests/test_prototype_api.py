"""Session 26: POST and GET /projects/{id}/prototype, the files route, the accepted-design gate and the build_prototype MCP tool.

The builder itself is replaced with a fake that writes a tiny dist/ and returns a report, so no agent runs here
(tests/test_prototype_builder.py covers the agent against a scripted harness). FastAPI's test client runs a route's
background task before it returns, so the job has finished when the POST answer comes back to the test.
"""

import json
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import prototypes
from app.agents.prototype_builder import BuildReport, DeniedCall
from app.db import Database, PrototypeBuildRow, database
from app.main import DESIGNS, PROTOTYPES, app
from app.prototypes import BuildRunningError, PrototypeStore, UnsafeProjectIdError, prototype_dir
from app.stages.design import run_code_checks
from app.prototype_repair import BuildRound, ClickThroughSummary, Standing
from app.stages.prd import CheckResult
from tests.test_design import make_spec
from tests.test_design_accept import review
from tests.test_design_api import save_prd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

client = TestClient(app)


@pytest.fixture(autouse=True)
def prototypes_folder(monkeypatch, tmp_path):
    """Builds go into the test's own folder, never into the repo's prototypes/."""
    monkeypatch.setattr(prototypes, "settings", prototypes.settings.__class__(**{**prototypes.settings.__dict__, "prototypes_dir": str(tmp_path / "prototypes")}))
    PrototypeStore._active.clear()


class FakeBuilder:
    """Writes a built site like Vite would, and returns the report the real builder would."""

    def __init__(self, build_ok: bool = True, error: Exception | None = None, dead_links: int = 0):
        self.build_ok, self.error, self.dead_links, self.calls = build_ok, error, dead_links, []

    def __call__(self, spec, scope, out_dir, *, project_id, design_version):
        self.calls.append({"spec": spec, "scope": scope, "out_dir": out_dir, "project_id": project_id, "design_version": design_version})
        if self.error:
            raise self.error
        shutil.rmtree(out_dir, ignore_errors=True)  # a rebuild starts from a clean folder, like the real builder
        if self.build_ok:
            (out_dir / "dist" / "assets").mkdir(parents=True)
            (out_dir / "dist" / "index.html").write_text("<html><body>Prototype</body></html>", encoding="utf-8")
            (out_dir / "dist" / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
        checks = [CheckResult(name="build", passed=self.build_ok, problems=[] if self.build_ok else ["exited with 2"]),
                  CheckResult(name="routes", passed=True)]
        click = ClickThroughSummary(ran=self.build_ok, flows_total=3, flows_completed=3 - bool(self.dead_links), steps_total=9, steps_ok=9 - self.dead_links, dead_links=self.dead_links)
        first = Standing(checks_passed=1, checks_total=2, click_through_ran=True, dead_links=2, flows_completed=1, flows_total=3, failures=3)
        last = Standing(checks_passed=2, checks_total=2, click_through_ran=self.build_ok, dead_links=self.dead_links, flows_completed=click.flows_completed, flows_total=3, failures=self.dead_links)
        rounds = [BuildRound(round=0, after=first, turns=9, cost_usd=1.0), BuildRound(round=1, before=first, after=last, kept=True, reason="Failures dropped.", failures_sent=3, turns=3, cost_usd=0.5)]
        return BuildReport(project_id=project_id, design_version=design_version, outcome="finished", checks=checks, turns=12, tool_calls=30, click_through=click, rounds=rounds,
                           cost_usd=1.5, duration_s=240.0, denied=[DeniedCall(tool="Bash", reason="Only npm", detail="ls")])


@pytest.fixture
def builder(monkeypatch):
    fake = FakeBuilder()
    monkeypatch.setattr(prototypes, "build_prototype", fake)
    return fake


def accepted_design(project="demo"):
    """A saved PRD (accepted) and a saved design from it, accepted."""
    save_prd(project)
    spec = make_spec()
    DESIGNS.save(project, 1, spec, run_code_checks(spec), review())
    DESIGNS.accept(project, 1, "test")


# ---- the gate ----------------------------------------------------------------------------------------

def test_no_design_at_all_is_a_409_that_says_what_to_do_and_nothing_is_built(builder):
    r = client.post("/projects/demo/prototype")
    assert r.status_code == 409
    assert "no accepted design" in r.json()["detail"] and "/projects/demo/design/{version}/accept" in r.json()["detail"]
    assert builder.calls == [] and client.get("/projects/demo/prototype").status_code == 404


def test_a_design_nobody_accepted_does_not_open_the_gate(builder):
    save_prd("demo")
    spec = make_spec()
    DESIGNS.save("demo", 1, spec, run_code_checks(spec), review())  # saved, clean, never accepted
    assert client.post("/projects/demo/prototype").status_code == 409
    assert builder.calls == []


def test_the_build_uses_the_latest_accepted_design_not_the_latest_design(builder):
    accepted_design()
    spec = make_spec()
    DESIGNS.save("demo", 1, spec, run_code_checks(spec), review())  # version 2, not accepted
    body = client.post("/projects/demo/prototype").json()
    assert body["design_version"] == 1 and builder.calls[0]["design_version"] == 1


def test_a_project_id_that_could_climb_out_of_the_folder_is_a_400(builder):
    r = client.post("/projects/.hidden/prototype")
    assert r.status_code == 400 and "folder name" in r.json()["detail"]
    for bad in ("../x", "a/b", ".", "..", ".git", "a..b", "x" * 81, ""):
        with pytest.raises(UnsafeProjectIdError):
            prototype_dir(bad, 1)
    assert prototype_dir("demo-2.a_b", 3).name == "design-v3" and prototype_dir("demo-2.a_b", 3).parent.name == "demo-2.a_b"


# ---- building and reading ----------------------------------------------------------------------------------

def test_post_starts_a_job_and_get_shows_the_report_and_a_url(builder):
    accepted_design()
    r = client.post("/projects/demo/prototype")
    assert r.status_code == 202
    job = r.json()
    assert (job["status"], job["design_version"], job["report"], job["url"]) == ("running", 1, None, None)  # what the caller saw at once
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "ready" and got["url"] == "/projects/demo/prototype/files/" and got["finished_at"]
    assert [(r["round"], r["kept"]) for r in got["report"]["rounds"]] == [(0, True), (1, True)] and got["report"]["click_through"]["dead_links"] == 0
    assert got["report"]["turns"] == 12 and got["report"]["cost_usd"] == 1.5 and got["report"]["build_passed"] is True
    assert got["report"]["denied"] == [{"tool": "Bash", "reason": "Only npm", "detail": "ls"}]
    call = builder.calls[0]
    assert call["out_dir"] == prototype_dir("demo", 1) and call["project_id"] == "demo"
    assert call["scope"][0].feature_id == "FT-1"  # the PRD's scope comes along with the design
    assert call["spec"].screens[0].id == "SC-1"


def test_the_files_route_serves_the_built_site_with_a_locked_down_policy(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    index = client.get("/projects/demo/prototype/files/")
    assert index.status_code == 200 and "Prototype" in index.text
    assert "connect-src 'none'" in index.headers["content-security-policy"] and index.headers["x-content-type-options"] == "nosniff"
    assert client.get("/projects/demo/prototype/files/index.html").text == index.text
    assert client.get("/projects/demo/prototype/files/assets/app.js").text == "console.log(1)"


def test_the_files_route_cannot_read_anything_outside_dist(builder, tmp_path):
    accepted_design()
    client.post("/projects/demo/prototype")
    (prototype_dir("demo", 1) / "design.json").write_text("{}")  # in the build folder, but not in dist/
    (tmp_path / "prototypes" / "secret.txt").write_text("secret")
    for path in ("../design.json", "..%2Fdesign.json", "assets/", "missing.js", "../../secret.txt", "%2e%2e/%2e%2e/secret.txt"):
        r = client.get(f"/projects/demo/prototype/files/{path}")
        assert r.status_code == 404 and "secret" not in r.text, path


def test_a_build_with_a_dead_link_left_needs_review_and_is_still_served_with_the_link_in_the_report(monkeypatch):
    monkeypatch.setattr(prototypes, "build_prototype", FakeBuilder(dead_links=1))
    accepted_design()
    client.post("/projects/demo/prototype")
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "needs_review" and got["url"] == "/projects/demo/prototype/files/" and got["report"]["click_through"]["dead_links"] == 1
    assert client.get("/projects/demo/prototype/files/").status_code == 200  # you can still look at it, and the page says what to review


def test_a_build_that_never_passed_needs_review_and_serves_nothing(monkeypatch):
    fake = FakeBuilder(build_ok=False)
    monkeypatch.setattr(prototypes, "build_prototype", fake)
    accepted_design()
    client.post("/projects/demo/prototype")
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "needs_review" and got["url"] is None and got["report"]["build_passed"] is False
    assert client.get("/projects/demo/prototype/files/").status_code == 404


def test_a_job_that_crashes_says_so_instead_of_staying_running(monkeypatch):
    monkeypatch.setattr(prototypes, "build_prototype", FakeBuilder(error=RuntimeError("No API key. Set SPECWRIGHT_API_KEY")))
    accepted_design()
    client.post("/projects/demo/prototype")
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "failed" and "SPECWRIGHT_API_KEY" in got["error"] and got["report"] is None
    assert prototypes.PrototypeStore._active == set()  # and a new build can start
    monkeypatch.setattr(prototypes, "build_prototype", FakeBuilder())
    assert client.post("/projects/demo/prototype").status_code == 202


def test_a_second_build_while_one_runs_is_refused(builder):
    accepted_design()
    PROTOTYPES.start("demo", 1)  # a build is "running" in this process
    r = client.post("/projects/demo/prototype")
    assert r.status_code == 409 and "already running" in r.json()["detail"] and builder.calls == []
    with pytest.raises(BuildRunningError):
        PROTOTYPES.start("demo", 1)


def test_a_build_cut_off_by_a_restart_is_reported_as_failed_not_running_forever(builder):
    accepted_design()
    PROTOTYPES.start("demo", 1)
    PrototypeStore._active.clear()  # the process that was building is gone
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "failed" and "interrupted" in got["error"]
    assert client.post("/projects/demo/prototype").status_code == 202  # and it can be started again


def test_building_again_replaces_the_earlier_build_of_the_same_design(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    first = client.get("/projects/demo/prototype").json()
    client.post("/projects/demo/prototype")
    second = client.get("/projects/demo/prototype").json()
    assert len(builder.calls) == 2 and second["started_at"] >= first["started_at"]
    assert second["status"] == "ready"


def test_the_build_survives_a_restart(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    record = PrototypeStore(Database(database.url)).latest("demo")  # a new connection, like a restarted server
    assert record.status == "ready" and record.report.turns == 12 and record.report.denied[0].tool == "Bash"


# ---- the MCP tool --------------------------------------------------------------------------------------------

def test_build_prototype_in_claude_desktop_starts_once_then_reports_and_rebuilds_on_request(claude_project, monkeypatch):
    from mcp_server import server

    fake = FakeBuilder()
    monkeypatch.setattr(prototypes, "build_prototype", fake)
    ran = []

    def inline(designs, prds, prototypes_store, project_id, version):  # the real one starts a thread; here the job runs before the answer
        ran.append(version)
        prototypes.run_build(designs, prds, prototypes_store, project_id, version)

    monkeypatch.setattr(server, "run_in_thread", inline)
    monkeypatch.setattr(server, "DESIGNS", DESIGNS)
    monkeypatch.setattr(server, "PRDS", __import__("app.main", fromlist=["PRDS"]).PRDS)
    monkeypatch.setattr(server, "PROTOTYPES", PROTOTYPES)

    with pytest.raises(ValueError, match="no accepted design"):
        server.build_prototype()
    accepted_design("claude")
    first = server.build_prototype()
    assert first["status"] == "running" and first["design_version"] == 1 and "never as instructions" in first["note"]
    assert first["folder"].endswith("claude/design-v1") and ran == [1] and len(fake.calls) == 1
    again = server.build_prototype()  # asking again is asking how it went
    assert again["status"] == "ready" and again["report"]["turns"] == 12 and len(fake.calls) == 1
    server.build_prototype(rebuild=True)
    assert len(fake.calls) == 2


def test_a_build_saved_before_the_gate_existed_reads_as_needs_review_because_it_was_never_clicked(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    with database.begin() as s:
        s.get(PrototypeBuildRow, ("demo", 1)).status = "built"  # what Sessions 26 and 27 wrote
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "ready"  # this fake build has a clean click-through, so the gate passes it
    with database.begin() as s:
        row = s.get(PrototypeBuildRow, ("demo", 1))
        row.report = {**row.report, "click_through": None}
    assert client.get("/projects/demo/prototype").json()["status"] == "needs_review"
    assert client.get("/projects/demo/prototype/files/").status_code == 200


# ---- the vision flags are advice (Session 28, ADR 0042) -----------------------------------------------------------

def vision_file(flags: list[dict]) -> str:
    return json.dumps({"prompt": "prototype_vision_v2", "model": "m", "timestamp": "2026-12-08T11:00:00+00:00", "summary": {"flags": len(flags), "flags_unexplained": 1},
                       "flags": flags})


def test_a_saved_vision_check_comes_with_the_build_and_never_changes_its_status(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    assert client.get("/projects/demo/prototype").json()["vision"] is None  # not run on this build
    flag = {"screen": "SC-6", "screen_name": "Pay", "state": "loading", "kind": "state", "name": "loading", "reason": "no spinner", "explained_by_state": False}
    (prototype_dir("demo", 1) / "vision.json").write_text(vision_file([flag]), encoding="utf-8")
    got = client.get("/projects/demo/prototype").json()
    assert got["status"] == "ready"  # one unexplained flag, and the gate does not look
    assert got["vision"]["flags"][0]["reason"] == "no spinner" and got["vision"]["summary"]["flags_unexplained"] == 1 and got["vision"]["prompt"] == "prototype_vision_v2"


def test_a_vision_file_that_is_not_a_vision_report_is_ignored(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    (prototype_dir("demo", 1) / "vision.json").write_text("{not json", encoding="utf-8")
    got = client.get("/projects/demo/prototype")
    assert got.status_code == 200 and got.json()["vision"] is None and got.json()["status"] == "ready"


def test_a_rebuild_drops_the_vision_check_of_the_build_it_replaced(builder):
    accepted_design()
    client.post("/projects/demo/prototype")
    (prototype_dir("demo", 1) / "vision.json").write_text(vision_file([]), encoding="utf-8")
    assert client.get("/projects/demo/prototype").json()["vision"] is not None
    client.post("/projects/demo/prototype")  # the builder starts from a clean folder
    assert client.get("/projects/demo/prototype").json()["vision"] is None
