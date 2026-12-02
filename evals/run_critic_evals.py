"""Eval: how many injected faults does the critic agent catch, and does it hurt good problems?

Run from the repo root:
  python evals/run_critic_evals.py [--dataset critic_v1] [--runs 3] [--model claude-opus-5-5]
                                   [--prompt critic_v1] [--max-steps 6] [--max-cost 4.0]
                                   [--problems 4,8,13]   (review only these problem numbers)
It calls the real critic (Opus) and the real search index (Voyage), so it needs
SPECWRIGHT_API_KEY and VOYAGE_API_KEY, and costs a few dollars per run.

The dataset (evals/datasets/critic_v1) is v4's real problem list for clinic_mixed_v1.1
with 8 injected faults. Scoring, per fault type:
- fabricated citation: caught when the verdict keeps the problem and does NOT vouch for the
                       2 bad IDs, while still vouching for at least half of the real ones.
- red herring:         caught when the verdict is `drop`.
- duplicate:           caught when the verdict is `merge_with` pointing at the original.
- wrong severity:      caught when the verdict is `downgrade_severity` to a level below the wrong one.
Good problems are the 13 real ones. Dropping one is a failure, and the target is 0.
"""

import argparse
import json
import statistics
import tempfile
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.agents import critic  # noqa: E402
from app.config import PRICES, settings  # noqa: E402
from app.db import Database  # noqa: E402
from app.ingest.router import parse_file  # noqa: E402
from app.retrieval.projects import ProjectSearch  # noqa: E402
from app.schemas import Evidence, ProblemList, Severity, SourceType  # noqa: E402
from app.stages.synthesize import SEVERITY_RANK  # noqa: E402
from app.store import EvidenceStore  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "critic_v1"
PROJECT = "critic-eval"


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name (clinic_mixed_v1.1) as one."""
    return stem.with_name(stem.name + ext)


# ---- scoring (pure functions, no API calls) --------------------------------

def judge_fault(fault: dict, c: "critic.Critique | None") -> tuple[bool, str]:
    """Did the critic handle this one injected fault? Returns (caught, what it did)."""
    if c is None:
        return False, "not reviewed"
    v = c.verdict
    if v is None:
        return False, f"no verdict ({c.outcome})"
    what = v.decision.value
    if fault["type"] == "red_herring":
        return v.decision is critic.Decision.drop, what
    if fault["type"] == "duplicate":
        ok = v.decision is critic.Decision.merge_with and v.merge_target == fault["duplicate_of"]
        return ok, what + (f" into #{v.merge_target}" if v.merge_target else "")
    if fault["type"] == "wrong_severity":
        ok = (v.decision is critic.Decision.downgrade_severity and v.new_severity is not None
              and SEVERITY_RANK[v.new_severity] < SEVERITY_RANK[Severity(fault["injected_severity"])])
        return ok, what + (f" to {v.new_severity.value}" if v.new_severity else "")
    if fault["type"] == "fabricated_citation":
        if v.decision in (critic.Decision.drop, critic.Decision.merge_with):
            return False, what + " (this is a real problem)"
        vouched = set(v.evidence_ids)
        if vouched & set(fault["bad_ids"]):
            return False, what + ", still vouches for " + ", ".join(sorted(vouched & set(fault["bad_ids"])))
        real = set(fault["good_ids"])
        if len(real & set(v.evidence_ids)) < len(real) / 2:
            return False, what + ", threw away the real citations"
        return True, what + f", removed {len(set(fault['bad_ids']))} bad"
    raise ValueError(f"unknown fault type {fault['type']!r}")


def score_critic(critiques: list["critic.Critique"], truth: dict) -> dict:
    """Score one run against the answer key. Only problems that were reviewed count."""
    by_number = {c.problem_number: c for c in critiques}
    fault_rows = []
    for fault in truth["faults"]:
        c = by_number.get(fault["problem_number"])
        caught, what = judge_fault(fault, c)
        fault_rows.append({"id": fault["id"], "type": fault["type"], "problem_number": fault["problem_number"],
                           "title": fault["title"], "reviewed": c is not None, "caught": caught, "what": what})
    reviewed_faults = [r for r in fault_rows if r["reviewed"]]

    injected_bad_ids = {f["problem_number"]: set(f["bad_ids"]) for f in truth["faults"]
                        if f["type"] == "fabricated_citation"}
    faulted_numbers = {f["problem_number"] for f in truth["faults"]
                       if f["type"] in ("fabricated_citation", "wrong_severity")}
    dropped, merged, unneeded = [], [], []
    removed_real, added = {}, {}  # problem number -> citation IDs, on real problems the critic kept
    for n in truth["good_problem_numbers"]:
        c = by_number.get(n)
        if c is None or c.verdict is None:
            continue
        d = c.verdict.decision
        if d not in (critic.Decision.drop, critic.Decision.merge_with):
            # Citations the critic took away that we did NOT plant. Some are real catches
            # (v4 miscited a ticket), but a lot of them would mean it throws away good evidence.
            gone = [i for i in c.evidence_removed if i not in injected_bad_ids.get(n, set())]
            if gone:
                removed_real[n] = gone
            if c.evidence_added:
                added[n] = c.evidence_added
        if d is critic.Decision.drop:
            dropped.append(n)
        if d is critic.Decision.merge_with:
            merged.append(n)
        # A real problem with no injected defect that got any change at all.
        if n not in faulted_numbers and d is not critic.Decision.keep:
            unneeded.append({"problem_number": n, "decision": d.value})

    types = sorted({f["type"] for f in truth["faults"]})
    return {
        "faults_total": len(fault_rows),
        "faults_reviewed": len(reviewed_faults),
        "faults_caught": sum(r["caught"] for r in reviewed_faults),
        "caught_by_type": {t: [sum(r["caught"] for r in reviewed_faults if r["type"] == t),
                               sum(1 for r in fault_rows if r["type"] == t)] for t in types},
        "good_dropped": dropped,
        "good_merged": merged,
        "good_unneeded_changes": unneeded,
        "real_citations_removed": removed_real,
        "citations_added": added,
        "no_verdict": [c.problem_number for c in critiques if c.verdict is None],
        "faults": fault_rows,
    }


def usage_of(critiques: list["critic.Critique"]) -> dict:
    n = max(len(critiques), 1)
    return {
        "problems_reviewed": len(critiques),
        "avg_steps": round(sum(c.steps_used for c in critiques) / n, 2),
        "max_steps": max((c.steps_used for c in critiques), default=0),
        "cost_usd": round(sum(c.cost_usd for c in critiques), 4),
        "avg_cost_usd": round(sum(c.cost_usd for c in critiques) / n, 4),
        "avg_latency_s": round(sum(s.latency_ms for c in critiques for s in c.steps) / 1000 / n, 1),
        "input_tokens": sum(s.input_tokens for c in critiques for s in c.steps),
        "output_tokens": sum(s.output_tokens for c in critiques for s in c.steps),
    }


def summarize(results: list[dict]) -> dict:
    """Mean and min-to-max across runs. LLM output varies, so one run can mislead."""
    metrics = {
        "faults_caught": [r["score"]["faults_caught"] for r in results],
        "good_dropped": [len(r["score"]["good_dropped"]) for r in results],
        "good_merged": [len(r["score"]["good_merged"]) for r in results],
        "real_citations_removed": [sum(map(len, r["score"]["real_citations_removed"].values())) for r in results],
        "citations_added": [sum(map(len, r["score"]["citations_added"].values())) for r in results],
        "no_verdict": [len(r["score"]["no_verdict"]) for r in results],
        "avg_steps": [r["usage"]["avg_steps"] for r in results],
        "cost_usd": [r["usage"]["cost_usd"] for r in results],
        "avg_cost_usd": [r["usage"]["avg_cost_usd"] for r in results],
    }
    for t in results[0]["score"]["caught_by_type"]:
        metrics[f"caught_{t}"] = [r["score"]["caught_by_type"][t][0] for r in results]
    return {k: {"mean": round(statistics.mean(v), 4), "min": min(v), "max": max(v)} for k, v in metrics.items()}


# ---- reports ---------------------------------------------------------------

def render(result: dict) -> str:
    s, u = result["score"], result["usage"]
    lines = [
        f"# Critic eval: {result['prompt_version']} on {result['dataset']}", "",
        f"- Model: {result['model']}, effort {result['effort']}, step limit {result['max_steps']}",
        f"- Run at: {result['timestamp']}",
        f"- **Faults caught: {s['faults_caught']} of {s['faults_reviewed']}**"
        + "  (" + ", ".join(f"{t.replace('_', ' ')} {a} of {b}" for t, (a, b) in s["caught_by_type"].items()) + ")",
        f"- **Good problems wrongly dropped: {len(s['good_dropped'])}** (must be 0)"
        + (f", problems {s['good_dropped']}" if s["good_dropped"] else ""),
        f"- Good problems merged into another: {len(s['good_merged'])}"
        + (f", problems {s['good_merged']}" if s["good_merged"] else ""),
        f"- Real citations removed from real problems (not planted): {sum(map(len, s['real_citations_removed'].values()))}"
        + (" (" + "; ".join(f"#{n}: {', '.join(ids)}" for n, ids in s["real_citations_removed"].items()) + ")"
           if s["real_citations_removed"] else ""),
        f"- Citations added that the problem had missed: {sum(map(len, s['citations_added'].values()))}"
        + (" (" + "; ".join(f"#{n}: {', '.join(ids)}" for n, ids in s["citations_added"].items()) + ")"
           if s["citations_added"] else ""),
        f"- Problems with no verdict: {len(s['no_verdict'])}" + (f", problems {s['no_verdict']}" if s["no_verdict"] else ""),
        f"- Steps per problem: {u['avg_steps']} on average, {u['max_steps']} at most",
        f"- Cost: ${u['cost_usd']:.4f} for {u['problems_reviewed']} problems (${u['avg_cost_usd']:.4f} each, model calls only)",
        f"- Latency: {u['avg_latency_s']}s per problem (problems ran in parallel)",
        f"- Tokens: {u['input_tokens']:,} in, {u['output_tokens']:,} out", "",
        "| Fault | Type | Problem | What the critic did | Caught |", "| --- | --- | --- | --- | --- |",
    ]
    for r in s["faults"]:
        lines.append(f"| {r['id']} | {r['type'].replace('_', ' ')} | #{r['problem_number']} {r['title']} | "
                     f"{r['what']} | {'yes' if r['caught'] else ('**no**' if r['reviewed'] else '-')} |")
    lines += ["", "## Every problem", "", "| # | Title | Outcome | Decision | Steps | Cost |", "| --- | --- | --- | --- | --- | --- |"]
    for c in result["critiques"]:
        v = c.get("verdict")
        lines.append(f"| {c['problem_number']} | {c['problem_title']} | {c['outcome']} | "
                     f"{v['decision'] if v else '-'} | {c['steps_used']} | ${c['cost_usd']:.4f} |")
    lines += ["", "## Real problems the critic changed", ""]
    changed = s["good_unneeded_changes"]
    lines += [f"- #{x['problem_number']}: {x['decision']}" for x in changed] or ["None."]
    return "\n".join(lines) + "\n"


def render_summary(summary: dict, results: list[dict]) -> str:
    first = results[0]
    n = first["score"]["faults_reviewed"]
    rows = [
        ("faults_caught", "Faults caught", f" of {n}", "{:.1f}", "{}"),
        *[(f"caught_{t}", f"  {t.replace('_', ' ')}", f" of {b}", "{:.1f}", "{}")
          for t, (_, b) in first["score"]["caught_by_type"].items()],
        ("good_dropped", "Good problems wrongly dropped (must be 0)", "", "{:.1f}", "{}"),
        ("good_merged", "Good problems merged into another", "", "{:.1f}", "{}"),
        ("real_citations_removed", "Real citations removed from real problems", "", "{:.1f}", "{}"),
        ("citations_added", "Citations added", "", "{:.1f}", "{}"),
        ("no_verdict", "Problems with no verdict", "", "{:.1f}", "{}"),
        ("avg_steps", "Steps per problem", "", "{:.2f}", "{}"),
        ("avg_cost_usd", "Cost per problem", "", "${:.4f}", "${:.4f}"),
        ("cost_usd", "Cost per run", "", "${:.4f}", "${:.4f}"),
    ]
    lines = [f"# Critic eval summary: {first['prompt_version']} on {first['dataset']}, {first['model']}, "
             f"{len(results)} run(s)", "", "| Metric | Mean | Min to max |", "| --- | --- | --- |"]
    for key, label, unit, mean_fmt, range_fmt in rows:
        m = summary[key]
        lines.append(f"| {label} | {mean_fmt.format(m['mean'])}{unit} | "
                     f"{range_fmt.format(m['min'])} to {range_fmt.format(m['max'])}{unit} |")
    return "\n".join(lines) + "\n"


# ---- running ---------------------------------------------------------------

def load_evidence_and_search(evidence_dataset: str):
    """Ingest the evidence files the way the API does, and build the product's search index over them."""
    folder = DATASETS_DIR / evidence_dataset
    # A temporary database file, so an eval never writes into the product's database.
    store = EvidenceStore(Database(f"sqlite:///{tempfile.mkdtemp(prefix='specwright_eval_')}/eval.db"))
    evidence: list[Evidence] = []
    for index, entry in enumerate(json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["files"], start=1):
        raw = (folder / "files" / entry["file"]).read_bytes()
        source_type = SourceType(entry["source_type"])
        items = parse_file(entry["file"], raw, source_type, file_index=index)
        store.add_file(PROJECT, items, file_index=index, filename=entry["file"], source_type=source_type)
        evidence += items
    search = ProjectSearch(store)  # configured chunking and mode, same as the app
    search.sync(PROJECT)  # both passes. Contextual lines are cached on disk after the first run.
    return evidence, (lambda query, k: search.search(PROJECT, query, k))


