"""Eval: can the prototype builder turn an accepted design into a prototype that builds and passes its code checks?

Run from the repo root:
  python evals/run_prototype_evals.py [--dataset design_v1] [--runs 2] [--prompt prototype_builder_v1]
                                      [--max-turns 60] [--max-cost 6.0]
It takes the fixed accepted design in `datasets/design_v1/accepted_design.json` (11 screens, 4 message templates, 20 flows,
95 flow steps: the design the design eval wrote with all eight checks passing and no critic flag). It saves that design
in a throwaway database and accepts it through `DesignStore.accept`, the gate a PM meets, then runs the real builder:
an agent in the Claude Agent SDK harness that writes a Vite + React + TypeScript + Tailwind app and builds it. It
needs SPECWRIGHT_API_KEY and network access to the npm registry. A run takes several minutes and costs a few dollars.

Numbers the brief asks for, per run and as a mean:
- Build passes: did `npm run build`, run by our code after the agent stopped, produce dist/index.html?
- Check pass rate: of five code checks (build, routes, flow steps, story and criterion tags, no network calls), how many passed.
- Turns, cost and wall time, from the harness's own result message.

"Show me only flagged items with the reason." So `*_flagged.md` lists what failed and nothing else: each failed
check with its problems, each tool call the guard refused (the agent tried something outside its limits), and a run that
stopped on the turn limit, the cost cap or an error. A passing check is not listed. What the click-through really
does is Session 27's eval: these checks read source text.
"""

import argparse
import dataclasses
import json
import statistics
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.agents import prototype_builder as pb  # noqa: E402
from app.agents.design_critic import DesignReport  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Database  # noqa: E402
from app.designs import DesignStore  # noqa: E402
from app.prototypes import prototype_dir  # noqa: E402
from app.stages.design import DesignSpec, run_code_checks  # noqa: E402
from app.stages.prd import ScopeItem  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "design_v1"
CHECK_ORDER = ["build", "routes", "flow_steps", "traceability", "no_external_calls"]


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name as one."""
    return stem.with_name(stem.name + ext)


def load_accepted_design(dataset: str) -> tuple[DesignSpec, list[ScopeItem]]:
    """The dataset's design, taken through the real acceptance gate in a throwaway database. Exits if the gate refuses it."""
    data = json.loads((DATASETS_DIR / dataset / "accepted_design.json").read_text(encoding="utf-8"))
    spec = DesignSpec.model_validate(data["spec"])
    store = DesignStore(Database(f"sqlite:///{tempfile.mkdtemp(prefix='specwright_prototype_eval_')}/eval.db"))
    store.save(dataset, data["prd_version"], spec, run_code_checks(spec), DesignReport.model_validate(data["review"]))
    record = store.accept(dataset, 1, accepted_by="eval")  # raises DesignNotAcceptableError, and says why, if it isn't acceptable
    return record.spec, [ScopeItem.model_validate(s) for s in data["scope"]]


# ---- scoring (pure functions, no API calls) --------------------------------------

def score_run(report: dict, source_lines: int = 0) -> dict:
    """One run's numbers from a saved BuildReport (as a dict)."""
    checks = {c["name"]: c["passed"] for c in report["checks"]}
    passed = sum(checks.values())
    return {
        "outcome": report["outcome"], "stop_reason": report["stop_reason"], "build_passed": bool(checks.get("build")),
        "checks_passed": passed, "checks_total": len(checks), "check_pass_rate": round(passed / len(checks), 4) if checks else 0.0,
        "checks": checks, "turns": report["turns"], "tool_calls": report["tool_calls"], "cost_usd": report["cost_usd"],
        "wall_time_s": report["duration_s"], "denied_calls": len(report["denied"]), "files": len(report["files"]), "source_lines": source_lines,
    }


def summarize(scores: list[dict]) -> dict:
    n = len(scores)
    def mean(key: str) -> float:
        return round(statistics.mean(s[key] for s in scores), 4) if scores else 0.0
    return {
        "runs": n, "builds_passed": sum(s["build_passed"] for s in scores), "all_checks_passed_runs": sum(s["checks_passed"] == s["checks_total"] for s in scores),
        "check_pass_rate": mean("check_pass_rate"), "mean_turns": mean("turns"), "mean_cost_usd": mean("cost_usd"), "mean_wall_time_s": mean("wall_time_s"),
        "total_cost_usd": round(sum(s["cost_usd"] for s in scores), 4), "denied_calls": sum(s["denied_calls"] for s in scores),
    }


def count_lines(out_dir: Path) -> int:
    return sum(len(text.splitlines()) for text in pb.read_sources(out_dir).values())


# ---- the report -------------------------------------------------------------------

