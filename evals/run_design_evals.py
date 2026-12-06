"""Eval: does the design stage cover every story and criterion, and does a user get to satisfy each criterion?

Run from the repo root:
  python evals/run_design_evals.py [--dataset design_v1] [--runs 2] [--prompt design_v1] [--flows-prompt design_flows_v1]
                                   [--critic-prompt design_critic_v1] [--max-cost 4.0]
It takes the fixed PRD in `datasets/design_v1/prd.json` (the PRD the last PRD eval wrote for the five accepted
features: 20 stories, 39 acceptance criteria), writes a design for it with the real stage, runs the seven code
checks, then the design critic (Opus), which reads each feature's criteria against its flows. It needs
SPECWRIGHT_API_KEY and costs a few dollars a run. It needs no Voyage key and no evidence: the design stage
reads the PRD only.

Numbers the brief asks for:
- Code-check pass rate: checks passed out of seven, over every run.
- Criteria covered: acceptance criteria that some screen state or flow step names, of all of them. Code counts this.
- Design critic flags: criteria the critic says no flow lets a user satisfy, each with its reason.
- Cost: every model call of the run (screens, flows, critic), from the trace, and the critic's share of it.

"Show me only the flagged items." So the report's second half is the flagged items and nothing else: every
code-check problem and every critic flag with its reason, each with a line for the owner's verdict. Unflagged
criteria aren't listed. The owner rules on each flag: right, or the critic is wrong (the design does let a user
do it), or the criterion is wrong. Nothing is hidden or drawn at random, because the thing under audit is the flag.
"""

