"""Tests for the design eval: its scorer, flagged-items report and dataset. No API key needed."""

import importlib.util
import json
import sys
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_design_evals as ev  # noqa: E402
from app.agents import design_critic as dc  # noqa: E402
from app.stages.design import criterion_refs, story_refs  # noqa: E402
from tests.test_design import make_spec, scripted  # noqa: E402
from tests.test_design_critic import READ_ALL, FakeCritic, finding, submit, turn  # noqa: E402

DATASET = ROOT / "evals" / "datasets" / "design_v1"


def run_dict(flag_reason="Nothing shows the error text."):
    """A finished run, as run_once makes it: the spec, the code checks and the critic's report."""
    spec = make_spec()
    spec.screens[1].states[2].criteria = []  # AC2 is now only on the branch step
    checks = [{"name": "stories_have_screens", "passed": True, "problems": []},
              {"name": "screens_reachable", "passed": False, "problems": ["SC-3 (Reminder log) can't be reached from SC-1 by any flow"]}]
    findings = [dict(finding("FT-1.AC1"), text="Given a, when b, then c"),
                dict(finding("FT-1.AC2", ok=False, reason=flag_reason), text="Given d, when e, then f")]
    review = {"reviews": [{"feature_id": "FT-1", "outcome": "review", "summary": "x", "findings": findings, "unreviewed": []},
                          {"feature_id": "FT-2", "outcome": "step_limit", "summary": "", "findings": [], "unreviewed": ["FT-2.AC1"], "error": None}]}
    return {"spec": spec.model_dump(mode="json"), "code_checks": checks, "review": review,
            "usage": {"cost_usd": 1.5}, "critic_usage": {"cost_usd": 0.5},
            "score": ev.score_run(spec.model_dump(mode="json"), checks, review)}


# ---- scoring -----------------------------------------------------------------------

def test_score_run_counts_coverage_flags_and_unreviewed_criteria():
    sc = run_dict()["score"]
    assert (sc["stories"], sc["criteria"], sc["screens"], sc["flows"], sc["branches"]) == (2, 2, 3, 2, 1)
    assert (sc["code_checks_passed"], sc["code_checks_total"], sc["failed_checks"]) == (1, 2, ["screens_reachable"])
    assert (sc["criteria_covered"], sc["criteria_covered_share"]) == (2, 1.0)  # AC1 on a step, AC2 on a branch step
    assert (sc["criteria_reviewed"], sc["criteria_satisfiable"], sc["criteria_flagged"], sc["criteria_unreviewed"]) == (2, 1, 1, 1)
    assert sc["flagged"] == ["FT-1.AC2"]


def test_summary_pools_checks_and_criteria_across_runs():
    runs = [run_dict(), run_dict()]
    s = ev.summarize(runs)
    assert (s["runs"], s["code_checks_passed"], s["code_checks_total"], s["code_check_pass_rate"]) == (2, 2, 4, 0.5)
    assert (s["criteria"], s["criteria_covered"], s["criteria_flagged"], s["criteria_unreviewed"]) == (4, 4, 2, 2)
    assert s["cost_usd"] == 3.0 and s["critic_cost_usd"] == 1.0 and s["mean_screens"] == 3.0


# ---- the flagged items --------------------------------------------------------------

def test_only_flagged_items_are_listed_with_their_reasons():
    items = ev.flagged_items([run_dict()])
    assert [i["source"] for i in items] == ["code check `screens_reachable`", "design critic (FT-1)", "design critic (FT-2)"]
    assert items[0]["what"].startswith("SC-3 (Reminder log)")
    assert items[1]["what"].startswith("FT-1.AC2: Given d, when e") and items[1]["reason"] == "Nothing shows the error text."
    assert items[2]["what"] == "Not reviewed: FT-2.AC1" and "step_limit" in items[2]["reason"]


def test_a_criterion_flagged_by_the_code_check_and_the_critic_is_one_item_with_both_reasons():
    run = run_dict()
    run["code_checks"].append({"name": "criteria_mapped", "passed": False, "problems": [
        "FT-1.AC2 is on no state or step: Given d, when e, then f", "FT-1.AC9 is on no state or step: Given x, when y, then z"]})
    items = ev.flagged_items([run])
    both = [i for i in items if i["what"].startswith("FT-1.AC2")]
    assert len(both) == 1 and both[0]["source"] == "design critic (FT-1) and code check `criteria_mapped`"
    assert both[0]["reason"].endswith("The code check also found it on no screen state or step.")
    alone = [i for i in items if i["what"].startswith("FT-1.AC9")]  # the critic didn't flag this one, so it stands alone
    assert len(alone) == 1 and alone[0]["source"] == "code check `criteria_mapped`"


def test_the_flagged_report_leaves_out_everything_unflagged_and_asks_for_a_ruling():
    result = {"prompt": "design_v1", "dataset": "design_v1", "runs": [run_dict()], "summary": {"runs": 1}}
    text = ev.render_flagged(result)
    assert "3 flags over 1 runs" in text and text.count("**Your ruling:**") == 3
    assert "FT-1.AC1" not in text and "Given a, when b" not in text  # the supported criterion isn't shown
    assert "**Why it was flagged:** Nothing shows the error text." in text


# ---- the dataset and one scripted run --------------------------------------------------

def test_the_committed_prd_matches_the_build_script():
    spec = importlib.util.spec_from_file_location("build_design_v1", DATASET / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.build() == json.loads((DATASET / "prd.json").read_text(encoding="utf-8"))


def test_the_fixed_prd_has_five_features_twenty_stories_and_thirty_nine_criteria():
    prd = ev.load_prd("design_v1")
    assert [i.feature_id for i in prd.scope] == ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"]
    assert (len(story_refs(prd)), len(criterion_refs(prd))) == (20, 39)


def test_run_once_writes_checks_and_reviews_with_scripted_models(monkeypatch, tmp_path):
    from tests.test_design import prd_with, reminders_feature
    monkeypatch.setattr(dc, "TRACE_PATH", tmp_path / "design_critic.jsonl")
    monkeypatch.setattr(ev.llm, "TRACE_PATH", tmp_path / "calls.jsonl")
    scripted(monkeypatch)
    monkeypatch.setattr(dc, "call_with_tools", FakeCritic(
        turn(READ_ALL), turn(submit(finding("FT-1.AC1"), finding("FT-1.AC2", ok=False, reason="No error text.")))))
    args = Namespace(prompt="design_v1", flows_prompt="design_flows_v1", critic_prompt="design_critic_v1", max_cost=4.0, workers=1)
    run = ev.run_once(prd_with(reminders_feature()), args)
    assert run["score"]["code_checks_passed"] == 7 and run["score"]["flagged"] == ["FT-1.AC2"]
    assert "steps" not in run["review"]["reviews"][0]
