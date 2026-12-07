"""Eval: does the design cover every story and criterion where its surface says, and does a user get to satisfy each one?

Run from the repo root:
  python evals/run_design_evals.py [--dataset design_v1] [--runs 2] [--prompt design_v2] [--flows-prompt design_flows_v2]
                                   [--surface-prompt design_surface_v1] [--fix-prompt design_fix_v2] [--fix-rounds 2]
                                   [--critic-prompt design_critic_v2] [--max-cost 4.0]
It takes the fixed PRD in `datasets/design_v1/prd.json` (the PRD the last PRD eval wrote for the five accepted
features: 20 stories, 39 acceptance criteria). Eight of the criteria carry a surface the owner ruled on and saved on the
feature (`surface_rulings.json`), so the design stage uses those and classifies the other 31. It writes a design with the real stage, which
classifies each criterion as a screen, message or system criterion first. It runs the eight code checks, sends failed
checks and the design critic's flags back to the writer (the fix loop, up to two rounds), and re-checks. The critic
(Opus) reads each feature's screen and message criteria against its flows and templates, before the loop and after
each round that changed something. It needs SPECWRIGHT_API_KEY and
costs a few dollars a run. It needs no Voyage key and no evidence: the design stage reads the PRD only.

Numbers the brief asks for:
- Code-check pass rate: checks passed out of eight, before the fix loop and after it, over every run.
- Criteria covered: screen criteria named by a state or step, plus message criteria named by a template, of all
  of those. System criteria are counted apart: they have no screen to show them, they are tested behind the scenes,
  and they don't count as uncovered.
- Design critic flags: screen and message criteria the critic says the design doesn't let a user satisfy, each with its reason,
  before the fix loop and after it.
- Uncertain surfaces: criteria the classifier wasn't sure of. The owner rules on those.
- Cost: every model call of the run (surfaces, screens, flows, fixes, critic), from the trace, and the critic's share.

"Show me only the remaining flags." So the report's second half is what is still flagged AFTER the fix loop and nothing
else: each remaining code-check problem, each critic flag with its reason, and each uncertain surface, with a line for
the owner's ruling. Unflagged criteria aren't listed. Nothing is hidden or drawn at random, because the thing under audit
is the flag.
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
from app.stages import design as design_stage, design_fix  # noqa: E402
from app.stages.design import DesignSpec, covered_criteria, run_code_checks, write_design  # noqa: E402
from app.stages.design_fix import run_fix_loop  # noqa: E402
from app.stages.prd import Prd  # noqa: E402
from run_evals import read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "design_v1"


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name as one."""
    return stem.with_name(stem.name + ext)


# ---- scoring (pure functions, no API calls) --------------------------------------

def score_run(spec: dict, code_checks: list[dict], review: dict, checks_before: list[dict] | None = None,
              flags_before: int | None = None) -> dict:
    """One run's numbers, from the saved spec, the code checks (after the fix loop) and the critic's report, all as plain dicts.

    `checks_before` and `flags_before` are what the code checks and the critic found before the fix loop. Without them,
    before and after are the same.
    """
    spec_model = DesignSpec.model_validate(spec)
    checks_before = checks_before or code_checks
    covered = covered_criteria(spec_model)
    designed = [c for c in spec_model.criteria if c.surface != "system"]  # a screen or a message carries these
    system = [c for c in spec_model.criteria if c.surface == "system"]
    findings = [f for r in review["reviews"] for f in r["findings"]]
    designed_covered = sum(c.id in covered for c in designed)
    return {
        "stories": len(spec_model.stories), "criteria": len(spec_model.criteria),
        "screens": len(spec_model.screens), "messages": len(spec_model.messages), "flows": len(spec_model.flows),
        "branches": sum(len(f.branches) for f in spec_model.flows),
        "surfaces": {s: sum(c.surface == s for c in spec_model.criteria) for s in ("screen", "message", "system")},
        "uncertain_surfaces": [c.id for c in spec_model.uncertain_surfaces],
        "code_checks_before": sum(c["passed"] for c in checks_before), "code_checks_passed": sum(c["passed"] for c in code_checks),
        "code_checks_total": len(code_checks),
        "problems_before": sum(len(c["problems"]) for c in checks_before), "problems_after": sum(len(c["problems"]) for c in code_checks),
        "failed_checks": [c["name"] for c in code_checks if not c["passed"]],
        "fix_rounds": [{"round": r.round, "outcome": r.outcome, "before": r.problems_before, "after": r.problems_after}
                       for r in spec_model.fix_rounds],
        "write_retry": spec_model.write_retry.model_dump(mode="json") if spec_model.write_retry else None,  # the first write was thrown away
        "designed_criteria": len(designed), "designed_covered": designed_covered,
        "designed_covered_share": round(designed_covered / len(designed), 4) if designed else None,
        "system_criteria": len(system), "system_noted": sum(c.id in covered for c in system),  # not counted as uncovered
        "criteria_reviewed": len(findings), "criteria_satisfiable": sum(f["satisfiable"] for f in findings),
        "criteria_flagged": sum(not f["satisfiable"] for f in findings),
        "flags_before": sum(not f["satisfiable"] for f in findings) if flags_before is None else flags_before,
        "criteria_unreviewed": sum(len(r["unreviewed"]) for r in review["reviews"]),
        "flagged": [f["criterion"] for f in findings if not f["satisfiable"]],
        "flows_errors": len(spec_model.errors),
    }


