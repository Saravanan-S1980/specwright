"""Eval for the classify stage: can Haiku tell what kind of document a file is?

Run from the repo root:
  python evals/run_classify_evals.py [--dataset doc_types_v1] [--model claude-haiku-5-5] [--runs 3]
It calls the real model (30 small calls per run, a fraction of a cent), so it
needs SPECWRIGHT_API_KEY. Run one eval at a time: they share the trace file.

Reports accuracy and a confusion table: rows are the true type, columns are what
the model said. Everything off the diagonal is a mistake, and the table shows
which types get mixed up (interview vs transcript is the likely pair).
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

from run_evals import read_trace_since, usage_and_cost  # noqa: E402

from app import llm  # noqa: E402
from app.config import PRICES, settings  # noqa: E402
from app.ingest.preview import text_head  # noqa: E402
from app.schemas import SourceType  # noqa: E402
from app.stages import classify as classify_stage  # noqa: E402
from app.stages.classify import classify  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
DEFAULT_DATASET = "doc_types_v1"
RESULTS_DIR = ROOT / "evals" / "results"
TARGET = 0.95  # the Session 11 goal
TYPES = [t.value for t in SourceType]


def score(predictions: dict[str, str], labels: dict[str, str]) -> dict:
    """Accuracy and confusion table. Pure function, no API calls.

    A file with no prediction (the model failed) counts as wrong, under "none".
    """
    confusion = {t: {p: 0 for p in [*TYPES, "none"]} for t in TYPES}
    wrong = []
    for name, truth in labels.items():
        guess = predictions.get(name, "none")
        confusion[truth][guess] += 1
        if guess != truth:
            wrong.append({"file": name, "expected": truth, "got": guess})
    correct = len(labels) - len(wrong)
    return {
        "total": len(labels),
        "correct": correct,
        "accuracy": round(correct / len(labels), 4) if labels else 0.0,
        "confusion": confusion,
        "wrong": wrong,
    }


def render_confusion(confusion: dict) -> list[str]:
    cols = [c for c in [*TYPES, "none"] if any(row[c] for row in confusion.values())] or TYPES
    lines = ["| true \\ said | " + " | ".join(cols) + " |", "| --- |" + " --- |" * len(cols)]
    for truth, row in confusion.items():
        lines.append(f"| {truth} | " + " | ".join(str(row[c]) for c in cols) + " |")
    return lines


def render(result: dict) -> str:
    s = result["score"]
    lines = [
        f"# Classify eval: {result['dataset']}",
        "",
        f"- Model: {result['model']}",
        f"- Run at: {result['timestamp']}",
        f"- **Accuracy: {s['correct']} of {s['total']} ({s['accuracy']:.1%})**, target {TARGET:.0%}",
        f"- Cost: ${result['usage']['cost_usd']:.4f}, {result['latency_s']}s",
        "",
        "## Confusion table",
        "",
        *render_confusion(s["confusion"]),
    ]
    if s["wrong"]:
        lines += ["", "## Mistakes", ""]
        for w in s["wrong"]:
            reason = result["reasons"].get(w["file"], "")
            lines.append(f"- `{w['file']}`: expected {w['expected']}, got {w['got']}. Model said: {reason}")
    return "\n".join(lines) + "\n"


def run_once(dataset_dir: Path, labels: dict[str, str], model: str) -> dict:
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    start = time.perf_counter()
    predictions: dict[str, str] = {}
    reasons: dict[str, str] = {}
    for name in labels:
        data = (dataset_dir / "files" / name).read_bytes()
        try:
            result = classify(name, text_head(name, data), model=model)
        except llm.StructuredOutputError as exc:
            reasons[name] = f"model failed: {exc}"
            continue
        predictions[name] = result.source_type.value
        reasons[name] = result.reason
    return {
        "dataset": dataset_dir.name,
        "model": model,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "latency_s": round(time.perf_counter() - start, 1),
        "usage": usage_and_cost(read_trace_since(offset)),
        "score": score(predictions, labels),
        "reasons": reasons,
    }


def summarize(results: list[dict]) -> dict:
    """Mean and min-max across runs. LLM output varies, so one run can mislead."""
    metrics = {
        "accuracy": [r["score"]["accuracy"] for r in results],
        "correct": [r["score"]["correct"] for r in results],
        "cost_usd": [r["usage"]["cost_usd"] for r in results],
        "latency_s": [r["latency_s"] for r in results],
    }
    return {n: {"mean": round(statistics.mean(v), 4), "min": min(v), "max": max(v)}
            for n, v in metrics.items()}


def render_summary(summary: dict, results: list[dict]) -> str:
    first, total = results[0], results[0]["score"]["total"]
    a, c = summary["accuracy"], summary["correct"]
    return "\n".join([
        f"# Classify summary: {first['dataset']}, {first['model']}, {len(results)} run(s)",
        "",
        "| Metric | Mean | Min to max |",
        "| --- | --- | --- |",
        f"| Accuracy | {a['mean']:.1%} | {a['min']:.1%} to {a['max']:.1%} |",
        f"| Correct | {c['mean']:.1f} of {total} | {c['min']} to {c['max']} |",
        f"| Cost per run | ${summary['cost_usd']['mean']:.4f} | "
        f"${summary['cost_usd']['min']:.4f} to ${summary['cost_usd']['max']:.4f} |",
        f"| Latency | {summary['latency_s']['mean']:.1f}s | "
        f"{summary['latency_s']['min']:.1f}s to {summary['latency_s']['max']:.1f}s |",
        "",
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the classify stage on labelled files.")
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--model", default=settings.model_fast, choices=sorted(PRICES))
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--prompt", default=classify_stage.PROMPT_VERSION,
                        choices=sorted(x.stem for x in classify_stage.PROMPT_PATH.parent.glob("classify_v*.md")),
                        help="which classifier prompt to score (default: the one the product uses)")
    args = parser.parse_args()
    if args.runs < 1:
        sys.exit("--runs must be at least 1")
    # Point the stage at the chosen prompt, so the same script can score an old version.
    classify_stage.PROMPT_VERSION = args.prompt
    classify_stage.PROMPT_PATH = classify_stage.PROMPT_PATH.with_name(f"{args.prompt}.md")
    dataset_dir = DATASETS_DIR / args.dataset
    if not dataset_dir.is_dir():
        sys.exit(f"No dataset at {dataset_dir}")
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real model.")

    labels = json.loads((dataset_dir / "labels.json").read_text(encoding="utf-8"))["labels"]
    print(f"Loaded {len(labels)} files. Calling {args.model} x{args.runs}...")

    RESULTS_DIR.mkdir(exist_ok=True)
    results = []
    for i in range(1, args.runs + 1):
        result = run_once(dataset_dir, labels, args.model)
        results.append(result)
        stem = RESULTS_DIR / f"{result['timestamp']}_{args.dataset}_{classify_stage.PROMPT_VERSION}_{args.model}_run{i}"
        stem.with_suffix(".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        report = render(result)
        stem.with_suffix(".md").write_text(report, encoding="utf-8")
        print(report)

    if args.runs > 1:
        summary = summarize(results)
        text = render_summary(summary, results)
        stem = RESULTS_DIR / f"{results[0]['timestamp']}_{args.dataset}_{classify_stage.PROMPT_VERSION}_{args.model}_summary"
        stem.with_suffix(".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        stem.with_suffix(".md").write_text(text, encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