def render(result: dict) -> str:
    s = result["summary"]
    lines = [f"# Prototype eval: {result['dataset']}, {result['prompt']}, {result['model']}", "",
             f"{s['runs']} runs on the accepted design ({result['screens']} screens, {result['steps']} flow steps). "
             f"Limits: {result['max_turns']} turns, ${result['max_cost_usd']:.2f} per build.", "",
             "| Run | Outcome | Build | Checks | Turns | Tool calls | Cost | Wall time | Refused calls | Source lines |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, run in enumerate(result["runs"], start=1):
        sc = run["score"]
        lines.append(f"| {n} | {sc['outcome']} | {'pass' if sc['build_passed'] else 'FAIL'} | {sc['checks_passed']}/{sc['checks_total']} | {sc['turns']} | "
                     f"{sc['tool_calls']} | ${sc['cost_usd']:.2f} | {sc['wall_time_s'] / 60:.1f} min | {sc['denied_calls']} | {sc['source_lines']} |")
    lines += ["", "| Check | " + " | ".join(f"Run {n}" for n in range(1, s["runs"] + 1)) + " |", "| --- |" + " --- |" * s["runs"]]
    for name in CHECK_ORDER:
        lines.append(f"| {name} | " + " | ".join("pass" if r["score"]["checks"].get(name) else "FAIL" for r in result["runs"]) + " |")
    lines += ["", f"Mean over {s['runs']} runs: build passes {s['builds_passed']} of {s['runs']}, check pass rate {s['check_pass_rate']:.0%}, "
                  f"{s['mean_turns']:.0f} turns, ${s['mean_cost_usd']:.2f}, {s['mean_wall_time_s'] / 60:.1f} minutes. Total ${s['total_cost_usd']:.2f}.", ""]
    return "\n".join(lines)


def render_flagged(result: dict) -> str:
    """Only what failed or was refused, each with its reason. Nothing that passed."""
    lines = [f"# Flagged items: prototype eval {result['dataset']}, {result['prompt']}", "",
             "Only failed checks, refused tool calls and early stops are listed. Write your ruling after each: **right** (a real problem) or **wrong** (the check or the guard is too strict).", ""]
    items = 0
    for n, run in enumerate(result["runs"], start=1):
        report = run["report"]
        for check in report["checks"]:
            if not check["passed"]:
                items += 1
                lines += [f"## Run {n}: check `{check['name']}` failed", ""] + [f"- {p}" for p in check["problems"][:10]] + ["", "Ruling: ", ""]
        for d in report["denied"]:
            items += 1
            lines += [f"## Run {n}: the guard refused {d['tool']} `{d['detail']}`", "", f"Reason given to the agent: {d['reason']}", "", "Ruling: ", ""]
        if report["outcome"] != "finished":
            items += 1
            lines += [f"## Run {n}: stopped early ({report['outcome']})", "", f"Harness: {report['stop_reason'] or 'no result message'}. {report.get('error') or ''}", "", "Ruling: ", ""]
    if not items:
        lines.append("Nothing was flagged.")
    return "\n".join(lines) + "\n"


# ---- running ----------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the prototype builder: does the build pass, how many code checks pass, what it costs.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--prompt", default=settings.prototype_prompt, choices=pb.available_prompts())
    p.add_argument("--max-turns", type=int, default=settings.prototype_max_turns)
    p.add_argument("--max-cost", type=float, default=settings.prototype_max_cost_usd, help="cap for one build, in dollars")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real model.")
    if not (DATASETS_DIR / args.dataset / "accepted_design.json").is_file():
        sys.exit(f"No accepted_design.json in {DATASETS_DIR / args.dataset}")
    spec, scope = load_accepted_design(args.dataset)
    # The builder reads its limits from `settings`. Swap in a copy with this run's values, for this process only.
    pb.settings = dataclasses.replace(pb.settings, prototype_prompt=args.prompt, prototype_max_turns=args.max_turns, prototype_max_cost_usd=args.max_cost)
    steps = len(pb.required_ids(spec)["step_ids"])
    print(f"Accepted design: {len(spec.screens)} screens, {len(spec.messages)} messages, {steps} flow steps. Building {args.runs} prototype(s)...")

    runs = []
    for n in range(1, args.runs + 1):
        out_dir = prototype_dir(f"eval-{args.dataset}-run{n}", 1)
        report = pb.build_prototype(spec, scope, out_dir, project_id=f"eval-{args.dataset}-run{n}", design_version=1)
        score = score_run(report.model_dump(mode="json"), count_lines(out_dir))
        runs.append({"report": report.model_dump(mode="json"), "score": score, "folder": str(out_dir.relative_to(ROOT))})
        print(f"  run {n}: {score['outcome']}, build {'passes' if score['build_passed'] else 'FAILS'}, checks {score['checks_passed']}/{score['checks_total']}, "
              f"{score['turns']} turns, ${score['cost_usd']:.2f}, {score['wall_time_s'] / 60:.1f} min, {score['denied_calls']} refused calls")

    result = {
        "dataset": args.dataset, "prompt": args.prompt, "model": settings.model_main, "max_turns": args.max_turns, "max_cost_usd": args.max_cost,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"), "screens": len(spec.screens), "steps": steps,
        "summary": summarize([r["score"] for r in runs]), "runs": runs,
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_prototype_{args.dataset}_{args.prompt}_{settings.model_main}"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with_ext(stem, ".md").write_text(render(result), encoding="utf-8")
    with_ext(stem, "_flagged.md").write_text(render_flagged(result), encoding="utf-8")
    print(render(result))
    print(f"Saved to {stem}.json, .md and _flagged.md")


if __name__ == "__main__":
    main()
