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
    assert rec["evidence_lines"] == 4 and rec["proposed_lines"] > 4
    assert all(c["passed"] for c in rec["code_checks"])


def test_a_line_that_cites_nothing_or_a_bad_id_is_broken_before_any_model_reads_it():
    feature = make_feature()
    spec = make_spec(feature, problem_statement=ProblemStatement(
        as_is=[Line(basis="evidence", text="Cites nothing.", evidence_ids=[], rationale=""), ev_line("Made up.", "T-999"), ev_line("Not shown.", "T-3")],
        challenges=[ev_line("Fine.", "T-1")], opportunity=[prop("y")]))
    rec = ev.spec_record(spec, feature, EVIDENCE, ["T-1", "T-2"])
    assert rec["broken_evidence_lines"] == ["problem_statement.as_is.1", "problem_statement.as_is.2", "problem_statement.as_is.3"]


def test_unlabelled_proposals_count_checker_flags_and_broken_lines_once_each():
    records = [{"feature_id": "FT-1", "code_checks": [{"name": "a", "passed": True, "problems": []}], "sections_complete": sp.SECTIONS,
                "sections_incomplete": {}, "evidence_lines": 4, "proposed_lines": 6, "broken_evidence_lines": ["x.1"]}]
    citations = {"findings": [finding("FT-1.x.1", False), finding("FT-1.y.1", False), finding("FT-1.z.1", True)], "unchecked": ["FT-1.w.1"]}
    score = ev.score_run(["FT-1", "FT-2"], records, {"FT-2": "no answer"}, citations)
    assert score["unlabelled_proposals"] == ["FT-1.x.1", "FT-1.y.1"]  # x.1 was both broken and flagged: one failure
    assert (score["unlabelled_flagged_by_checker"], score["unlabelled_broken"]) == (2, 1)
    assert (score["evidence_lines_read"], score["evidence_lines_supported"], score["evidence_lines_unread"]) == (3, 1, 1)
    assert score["supported_share"] == round(1 / 3, 4)
    assert score["specs_written"] == 1 and score["spec_errors"] == ["FT-2"]
    assert (score["sections_complete"], score["sections_total"]) == (6, 12)  # a feature with no spec has no complete section
    assert score["proposals_per_feature"] == 6.0


def test_summary_pools_lines_across_runs():
    def run(read, supported, unlabelled, cost):
        return {"usage": {"cost_usd": cost}, "score": {
            "features": 5, "specs_written": 5, "sections_complete": 30, "sections_total": 30, "code_checks_passed": 25, "code_checks_total": 25,
            "evidence_lines": read, "evidence_lines_read": read, "evidence_lines_supported": supported, "evidence_lines_unread": 0,
            "unlabelled_proposals": ["r"] * unlabelled, "proposed_lines": 100}}
    s = ev.summarize([run(40, 36, 4, 0.5), run(60, 60, 0, 0.7)])
    assert (s["evidence_lines_read"], s["evidence_lines_supported"], s["supported_share"]) == (100, 96, 0.96)
    assert (s["unlabelled_proposals"], s["proposals_per_feature"], s["cost_usd"]) == (4, 20.0, 1.2)
    assert (s["sections_complete"], s["sections_total"]) == (60, 60)


def test_the_report_lists_flagged_lines_and_nothing_else():
    feature = make_feature()
    rec = ev.spec_record(make_spec(feature), feature, EVIDENCE, ["T-1", "T-2"])
    citations = {"findings": [finding("FT-1.problem_statement.as_is.1", True, "UNFLAGGED-REASON"),
                              finding("FT-1.problem_statement.challenges.1", False, "adds a cause the item doesn't say")], "unchecked": []}
    score = ev.score_run(["FT-1"], [rec], {}, citations)
    run = {"records": [rec], "errors": {}, "citations": citations, "usage": {"cost_usd": 0.1}, "score": score}
    result = {"dataset": "d", "prompt": "specify_v1", "writer_model": "w", "checker_model": "c", "checker_prompt": "p", "timestamp": "t",
              "features": ["FT-1"], "runs": [run], "summary": ev.summarize([run])}
    report = ev.render(result)
    assert "adds a cause the item doesn't say" in report and "FT-1.problem_statement.challenges.1" in report
    assert "UNFLAGGED-REASON" not in report and "Unlabelled proposals: 1" in report
