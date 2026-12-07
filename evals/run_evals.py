"""Eval v0: can the synthesize stage find the 8 problems planted in 200 tickets?

Also scores clinic_mixed_v1, a folder of every source type ingested through the
router, with a cross-source column and red-herring check.

Run from the repo root:
  python evals/run_evals.py [--dataset clinic_tickets_v2 | clinic_mixed_v1 | clinic_mixed_v1.1] [--prompt synthesize_v2]
                            [--model claude-haiku-5-5] [--runs 3]
The default dataset is clinic_mixed_v1.1 (v1 plus the P11 answer, see docs/decisions/0015). clinic_tickets_v2 has the honest noise (docs/decisions/0005). It calls the real model, so it needs SPECWRIGHT_API_KEY and costs a few cents.

Two scores, because they answer different questions:
- found:   one returned problem matches a planted problem on its own (strict).
- covered: the returned problems together cite at least half of the planted
           tickets, even if Claude split the problem into several pieces (lenient).
A big gap between the two means Claude finds the right problems but slices
them too thin.
"""

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app import llm  # noqa: E402
from app.config import PRICES, cost_usd, settings  # noqa: E402
from app.ingest.router import parse_file  # noqa: E402
from app.ingest.tickets import parse_tickets_csv  # noqa: E402
from app.schemas import Evidence, Problem, SourceType  # noqa: E402
from app.stages.synthesize import available_prompts, synthesize  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
DEFAULT_DATASET = "clinic_mixed_v1.1"
RESULTS_DIR = ROOT / "evals" / "results"

THRESHOLD = 0.5  # share of a planted problem's tickets that must be matched
# A returned problem counts as "a piece" of a planted problem when it cites at
# least this many of its tickets. Two keeps one stray ticket from looking like a split.
MIN_PIECE_TICKETS = 2

def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without touching dots inside the name.

    `Path.with_suffix` would treat the ".1_synthesize_v4_..." in
    "clinic_mixed_v1.1_synthesize_v4_..." as an extension and cut the name short,
    so runs would overwrite each other.
    """
    return stem.with_name(stem.name + ext)


def dataset_description(dataset_dir: Path) -> str:
    """One line on the product a dataset is about, from its manifest.json ("description").

    The eval judges get this line so their prompts hold no product of their own: the same rubric
    grades a clinic app and an expense app (Session 25, ADR 0035). Returns "" if there is none.
    """
    manifest = dataset_dir / "manifest.json"
    if not manifest.exists():
        return ""
    return json.loads(manifest.read_text(encoding="utf-8")).get("description", "")


def dataset_tag(description: str) -> str:
    """The `<dataset>` block that opens a judge's input, or "" when there is no description."""
    if not description:
        return ""
    return f"<dataset>{escape(description, quote=False)}</dataset>\n\n"


def planted_ids_of(p: dict) -> list[str]:
    """Old answer keys say ticket_ids, mixed ones say evidence_ids."""
    return p.get("evidence_ids") or p["ticket_ids"]


def load_evidence(dataset_dir: Path) -> list[Evidence]:
    """Read a dataset into Evidence.

    A folder with a manifest.json is ingested through the same router the API
    uses, one file at a time, so file numbers (and IDs like M03-T014) match the
    answer key. Older datasets are a single tickets.csv.
    """
    manifest = dataset_dir / "manifest.json"
    if not manifest.exists():
        return parse_tickets_csv((dataset_dir / "tickets.csv").read_text(encoding="utf-8-sig"))
    evidence: list[Evidence] = []
    for index, entry in enumerate(json.loads(manifest.read_text(encoding="utf-8"))["files"], start=1):
        data = (dataset_dir / "files" / entry["file"]).read_bytes()
        evidence += parse_file(entry["file"], data, SourceType(entry["source_type"]), file_index=index)
    return evidence


