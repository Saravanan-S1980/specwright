"""Tests for the Specify eval's scoring and report. No API key needed."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_specify_evals as ev  # noqa: E402
from app.stages import specify as sp  # noqa: E402
from app.stages.specify import Line, ProblemStatement  # noqa: E402
from tests.test_prd import EVIDENCE, make_feature  # noqa: E402
from tests.test_specify import ev_line, make_spec, prop  # noqa: E402


def finding(ref, supported, reason="reason"):
    return {"ref": ref, "section": "x", "text": "t", "kind": "fact", "evidence_ids": ["T-1"], "supported": supported, "reason": reason}


def test_a_clean_spec_scores_full_sections_and_no_broken_lines():
    feature = make_feature()
    rec = ev.spec_record(make_spec(feature), feature, EVIDENCE, ["T-1", "T-2"])
    assert rec["sections_complete"] == sp.SECTIONS and rec["sections_incomplete"] == {}
    assert rec["broken_evidence_lines"] == []
    assert rec["evidence_lines"] == 4 and rec["feature_lines"] == 0 and rec["proposed_lines"] > 4
    assert all(c["passed"] for c in rec["code_checks"])


def test_a_line_that_cites_nothing_or_a_bad_id_is_broken_before_any_model_reads_it():
    feature = make_feature()
    spec = make_spec(feature, problem_statement=ProblemStatement(
        as_is=[Line(basis="evidence", text="Cites nothing.", evidence_ids=[], feature_refs=[], rationale="", weight="none"),
               ev_line("Made up.", "T-999"), ev_line("Not shown.", "T-3")],
        challenges=[ev_line("Fine.", "T-1")], opportunity=[prop("y")]))
    rec = ev.spec_record(spec, feature, EVIDENCE, ["T-1", "T-2"])
    assert rec["broken_evidence_lines"] == ["problem_statement.as_is.1", "problem_statement.as_is.2", "problem_statement.as_is.3"]


def test_the_final_record_counts_what_a_pm_must_look_at_after_the_demotion():
    feature = make_feature()
    before = make_spec(feature)
    after = sp.demote_unsupported(before, {"problem_statement.challenges.1": "Not in the item."})
    fin = ev.final_record(after, feature, EVIDENCE, ["T-1", "T-2"])
    assert fin["demoted"] == 1 and fin["proposals"] == len(sp.proposals(before)) + 1
    # the metric target is the one decision. The demoted line is a check and the open item a question (ADR 0046), so neither is a decision.
    assert fin["decisions"] == 1 and fin["checks"] == 1 and fin["questions"] == 1 and fin["defaults"] == fin["proposals"] - 3
    assert all(c["passed"] for c in fin["code_checks"])


def record(**kw):
    base = {"feature_id": "FT-1", "code_checks": [{"name": "a", "passed": True, "problems": []}], "sections_complete": sp.SECTIONS,
            "sections_incomplete": {}, "evidence_lines": 4, "feature_lines": 2, "proposed_lines": 6, "broken_evidence_lines": []}
    return {**base, **kw}


def final(**kw):
    return {**{"feature_id": "FT-1", "code_checks": [{"name": "a", "passed": True, "problems": []}], "proposals": 8, "decisions": 3, "defaults": 3, "questions": 1, "checks": 1, "demoted": 2}, **kw}


def test_unlabelled_proposals_are_counted_before_the_demotion_and_once_each():
    records = [record(broken_evidence_lines=["x.1"])]
    citations = {"findings": [finding("FT-1.x.1", False), finding("FT-1.y.1", False), finding("FT-1.z.1", True)], "unchecked": ["FT-1.w.1"]}
    score = ev.score_run(["FT-1", "FT-2"], records, [final()], {"FT-2": "no answer"}, citations)
    assert score["unlabelled_proposals"] == ["FT-1.x.1", "FT-1.y.1"]  # x.1 was both broken and flagged: one failure
    assert (score["unlabelled_flagged_by_checker"], score["unlabelled_broken"]) == (2, 1)
    assert (score["evidence_lines_read"], score["evidence_lines_supported"], score["evidence_lines_unread"]) == (3, 1, 1)
    assert score["supported_share"] == round(1 / 3, 4)  # the rate the checker found, not the rate after the clean-up
    assert score["specs_written"] == 1 and score["spec_errors"] == ["FT-2"]
    assert (score["sections_complete"], score["sections_total"]) == (6, 12)  # a feature with no spec has no complete section
    assert (score["feature_lines"], score["demoted"]) == (2, 2)


def test_proposals_and_decisions_per_feature_are_counted_after_the_demotion_and_the_aim_is_flagged():
    records = [record(feature_id="FT-1"), record(feature_id="FT-2")]
    finals = [final(feature_id="FT-1", proposals=40, decisions=12, defaults=28), final(feature_id="FT-2", proposals=50, decisions=19, defaults=31)]
    score = ev.score_run(["FT-1", "FT-2"], records, finals, {}, {"findings": [], "unchecked": []})
    assert (score["proposals_per_feature"], score["decisions_per_feature"]) == (45.0, 15.5)
    assert score["decisions_by_feature"] == {"FT-1": 12, "FT-2": 19} and score["features_over_aim"] == ["FT-2"]
    bad = final(code_checks=[{"name": "basis_labelled", "passed": False, "problems": ["x"]}])
    assert ev.score_run(["FT-1"], [record()], [bad], {}, {"findings": [], "unchecked": []})["final_failed_checks"] == ["FT-1: basis_labelled"]


def test_summary_pools_lines_across_runs():
    def run(read, supported, unlabelled, cost, decisions):
        return {"usage": {"cost_usd": cost}, "score": {
            "features": 5, "specs_written": 5, "sections_complete": 30, "sections_total": 30, "code_checks_passed": 25, "code_checks_total": 25,
            "final_checks_passed": 25, "final_checks_total": 25, "feature_lines": 10, "evidence_lines": read,
            "evidence_lines_read": read, "evidence_lines_supported": supported, "evidence_lines_unread": 0,
            "unlabelled_proposals": ["r"] * unlabelled, "demoted": unlabelled, "proposed_lines": 100, "decisions": decisions, "defaults": 100 - decisions, "questions": 3, "checks": 1,
            "decisions_by_feature": {"FT-1": decisions}, "features_over_aim": []}}
    s = ev.summarize([run(40, 36, 4, 0.5, 50), run(60, 60, 0, 0.7, 30)])
    assert (s["evidence_lines_read"], s["evidence_lines_supported"], s["supported_share"]) == (100, 96, 0.96)
    assert (s["unlabelled_proposals"], s["proposals_per_feature"], s["cost_usd"]) == (4, 20.0, 1.2)
    assert (s["decisions_per_feature"], s["decisions_max"], s["demoted"]) == (8.0, 50, 4)
    assert (s["sections_complete"], s["sections_total"]) == (60, 60)
    assert (s["questions"], s["checks"]) == (6, 2)  # set by code, counted apart from the decisions


def test_the_report_lists_flagged_lines_and_nothing_else():
    feature = make_feature()
    before = make_spec(feature)
    rec = ev.spec_record(before, feature, EVIDENCE, ["T-1", "T-2"])
    fin = ev.final_record(before, feature, EVIDENCE, ["T-1", "T-2"])
    citations = {"findings": [finding("FT-1.problem_statement.as_is.1", True, "UNFLAGGED-REASON"),
                              finding("FT-1.problem_statement.challenges.1", False, "adds a cause the item doesn't say")], "unchecked": []}
    score = ev.score_run(["FT-1"], [rec], [fin], {}, citations)
    run = {"records": [rec], "finals": [fin], "errors": {}, "citations": citations, "usage": {"cost_usd": 0.1}, "score": score,
           "specs": [before.model_dump(mode="json")]}
    result = {"dataset": "d", "prompt": "specify_v3", "writer_model": "w", "checker_model": "c", "checker_prompt": "p", "timestamp": "t",
              "features": ["FT-1"], "runs": [run], "summary": ev.summarize([run]), "weight_flags": ev.weight_flags([run, run])}
    report = ev.render(result)
    assert "adds a cause the item doesn't say" in report and "FT-1.problem_statement.challenges.1" in report
    assert "UNFLAGGED-REASON" not in report and "Unlabelled proposals, before the demotion: 1" in report
    assert "Decisions per feature" in report and "over the aim" not in report.split("## Run 1")[1]  # one decision: nothing to flag


# ---- weight flags (Session 33) ---------------------------------------------------------------

def spec_with(*lines):
    """A spec whose business rules are these lines (everything else as make_spec has it)."""
    spec = make_spec()
    spec.solution_details.business_rules = list(lines)
    return spec


def test_a_default_that_names_a_trade_off_is_flagged_with_the_word_that_matched():
    spec = spec_with(prop("A cancelled booking sends no reminder.", "Obvious.", "default"),
                     prop("The SMS is retried twice.", "Usual.", "default"),
                     prop("Each send is logged with the booking ID.", "Standard.", "default"),
                     prop("A booking that is rescheduled gets a new reminder.", "Follows the criteria.", "decision"))
    flags = ev.default_flags(spec)
    assert [(f["ref"], f["term"]) for f in flags] == [
        ("solution_details.business_rules.1", "cancelled"), ("solution_details.business_rules.2", "retried")]
    assert flags[0]["rationale"] == "Obvious."  # the writer's own reason travels with the flag, so the owner can judge it
    assert not [f for f in flags if "logged" in f["text"]] and not [f for f in flags if "rescheduled" in f["text"]]  # a decision is left alone


def test_the_same_line_weighted_differently_in_two_runs_is_flagged():
    a = spec_with(prop("Reminders are retried twice if the SMS provider fails.", weight="default"), prop("Each send is logged.", weight="default"))
    b = spec_with(prop("Reminders are retried twice if the SMS provider fails to accept them.", weight="decision"), prop("Each send is logged.", weight="default"))
    flags = ev.mismatch_flags(a, b)
    assert [(f["run1_weight"], f["run2_weight"], f["run1_ref"]) for f in flags] == [("default", "decision", "solution_details.business_rules.1")]
    assert ev.mismatch_flags(a, a) == []  # the same weight twice is no flag
    unlike = spec_with(prop("Something else entirely about batches.", weight="decision"))
    assert not [f for f in ev.mismatch_flags(a, unlike) if f["run1_ref"].endswith("business_rules.1")]  # lines that aren't alike aren't the same content


def test_questions_and_checks_are_not_compared_across_runs_because_code_sets_them():
    a, b = make_spec(), make_spec()
    b.open_items.open_items[0].weight = "decision"  # even if a run disagreed, a question isn't the writer's weight
    assert ev.mismatch_flags(a, b) == []