def summarize(runs: list[dict]) -> dict:
    """Roll the runs up. Rates pool every check and criterion, not the per-run rates."""
    scores = [r["score"] for r in runs]
    total_checks = sum(s["code_checks_total"] for s in scores)
    total_designed = sum(s["designed_criteria"] for s in scores)
    covered = sum(s["designed_covered"] for s in scores)
    return {
        "runs": len(runs),
        "code_check_pass_rate": round(sum(s["code_checks_passed"] for s in scores) / total_checks, 4) if total_checks else None,
        "code_check_pass_rate_before": round(sum(s["code_checks_before"] for s in scores) / total_checks, 4) if total_checks else None,
        "code_checks_passed": sum(s["code_checks_passed"] for s in scores), "code_checks_before": sum(s["code_checks_before"] for s in scores),
        "code_checks_total": total_checks,
        "problems_before": sum(s["problems_before"] for s in scores), "problems_after": sum(s["problems_after"] for s in scores),
        "criteria": sum(s["criteria"] for s in scores),
        "designed_criteria": total_designed, "designed_covered": covered,
        "designed_covered_share": round(covered / total_designed, 4) if total_designed else None,
        "system_criteria": sum(s["system_criteria"] for s in scores), "system_noted": sum(s["system_noted"] for s in scores),
        "uncertain_surfaces": sum(len(s["uncertain_surfaces"]) for s in scores),
        "criteria_reviewed": sum(s["criteria_reviewed"] for s in scores),
        "criteria_satisfiable": sum(s["criteria_satisfiable"] for s in scores),
        "criteria_flagged": sum(s["criteria_flagged"] for s in scores),
        "flags_before": sum(s["flags_before"] for s in scores),
        "criteria_unreviewed": sum(s["criteria_unreviewed"] for s in scores),
        "mean_screens": round(statistics.mean(s["screens"] for s in scores), 1) if scores else None,
        "mean_messages": round(statistics.mean(s["messages"] for s in scores), 1) if scores else None,
        "mean_flows": round(statistics.mean(s["flows"] for s in scores), 1) if scores else None,
        "critic_cost_usd": round(sum(r["critic_usage"]["cost_usd"] for r in runs), 4),
        "cost_usd": round(sum(r["usage"]["cost_usd"] for r in runs), 4),
    }


# ---- the reports ---------------------------------------------------------------------

def pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


# The three "not where its surface says" problems the code check writes (stages/design.py, check_criteria_mapped).
UNMAPPED = re.compile(
    r"^(\S+\.AC\d+) \((?:screen|message|system)\) (?:is on no state or step|is in no message template|has no behind-the-scenes note): ")


