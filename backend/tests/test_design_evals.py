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
from app.stages.design_fix import DesignFixes  # noqa: E402
from tests.test_design import good_message, make_spec, scripted  # noqa: E402
from tests.test_design_critic import READ_ALL, FakeCritic, finding, msg_finding, submit, turn  # noqa: E402

DATASET = ROOT / "evals" / "datasets" / "design_v1"


def run_dict(flag_reason="Nothing shows the error text."):
    """A finished run, as run_once makes it: the spec, the checks before and after the fix loop, and the critic's report."""
    spec = make_spec()
    spec.screens[1].states[2].criteria = []  # AC2 is now only on the branch step
    spec.criteria[2] = spec.criteria[2].model_copy(update={"surface_certain": False, "surface_source": "design", "surface_reason": "An SMS, or the log of one."})
    before = [{"name": "stories_have_flows", "passed": False, "problems": ["FT-1.S2 has no flow: As front desk staff, I want x"]},
              {"name": "screens_reachable", "passed": False, "problems": ["SC-3 (Reminder log) can't be reached from SC-1 by any flow"]}]
    after = [{"name": "stories_have_flows", "passed": True, "problems": []},
             {"name": "screens_reachable", "passed": False, "problems": ["SC-3 (Reminder log) can't be reached from SC-1 by any flow"]}]
    findings = [dict(finding("FT-1.AC1"), text="Given a, when b, then c"),
                dict(finding("FT-1.AC2", ok=False, reason=flag_reason), text="Given d, when e, then f"),
                dict(msg_finding(), text="Given g, when h, then i")]
    review = {"reviews": [{"feature_id": "FT-1", "outcome": "review", "summary": "x", "findings": findings, "unreviewed": []},
                          {"feature_id": "FT-2", "outcome": "step_limit", "summary": "", "findings": [], "unreviewed": ["FT-2.AC1"], "error": None}]}
    return {"spec": spec.model_dump(mode="json"), "code_checks_before": before, "code_checks": after, "review": review,
            "usage": {"cost_usd": 1.5}, "critic_usage": {"cost_usd": 0.5},
            "score": ev.score_run(spec.model_dump(mode="json"), after, review, before)}


# ---- scoring -----------------------------------------------------------------------

def test_score_run_counts_coverage_by_surface_flags_and_the_fix_loop():
    sc = run_dict()["score"]
    assert (sc["stories"], sc["criteria"], sc["screens"], sc["messages"], sc["flows"], sc["branches"]) == (2, 4, 3, 1, 2, 1)
    assert sc["surfaces"] == {"screen": 2, "message": 1, "system": 1}
    assert (sc["code_checks_before"], sc["code_checks_passed"], sc["code_checks_total"], sc["failed_checks"]) == (0, 1, 2, ["screens_reachable"])
    assert (sc["problems_before"], sc["problems_after"]) == (2, 1)
    # The screen criteria are on a step or branch step and the message is in its template: all three covered.
    assert (sc["designed_criteria"], sc["designed_covered"], sc["designed_covered_share"]) == (3, 3, 1.0)
    assert (sc["system_criteria"], sc["system_noted"]) == (1, 1)  # counted apart, and not as uncovered
    assert (sc["criteria_reviewed"], sc["criteria_satisfiable"], sc["criteria_flagged"], sc["criteria_unreviewed"]) == (3, 2, 1, 1)
    assert sc["flagged"] == ["FT-1.AC2"] and sc["uncertain_surfaces"] == ["FT-1.AC3"]


def test_a_system_criterion_with_no_note_is_not_a_designed_criterion_and_a_missing_message_is_uncovered():
    spec = make_spec()
    spec.behind_the_scenes, spec.messages[0].criteria = [], []
    sc = ev.score_run(spec.model_dump(mode="json"), [], {"reviews": []})
    assert (sc["designed_criteria"], sc["designed_covered"]) == (3, 2)  # AC3 (message) is no longer in a template
    assert (sc["system_criteria"], sc["system_noted"]) == (1, 0)


