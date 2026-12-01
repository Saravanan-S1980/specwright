"""Retrieval eval: which search mode finds the right evidence for a PM's question?

Compares four modes on evals/datasets/retrieval_v1 (questions over the 350
items of clinic_mixed_v1.1): keyword, vector, hybrid, hybrid + rerank.

Run from the repo root:
  python evals/run_retrieval_evals.py [--rerank-models rerank-2.5,rerank-3]
      [--chunking plain|qa|contextual] [--labels pooled_v2|pooled|answer_key]

--chunking plain is the Session 15 index; qa adds question context to
transcript answers and leaves out interviewer and very short turns;
contextual is qa plus a model-written line placing each chunk in its document
(needs SPECWRIGHT_API_KEY the first time; the lines are cached on disk).
--labels pooled_v2 reads qrels_v2.json (Session 15c, rubric v2), pooled reads
qrels.json (Session 15b, rubric v1), answer_key uses the planted problems'
evidence IDs, as Session 15 did. Judge label 2 = relevant. Never compare
numbers across label sets: they measure against different answers.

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
from app.retrieval.chunks import Chunking  # noqa: E402
from app.retrieval.embed import Embedder  # noqa: E402
from app.retrieval.index import EvidenceIndex, Mode  # noqa: E402
from run_evals import load_evidence, with_ext  # noqa: E402

DATASET_DIR = ROOT / "evals" / "datasets" / "retrieval_v1"
QRELS_PATH = DATASET_DIR / "qrels.json"
QRELS_V2_PATH = DATASET_DIR / "qrels_v2.json"
# Questions reported on their own, because one average hides them. P7-Q2 is
# "where does the front desk enter the same data twice?", the failure that
# started Session 15c.
FOCUS_QUESTIONS = ("P7-Q2",)
RESULTS_DIR = ROOT / "evals" / "results"
GATE_MODE = Mode.hybrid_rerank
# Since Session 15c the gate is capped precision@5, not plain precision@5. Plain
# precision@5 can't reach 1.0 when a problem has fewer than 5 relevant items
# (a perfect retriever scores 0.897 here), so it asks for 95% of the best
# possible. Capped divides by min(5, relevant) and tops out at 1.0. See ADR 0019.
# Results written before the change still say "precision@5" in their gate field.
GATE_METRIC = "capped_precision@5"
GATE_TARGET = 0.85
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


def precision_ceiling(relevant: dict[str, set[str]], k: int = 5) -> float:
    """Best precision@k a perfect retriever could reach on these questions."""
    sizes = [len(r) for r in relevant.values() if r]
    return round(statistics.mean(min(k, n) / k for n in sizes), 3)


def cutoff_check(answer_tops: list[float], no_answer_tops: list[float]) -> dict:
    """If we set the "no good match" cut-off just above the best no-answer score,
    how many answerable questions would still clear it?"""
    cutoff = max(no_answer_tops)
    kept = sum(s > cutoff for s in answer_tops)
    return {"cutoff": cutoff, "answerable_above": kept, "answerable_total": len(answer_tops)}


def load_labels(questions: list[dict], labels: str) -> tuple[dict[str, set[str]], dict[str, set[str]] | None]:
    """Relevant items per question, plus (for pooled labels) every judged item.

    answer_key: the planted problem's evidence IDs (Session 15).
    pooled:     items the judge labelled 2 in qrels.json (Session 15b).
    pooled_v2:  items the judge labelled 2 in qrels_v2.json (Session 15c).
    """
    if labels == "answer_key":
        return {q["id"]: set(q["relevant_ids"]) for q in questions}, None
    path = QRELS_V2_PATH if labels == "pooled_v2" else QRELS_PATH
    qrels = json.loads(path.read_text(encoding="utf-8"))
    relevant, judged = {}, {}
    for q in questions:
        entry = qrels["questions"].get(q["id"], {"labels": {}})
        relevant[q["id"]] = {i for i, j in entry["labels"].items() if j["label"] >= qrels["relevant_label"]}
        judged[q["id"]] = set(entry["labels"])
    return relevant, judged


def evaluate_gate(gate_name: str, metrics: dict) -> dict:
    """Pass if the gated metric reaches the target. Exactly the target passes.

    `metrics` is already rounded to 3 decimals (mean_metrics), so 0.8496 reads as 0.850 and passes.
    """
    value = metrics[GATE_METRIC]
    return {"mode": gate_name, "metric": GATE_METRIC, "target": GATE_TARGET,
            "value": value, "passed": value >= GATE_TARGET}


def mode_name(mode: Mode, rerank_model: str | None) -> str:
    return f"hybrid_rerank:{rerank_model}" if rerank_model else mode.value


def run(rerank_models: list[str], chunking: Chunking, labels: str) -> dict:
    data = json.loads((DATASET_DIR / "questions.json").read_text(encoding="utf-8"))
    evidence = load_evidence(ROOT / "evals" / "datasets" / data["built_on"])
    embedder = Embedder(rerank_model=rerank_models[0])

    start = time.perf_counter()
    index = EvidenceIndex(evidence, embedder, chunking=chunking)
    build = {"seconds": round(time.perf_counter() - start, 2),
             "embed_tokens_billed": embedder.usage.embed_tokens,
             "cost_usd": round(voyage_cost_usd(embedder.model, embedder.usage.embed_tokens), 5),
             "items": len(evidence), "searchable": len(index.chunks)}
    if chunking is Chunking.contextual:
        # The one-off cost of writing the context lines, counted from the original
        # calls even when this run read them from the disk cache.
        build["contextualize"] = {"model": index.contextualizer.model,
                                  **index.contextualizer.usage.summary(index.contextualizer.model)}

    questions = data["questions"]
    relevant, judged = load_labels(questions, labels)
    # Which group a question belongs to comes from the dataset, not the labels:
    # a no-answer question stays one even if the judge finds a partial match.
    answerable_ids = {q["id"] for q in questions if q["relevant_ids"]}
    no_relevant = sorted(q for q in answerable_ids if not relevant[q])
    no_answer_with_relevant = sorted(q["id"] for q in questions
                                     if q["id"] not in answerable_ids and relevant[q["id"]])
    scored_ids = answerable_ids - set(no_relevant)

    embed_ms, query_tokens = measure_query_embeddings(embedder, [q["question"] for q in questions])
    embedder.embed([q["question"] for q in questions], input_type="query")  # warm the cache in one call
    query_tokens_each = query_tokens / len(questions)

    runs = [(Mode.keyword, None), (Mode.vector, None), (Mode.hybrid, None)]
    runs += [(Mode.hybrid_rerank, m) for m in rerank_models]
    modes = {}
    for mode, rerank_model in runs:
        if rerank_model:
            embedder.rerank_model = rerank_model
        u = embedder.usage
        tokens_before = u.rerank_tokens + u.rerank_tokens_cached
        per_question, latencies, unjudged = [], [], 0
        for q in questions:
            wait_before, cached_before = u.wait_seconds, u.rerank_seconds_cached
            t0 = time.perf_counter()
            hits = index.search(q["question"], k=DEPTH, mode=mode)
            # Rate-limit waits measure our Voyage plan, not search speed. Leave them out.
            elapsed = (time.perf_counter() - t0 - (u.wait_seconds - wait_before)) * 1000
            # A cached rerank answer took ~0 ms here; add back what the live call took.
            elapsed += (u.rerank_seconds_cached - cached_before) * 1000
            if mode is not Mode.keyword:
                elapsed += embed_ms  # the query embedding the cache skipped
            latencies.append(elapsed)
            ranked = [h.evidence.id for h in hits]
            row = {"id": q["id"], "question": q["question"], "top5": ranked[:5],
                   "top_score": round(hits[0].score, 4) if hits else None}
            if judged is not None:
                # An unjudged item counts as not relevant. Pooling should leave none.
                missing = [i for i in ranked[:5] if i not in judged[q["id"]]]
                unjudged += len(missing)
                if missing:
                    row["unjudged_top5"] = missing
            if q["id"] in scored_ids:
                row.update(score_question(ranked, relevant[q["id"]]))
            per_question.append(row)

        # Billed plus cached tokens: what this many queries cost live.
        rerank_tokens = u.rerank_tokens + u.rerank_tokens_cached - tokens_before
        cost = voyage_cost_usd(embedder.model, query_tokens_each * len(questions)) if mode is not Mode.keyword else 0.0
        cost += voyage_cost_usd(rerank_model, rerank_tokens) if rerank_model else 0.0
        answer_rows = [r for r in per_question if "mrr" in r]
        na_rows = [r for r in per_question if r["id"] not in answerable_ids]
        answer_tops = [r["top_score"] or 0.0 for r in answer_rows]
        na_tops = [r["top_score"] or 0.0 for r in na_rows]
        modes[mode_name(mode, rerank_model)] = {
            "metrics": mean_metrics(answer_rows),
            "latency_ms_median": round(statistics.median(latencies), 1),
            "latency_ms_p95": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 1),
            "cost_usd_per_1000_queries": round(cost / len(questions) * 1000, 4),
            "rerank_tokens": rerank_tokens,
            "unjudged_in_top5": unjudged if judged is not None else None,
            "answerable_top_score": {"min": min(answer_tops, default=None),
                                     "median": statistics.median(answer_tops) if answer_tops else None},
            "no_answer_top_scores": {r["id"]: r["top_score"] for r in na_rows},
            "cutoff_check": cutoff_check(answer_tops, na_tops),
            "questions": per_question,
        }

    gate_name = mode_name(GATE_MODE, rerank_models[0])
    return {
        "dataset": data["dataset"],
        "built_on": data["built_on"],
        "embed_model": embedder.model,
        "rerank_models": rerank_models,
        "chunking": chunking.value,
        "labels": labels,
        "answerable_questions": len(scored_ids),
        "no_answer_questions": len(questions) - len(answerable_ids),
        "answerable_without_relevant_items": no_relevant,
        "no_answer_with_relevant_items": no_answer_with_relevant,
        "index_build": build,
        "precision@5_ceiling": precision_ceiling({q: relevant[q] for q in scored_ids}),
        "query_embed_ms_mean": round(embed_ms, 1),
        "modes": modes,
        "gate": evaluate_gate(gate_name, modes[gate_name]["metrics"]),
    }


def render(result: dict) -> str:
    g = result["gate"]
    label_note = {"pooled": "pooled labels (judge label 2 = relevant, see qrels.json)",
                  "pooled_v2": "pooled labels v2 (judge label 2 = relevant, rubric v2, see qrels_v2.json)",
                  "answer_key": "answer-key labels (a problem's evidence IDs)"}[result["labels"]]
    lines = [
        f"# Retrieval eval: {result['dataset']} on {result['built_on']}",
        "",
        f"Embedding `{result['embed_model']}`, rerankers {', '.join(f'`{m}`' for m in result['rerank_models'])}. "
        f"Chunking `{result['chunking']}`, {label_note}.",
        f"{result['answerable_questions']} answerable questions scored, {result['no_answer_questions']} with no answer.",
        f"Index build: {result['index_build']['items']} items, {result['index_build']['searchable']} searchable, "
        f"in {result['index_build']['seconds']}s, {result['index_build']['embed_tokens_billed']} tokens billed this run "
        f"(0 means every vector came from the cache).",
    ]
    c = result["index_build"].get("contextualize")
    if c:
        lines.append(
            f"Context lines (`{c['model']}`): {c['chunks']} chunks, {c['live_calls']} written this run, "
            f"{c['disk_hits']} read from the disk cache. One-off cost ${c['cost_usd']:.4f} "
            f"(${c['cost_without_caching_usd']:.4f} without prompt caching, saving ${c['savings_usd']:.4f}). "
            f"Tokens: {c['input_tokens']} uncached input, {c['cache_write_tokens']} cache write, "
            f"{c['cache_read_tokens']} cache read, {c['output_tokens']} output.")
    lines += [
        "",
        f"A perfect retriever scores {result['precision@5_ceiling']} on precision@5 with these labels "
        f"(some questions have fewer than 5 relevant items). Capped precision@5 divides by "
        f"min(5, relevant) instead, so perfect is 1.0.",
    ]
    if result["answerable_without_relevant_items"]:
        lines.append(f"Left out of the averages (no item labelled relevant): "
                     f"{', '.join(result['answerable_without_relevant_items'])}.")
    if result["no_answer_with_relevant_items"]:
        lines.append(f"No-answer questions where the judge found a relevant item: "
                     f"{', '.join(result['no_answer_with_relevant_items'])}.")
    lines += [
        "",
        "| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries | Unjudged in top 5 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, m in result["modes"].items():
        x = m["metrics"]
        unj = "n/a" if m["unjudged_in_top5"] is None else m["unjudged_in_top5"]
        lines.append(f"| {name} | {x['hit@5']:.3f} | {x['precision@5']:.3f} | {x['capped_precision@5']:.3f} | {x['recall@20']:.3f} | "
                     f"{x['mrr']:.3f} | {m['latency_ms_median']} ms ({m['latency_ms_p95']} ms) | "
                     f"${m['cost_usd_per_1000_queries']:.4f} | {unj} |")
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
    lines += ["", "## Questions reported on their own", "",
              "| Question | Mode | precision@5 | hit@5 | MRR | Top 5 |", "| --- | --- | --- | --- | --- | --- |"]
    for qid in FOCUS_QUESTIONS:
        for name, m in result["modes"].items():
            r = next((x for x in m["questions"] if x["id"] == qid and "mrr" in x), None)
            if r:
                lines.append(f"| {qid} \"{r['question']}\" | {name} | {r['precision@5']:.1f} | "
                             f"{r['hit@5']:.0f} | {r['mrr']:.2f} | {', '.join(r['top5'])} |")
    lines += ["", f"## Weakest questions ({g['mode']}, precision@5 below 0.6)", ""]
    for r in result["modes"][g["mode"]]["questions"]:
        if "precision@5" in r and r["precision@5"] < 0.6:
            lines.append(f"- {r['id']} \"{r['question']}\": p@5 {r['precision@5']:.1f}, top 5 {r['top5']}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare retrieval modes on retrieval_v1.")
    parser.add_argument("--rerank-models", default=settings.rerank_model,
                        help="comma-separated; the first one is gated (default: config's reranker)")
    parser.add_argument("--chunking", choices=[c.value for c in Chunking], default=Chunking.qa.value)
    parser.add_argument("--labels", choices=["pooled_v2", "pooled", "answer_key"], default="pooled_v2")
    args = parser.parse_args()
    if not settings.voyage_api_key:
        sys.exit("VOYAGE_API_KEY is not set.")
    if args.chunking == Chunking.contextual.value and not settings.api_key:
        sys.exit("Contextual chunking needs SPECWRIGHT_API_KEY (or a full disk cache in .cache/contexts).")
    models = [m.strip() for m in args.rerank_models.split(",") if m.strip()]
    result = run(models, Chunking(args.chunking), args.labels)
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    stem = RESULTS_DIR / (f"{stamp}_{result['dataset']}_{result['embed_model']}_"
                          f"{args.chunking}_{args.labels}")
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = render(result)
    with_ext(stem, ".md").write_text(report, encoding="utf-8")
    print(report)
    sys.exit(0 if result["gate"]["passed"] else 1)


if __name__ == "__main__":
    main()
