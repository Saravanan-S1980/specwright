"""Tests for the retrieval eval's metrics. Pure functions, no API calls."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

from run_retrieval_evals import (  # noqa: E402
    capped_precision_at,
    cutoff_check,
    precision_ceiling,
    hit_at,
    load_labels,
    mode_name,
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


def test_capped_precision_reaches_one_for_small_problems():
    assert capped_precision_at(["a", "b", "x"], {"a", "b"}, 5) == 1.0
    assert capped_precision_at(RANKED, RELEVANT, 5) == pytest.approx(2 / 4)


def test_precision_ceiling():
    rel = {"q1": set("abcdef"), "q2": {"a", "b"}, "q3": set()}
    assert precision_ceiling(rel) == pytest.approx((1.0 + 0.4) / 2)


def test_cutoff_check():
    c = cutoff_check([0.9, 0.7, 0.5], [0.6, 0.4])
    assert c == {"cutoff": 0.6, "answerable_above": 2, "answerable_total": 3}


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


def test_load_labels_answer_key():
    qs = [{"id": "Q1", "relevant_ids": ["a", "b"]}]
    relevant, judged = load_labels(qs, "answer_key")
    assert relevant == {"Q1": {"a", "b"}} and judged is None


def test_load_labels_pooled_treats_only_2_as_relevant(tmp_path, monkeypatch):
    import run_retrieval_evals as r
    qrels = {"relevant_label": 2, "questions": {"Q1": {"labels": {
        "a": {"label": 2, "reason": ""}, "b": {"label": 1, "reason": ""}, "c": {"label": 0, "reason": ""}}}}}
    path = tmp_path / "qrels.json"
    path.write_text(json.dumps(qrels))
    monkeypatch.setattr(r, "QRELS_PATH", path)
    relevant, judged = load_labels([{"id": "Q1", "relevant_ids": []}, {"id": "Q2", "relevant_ids": []}], "pooled")
    assert relevant == {"Q1": {"a"}, "Q2": set()}
    assert judged == {"Q1": {"a", "b", "c"}, "Q2": set()}


def test_mode_name():
    from app.retrieval.index import Mode
    assert mode_name(Mode.vector, None) == "vector"
    assert mode_name(Mode.hybrid_rerank, "rerank-3") == "hybrid_rerank:rerank-3"