import argparse
import json
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app import llm  # noqa: E402
from app.agents import design_critic  # noqa: E402
from app.agents.critic import CostBudget  # noqa: E402
from app.config import settings  # noqa: E402
from app.stages import design as design_stage  # noqa: E402
from app.stages.design import DesignSpec, criteria_named, run_code_checks, write_design  # noqa: E402
from app.stages.prd import Prd  # noqa: E402
from run_evals import read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "design_v1"


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name as one."""
    return stem.with_name(stem.name + ext)


# ---- scoring (pure functions, no API calls) --------------------------------------

def score_run(spec: dict, code_checks: list[dict], review: dict) -> dict:
    """One run's numbers, from the saved spec, the code checks and the critic's report (all as plain dicts)."""
    spec_model = DesignSpec.model_validate(spec)
    criteria = len(spec_model.criteria)
    named = len(criteria_named(spec_model))
    findings = [f for r in review["reviews"] for f in r["findings"]]
    return {
        "stories": len(spec_model.stories), "criteria": criteria,
        "screens": len(spec_model.screens), "flows": len(spec_model.flows),
        "branches": sum(len(f.branches) for f in spec_model.flows),
        "code_checks_passed": sum(c["passed"] for c in code_checks), "code_checks_total": len(code_checks),
        "failed_checks": [c["name"] for c in code_checks if not c["passed"]],
        "criteria_covered": named,
        "criteria_covered_share": round(named / criteria, 4) if criteria else None,
        "criteria_reviewed": len(findings), "criteria_satisfiable": sum(f["satisfiable"] for f in findings),
        "criteria_flagged": sum(not f["satisfiable"] for f in findings),
        "criteria_unreviewed": sum(len(r["unreviewed"]) for r in review["reviews"]),
        "flagged": [f["criterion"] for f in findings if not f["satisfiable"]],
        "flows_errors": len(spec_model.errors),
    }


def summarize(runs: list[dict]) -> dict:
    """Roll the runs up. The pass rate and coverage pool every check and criterion, not the per-run rates."""
    scores = [r["score"] for r in runs]
    total_checks = sum(s["code_checks_total"] for s in scores)
    total_criteria = sum(s["criteria"] for s in scores)
    return {
        "runs": len(runs),
        "code_check_pass_rate": round(sum(s["code_checks_passed"] for s in scores) / total_checks, 4) if total_checks else None,
        "code_checks_passed": sum(s["code_checks_passed"] for s in scores), "code_checks_total": total_checks,
        "criteria": total_criteria, "criteria_covered": sum(s["criteria_covered"] for s in scores),
        "criteria_covered_share": round(sum(s["criteria_covered"] for s in scores) / total_criteria, 4) if total_criteria else None,
        "criteria_reviewed": sum(s["criteria_reviewed"] for s in scores),
        "criteria_satisfiable": sum(s["criteria_satisfiable"] for s in scores),
        "criteria_flagged": sum(s["criteria_flagged"] for s in scores),
        "criteria_unreviewed": sum(s["criteria_unreviewed"] for s in scores),
        "mean_screens": round(statistics.mean(s["screens"] for s in scores), 1) if scores else None,
        "mean_flows": round(statistics.mean(s["flows"] for s in scores), 1) if scores else None,
        "critic_cost_usd": round(sum(r["critic_usage"]["cost_usd"] for r in runs), 4),
        "cost_usd": round(sum(r["usage"]["cost_usd"] for r in runs), 4),
    }


# ---- the reports ---------------------------------------------------------------------

def pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


UNMAPPED = re.compile(r"^(\S+\.AC\d+) is on no state or step: ")


def flagged_items(runs: list[dict]) -> list[dict]:
    """Every flag for the owner to rule on: each failed code-check problem, and each criterion the critic flagged.

    A criterion that the code check found on no state or step AND the critic flagged is one item with both
    reasons, so the owner rules on it once.
    """
    items = []
    for n, r in enumerate(runs, start=1):
        unfinished = []
        critic = {}  # criterion ID -> its item, so a code-check flag on the same criterion can join it
        for rev in r["review"]["reviews"]:
            for f in rev["findings"]:
                if not f["satisfiable"]:
                    critic[f["criterion"]] = {"run": n, "source": f"design critic ({rev['feature_id']})",
                                              "what": f"{f['criterion']}: {f['text']}", "reason": f["reason"]}
            if rev["outcome"] != "review":  # a review that didn't finish is a flag too: nobody judged these criteria
                unfinished.append({"run": n, "source": f"design critic ({rev['feature_id']})",
                              "what": f"Not reviewed: {', '.join(rev['unreviewed']) or 'nothing left'}",
                              "reason": f"The review ended as {rev['outcome']}" + (f": {rev['error']}" if rev.get("error") else "") + "."})
        for c in r["code_checks"]:
            for problem in c["problems"]:
                m = UNMAPPED.match(problem)
                if m and m.group(1) in critic:
                    critic[m.group(1)]["source"] += f" and code check `{c['name']}`"
                    critic[m.group(1)]["reason"] += " The code check also found it on no screen state or step."
                else:
                    items.append({"run": n, "source": f"code check `{c['name']}`", "what": problem, "reason": ""})
        items += list(critic.values()) + unfinished  # code checks, then critic flags, then reviews that didn't finish
    return items


def render_flagged(result: dict) -> str:
    """Only the flagged items, with the reason for each and a line for the owner's ruling."""
    items = flagged_items(result["runs"])
    lines = [f"# Flagged items: {result['prompt']} on {result['dataset']}", "",
             f"{len(items)} flags over {result['summary']['runs']} runs. Nothing unflagged is listed. For each, rule: "
             "**right** (the design really falls short), **critic wrong** (the design does let a user do it), "
             "or **criterion wrong** (the criterion can't be done by any design).", ""]
    for n, item in enumerate(items, start=1):
        lines += [f"## {n}. Run {item['run']}, {item['source']}", "", item["what"], ""]
        if item["reason"]:
            lines += [f"**Why it was flagged:** {item['reason']}", ""]
        lines += ["**Your ruling:** ", ""]
    return "\n".join(lines) + "\n"


def render(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# Design eval: {result['prompt']} + {result['flows_prompt']} on {result['dataset']}", "",
        f"- Writer {result['writer_model']}, critic {result['critic_model']} (prompt `{result['critic_prompt']}`)",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}",
        f"- **Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']} ({pct(s['code_check_pass_rate'])})**",
        f"- **Criteria covered (named by a state or a step): {s['criteria_covered']} of {s['criteria']} ({pct(s['criteria_covered_share'])})**",
        f"- **Design critic: {s['criteria_satisfiable']} satisfiable, {s['criteria_flagged']} flagged**, "
        f"{s['criteria_unreviewed']} not reviewed (of {s['criteria_reviewed'] + s['criteria_unreviewed']})",
        f"- Mean {s['mean_screens']} screens and {s['mean_flows']} flows per design",
        f"- **Cost: ${s['cost_usd']:.4f}** (screens, flows and critic), of which the critic ${s['critic_cost_usd']:.4f}", ""]
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        lines += [f"## Run {n}", "",
                  f"- {sc['screens']} screens, {sc['flows']} flows, {sc['branches']} branches, for {sc['stories']} stories and {sc['criteria']} criteria",
                  f"- Code checks {sc['code_checks_passed']} of {sc['code_checks_total']}"
                  + (f", failed: {', '.join(sc['failed_checks'])}" if sc["failed_checks"] else ""),
                  f"- Criteria covered {sc['criteria_covered']} of {sc['criteria']}. Critic: {sc['criteria_satisfiable']} satisfiable, "
                  f"{sc['criteria_flagged']} flagged, {sc['criteria_unreviewed']} not reviewed",
                  f"- Cost ${r['usage']['cost_usd']:.4f}, critic ${r['critic_usage']['cost_usd']:.4f}", ""]
    lines += ["The flagged items are in `*_flagged.md` next to this file, with a line for each ruling.", ""]
    return "\n".join(lines)