def flagged_items(runs: list[dict]) -> list[dict]:
    """Every flag still standing for the owner to rule on: each remaining code-check problem (after the fix loop),
    each criterion the critic flagged, each review that didn't finish, and each surface the classifier wasn't sure of.

    A criterion that the code check found uncovered AND the critic flagged is one item with both reasons, so the
    owner rules on it once.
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
            if rev["outcome"] not in ("review", "nothing_to_review"):  # a review that didn't finish is a flag too
                unfinished.append({"run": n, "source": f"design critic ({rev['feature_id']})",
                                   "what": f"Not reviewed: {', '.join(rev['unreviewed']) or 'nothing left'}",
                                   "reason": f"The review ended as {rev['outcome']}" + (f": {rev['error']}" if rev.get("error") else "") + "."})
        for c in r["code_checks"]:
            for problem in c["problems"]:
                m = UNMAPPED.match(problem)
                if m and m.group(1) in critic:
                    critic[m.group(1)]["source"] += f" and code check `{c['name']}`"
                    critic[m.group(1)]["reason"] += " The code check also found it uncovered."
                else:
                    items.append({"run": n, "source": f"code check `{c['name']}`", "what": problem, "reason": ""})
        items += list(critic.values()) + unfinished  # code checks, then critic flags, then reviews that didn't finish
        for c in r["spec"]["criteria"]:
            if not c["surface_certain"]:
                items.append({"run": n, "source": "surface classifier", "what": f"{c['id']}: Given {c['given']}, when {c['when']}, then {c['then']}",
                              "reason": f"Classified as {c['surface']}"
                                        + (" (never classified, so assumed)" if c["surface_source"] == "assumed" else ", not sure")
                                        + (f". {c['surface_reason']}" if c.get("surface_reason") else ".")})
    return items


def render_flagged(result: dict) -> str:
    """Only what is still flagged after the fix loop, with the reason for each and a line for the owner's ruling."""
    items = flagged_items(result["runs"])
    lines = [f"# Remaining flags: {result['prompt']} on {result['dataset']}", "",
             f"{len(items)} flags over {result['summary']['runs']} runs, after the fix loop. Nothing unflagged is listed. For each, rule: "
             "**right** (the design really falls short), **critic wrong** (the design does let a user do it), "
             "or **criterion wrong** (the criterion can't be done by any design). For a surface, say which of "
             "screen, message or system it is.", ""]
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
        f"- Writer {result['writer_model']}, critic {result['critic_model']} (prompt `{result['critic_prompt']}`), "
        f"surfaces `{result['surface_prompt']}`, fixes `{result['fix_prompt']}` (up to {result['fix_rounds']} rounds)",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}",
        f"- **Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']} ({pct(s['code_check_pass_rate'])}) after the fix loop**, "
        f"{s['code_checks_before']} of {s['code_checks_total']} ({pct(s['code_check_pass_rate_before'])}) before. "
        f"Check problems: {s['problems_before']} before, {s['problems_after']} after",
        f"- **Screen and message criteria covered: {s['designed_covered']} of {s['designed_criteria']} ({pct(s['designed_covered_share'])})**",
        f"- **System criteria: {s['system_criteria']}, with a test approach in Behind the scenes: {s['system_noted']}.** Not counted as uncovered",
        f"- **Design critic after the fix loop: {s['criteria_satisfiable']} satisfiable, {s['criteria_flagged']} flagged** "
        f"({s['flags_before']} flagged before it), "
        f"{s['criteria_unreviewed']} not reviewed (of {s['criteria_reviewed'] + s['criteria_unreviewed']})",
        f"- Uncertain surfaces for the owner: {s['uncertain_surfaces']}",
        f"- Mean {s['mean_screens']} screens, {s['mean_messages']} messages and {s['mean_flows']} flows per design",
        f"- **Cost: ${s['cost_usd']:.4f}** (surfaces, screens, flows, fixes and critic), of which the critic ${s['critic_cost_usd']:.4f}", ""]
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        rounds = ", ".join(f"round {x['round']} {x['outcome']} ({x['before']} to {x['after']} problems)" for x in sc["fix_rounds"]) or "none needed"
        lines += [f"## Run {n}", "",
                  f"- {sc['screens']} screens, {sc['messages']} messages, {sc['flows']} flows, {sc['branches']} branches, "
                  f"for {sc['stories']} stories and {sc['criteria']} criteria "
                  f"({sc['surfaces']['screen']} screen, {sc['surfaces']['message']} message, {sc['surfaces']['system']} system)",
                  *([f"- **First write discarded and written again** ({sc['write_retry']['reason']}): "
                     f"{sc['write_retry']['first_screens']} screens and {sc['write_retry']['first_covered']} of {sc['write_retry']['first_total']} "
                     f"criteria covered the first time"
                     + (f", {sc['write_retry']['second_screens']} screens and {sc['write_retry']['second_covered']} the second. The cost above includes both writes"
                        if sc["write_retry"]["outcome"] == "rewritten" else ". The second write failed, so the first stands")] if sc.get("write_retry") else []),
                  f"- Code checks {sc['code_checks_before']} of {sc['code_checks_total']} before the fix loop, {sc['code_checks_passed']} after"
                  + (f", still failing: {', '.join(sc['failed_checks'])}" if sc["failed_checks"] else ""),
                  f"- Fix loop: {rounds}",
                  f"- Covered {sc['designed_covered']} of {sc['designed_criteria']} screen and message criteria. Critic: "
                  f"{sc['criteria_satisfiable']} satisfiable, {sc['criteria_flagged']} flagged ({sc['flags_before']} before the fix loop), "
                  f"{sc['criteria_unreviewed']} not reviewed",
                  f"- Cost ${r['usage']['cost_usd']:.4f}, critic ${r['critic_usage']['cost_usd']:.4f}", ""]
    lines += ["The flags still standing are in `*_flagged.md` next to this file, with a line for each ruling.", ""]
    return "\n".join(lines)


