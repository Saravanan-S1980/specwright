"""Tests for the prototype eval: its dataset, its scorer and its flagged-items report. No API key, no agent, no npm."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_prototype_evals as ev  # noqa: E402
from app.agents import prototype_builder as pb  # noqa: E402
from app.agents.prototype_builder import BuildReport, DeniedCall  # noqa: E402
from app.designs import DesignNotAcceptableError  # noqa: E402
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