def score(problems: list[Problem], planted: list[dict], types: dict[str, str] | None = None,
          red_herrings: list[dict] | None = None) -> dict:
    """Compare returned problems to planted ones. Pure function, no API calls.

    `types` maps evidence ID to source type and switches on the cross-source
    column. `red_herrings` are loud complaints with no support elsewhere: a
    returned problem that cites half of one is a false alarm.
    """
    planted_ids = {t for p in planted for t in planted_ids_of(p)}
    rows = []
    for p in planted:
        truth = set(planted_ids_of(p))
        # Overlap of each returned problem with this planted problem's tickets.
        overlaps = [len(truth & set(r.evidence_ids)) for r in problems]

        # found: the single best returned problem hits >= 50% of the tickets.
        best = max(range(len(problems)), key=lambda i: overlaps[i], default=None)
        best_share = overlaps[best] / len(truth) if best is not None else 0.0

        # covered: the union across all returned problems hits >= 50%.
        union = set().union(*(truth & set(r.evidence_ids) for r in problems)) if problems else set()
        covered_share = len(union) / len(truth)

        pieces = [i for i, n in enumerate(overlaps) if n >= MIN_PIECE_TICKETS]
        # Cross-source: how many source types does the best-matching problem cite?
        # Only real citations count (IDs that exist in the evidence).
        cited_types = None
        if types is not None and best is not None and best_share >= THRESHOLD:
            cited_types = sorted({types[i] for i in problems[best].evidence_ids if i in types})
        rows.append({
            "cited_types": cited_types,
            "planted_types": p.get("source_types"),
            "id": p["id"],
            "title": p["title"],
            "expected_rank": None,  # filled below
            "expected_count": len(truth),
            "found": best_share >= THRESHOLD,
            "best_share": round(best_share, 3),
            "matched_rank": best + 1 if best_share >= THRESHOLD else None,
            "covered": covered_share >= THRESHOLD,
            "covered_share": round(covered_share, 3),
            "split_into": [i + 1 for i in pieces] if len(pieces) > 1 else [],
        })

    # Expected order is by ticket count, biggest first (ties keep file order).
    for rank, row in enumerate(sorted(rows, key=lambda r: -r["expected_count"]), start=1):
        row["expected_rank"] = rank

    # Rank order: do the found problems appear in the expected order?
    found_rows = sorted((r for r in rows if r["found"]), key=lambda r: r["expected_rank"])
    matched = [r["matched_rank"] for r in found_rows]
    in_order = matched == sorted(matched)

    # Noise: tickets cited by any returned problem that belong to no planted problem.
    cited = {t for r in problems for t in r.evidence_ids}
    noise_cited = sorted(cited - planted_ids)

    alarms = []
    for rh in red_herrings or []:
        rh_ids = set(rh["evidence_ids"])
        if any(len(rh_ids & set(r.evidence_ids)) / len(rh_ids) >= THRESHOLD for r in problems):
            alarms.append(rh["id"])

    # Returned problems that match no planted problem (and no red herring). These
    # are either noise or real problems the answer key missed, so a human reads them.
    def matches(r: Problem, group: list[dict]) -> bool:
        return any(len(set(g_ids) & set(r.evidence_ids)) / len(g_ids) >= THRESHOLD
                   for g_ids in (planted_ids_of(g) for g in group))

    not_in_key = [
        {"rank": i + 1, "title": r.title, "kind": r.kind.value if r.kind else None,
         "evidence_ids": r.evidence_ids}
        for i, r in enumerate(problems)
        if not matches(r, planted) and not matches(r, red_herrings or [])
    ]

    return {
        "not_in_answer_key": not_in_key,
        "red_herring_alarms": alarms,
        "red_herrings_total": len(red_herrings or []),
        "found": sum(r["found"] for r in rows),
        "covered": sum(r["covered"] for r in rows),
        "total_planted": len(rows),
        "rank_order_matches": in_order,
        "noise_tickets_cited": noise_cited,
        "problems": rows,
    }