def test_summary_pools_checks_and_criteria_across_runs():
    runs = [run_dict(), run_dict()]
    s = ev.summarize(runs)
    assert (s["runs"], s["code_checks_passed"], s["code_checks_before"], s["code_checks_total"]) == (2, 2, 0, 4)
    assert (s["code_check_pass_rate"], s["code_check_pass_rate_before"]) == (0.5, 0.0)
    assert (s["problems_before"], s["problems_after"]) == (4, 2)
    assert (s["designed_criteria"], s["designed_covered"], s["system_criteria"], s["system_noted"]) == (6, 6, 2, 2)
    assert (s["criteria_flagged"], s["criteria_unreviewed"], s["uncertain_surfaces"]) == (2, 2, 2)
    assert s["cost_usd"] == 3.0 and s["critic_cost_usd"] == 1.0 and s["mean_screens"] == 3.0 and s["mean_messages"] == 1.0


# ---- the flagged items --------------------------------------------------------------

def test_only_flagged_items_are_listed_with_their_reasons():
    items = ev.flagged_items([run_dict()])
    assert [i["source"] for i in items] == ["code check `screens_reachable`", "design critic (FT-1)", "design critic (FT-2)", "surface classifier"]
    assert items[0]["what"].startswith("SC-3 (Reminder log)")
    assert items[1]["what"].startswith("FT-1.AC2: Given d, when e") and items[1]["reason"] == "Nothing shows the error text."
    assert items[2]["what"] == "Not reviewed: FT-2.AC1" and "step_limit" in items[2]["reason"]
    assert items[3]["what"].startswith("FT-1.AC3: Given a booking at 10:00")  # the surface the classifier wasn't sure of
    assert items[3]["reason"] == "Classified as message, not sure. An SMS, or the log of one."


def test_only_the_problems_left_after_the_fix_loop_are_flagged():
    items = ev.flagged_items([run_dict()])
    assert not any("FT-1.S2 has no flow" in i["what"] for i in items)  # the loop fixed it, so it isn't shown


def test_a_criterion_flagged_by_the_code_check_and_the_critic_is_one_item_with_both_reasons():
    run = run_dict()
    run["code_checks"].append({"name": "criteria_mapped", "passed": False, "problems": [
        "FT-1.AC2 (screen) is on no state or step: Given d, when e, then f", "FT-1.AC9 (message) is in no message template: Given x, when y, then z"]})
    items = ev.flagged_items([run])
    both = [i for i in items if i["what"].startswith("FT-1.AC2")]
    assert len(both) == 1 and both[0]["source"] == "design critic (FT-1) and code check `criteria_mapped`"
    assert both[0]["reason"].endswith("The code check also found it uncovered.")
    alone = [i for i in items if i["what"].startswith("FT-1.AC9")]  # the critic didn't flag this one, so it stands alone
    assert len(alone) == 1 and alone[0]["source"] == "code check `criteria_mapped`"


def test_the_flagged_report_leaves_out_everything_unflagged_and_asks_for_a_ruling():
    result = {"prompt": "design_v2", "dataset": "design_v1", "runs": [run_dict()], "summary": {"runs": 1}}
    text = ev.render_flagged(result)
    assert "4 flags over 1 runs, after the fix loop" in text and text.count("**Your ruling:**") == 4
    assert "FT-1.AC1" not in text and "Given a, when b" not in text  # the supported criterion isn't shown
    assert "FT-1.AC4" not in text  # a system criterion with a note is not a flag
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


