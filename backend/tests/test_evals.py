"""Tests for the eval scorer. No API key needed: score() is a pure function."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evals"))

from run_evals import render_summary, score, summarize, usage_and_cost  # noqa: E402

from app.schemas import Problem, Severity  # noqa: E402


def prob(ids: list[str]) -> Problem:
    return Problem(title="t", description="d", persona="p", severity=Severity.high, evidence_ids=ids)


PLANTED = [
    {"id": "P1", "title": "Big", "ticket_ids": [f"A{i}" for i in range(10)]},
    {"id": "P2", "title": "Small", "ticket_ids": [f"B{i}" for i in range(4)]},
]


def test_found_needs_one_problem_with_half_the_tickets():
    s = score([prob([f"A{i}" for i in range(5)])], PLANTED)
    assert s["found"] == 1 and s["covered"] == 1


def test_split_problem_is_covered_but_not_found():
    # 3 + 3 of 10 tickets: no single piece reaches 50%, together they hit 60%.
    s = score([prob(["A0", "A1", "A2"]), prob(["A3", "A4", "A5"])], PLANTED)
    p1 = s["problems"][0]
    assert not p1["found"] and p1["covered"]
    assert p1["split_into"] == [1, 2]
    assert s["found"] == 0 and s["covered"] == 1


def test_single_stray_ticket_is_not_a_split():
    s = score([prob([f"A{i}" for i in range(6)]), prob(["A9"])], PLANTED)
    assert s["problems"][0]["split_into"] == []


def test_noise_tickets_are_counted_once():
    s = score([prob(["A0", "N1", "N2"]), prob(["N2", "B0"])], PLANTED)
    assert s["noise_tickets_cited"] == ["N1", "N2"]


def test_rank_order_detects_swap():
    # Expected: P1 first, P2 second. Returned in the opposite order.
    s = score([prob(["B0", "B1"]), prob([f"A{i}" for i in range(6)])], PLANTED)
    assert s["found"] == 2 and not s["rank_order_matches"]


def test_empty_result_scores_zero():
    s = score([], PLANTED)
    assert s["found"] == 0 and s["covered"] == 0


def test_cost_uses_price_table():
    calls = [{"model": "claude-sonnet-5-5", "input_tokens": 1_000_000, "output_tokens": 100_000}]
    assert usage_and_cost(calls)["cost_usd"] == 3.0  # $2 in + $1 out


def test_cost_prefers_the_cost_in_the_trace():
    calls = [{"model": "claude-sonnet-5-5", "input_tokens": 1, "output_tokens": 1, "cost_usd": 0.5}]
    assert usage_and_cost(calls)["cost_usd"] == 0.5


def fake_result(found, covered, noise, cost, latency):
    return {
        "dataset": "d", "prompt_version": "p", "model": "m", "noise_total": 88,
        "score": {"found": found, "covered": covered, "total_planted": 8,
                  "noise_tickets_cited": [f"N{i}" for i in range(noise)]},
        "usage": {"cost_usd": cost}, "latency_s": latency,
    }


def test_summarize_gives_mean_and_range():
    runs = [fake_result(7, 8, 0, 0.06, 30.0), fake_result(8, 8, 2, 0.08, 40.0),
            fake_result(6, 7, 1, 0.07, 35.0)]
    s = summarize(runs)
    assert s["found"] == {"mean": 7.0, "min": 6, "max": 8}
    assert s["covered"]["min"] == 7 and s["covered"]["max"] == 8
    assert s["noise_cited"]["mean"] == 1.0
    assert s["cost_usd"]["mean"] == 0.07
    assert s["latency_s"]["max"] == 40.0
    assert "| Found | 7.0 of 8 | 6 to 8 of 8 |" in render_summary(s, runs)


# --- clinic_mixed_v1: folder ingest, cross-source column, red herrings -----------------

from run_evals import load_evidence  # noqa: E402

MIXED = Path(__file__).resolve().parents[2] / "evals" / "datasets" / "clinic_mixed_v1"


def test_load_evidence_ingests_the_folder_through_the_router():
    ids = {e.id for e in load_evidence(MIXED)}
    assert {"T-001", "M01-T001", "I05", "D10-P001"} <= ids


def test_cross_source_counts_the_types_a_found_problem_cites():
    planted = [{"id": "P", "title": "t", "evidence_ids": ["A", "B", "C", "D"],
                "source_types": ["ticket", "interview", "sop"]}]
    types = {"A": "ticket", "B": "ticket", "C": "interview", "D": "sop"}
    s = score([prob(["A", "B", "C"])], planted, types=types)
    assert s["problems"][0]["cited_types"] == ["interview", "ticket"]
    s = score([prob(["A"])], planted, types=types)  # below 50%: not found, nothing to count
    assert s["problems"][0]["cited_types"] is None


def test_a_problem_built_on_a_red_herring_is_a_false_alarm():
    planted = [{"id": "P", "title": "t", "evidence_ids": ["A", "B"]}]
    herrings = [{"id": "RH1", "title": "loud", "evidence_ids": ["X", "Y"]}]
    assert score([prob(["X", "Y", "A"])], planted, red_herrings=herrings)["red_herring_alarms"] == ["RH1"]
    assert score([prob(["A", "B"])], planted, red_herrings=herrings)["red_herring_alarms"] == []


def test_result_filenames_keep_dots_in_the_dataset_name():
    from run_evals import with_ext
    stem = Path("results/2026_clinic_mixed_v1.1_synthesize_v4_model_run1")
    assert with_ext(stem, ".json").name == "2026_clinic_mixed_v1.1_synthesize_v4_model_run1.json"
