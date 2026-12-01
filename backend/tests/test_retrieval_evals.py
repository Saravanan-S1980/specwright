"""Tests for the retrieval eval's metrics. Pure functions, no API calls."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

from run_retrieval_evals import (  # noqa: E402
    hit_at,
    mean_metrics,
    precision_at,
    recall_at,
    reciprocal_rank,
    score_question,
)

RANKED = ["a", "x", "b", "y", "z", "c"]
RELEVANT = {"a", "b", "c", "d"}


def test_hit_at():
    assert hit_at(RANKED, RELEVANT, 1) == 1.0
    assert hit_at(["x", "y"], RELEVANT, 5) == 0.0


def test_precision_divides_by_k_even_when_fewer_came_back():
    assert precision_at(RANKED, RELEVANT, 5) == pytest.approx(2 / 5)
    assert precision_at(["a"], RELEVANT, 5) == pytest.approx(1 / 5)


def test_recall_at():
    assert recall_at(RANKED, RELEVANT, 20) == pytest.approx(3 / 4)
    assert recall_at(RANKED, set(), 20) == 0.0


def test_reciprocal_rank():
    assert reciprocal_rank(["x", "y", "a"], RELEVANT) == pytest.approx(1 / 3)
    assert reciprocal_rank(["x"], RELEVANT) == 0.0


def test_mean_metrics():
    rows = [score_question(RANKED, RELEVANT), score_question(["x"], RELEVANT)]
    m = mean_metrics(rows)
    assert m["hit@5"] == 0.5 and m["mrr"] == 0.5


def test_question_set_matches_the_answer_key():
    """Every relevant ID exists in the planted key, and the shape is 11 x 3 + 5."""
    q = json.loads((ROOT / "evals/datasets/retrieval_v1/questions.json").read_text())
    key = json.loads((ROOT / "evals/datasets/clinic_mixed_v1.1/planted_problems.json").read_text())
    by_problem = {p["id"]: set(p["evidence_ids"]) for p in key["problems"]}
    answerable = [x for x in q["questions"] if x["relevant_ids"]]
    assert len(answerable) == 33 and len(q["questions"]) == 38
    for x in answerable:
        assert set(x["relevant_ids"]) == by_problem[x["problem"]]