def test_the_owners_eight_rulings_are_saved_on_the_features_and_the_other_31_are_left_to_the_classifier():
    rulings = json.loads((DATASET / "surface_rulings.json").read_text(encoding="utf-8"))["surfaces"]
    refs = {c.id: c for c in criterion_refs(ev.load_prd("design_v1"))}
    assert rulings == {"FT-4.AC6": "system", "FT-4.AC7": "screen", "FT-4.AC8": "message",
                       "FT-5.AC4": "system", "FT-5.AC5": "message", "FT-5.AC6": "screen", "FT-5.AC7": "system",
                       "FT-8.AC8": "system"}
    for criterion_id, surface in rulings.items():  # a saved surface is kept, and certain, so nothing asks the classifier about it
        assert (refs[criterion_id].surface, refs[criterion_id].surface_source, refs[criterion_id].surface_certain) == (surface, "feature", True)
    assert sum(c.surface_source == "assumed" for c in refs.values()) == 31


def test_the_edit_log_says_who_changed_what_and_matches_a_rebuild():
    spec = importlib.util.spec_from_file_location("build_design_v1", DATASET / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    log = json.loads((DATASET / "surface_edits.json").read_text(encoding="utf-8"))
    assert module.save_rulings()[1] == log
    assert [(e["feature"], e["changed_by"], e["field"]) for e in log] == [("FT-4", "owner", "acceptance_criteria"), ("FT-5", "owner", "acceptance_criteria"),
                                                                                            ("FT-8", "owner", "acceptance_criteria")]
    assert log[0]["criteria"]["FT-4.AC8"] == {"from": None, "to": "message"}


def test_run_once_checks_before_and_after_the_fix_loop_and_reviews_with_scripted_models(monkeypatch, tmp_path):
    from tests.test_design import prd_with, reminders_feature
    from app.stages.design import Message
    monkeypatch.setattr(dc, "TRACE_PATH", tmp_path / "design_critic.jsonl")
    monkeypatch.setattr(ev.llm, "TRACE_PATH", tmp_path / "calls.jsonl")
    # The writer gives the message a channel that doesn't exist. The fix loop's writer gives it back right.
    inventory = ev_inventory_with_bad_channel()
    scripted(monkeypatch, inventory=inventory, fixes=DesignFixes(messages=[Message(id="MSG-1", **good_message().model_dump())]))
    def critic(model, system, messages, tools, effort="medium", max_tokens=8000):
        """Reads the screens, then flags FT-1.AC2 every time it is asked. The fix loop can't make that flag go away."""
        if len(messages) == 1:
            return turn(READ_ALL)
        return turn(submit(finding("FT-1.AC1"), finding("FT-1.AC2", ok=False, reason="No error text."), msg_finding()))

    monkeypatch.setattr(dc, "call_with_tools", critic)
    args = Namespace(prompt="design_v2", flows_prompt="design_flows_v2", surface_prompt="design_surface_v1", fix_prompt="design_fix_v2",
                     fix_rounds=2, critic_prompt="design_critic_v2", max_cost=4.0, workers=1)
    run = ev.run_once(prd_with(reminders_feature(surfaces=False)), args)
    sc = run["score"]
    assert (sc["code_checks_before"], sc["code_checks_passed"], sc["code_checks_total"]) == (7, 8, 8)
    # Round 1 fixes the channel (1 check problem and 1 flag become 1 flag) and is kept. Round 2 can't clear the flag and is reverted.
    assert [(r["round"], r["outcome"]) for r in sc["fix_rounds"]] == [(1, "kept"), (2, "reverted")]
    assert (sc["problems_before"], sc["problems_after"]) == (1, 0) and (sc["flags_before"], sc["criteria_flagged"]) == (1, 1)
    assert sc["flagged"] == ["FT-1.AC2"] and sc["surfaces"] == {"screen": 2, "message": 1, "system": 1}
    assert len(sc["uncertain_surfaces"]) == 0  # the scripted classifier was sure of every one
    assert "steps" not in run["review"]["reviews"][0]


def ev_inventory_with_bad_channel():
    from tests.test_design import good_inventory
    inventory = good_inventory()
    inventory.messages[0].channel = "pigeon"
    return inventory
