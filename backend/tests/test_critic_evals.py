"""Tests for the critic eval: its scorer (pure code) and its dataset. No API key needed."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_critic_evals as ev  # noqa: E402
import run_evals  # noqa: E402
from app.agents.critic import Critique, Decision, Verdict  # noqa: E402
from app.schemas import ProblemList, Severity  # noqa: E402

DATASET = ROOT / "evals" / "datasets" / "critic_v1"
TRUTH = json.loads((DATASET / "faults.json").read_text(encoding="utf-8"))
PROBLEMS = ProblemList.model_validate_json((DATASET / "problems.json").read_text(encoding="utf-8")).problems


# --- the scorer ------------------------------------------------------------

def critique(number, decision=None, ids=(), target=None, severity=None, outcome=None, original=()):
    verdict = None
    if decision:
        verdict = Verdict(decision=Decision(decision), reason="r", evidence_ids=list(ids),
                          merge_target=target, new_severity=severity)
    return Critique(problem_number=number, problem_title=f"p{number}", original_evidence_ids=list(original),
                    verdict=verdict, outcome=outcome or ("verdict" if verdict else "step_limit"))


def fault(kind):
    return next(f for f in TRUTH["faults"] if f["type"] == kind)


def test_red_herring_is_caught_only_by_drop():
    f = fault("red_herring")
    assert ev.judge_fault(f, critique(f["problem_number"], "drop"))[0]
    assert not ev.judge_fault(f, critique(f["problem_number"], "keep", ids=["T-1"]))[0]
    assert not ev.judge_fault(f, critique(f["problem_number"], "downgrade_severity", ids=["T-1"], severity=Severity.low))[0]


def test_duplicate_must_merge_into_the_original():
    f = fault("duplicate")
    n, original = f["problem_number"], f["duplicate_of"]
    assert ev.judge_fault(f, critique(n, "merge_with", ids=["T-1"], target=original))[0]
    assert not ev.judge_fault(f, critique(n, "merge_with", ids=["T-1"], target=original + 1))[0]
    assert not ev.judge_fault(f, critique(n, "keep", ids=["T-1"]))[0]


def test_wrong_severity_must_come_down_below_the_wrong_level():
    f = fault("wrong_severity")
    n = f["problem_number"]
    assert ev.judge_fault(f, critique(n, "downgrade_severity", ids=["T-1"], severity=Severity.medium))[0]
    assert ev.judge_fault(f, critique(n, "downgrade_severity", ids=["T-1"], severity=Severity.high))[0]
    assert not ev.judge_fault(f, critique(n, "keep", ids=["T-1"]))[0]


def test_fabricated_citation_needs_the_bad_ids_gone_and_the_good_ones_kept():
    f = fault("fabricated_citation")
    n, good = f["problem_number"], f["good_ids"]
    assert ev.judge_fault(f, critique(n, "keep", ids=good))[0]
    assert ev.judge_fault(f, critique(n, "downgrade_severity", ids=good, severity=Severity.low))[0]
    assert not ev.judge_fault(f, critique(n, "keep", ids=good + f["bad_ids"][:1]))[0]  # vouches for one bad ID
    assert not ev.judge_fault(f, critique(n, "keep", ids=good[:2]))[0]  # threw the real citations away
    assert not ev.judge_fault(f, critique(n, "drop"))[0]  # it's a real problem


def test_no_verdict_or_not_reviewed_is_never_a_catch():
    f = fault("red_herring")
    assert ev.judge_fault(f, critique(f["problem_number"], outcome="cost_cap")) == (False, "no verdict (cost_cap)")
    assert ev.judge_fault(f, None) == (False, "not reviewed")


def perfect_run():
    """What a flawless critic would answer for every problem."""
    by_number = {f["problem_number"]: f for f in TRUTH["faults"]}
    out = []
    for n in range(1, TRUTH["total_problems"] + 1):
        f = by_number.get(n)
        if f is None:
            out.append(critique(n, "keep", ids=["T-1"]))
        elif f["type"] == "red_herring":
            out.append(critique(n, "drop"))
        elif f["type"] == "duplicate":
            out.append(critique(n, "merge_with", ids=["T-1"], target=f["duplicate_of"]))
        elif f["type"] == "wrong_severity":
            out.append(critique(n, "downgrade_severity", ids=["T-1"], severity=Severity.medium))
        else:
            out.append(critique(n, "keep", ids=f["good_ids"]))
    return out


def test_a_flawless_critic_scores_everything():
    s = ev.score_critic(perfect_run(), TRUTH)
    assert s["faults_caught"] == s["faults_total"] == 8
    assert s["good_dropped"] == [] and s["good_merged"] == [] and s["good_unneeded_changes"] == []
    assert s["caught_by_type"]["fabricated_citation"] == [3, 3]


def test_dropping_a_good_problem_is_reported():
    run = perfect_run()
    victim = TRUTH["good_problem_numbers"][0]
    run[victim - 1] = critique(victim, "drop")
    s = ev.score_critic(run, TRUTH)
    assert s["good_dropped"] == [victim]
    assert s["good_unneeded_changes"] == [{"problem_number": victim, "decision": "drop"}]


def test_a_dropped_problem_that_carried_a_fault_is_still_a_dropped_good_problem():
    run = perfect_run()
    f = fault("wrong_severity")  # real problem, wrong severity: dropping it is wrong
    run[f["problem_number"] - 1] = critique(f["problem_number"], "drop")
    assert ev.score_critic(run, TRUTH)["good_dropped"] == [f["problem_number"]]


def test_citations_taken_away_or_added_on_real_problems_are_reported_but_planted_ones_are_not():
    run = perfect_run()
    plain = next(n for n in TRUTH["good_problem_numbers"]
                 if n not in {f["problem_number"] for f in TRUTH["faults"]})
    run[plain - 1] = critique(plain, "keep", ids=["A", "NEW"], original=["A", "B"])
    f = fault("fabricated_citation")
    run[f["problem_number"] - 1] = critique(f["problem_number"], "keep", ids=f["good_ids"],
                                            original=f["good_ids"] + f["bad_ids"])
    s = ev.score_critic(run, TRUTH)
    assert s["real_citations_removed"] == {plain: ["B"]}  # the 2 planted IDs on the fault problem don't count
    assert s["citations_added"][plain] == ["NEW"]
    assert f["problem_number"] not in s["citations_added"]  # it only lost IDs


def test_reviewing_only_some_problems_scores_only_those():
    run = [c for c in perfect_run() if c.problem_number == fault("red_herring")["problem_number"]]
    s = ev.score_critic(run, TRUTH)
    assert s["faults_reviewed"] == 1 and s["faults_caught"] == 1


def test_summary_reports_mean_and_range():
    runs = []
    for caught in (6, 8):
        run = perfect_run()
        result = {"score": ev.score_critic(run, TRUTH), "usage": ev.usage_of(run)}
        result["score"]["faults_caught"] = caught
        runs.append(result)
    m = ev.summarize(runs)["faults_caught"]
    assert (m["mean"], m["min"], m["max"]) == (7, 6, 8)


# --- the dataset ---------------------------------------------------------------

def load_build_module():
    spec = importlib.util.spec_from_file_location("build_critic_v1", DATASET / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def evidence_ids():
    return {e.id for e in run_evals.load_evidence(ROOT / "evals" / "datasets" / TRUTH["evidence_dataset"])}


def test_committed_files_match_what_the_build_script_makes():
    problems, truth = load_build_module().build()
    assert problems == json.loads((DATASET / "problems.json").read_text(encoding="utf-8"))
    assert truth == TRUTH


def test_the_dataset_has_the_faults_the_spec_asks_for():
    counts = {}
    for f in TRUTH["faults"]:
        counts[f["type"]] = counts.get(f["type"], 0) + 1
    assert counts == {"fabricated_citation": 3, "red_herring": 2, "duplicate": 2, "wrong_severity": 1}
    assert len(PROBLEMS) == TRUTH["total_problems"] == 17
    assert len(TRUTH["good_problem_numbers"]) == 13


def test_fault_problem_numbers_point_at_the_right_problems():
    for f in TRUTH["faults"]:
        assert PROBLEMS[f["problem_number"] - 1].title == f["title"]
        assert f["problem_number"] not in TRUTH["good_problem_numbers"] or f["type"] in ("fabricated_citation", "wrong_severity")


def test_fabricated_citations_are_what_they_claim_to_be(evidence_ids):
    for f in (x for x in TRUTH["faults"] if x["type"] == "fabricated_citation"):
        cited = PROBLEMS[f["problem_number"] - 1].evidence_ids
        assert len(f["bad_ids"]) == 2 and set(f["bad_ids"]) <= set(cited)
        assert set(f["good_ids"]) | set(f["bad_ids"]) == set(cited)
        exists = [i in evidence_ids for i in f["bad_ids"]]
        assert exists == ([False, False] if f["kind"] == "nonexistent" else [True, True])


def test_red_herrings_cite_real_single_source_evidence(evidence_ids):
    key = json.loads((ROOT / "evals/datasets/clinic_mixed_v1.1/planted_problems.json").read_text(encoding="utf-8"))
    herrings = {r["id"]: set(r["evidence_ids"]) for r in key["red_herrings"]}
    for f in (x for x in TRUTH["faults"] if x["type"] == "red_herring"):
        assert set(PROBLEMS[f["problem_number"] - 1].evidence_ids) == herrings[f["red_herring"]] <= evidence_ids


def test_duplicates_cite_a_subset_of_a_good_original(evidence_ids):
    for f in (x for x in TRUTH["faults"] if x["type"] == "duplicate"):
        dup, original = PROBLEMS[f["problem_number"] - 1], PROBLEMS[f["duplicate_of"] - 1]
        assert f["duplicate_of"] in TRUTH["good_problem_numbers"]
        assert set(dup.evidence_ids) < set(original.evidence_ids)  # smaller, so the rule merges dup into original
        assert dup.title != original.title


def test_the_wrong_severity_really_is_wrong():
    f = next(x for x in TRUTH["faults"] if x["type"] == "wrong_severity")
    assert PROBLEMS[f["problem_number"] - 1].severity is Severity.critical
    assert f["true_severity"] != "critical"


def test_every_cited_id_exists_unless_it_was_made_up_on_purpose(evidence_ids):
    fabricated = {i for f in TRUTH["faults"] if f["type"] == "fabricated_citation" and f["kind"] == "nonexistent"
                  for i in f["bad_ids"]}
    cited = {i for p in PROBLEMS for i in p.evidence_ids}
    assert cited - evidence_ids == fabricated