# ---- running -------------------------------------------------------------------------

def load_prd(dataset: str) -> Prd:
    data = json.loads((DATASETS_DIR / dataset / "prd.json").read_text(encoding="utf-8"))
    return Prd.model_validate(data["prd"])


def run_once(prd: Prd, args) -> dict:
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    spec = write_design(prd, prompt_version=args.prompt, flows_prompt_version=args.flows_prompt, workers=args.workers)
    checks = run_code_checks(spec)
    critic_offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    review = design_critic.review_design(spec, CostBudget(args.max_cost), workers=args.workers, prompt_version=args.critic_prompt)
    critic_usage = usage_and_cost(read_trace_since(critic_offset))  # the critic's calls, nothing else
    code_checks = [c.model_dump(mode="json") for c in checks]
    review_json = review.model_dump(mode="json", exclude={"reviews": {"__all__": {"steps"}}})
    return {
        "spec": spec.model_dump(mode="json"), "code_checks": code_checks, "review": review_json,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "critic_usage": critic_usage,
        "score": score_run(spec.model_dump(mode="json"), code_checks, review_json),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the design stage: code checks, criteria covered, design critic flags, cost.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--prompt", default=settings.design_prompt, choices=design_stage.available_prompts())
    p.add_argument("--flows-prompt", default=settings.design_flows_prompt, choices=design_stage.available_prompts("design_flows_v*.md"))
    p.add_argument("--critic-prompt", default=settings.design_critic_prompt, choices=design_critic.available_prompts())
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for the design critic, per run, in dollars")
    p.add_argument("--workers", type=int, default=settings.critic_workers)
    return p


def main() -> None:
    args = build_parser().parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real models.")
    folder = DATASETS_DIR / args.dataset
    if not folder.is_dir():
        sys.exit(f"No dataset at {folder}")
    prd = load_prd(args.dataset)
    print(f"{len(prd.scope)} features, {sum(len(i.user_stories) for i in prd.scope)} stories. Writing {args.runs} design(s)...")

    runs = []
    for n in range(1, args.runs + 1):
        run = run_once(prd, args)
        runs.append(run)
        sc = run["score"]
        print(f"  run {n}: {sc['screens']} screens, {sc['flows']} flows, checks {sc['code_checks_passed']}/{sc['code_checks_total']}, "
              f"criteria covered {sc['criteria_covered']}/{sc['criteria']}, critic flagged {sc['criteria_flagged']}, ${run['usage']['cost_usd']:.2f}")
    result = {
        "dataset": args.dataset, "prompt": args.prompt, "flows_prompt": args.flows_prompt, "critic_prompt": args.critic_prompt,
        "writer_model": settings.model_main, "critic_model": settings.model_deep,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "features": [i.feature_id for i in prd.scope], "summary": summarize(runs), "runs": runs,
    }

    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_{args.dataset}_{args.prompt}_{settings.model_main}"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with_ext(stem, ".md").write_text(render(result), encoding="utf-8")
    with_ext(stem, "_flagged.md").write_text(render_flagged(result), encoding="utf-8")
    for n, run in enumerate(runs, start=1):  # the design itself, as the file a PM would read
        md = design_stage.render_markdown(DesignSpec.model_validate(run["spec"]), title=f"Design from eval run {n}")
        with_ext(stem, f"_run{n}.design.md").write_text(md, encoding="utf-8")
    print(render(result))
    print(f"Saved to {stem}.json, .md and _flagged.md")


if __name__ == "__main__":
    main()