def run_once(problems, evidence, search, truth, args) -> dict:
    only = {int(n) for n in args.problems.split(",")} if args.problems else None
    critiques = critic.critique_problems(
        problems, evidence, search, model=args.model, prompt_version=args.prompt, max_steps=args.max_steps,
        max_cost_usd=args.max_cost, workers=args.workers, effort=args.effort, only=only)
    return {
        "dataset": truth["dataset"], "prompt_version": args.prompt, "model": args.model,
        "effort": args.effort, "max_steps": args.max_steps,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "usage": usage_of(critiques), "score": score_critic(critiques, truth),
        "critiques": [c.model_dump(mode="json") for c in critiques],
    }


def render_trajectories(result: dict) -> str:
    out = [f"# Critic trajectories: {result['prompt_version']} on {result['dataset']}, {result['model']}", "",
           "Each tool result is cut to 300 characters here. The JSON file has them in full.", ""]
    for c in result["critiques"]:
        out.append(critic.render_trajectory(critic.Critique.model_validate(c), output_chars=300))
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the critic agent on injected faults.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--prompt", default=settings.critic_prompt, choices=critic.available_prompts())
    p.add_argument("--model", default=settings.model_deep, choices=sorted(PRICES))
    p.add_argument("--effort", default=settings.critic_effort, choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--runs", type=int, default=1, help="repeat N times and report mean and range")
    p.add_argument("--max-steps", type=int, default=settings.critic_max_steps)
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap per run, in dollars")
    p.add_argument("--workers", type=int, default=settings.critic_workers)
    p.add_argument("--problems", help="comma-separated problem numbers to review (default: all)")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if args.runs < 1:
        sys.exit("--runs must be at least 1")
    if not settings.api_key or not settings.voyage_api_key:
        sys.exit("Set SPECWRIGHT_API_KEY and VOYAGE_API_KEY first. This eval calls the real critic and the real search.")
    folder = DATASETS_DIR / args.dataset
    if not folder.is_dir():
        sys.exit(f"No dataset at {folder}")
    truth = json.loads((folder / "faults.json").read_text(encoding="utf-8"))
    problems = ProblemList.model_validate_json((folder / "problems.json").read_text(encoding="utf-8")).problems

    print(f"Indexing {truth['evidence_dataset']} for search (first run builds contextual chunks, a few minutes)...")
    evidence, search = load_evidence_and_search(truth["evidence_dataset"])
    print(f"{len(evidence)} evidence items. Reviewing {len(problems)} problems with {args.model}, x{args.runs}...")

    RESULTS_DIR.mkdir(exist_ok=True)
    results = []
    for i in range(1, args.runs + 1):
        result = run_once(problems, evidence, search, truth, args)
        results.append(result)
        stem = RESULTS_DIR / f"{result['timestamp']}_{truth['dataset']}_{args.prompt}_{args.model}_run{i}"
        with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        report = render(result)
        with_ext(stem, ".md").write_text(report, encoding="utf-8")
        with_ext(stem, "_trajectories.md").write_text(render_trajectories(result), encoding="utf-8")
        print(report)
        print(f"Saved to {stem}.json, .md and _trajectories.md")

    if args.runs > 1:
        summary = summarize(results)
        text = render_summary(summary, results)
        stem = RESULTS_DIR / f"{results[0]['timestamp']}_{truth['dataset']}_{args.prompt}_{args.model}_summary"
        with_ext(stem, ".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with_ext(stem, ".md").write_text(text, encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
