"""Retrieval eval: which search mode finds the right evidence for a PM's question?

Compares four modes on evals/datasets/retrieval_v1 (questions over the 350
items of clinic_mixed_v1.1): keyword, vector, hybrid, hybrid + rerank.

Run from the repo root:
  python evals/run_retrieval_evals.py [--rerank-model rerank-2.5]

It calls Voyage, so it needs VOYAGE_API_KEY. Document embeddings are cached in
.cache/embeddings, so only the first run pays to embed the evidence.
Retrieval is deterministic, so one run is enough.

Metrics, per mode, averaged over the answerable questions:
- hit@5:        did any relevant item make the top 5? (yes = 1, no = 0)
- precision@5:  what share of the top 5 is relevant?
- recall@20:    what share of all relevant items made the top 20?
- MRR:          1 / rank of the first relevant item (1.0 = it was first)
For the no-answer questions we report the top score, to pick a "no good match" cut-off.
"""

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app.config import settings, voyage_cost_usd  # noqa: E402
from app.retrieval.embed import Embedder  # noqa: E402
from app.retrieval.index import EvidenceIndex, Mode  # noqa: E402
from run_evals import load_evidence, with_ext  # noqa: E402

DATASET_DIR = ROOT / "evals" / "datasets" / "retrieval_v1"
RESULTS_DIR = ROOT / "evals" / "results"
GATE_MODE = Mode.hybrid_rerank
GATE_PRECISION_AT_5 = 0.85
DEPTH = 20  # how many results we ask for; recall@20 and MRR look this deep


# ---- Metrics. Pure functions, tested in backend/tests/test_retrieval_evals.py ----

def hit_at(ranked: list[str], relevant: set[str], k: int) -> float:
    return 1.0 if any(i in relevant for i in ranked[:k]) else 0.0


def precision_at(ranked: list[str], relevant: set[str], k: int) -> float:
    # Divide by k, not by how many came back: returning 2 items when 5 were
    # asked for shouldn't look better than returning 5.
    return sum(i in relevant for i in ranked[:k]) / k


def capped_precision_at(ranked: list[str], relevant: set[str], k: int) -> float:
    """Precision@k, but out of min(k, number relevant).

    A problem with only 2 relevant items can never score above 2/5 on plain
    precision@5. This version gives a perfect retriever 1.0 on every question,
    so it shows how far we are from the best possible, not from an impossible 1.0.
    """
    return sum(i in relevant for i in ranked[:k]) / min(k, len(relevant)) if relevant else 0.0