# ---- running -------------------------------------------------------------------------

def load_prd(dataset: str) -> Prd:
    data = json.loads((DATASETS_DIR / dataset / "prd.json").read_text(encoding="utf-8"))
    return Prd.model_validate(data["prd"])


def run_once(prd: Prd, args) -> dict:
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    written = write_design(prd, prompt_version=args.prompt, flows_prompt_version=args.flows_prompt,
                           surface_prompt_version=args.surface_prompt, workers=args.workers)
    before = [c.model_dump(mode="json") for c in run_code_checks(written)]

    # The loop asks the critic before it starts and again after each round that changed something. One cost cap covers
    # them all, and each call's trace lines are collected so the critic's share of the cost can be reported.
    budget = CostBudget(args.max_cost)
    critic_calls: list[dict] = []
    first_flags: list[int] = []  # the critic's flags on the design as first written

    def review(spec):
        start = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
        report = design_critic.review_design(spec, budget, workers=args.workers, prompt_version=args.critic_prompt)
        critic_calls.extend(read_trace_since(start))
        if not first_flags:  # only the very first review, of the design as written
            first_flags.append(len(report.flagged))
        return report

    spec, report = run_fix_loop(written, review=review, prompt_version=args.fix_prompt, max_rounds=args.fix_rounds)
    code_checks = [c.model_dump(mode="json") for c in run_code_checks(spec)]
    review_json = report.model_dump(mode="json", exclude={"reviews": {"__all__": {"steps"}}})
    spec_json = spec.model_dump(mode="json")
    return {
        "spec": spec_json, "code_checks_before": before, "code_checks": code_checks, "review": review_json,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "critic_usage": usage_and_cost(critic_calls),  # the critic's calls, nothing else (including rounds that were reverted)
        "score": score_run(spec_json, code_checks, review_json, before, flags_before=first_flags[0]),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the design stage: surfaces, code checks, the fix loop, coverage, design critic flags, cost.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--prompt", default=settings.design_prompt, choices=design_stage.available_prompts())
    p.add_argument("--flows-prompt", default=settings.design_flows_prompt, choices=design_stage.available_prompts("design_flows_v*.md"))
    p.add_argument("--surface-prompt", default=settings.design_surface_prompt, choices=design_stage.available_prompts("design_surface_v*.md"))
    p.add_argument("--fix-prompt", default=settings.design_fix_prompt, choices=design_fix.available_prompts())
    p.add_argument("--fix-rounds", type=int, default=settings.design_fix_rounds)
    p.add_argument("--critic-prompt", default=settings.design_critic_prompt, choices=design_critic.available_prompts())
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for every design critic review in a run, in dollars")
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
        print(f"  run {n}: {sc['screens']} screens, {sc['messages']} messages, {sc['flows']} flows, "
              f"checks {sc['code_checks_before']}/{sc['code_checks_total']} before fixes, {sc['code_checks_passed']}/{sc['code_checks_total']} after, "
              f"covered {sc['designed_covered']}/{sc['designed_criteria']}, critic flagged {sc['flags_before']} before, {sc['criteria_flagged']} after, ${run['usage']['cost_usd']:.2f}")
    result = {
        "dataset": args.dataset, "prompt": args.prompt, "flows_prompt": args.flows_prompt, "surface_prompt": args.surface_prompt,
        "fix_prompt": args.fix_prompt, "fix_rounds": args.fix_rounds, "critic_prompt": args.critic_prompt,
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