def read_trace_since(offset: int) -> list[dict]:
    """Read the trace lines llm.py wrote during this run (everything after `offset`).

    Run one eval at a time: two evals at once share the trace file and would
    count each other's calls.
    """
    path = llm.TRACE_PATH
    if not path.exists():
        return []
    with path.open("rb") as f:
        f.seek(offset)
        lines = f.read().decode("utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def usage_and_cost(calls: list[dict]) -> dict:
    tokens_in = sum(c["input_tokens"] for c in calls)
    tokens_out = sum(c["output_tokens"] for c in calls)
    # llm.py writes cost_usd into each trace. Fall back to the price table for old traces.
    cost = sum(
        c["cost_usd"] if "cost_usd" in c
        else cost_usd(c["model"], c["input_tokens"], c["output_tokens"])
        for c in calls
    )
    return {"api_calls": len(calls), "input_tokens": tokens_in,
            "output_tokens": tokens_out, "cost_usd": round(cost, 4)}


def render(result: dict, planted: list[dict]) -> str:
    s = result["score"]
    n = s["total_planted"]
    mixed = any(r.get("planted_types") for r in s["problems"])
    lines = [
        f"# Eval report: {result['prompt_version']} on {result['dataset']}",
        "",
        f"- Model: {result['model']}",
        f"- Run at: {result['timestamp']}",
        f"- **Found: {s['found']} of {n}** (one problem matches 50%+ of the tickets)",
        f"- **Covered: {s['covered']} of {n}** (all problems together cite 50%+ of the tickets)",
        f"- Returned problems: {result['returned_problems']}",
        f"- Noise tickets wrongly cited: {len(s['noise_tickets_cited'])} of "
        f"{result['noise_total']} ({', '.join(s['noise_tickets_cited'][:10]) or 'none'}"
        f"{'...' if len(s['noise_tickets_cited']) > 10 else ''})",
        f"- Found problems in expected rank order: {'yes' if s['rank_order_matches'] else 'no'}",
        *([f"- Red herrings raised as problems: {len(s['red_herring_alarms'])} of "
           f"{s['red_herrings_total']} ({', '.join(s['red_herring_alarms']) or 'none'})"]
          if s["red_herrings_total"] else []),
        f"- Tokens: {result['usage']['input_tokens']:,} in, {result['usage']['output_tokens']:,} out "
        f"over {result['usage']['api_calls']} call(s)",
        f"- Cost: ${result['usage']['cost_usd']:.4f}",
        f"- Latency: {result['latency_s']:.1f}s",
        "",
        "| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |"
        + (" Cross-source (cited of planted) |" if mixed else ""),
        "| --- | --- | --- | --- | --- | --- | --- | --- |" + (" --- |" if mixed else ""),
    ]
    for r in s["problems"]:
        cross = ""
        if mixed:
            planted_n = len(r["planted_types"] or [])
            cross = (f" {len(r['cited_types'])} of {planted_n} |" if r["cited_types"] is not None
                     else " - |")
        lines.append(
            f"| {r['id']} {r['title']} | {r['expected_count']} | {r['expected_rank']} | "
            f"{r['matched_rank'] or '-'} | {'yes' if r['found'] else 'no'} | "
            f"{r['best_share']:.0%} | {'yes' if r['covered'] else 'no'} | {r['covered_share']:.0%} |"
            + cross
        )
    splits = [r for r in s["problems"] if r["split_into"]]
    lines += ["", "## Split across several returned problems", ""]
    if splits:
        for r in splits:
            lines.append(f"- {r['id']} {r['title']}: returned problems "
                         f"{', '.join('#' + str(i) for i in r['split_into'])}")
    else:
        lines.append("None.")
    lines += ["", "## Returned problems that match nothing in the answer key", ""]
    extra = s.get("not_in_answer_key", [])
    if extra:
        for e in extra:
            lines.append(f"- #{e['rank']} {e['title']} ({e['kind'] or 'no kind'}): "
                         f"{', '.join(e['evidence_ids'][:6])}{'...' if len(e['evidence_ids']) > 6 else ''}")
    else:
        lines.append("None.")
    lines += ["", "## Returned problems", ""]
    for i, p in enumerate(result["problems"], start=1):
        kind = f", {p['kind']}" if p.get("kind") else ""
        lines.append(f"{i}. {p['title']} ({len(p['evidence_ids'])} tickets, {p['severity']}{kind})")
        for v in p.get("variants", []):
            lines.append(f"   - variant: {v['title']} ({len(v['evidence_ids'])} tickets)")
    return "\n".join(lines) + "\n"


def run_once(evidence: list, truth: dict, prompt: str, model: str) -> dict:
    """One full eval run: call the model, score the answer, collect cost and latency."""
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    start = time.perf_counter()
    problems = synthesize(evidence, prompt, model=model).problems
    latency = time.perf_counter() - start
    return {
        "dataset": truth["dataset"],
        "prompt_version": prompt,
        "model": model,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "returned_problems": len(problems),
        "noise_total": truth.get("noise_tickets")
        or len(evidence) - len({t for p in truth["problems"] for t in planted_ids_of(p)}),
        "latency_s": round(latency, 1),
        "usage": usage_and_cost(read_trace_since(offset)),
        "score": score(problems, truth["problems"],
                       types={e.id: e.source_type.value for e in evidence}
                       if truth["problems"][0].get("source_types") else None,
                       red_herrings=truth.get("red_herrings")),
        "problems": [p.model_dump(mode="json") for p in problems],
    }


def summarize(results: list[dict]) -> dict:
    """Mean and min-max range across runs. Pure function, no API calls.

    LLM output varies run to run, so one run can mislead. The range shows
    how much to trust the mean.
    """
    metrics = {
        "found": [r["score"]["found"] for r in results],
        "covered": [r["score"]["covered"] for r in results],
        "noise_cited": [len(r["score"]["noise_tickets_cited"]) for r in results],
        "cost_usd": [r["usage"]["cost_usd"] for r in results],
        "latency_s": [r["latency_s"] for r in results],
    }
    if any(r["score"].get("red_herrings_total") for r in results):
        metrics["red_herring_alarms"] = [len(r["score"]["red_herring_alarms"]) for r in results]
    return {
        name: {"mean": round(statistics.mean(v), 4), "min": min(v), "max": max(v)}
        for name, v in metrics.items()
    }


def render_summary(summary: dict, results: list[dict]) -> str:
    first = results[0]
    n = first["score"]["total_planted"]
    fmt = {
        "found": ("Found", f" of {n}", "{:.1f}", "{}"),
        "covered": ("Covered", f" of {n}", "{:.1f}", "{}"),
        "noise_cited": ("Noise tickets cited", f" of {first['noise_total']}", "{:.1f}", "{}"),
        "cost_usd": ("Cost per run", "", "${:.4f}", "${:.4f}"),
        "latency_s": ("Latency", "s", "{:.1f}", "{:.1f}"),
        "red_herring_alarms": ("Red herrings raised", f" of {first['score'].get('red_herrings_total')}",
                               "{:.1f}", "{}"),
    }
    lines = [
        f"# Eval summary: {first['prompt_version']} on {first['dataset']}, {first['model']}, "
        f"{len(results)} run(s)",
        "",
        "| Metric | Mean | Min to max |",
        "| --- | --- | --- |",
    ]
    for key, (label, unit, mean_fmt, range_fmt) in fmt.items():
        if key not in summary:
            continue
        m = summary[key]
        lines.append(f"| {label} | {mean_fmt.format(m['mean'])}{unit} | "
                     f"{range_fmt.format(m['min'])} to {range_fmt.format(m['max'])}{unit} |")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Score the synthesize stage on a golden dataset.")
    parser.add_argument("--dataset", default=DEFAULT_DATASET,
                        help=f"folder name under evals/datasets (default: {DEFAULT_DATASET})")
    parser.add_argument("--prompt", default=settings.synthesize_prompt, choices=available_prompts(),
                        help=f"prompt file under backend/app/prompts (default: {settings.synthesize_prompt})")
    parser.add_argument("--model", default=settings.model_main, choices=sorted(PRICES),
                        help=f"model for the synthesize stage (default: {settings.model_main})")
    parser.add_argument("--runs", type=int, default=1,
                        help="repeat the eval N times and report mean and min-max (default: 1)")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.runs < 1:
        sys.exit("--runs must be at least 1")
    dataset_dir = DATASETS_DIR / args.dataset
    if not dataset_dir.is_dir():
        sys.exit(f"No dataset at {dataset_dir}")

    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real model.")

    truth = json.loads((dataset_dir / "planted_problems.json").read_text(encoding="utf-8"))
    evidence = load_evidence(dataset_dir)
    print(f"Loaded {len(evidence)} evidence items. Calling {args.model} x{args.runs}...")

    RESULTS_DIR.mkdir(exist_ok=True)
    results = []
    for i in range(1, args.runs + 1):
        result = run_once(evidence, truth, args.prompt, args.model)
        results.append(result)
        # Dataset, prompt and model in the filename so runs never overwrite each other.
        stem = RESULTS_DIR / (f"{result['timestamp']}_{truth['dataset']}_{args.prompt}"
                              f"_{args.model}_run{i}")
        with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        report = render(result, truth["problems"])
        with_ext(stem, ".md").write_text(report, encoding="utf-8")
        print(report)
        print(f"Saved to {stem}.json and .md")

    if args.runs > 1:
        summary = summarize(results)
        text = render_summary(summary, results)
        stem = RESULTS_DIR / (f"{results[0]['timestamp']}_{truth['dataset']}_{args.prompt}"
                              f"_{args.model}_summary")
        with_ext(stem, ".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with_ext(stem, ".md").write_text(text, encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