def recall_at(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(i in relevant for i in ranked[:k]) / len(relevant) if relevant else 0.0


def reciprocal_rank(ranked: list[str], relevant: set[str]) -> float:
    for rank, i in enumerate(ranked, start=1):
        if i in relevant:
            return 1.0 / rank
    return 0.0


def score_question(ranked: list[str], relevant: set[str]) -> dict:
    return {
        "hit@5": hit_at(ranked, relevant, 5),
        "precision@5": precision_at(ranked, relevant, 5),
        "capped_precision@5": capped_precision_at(ranked, relevant, 5),
        "recall@20": recall_at(ranked, relevant, 20),
        "mrr": reciprocal_rank(ranked, relevant),
    }


def mean_metrics(rows: list[dict]) -> dict:
    keys = ["hit@5", "precision@5", "capped_precision@5", "recall@20", "mrr"]
    return {k: round(statistics.mean(r[k] for r in rows), 3) for k in keys}


# ---- Running ----

# How many single questions to time uncached. A sample, because Voyage's free
# tier allows 3 requests a minute and timing all 38 would take 13 minutes.
LATENCY_SAMPLE = 3


def measure_query_embeddings(embedder: Embedder, questions: list[str]) -> tuple[float, int]:
    """Real per-query embedding latency and token count, which the cache would hide.

    In the product every new question needs one embedding call. On a re-run the
    cache answers instantly, so we measure it here, uncached, and add it to the
    vector modes. Returns (mean ms for one question, tokens for all questions).
    """
    fresh = Embedder(model=embedder.model, rerank_model=embedder.rerank_model,
                     cache_dir=None, client=embedder._client())
    fresh.embed(questions, input_type="query")  # one batch: gives the token count
    tokens = fresh.usage.embed_tokens
    times = []
    for q in questions[:LATENCY_SAMPLE]:
        wait_before = fresh.usage.wait_seconds
        start = time.perf_counter()
        fresh.embed([q], input_type="query")
        times.append(time.perf_counter() - start - (fresh.usage.wait_seconds - wait_before))
    return statistics.mean(times) * 1000, tokens


def precision_ceiling(questions: list[dict], k: int = 5) -> float:
    """Best precision@k a perfect retriever could reach on these questions."""
    rel = [q for q in questions if q["relevant_ids"]]
    return round(statistics.mean(min(k, len(q["relevant_ids"])) / k for q in rel), 3)


def cutoff_check(answer_tops: list[float], no_answer_tops: list[float]) -> dict:
    """If we set the "no good match" cut-off just above the best no-answer score,
    how many answerable questions would still clear it?"""
    cutoff = max(no_answer_tops)
    kept = sum(s > cutoff for s in answer_tops)
    return {"cutoff": cutoff, "answerable_above": kept, "answerable_total": len(answer_tops)}


def run(rerank_model: str) -> dict:
    data = json.loads((DATASET_DIR / "questions.json").read_text(encoding="utf-8"))
    evidence = load_evidence(ROOT / "evals" / "datasets" / data["built_on"])
    embedder = Embedder(rerank_model=rerank_model)

    start = time.perf_counter()
    index = EvidenceIndex(evidence, embedder)
    build = {"seconds": round(time.perf_counter() - start, 2),
             "embed_tokens_billed": embedder.usage.embed_tokens,
             "cost_usd": round(voyage_cost_usd(embedder.model, embedder.usage.embed_tokens), 5),
             "items": len(evidence)}

    questions = data["questions"]
    answerable = [q for q in questions if q["relevant_ids"]]
    no_answer = [q for q in questions if not q["relevant_ids"]]
    embed_ms, query_tokens = measure_query_embeddings(embedder, [q["question"] for q in questions])
    embedder.embed([q["question"] for q in questions], input_type="query")  # warm the cache in one call
    query_tokens_each = query_tokens / len(questions)

    modes = {}
    for mode in Mode:
        rerank_before = embedder.usage.rerank_tokens
        per_question, latencies = [], []
        for q in questions:
            wait_before = embedder.usage.wait_seconds
            t0 = time.perf_counter()
            hits = index.search(q["question"], k=DEPTH, mode=mode)
            # Rate-limit waits measure our Voyage plan, not search speed. Leave them out.
            elapsed = (time.perf_counter() - t0 - (embedder.usage.wait_seconds - wait_before)) * 1000
            if mode is not Mode.keyword:
                elapsed += embed_ms  # the query embedding the cache skipped
            latencies.append(elapsed)
            ranked = [h.evidence.id for h in hits]
            row = {"id": q["id"], "question": q["question"], "top5": ranked[:5],
                   "top_score": round(hits[0].score, 4) if hits else None}
            if q["relevant_ids"]:
                row.update(score_question(ranked, set(q["relevant_ids"])))
            per_question.append(row)

        rerank_tokens = embedder.usage.rerank_tokens - rerank_before
        uses_vectors = mode is not Mode.keyword
        cost = (voyage_cost_usd(embedder.model, query_tokens_each * len(questions)) if uses_vectors else 0.0)
        cost += voyage_cost_usd(rerank_model, rerank_tokens)
        answer_rows = [r for r in per_question if "mrr" in r]
        na_rows = [r for r in per_question if "mrr" not in r]
        answer_tops = [r["top_score"] or 0.0 for r in answer_rows]
        na_tops = [r["top_score"] or 0.0 for r in na_rows]
        modes[mode.value] = {
            "metrics": mean_metrics(answer_rows),
            "latency_ms_median": round(statistics.median(latencies), 1),
            "latency_ms_p95": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 1),
            "cost_usd_per_1000_queries": round(cost / len(questions) * 1000, 4),
            "rerank_tokens": rerank_tokens,
            "answerable_top_score": {"min": min(answer_tops, default=None),
                                     "median": statistics.median(answer_tops) if answer_tops else None},
            "no_answer_top_scores": {r["id"]: r["top_score"] for r in na_rows},
            "cutoff_check": cutoff_check(answer_tops, na_tops),
            "questions": per_question,
        }

    gate_p5 = modes[GATE_MODE.value]["metrics"]["precision@5"]
    return {
        "dataset": data["dataset"],
        "built_on": data["built_on"],
        "embed_model": embedder.model,
        "rerank_model": rerank_model,
        "answerable_questions": len(answerable),
        "no_answer_questions": len(no_answer),
        "index_build": build,
        "precision@5_ceiling": precision_ceiling(questions),
        "query_embed_ms_mean": round(embed_ms, 1),
        "modes": modes,
        "gate": {"mode": GATE_MODE.value, "metric": "precision@5", "target": GATE_PRECISION_AT_5,
                 "value": gate_p5, "passed": gate_p5 >= GATE_PRECISION_AT_5},
    }


