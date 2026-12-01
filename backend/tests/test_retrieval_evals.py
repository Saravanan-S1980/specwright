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
    evaluate_gate,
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


def test_load_labels_pooled_v2_reads_its_own_file(tmp_path, monkeypatch):
    import run_retrieval_evals as r
    v1 = {"relevant_label": 2, "questions": {"Q1": {"labels": {"a": {"label": 2, "reason": ""}}}}}
    v2 = {"relevant_label": 2, "questions": {"Q1": {"labels": {"a": {"label": 1, "reason": ""},
                                                               "b": {"label": 2, "reason": ""}}}}}
    (tmp_path / "v1.json").write_text(json.dumps(v1))
    (tmp_path / "v2.json").write_text(json.dumps(v2))
    monkeypatch.setattr(r, "QRELS_PATH", tmp_path / "v1.json")
    monkeypatch.setattr(r, "QRELS_V2_PATH", tmp_path / "v2.json")
    qs = [{"id": "Q1", "relevant_ids": []}]
    assert load_labels(qs, "pooled")[0] == {"Q1": {"a"}}
    assert load_labels(qs, "pooled_v2")[0] == {"Q1": {"b"}}


def test_render_reports_context_cost_and_the_focus_question():
    import run_retrieval_evals as r
    row = {"id": "P7-Q2", "question": "same data twice?", "top5": ["D10-P008", "T-1"], "top_score": 0.9,
           "hit@5": 1.0, "precision@5": 0.4, "capped_precision@5": 1.0, "recall@20": 1.0, "mrr": 1.0}
    mode = {"metrics": {"hit@5": 1.0, "precision@5": 0.4, "capped_precision@5": 1.0, "recall@20": 1.0, "mrr": 1.0},
            "latency_ms_median": 1.0, "latency_ms_p95": 2.0, "cost_usd_per_1000_queries": 0.0,
            "unjudged_in_top5": 0, "answerable_top_score": {"min": 0.1, "median": 0.2},
            "no_answer_top_scores": {}, "cutoff_check": {"cutoff": 0.0, "answerable_above": 1, "answerable_total": 1},
            "questions": [row]}
    result = {"dataset": "d", "built_on": "b", "embed_model": "e", "rerank_models": ["rr"], "chunking": "contextual",
              "labels": "pooled_v2", "answerable_questions": 1, "no_answer_questions": 0,
              "answerable_without_relevant_items": [], "no_answer_with_relevant_items": [],
              "index_build": {"seconds": 1, "embed_tokens_billed": 0, "items": 2, "searchable": 2,
                              "contextualize": {"model": "claude-haiku-5-5", "chunks": 2, "live_calls": 0, "disk_hits": 2,
                                                "input_tokens": 1, "output_tokens": 1, "cache_read_tokens": 5,
                                                "cache_write_tokens": 5, "cost_usd": 0.001,
                                                "cost_without_caching_usd": 0.002, "savings_usd": 0.001}},
              "precision@5_ceiling": 1.0, "query_embed_ms_mean": 1.0, "modes": {"hybrid_rerank:rr": mode},
              "gate": {"mode": "hybrid_rerank:rr", "metric": "precision@5", "target": 0.85, "value": 0.4, "passed": False}}
    text = r.render(result)
    assert "One-off cost $0.0010 ($0.0020 without prompt caching, saving $0.0010)" in text
    assert "P7-Q2 \"same data twice?\" | hybrid_rerank:rr | 0.4" in text
    assert "pooled labels v2" in text


def test_gate_is_capped_precision_and_exactly_the_target_passes():
    m = {"precision@5": 0.764, "capped_precision@5": 0.85}
    g = evaluate_gate("hybrid_rerank:rr", m)
    assert g == {"mode": "hybrid_rerank:rr", "metric": "capped_precision@5", "target": 0.85,
                 "value": 0.85, "passed": True}
    # plain precision@5 no longer decides it, and 0.849 still fails
    assert evaluate_gate("x", {"precision@5": 0.95, "capped_precision@5": 0.849})["passed"] is False


def test_mode_name():
    from app.retrieval.index import Mode
    assert mode_name(Mode.vector, None) == "vector"
    assert mode_name(Mode.hybrid_rerank, "rerank-3") == "hybrid_rerank:rerank-3"
