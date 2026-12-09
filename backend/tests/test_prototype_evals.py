"""Tests for the prototype eval: its dataset, its scorer and its flagged-items report. No API key, no agent, no npm."""

import importlib.util
import json
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_prototype_evals as ev  # noqa: E402
from app.agents import prototype_builder as pb  # noqa: E402
from app.agents.prototype_builder import BuildReport, DeniedCall  # noqa: E402
from app.designs import DesignNotAcceptableError  # noqa: E402
from app.prototype_repair import BuildRound, ClickThroughSummary, Failure, Standing  # noqa: E402
from app.stages.prd import CheckResult  # noqa: E402

DATASET = ROOT / "evals" / "datasets" / "design_v1"


def report(failed: tuple[str, ...] = (), outcome="finished", denied=(), **extra) -> dict:
    checks = [CheckResult(name=n, passed=n not in failed, problems=[f"{n} problem"] if n in failed else []) for n in ev.CHECK_ORDER]
    return BuildReport(outcome=outcome, stop_reason="success", turns=16, tool_calls=15, cost_usd=0.65, duration_s=180.0, checks=checks,
                       denied=list(denied), files=["src/App.tsx"], **extra).model_dump(mode="json")


# ---- scoring -----------------------------------------------------------------------

def test_a_perfect_run_scores_five_of_five_with_its_cost_turns_and_time():
    sc = ev.score_run(report(), source_lines=1100)
    assert (sc["build_passed"], sc["checks_passed"], sc["checks_total"], sc["check_pass_rate"]) == (True, 5, 5, 1.0)
    assert (sc["turns"], sc["tool_calls"], sc["cost_usd"], sc["wall_time_s"], sc["source_lines"]) == (16, 15, 0.65, 180.0, 1100)


def test_a_failed_check_lowers_the_rate_and_a_failed_build_is_reported_apart():
    sc = ev.score_run(report(failed=("traceability",)))
    assert (sc["checks_passed"], sc["check_pass_rate"], sc["build_passed"]) == (4, 0.8, True) and sc["checks"]["traceability"] is False
    assert ev.score_run(report(failed=("build", "routes")))["build_passed"] is False


def test_the_summary_averages_runs_and_counts_clean_ones():
    a, b = ev.score_run(report()), ev.score_run(report(failed=("flow_steps",), outcome="max_turns", denied=[DeniedCall(tool="Bash", reason="r", detail="ls")]))
    s = ev.summarize([a, b])
    assert (s["runs"], s["builds_passed"], s["all_checks_passed_runs"], s["check_pass_rate"]) == (2, 2, 1, 0.9)
    assert (s["mean_turns"], s["mean_cost_usd"], s["total_cost_usd"], s["denied_calls"]) == (16.0, 0.65, 1.3, 1)