def render(result: dict) -> str:
    g = result["gate"]
    lines = [
        f"# Retrieval eval: {result['dataset']} on {result['built_on']}",
        "",
        f"Embedding `{result['embed_model']}`, reranker `{result['rerank_model']}`. "
        f"{result['answerable_questions']} answerable questions, {result['no_answer_questions']} with no answer.",
        f"Index build: {result['index_build']['items']} items in {result['index_build']['seconds']}s, "
        f"{result['index_build']['embed_tokens_billed']} tokens billed this run "
        f"(0 means every vector came from the cache).",
        "",
        f"precision@5 can't reach 1.0 here: P7, P9 and P11 have fewer than 5 relevant items, so a "
        f"perfect retriever scores {result['precision@5_ceiling']}. Capped precision@5 divides by "
        f"min(5, relevant) instead, so perfect is 1.0.",
        "",
        "| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, m in result["modes"].items():
        x = m["metrics"]
        lines.append(f"| {name} | {x['hit@5']:.3f} | {x['precision@5']:.3f} | {x['capped_precision@5']:.3f} | {x['recall@20']:.3f} | "
                     f"{x['mrr']:.3f} | {m['latency_ms_median']} ms ({m['latency_ms_p95']} ms) | "
                     f"${m['cost_usd_per_1000_queries']:.4f} |")
    lines += ["", f"**Gate:** {g['mode']} {g['metric']} = {g['value']:.3f}, target {g['target']}: "
              f"{'PASS' if g['passed'] else 'FAIL'}", "",
              "## Top score: answerable vs no-answer questions", "",
              "| Mode | Answerable min | Answerable median | No-answer scores | Answerable above the best no-answer score |",
              "| --- | --- | --- | --- | --- |"]
    for name, m in result["modes"].items():
        a = m["answerable_top_score"]
        na = ", ".join(f"{k} {v}" for k, v in m["no_answer_top_scores"].items())
        c = m["cutoff_check"]
        lines.append(f"| {name} | {a['min']} | {a['median']} | {na} | "
                     f"{c['answerable_above']} of {c['answerable_total']} (cut-off {c['cutoff']}) |")
    lines += ["", "## Weakest questions (hybrid_rerank, precision@5 below 0.6)", ""]
    for r in result["modes"]["hybrid_rerank"]["questions"]:
        if "precision@5" in r and r["precision@5"] < 0.6:
            lines.append(f"- {r['id']} \"{r['question']}\": p@5 {r['precision@5']:.1f}, top 5 {r['top5']}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare retrieval modes on retrieval_v1.")
    parser.add_argument("--rerank-model", default=settings.rerank_model)
    args = parser.parse_args()
    if not settings.voyage_api_key:
        sys.exit("VOYAGE_API_KEY is not set.")
    result = run(args.rerank_model)
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    stem = RESULTS_DIR / f"{stamp}_{result['dataset']}_{result['embed_model']}_{args.rerank_model}"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = render(result)
    with_ext(stem, ".md").write_text(report, encoding="utf-8")
    print(report)
    sys.exit(0 if result["gate"]["passed"] else 1)


if __name__ == "__main__":
    main()