def test_source_lines_are_counted_from_src_only(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.tsx").write_text("a\nb\nc\n")
    (tmp_path / "package.json").write_text("{\n}\n")
    assert ev.count_lines(tmp_path) == 3


# ---- the report -----------------------------------------------------------------------

def result_with(*runs: dict) -> dict:
    return {"dataset": "design_v1", "prompt": "prototype_builder_v1", "model": "m", "max_turns": 40, "max_cost_usd": 3.0, "screens": 11, "steps": 95,
            "summary": ev.summarize([ev.score_run(r) for r in runs]),
            "runs": [{"report": r, "score": ev.score_run(r)} for r in runs]}


def test_the_report_has_one_row_per_run_and_one_line_per_check():
    text = ev.render(result_with(report(), report(failed=("traceability",))))
    assert "| 1 | finished | pass | 5/5 | 16 | 15 | $0.65 | 3.0 min | 0 | 0 |" in text
    assert "| traceability | pass | FAIL |" in text and "| build | pass | pass |" in text
    assert "Mean over 2 runs: build passes 2 of 2, check pass rate 90%" in text


def test_the_flagged_report_lists_only_what_failed_was_refused_or_stopped_early():
    refused = DeniedCall(tool="Write", reason="Write and Edit work only on files inside src/.", detail="package.json")
    text = ev.render_flagged(result_with(report(), report(failed=("traceability",), denied=[refused], outcome="max_turns")))
    assert "## Run 2: check `traceability` failed" in text and "- traceability problem" in text
    assert "the guard refused Write `package.json`" in text and "work only on files inside src/" in text
    assert "## Run 2: stopped early (max_turns)" in text and text.count("Ruling:") == 3
    assert "## Run 1" not in text and "check `build`" not in text  # a clean run, and a check that passed, are not listed


def test_a_clean_eval_says_nothing_was_flagged():
    assert "Nothing was flagged." in ev.render_flagged(result_with(report(), report()))


# ---- the dataset ----------------------------------------------------------------------

def test_the_committed_accepted_design_matches_the_build_script():
    spec = importlib.util.spec_from_file_location("build_accepted_design", DATASET / "build_accepted_design.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.build() == json.loads((DATASET / "accepted_design.json").read_text(encoding="utf-8"))


def test_the_fixed_design_passes_the_real_acceptance_gate_and_has_the_expected_size():
    spec, scope = ev.load_accepted_design("design_v1")  # raises if DesignStore.accept refuses it
    need = pb.required_ids(spec)
    assert (len(spec.screens), len(spec.messages), len(spec.flows)) == (11, 4, 20)
    assert (len(need["step_ids"]), len(need["story_ids"]), len(need["criterion_ids"])) == (95, 20, 29)
    assert [s.feature_id for s in scope] == ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"]


def test_a_design_with_a_critic_flag_would_stop_the_eval_at_the_gate(tmp_path, monkeypatch):
    data = json.loads((DATASET / "accepted_design.json").read_text(encoding="utf-8"))
    data["review"]["reviews"][0]["findings"][0]["satisfiable"] = False
    folder = tmp_path / "flagged"
    folder.mkdir()
    (folder / "accepted_design.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(ev, "DATASETS_DIR", tmp_path)
    with pytest.raises(DesignNotAcceptableError, match="Unresolved critic flag"):
        ev.load_accepted_design("flagged")


def test_the_design_json_for_the_fixed_design_has_every_checklist_id_once():
    spec, scope = ev.load_accepted_design("design_v1")
    design = pb.design_for_agent(spec, scope)
    ids = design["required"]["step_ids"]
    assert len(ids) == len(set(ids)) == 95
    in_flows = [s["id"] for f in design["flows"] for s in f["steps"] + [x for b in f["branches"] for x in b["steps"]]]
    assert sorted(in_flows) == sorted(ids)


# ---- the repair loop in the numbers (Session 28) ------------------------------------------------------------

def looped_report(*, dead_after=0, failures=()) -> dict:
    first = Standing(checks_passed=4, checks_total=5, click_through_ran=True, dead_links=3, flows_completed=17, flows_total=20, failures=6)
    last = Standing(checks_passed=5, checks_total=5, click_through_ran=True, dead_links=dead_after, flows_completed=20 - bool(dead_after), flows_total=20, failures=len(failures))
    rounds = [BuildRound(round=0, after=first, turns=16, cost_usd=0.65, stop_reason="success"),
              BuildRound(round=1, before=first, after=last, kept=True, reason="Failures dropped from 6 to 0 and nothing new broke.", failures_sent=6, turns=5, cost_usd=0.2)]
    click = ClickThroughSummary(flows_total=20, flows_completed=last.flows_completed, steps_total=95, steps_ok=95 - dead_after, dead_links=dead_after)
    return report(click_through=click, rounds=rounds, failures=list(failures))


def test_a_loop_run_scores_its_status_and_every_round():
    sc = ev.score_run(looped_report())
    assert (sc["status"], sc["dead_links"], sc["flows_completed"], sc["flows_total"], sc["failures_left"]) == ("ready", 0, 20, 20, 0)
    first, repair = sc["rounds"]
    assert (first["round"], first["failures_before"], first["failures"], first["dead_links"], first["flows_completed"]) == (0, None, 6, 3, 17)
    assert (repair["round"], repair["failures_before"], repair["failures"], repair["kept"], repair["turns"], repair["cost_usd"]) == (1, 6, 0, True, 5, 0.2)


def test_a_run_with_a_dead_link_left_is_not_ready_and_the_summary_counts_ready_runs():
    left = [Failure(key="step:FT-1.S1:3", kind="dead_link", id="FT-1.S1:3", detail="something covers it")]
    runs = [ev.score_run(looped_report()), ev.score_run(looped_report(dead_after=1, failures=left))]
    assert [r["status"] for r in runs] == ["ready", "needs_review"] and ev.summarize(runs)["ready_runs"] == 1


def test_the_report_has_a_per_round_table_and_says_how_many_builds_reached_ready():
    text = ev.render(result_with(looped_report(), looped_report(dead_after=1, failures=[Failure(key="k", kind="dead_link", id="S", detail="d")])))
    assert "| 1 | 0 | 6 | 4/5 | 3 | 17/20 | 16 | $0.65 | first build |" in text
    assert "| 1 | 1 | 6 to 0 | 5/5 | 0 | 20/20 | 5 | $0.20 | kept |" in text
    assert "**1 of 2 builds reached `ready`.**" in text and "inside $3.00 and 40 turns" in text


def test_the_flagged_report_lists_what_is_still_wrong_after_the_loop_with_its_reason():
    left = [Failure(key="step:FT-1.S1:3", kind="dead_link", id="FT-1.S1:3", detail="on SC-2, should go to SC-3. something covers it")]
    text = ev.render_flagged(result_with(looped_report(), looped_report(dead_after=1, failures=left)))
    assert "## Run 2: still wrong after the repair loop: dead_link `FT-1.S1:3`" in text and "something covers it" in text and "## Run 1" not in text


def test_a_saved_build_unpacks_to_the_same_dist_design_and_source(tmp_path):
    import build_archive

    folder = tmp_path / "built" / "design-v1"
    (folder / "dist" / "assets").mkdir(parents=True)
    (folder / "dist" / "index.html").write_text("<html>scored</html>")
    (folder / "dist" / "assets" / "a.js").write_text("1")
    (folder / "design.json").write_text("{}")
    (folder / "src").mkdir()
    (folder / "src" / "App.tsx").write_text("the agent's code")
    (folder / "node_modules").mkdir()
    (folder / "node_modules" / "big.js").write_text("not saved")
    archive = build_archive.pack(folder, tmp_path / "out" / "run1_build.tar.gz")
    again = build_archive.unpack(archive, tmp_path / "restored")
    assert (again / "dist" / "index.html").read_text() == "<html>scored</html>" and (again / "dist" / "assets" / "a.js").read_text() == "1"
    assert (again / "design.json").exists() and (again / "src" / "App.tsx").read_text() == "the agent's code" and not (again / "node_modules").exists()


def test_a_doctored_archive_cannot_write_outside_the_folder_it_is_unpacked_into(tmp_path):
    import build_archive

    evil = tmp_path / "evil.tar.gz"
    payload = tmp_path / "payload.txt"
    payload.write_text("gotcha")
    with tarfile.open(evil, "w:gz") as tar:
        tar.add(payload, arcname="dist/../../escaped.txt")
    with pytest.raises(Exception):
        build_archive.unpack(evil, tmp_path / "restored")
    assert not (tmp_path / "escaped.txt").exists()


def test_nothing_is_saved_for_a_folder_with_no_build(tmp_path):
    import build_archive

    with pytest.raises(FileNotFoundError):
        build_archive.pack(tmp_path, tmp_path / "x.tar.gz")


def test_a_sixth_check_counts_only_for_a_build_that_had_it():
    five = report()
    six = {**five, "checks": five["checks"] + [{"name": ev.STATE_CHECK, "passed": True, "problems": []}]}
    assert ev.STATE_CHECK not in ev.score_run(five)["checks"] and ev.score_run(five)["checks_total"] == 5
    sc = ev.score_run(six)
    assert sc["checks"][ev.STATE_CHECK] is True and (sc["checks_passed"], sc["checks_total"]) == (6, 6)
