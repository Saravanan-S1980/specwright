"""Eval: does the Specify stage write complete specs, and does every `evidence` line hold up?

Run from the repo root:
  python evals/run_specify_evals.py [--dataset prd_v1] [--runs 2] [--prompt specify_v1] [--max-cost 4.0]
It takes the fixed set of accepted features in `datasets/prd_v1/accepted_features.json` (the newest accepted set), writes
one spec per feature on the clinic_mixed_v1.1 evidence with the real stage, runs the five code checks, then the citation
checker agent reads every `evidence` line against the items it cites. Needs SPECWRIGHT_API_KEY, no Voyage key.

Numbers it reports:
- Sections complete: of the six sections of every feature, how many have every part filled in. Code counts these.
- `evidence` lines supported: of the lines the checker read, the share it found supported (the Opus citation checker).
  **This is the rate BEFORE the demotion step** (`verify_specs` turns each unsupported line into a proposal afterwards),
  so it measures the writer, not the clean-up.
- **Unlabelled proposals**: `evidence` lines whose citations don't support them, before the demotion. This is the failure
  that matters: a decision wearing the label of a finding. Three kinds, all counted: the checker found the cited items
  don't say it, the line cites nothing, or it cites an ID that doesn't exist or wasn't shown.
- Demoted: how many of those became proposals, each with the checker's reason as its rationale. Nothing is dropped.
- Feature lines: lines that restate the accepted feature and cite it by number. They need no confirmation.
- Proposals per feature, after the demotion: the lines a PM has to look at. Four kinds (ADR 0046): the **decisions per feature**
  (the PM must choose a trade-off; the aim is 15 or fewer), the defaults (accepted a section at a time), the questions
  (every open item, set by code) and the checks (a demoted line, set by code). Questions and checks are not decisions.
- **Weight flags** (Session 33): where the writer's own weights look wrong. Two kinds. A `default` whose words name a business
  trade-off (a cancel, a fallback, a retry, a limit, a permission): the weights the owner found inconsistent. And the same
  line in the two runs of one feature with different weights. They are a net, not a verdict: the owner decides each one.
- Cost: every model call of the run (writer and checker), from the call trace.

The report shows only flagged lines (the owner's rule for audits, ADR 0027). The JSON keeps every spec and finding.
"""

import argparse
import difflib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app import llm  # noqa: E402
from app.agents import citation_checker  # noqa: E402
from app.agents.critic import CostBudget  # noqa: E402
from app.config import settings  # noqa: E402
from app.schemas import Evidence  # noqa: E402
from app.stages import specify as spec_stage  # noqa: E402
from app.stages.define import Feature  # noqa: E402
from app.stages.specify import SECTIONS, FeatureSpec  # noqa: E402
from app.store import StoredProblem  # noqa: E402
from run_evals import dataset_description, load_evidence, read_trace_since, usage_and_cost  # noqa: E402
from run_prd_evals import DATASETS_DIR, DEFAULT_DATASET, RESULTS_DIR, load_inputs, pct, with_ext  # noqa: E402


# ---- scoring (pure functions, no API calls) ---------------------------------------

DECISION_AIM = 15  # decisions per feature we aim for at most (the owner's target, Session 32 review)


def spec_record(spec: FeatureSpec, feature: Feature, evidence_by_id: dict[str, Evidence], allowed: list[str]) -> dict:
    """What one spec scores as the writer left it: its checks, which sections are complete, its lines by basis, and its evidence lines that are broken before any model reads them."""
    checks = spec_stage.run_code_checks(spec, feature, evidence_by_id, allowed)
    lines = list(spec_stage.iter_lines(spec))
    missing = spec_stage.missing_by_section(spec)
    # An evidence line that cites nothing, or cites an ID that isn't real or wasn't shown, is unlabelled without anyone reading it.
    broken = [l.ref for l in lines if l.item.basis == "evidence"
              and (not l.item.evidence_ids or any(i not in evidence_by_id or i not in allowed for i in l.item.evidence_ids))]
    return {
        "feature_id": spec.feature_id,
        "code_checks": [c.model_dump(mode="json") for c in checks],
        "sections_complete": [s for s in SECTIONS if s not in missing],
        "sections_incomplete": missing,
        "evidence_lines": sum(l.item.basis == "evidence" for l in lines),
        "feature_lines": sum(l.item.basis == "feature" for l in lines),
        "proposed_lines": sum(l.item.basis == "proposed" for l in lines),
        "broken_evidence_lines": broken,
    }


def final_record(spec: FeatureSpec, feature: Feature, evidence_by_id: dict[str, Evidence], allowed: list[str]) -> dict:
    """What one spec holds after the demotion: the lines a PM must look at, and the code checks again (a demotion must leave a valid spec)."""
    checks = spec_stage.run_code_checks(spec, feature, evidence_by_id, allowed)
    return {
        "feature_id": spec.feature_id,
        "code_checks": [c.model_dump(mode="json") for c in checks],
        "proposals": len(spec_stage.proposals(spec)), "decisions": len(spec_stage.decisions(spec)),
        "defaults": len(spec_stage.with_weight(spec, "default")), "questions": len(spec_stage.with_weight(spec, "question")),
        "checks": len(spec_stage.with_weight(spec, "check")),
        "demoted": len(spec.demoted),
    }


def score_run(feature_ids: list[str], records: list[dict], finals: list[dict], errors: dict[str, str], citations: dict) -> dict:
    """One run's numbers. A feature with no spec (its call failed) counts all six sections as incomplete.

    `records` and `citations` describe the specs as the writer left them. `finals` describe them after the demotion.
    """
    findings = citations["findings"]
    unsupported = [f["ref"] for f in findings if not f["supported"]]
    broken = [f"{r['feature_id']}.{ref}" for r in records for ref in r["broken_evidence_lines"]]
    # A line the checker found unsupported and that was also broken (cites a bad ID) is one failure, not two.
    unlabelled = list(dict.fromkeys(unsupported + broken))
    checks = [c for r in records for c in r["code_checks"]]
    final_checks = [c for r in finals for c in r["code_checks"]]
    written = len(records)
    decisions = [r["decisions"] for r in finals]
    return {
        "features": len(feature_ids), "specs_written": written, "spec_errors": sorted(errors),
        "sections_total": len(feature_ids) * len(SECTIONS),
        "sections_complete": sum(len(r["sections_complete"]) for r in records),
        "code_checks_passed": sum(c["passed"] for c in checks), "code_checks_total": len(checks),
        "failed_checks": [f"{r['feature_id']}: {c['name']}" for r in records for c in r["code_checks"] if not c["passed"]],
        "final_checks_passed": sum(c["passed"] for c in final_checks), "final_checks_total": len(final_checks),
        "final_failed_checks": [f"{r['feature_id']}: {c['name']}" for r in finals for c in r["code_checks"] if not c["passed"]],
        "evidence_lines": sum(r["evidence_lines"] for r in records), "feature_lines": sum(r["feature_lines"] for r in records),
        "evidence_lines_read": len(findings), "evidence_lines_supported": len(findings) - len(unsupported),
        "evidence_lines_unread": len(citations["unchecked"]),
        "supported_share": round((len(findings) - len(unsupported)) / len(findings), 4) if findings else None,
        "unlabelled_proposals": unlabelled, "unlabelled_flagged_by_checker": len(unsupported), "unlabelled_broken": len(broken),
        "demoted": sum(r["demoted"] for r in finals),
        "proposed_lines_written": sum(r["proposed_lines"] for r in records),
        "proposed_lines": sum(r["proposals"] for r in finals),
        "proposals_per_feature": round(sum(r["proposals"] for r in finals) / written, 2) if written else None,
        "decisions": sum(decisions), "defaults": sum(r["defaults"] for r in finals),
        "questions": sum(r["questions"] for r in finals), "checks": sum(r["checks"] for r in finals),
        "decisions_per_feature": round(sum(decisions) / written, 2) if written else None,
        "decisions_by_feature": {r["feature_id"]: r["decisions"] for r in finals},
        "features_over_aim": sorted(r["feature_id"] for r in finals if r["decisions"] > DECISION_AIM),
    }


def summarize(runs: list[dict]) -> dict:
    """Pool the runs. Shares pool every line, not the per-run shares."""
    s = [r["score"] for r in runs]
    read = sum(x["evidence_lines_read"] for x in s)
    written = sum(x["specs_written"] for x in s)
    return {
        "runs": len(runs), "specs_written": written, "features": sum(x["features"] for x in s),
        "sections_complete": sum(x["sections_complete"] for x in s), "sections_total": sum(x["sections_total"] for x in s),
        "code_checks_passed": sum(x["code_checks_passed"] for x in s), "code_checks_total": sum(x["code_checks_total"] for x in s),
        "final_checks_passed": sum(x["final_checks_passed"] for x in s), "final_checks_total": sum(x["final_checks_total"] for x in s),
        "evidence_lines": sum(x["evidence_lines"] for x in s), "feature_lines": sum(x["feature_lines"] for x in s),
        "evidence_lines_read": read, "evidence_lines_supported": sum(x["evidence_lines_supported"] for x in s),
        "evidence_lines_unread": sum(x["evidence_lines_unread"] for x in s),
        "supported_share": round(sum(x["evidence_lines_supported"] for x in s) / read, 4) if read else None,
        "unlabelled_proposals": sum(len(x["unlabelled_proposals"]) for x in s),
        "demoted": sum(x["demoted"] for x in s),
        "proposed_lines": sum(x["proposed_lines"] for x in s),
        "proposals_per_feature": round(sum(x["proposed_lines"] for x in s) / written, 2) if written else None,
        "decisions": sum(x["decisions"] for x in s), "defaults": sum(x["defaults"] for x in s),
        "questions": sum(x["questions"] for x in s), "checks": sum(x["checks"] for x in s),
        "decisions_per_feature": round(sum(x["decisions"] for x in s) / written, 2) if written else None,
        "decisions_max": max((v for x in s for v in x["decisions_by_feature"].values()), default=None),
        "feature_runs_over_aim": sum(len(x["features_over_aim"]) for x in s),
        "cost_usd": round(sum(r["usage"]["cost_usd"] for r in runs), 4),
    }


# ---- weight flags (Session 33): where the writer's own weights look wrong -----------------

# Words that name a business trade-off. A `default` line holding one of them is listed for the owner to judge. It is a net: a
# line that says "an admin can edit the lead time" is a fair default and will be flagged too. The owner decides each one.
TRADE_OFF = re.compile(
    r"\b(cancel\w*|reschedul\w*|fall ?back\w*|falls back|retr(?:y|ies|ied)|re-?send\w*|limit\w*|cap(?:s|ped)?|maximum|at most|"
    r"permission\w*|who (?:can|may)|(?:can|may|only) (?:edit|approve|delete))\b", re.IGNORECASE)
SAME_LINE = 0.8  # how alike two lines of the two runs must be (difflib ratio, lowercase) to count as the same content


def default_flags(spec: FeatureSpec) -> list[dict]:
    """Each `default` proposal whose words name a trade-off, with the word that matched."""
    out = []
    for line in spec_stage.with_weight(spec, "default"):
        m = TRADE_OFF.search(line.item.statement())
        if m:
            out.append({"feature_id": spec.feature_id, "ref": line.ref, "text": line.item.statement(), "term": m.group(0).lower(), "rationale": line.item.rationale})
    return out


def mismatch_flags(a: FeatureSpec, b: FeatureSpec) -> list[dict]:
    """Lines of the same feature in two runs that say nearly the same thing and carry a different weight (decision against default).

    Each line of run A is matched to its closest line of run B in the same section, and is a flag if they are at least
    SAME_LINE alike and the weights differ. Questions and checks are set by code, so only decision and default are compared.
    """
    def weighed(spec):
        return [l for l in spec_stage.proposals(spec) if l.item.weight in ("decision", "default")]

    out, mine, theirs = [], weighed(a), weighed(b)
    for la in mine:
        best = max(((difflib.SequenceMatcher(None, la.item.statement().lower(), lb.item.statement().lower()).ratio(), lb)
                    for lb in theirs if lb.section == la.section), key=lambda x: x[0], default=(0.0, None))
        if best[1] is not None and best[0] >= SAME_LINE and best[1].item.weight != la.item.weight:
            out.append({"feature_id": a.feature_id, "run1_ref": la.ref, "run1_weight": la.item.weight, "run2_ref": best[1].ref,
                        "run2_weight": best[1].item.weight, "text": la.item.statement(), "alike": round(best[0], 2)})
    return out


def weight_flags(runs: list[dict]) -> dict:
    """Flags over every run: defaults that name a trade-off (each run), and, when there are two runs, lines weighted differently between them."""
    specs = [{sp["feature_id"]: FeatureSpec.model_validate(sp) for sp in r["specs"]} for r in runs]
    defaults = [dict(f, run=n) for n, by_id in enumerate(specs, start=1) for sp in by_id.values() for f in default_flags(sp)]
    mismatches = [f for fid, a in specs[0].items() for f in mismatch_flags(a, specs[1][fid]) if fid in specs[1]] if len(specs) >= 2 else []
    return {"defaults_that_name_a_trade_off": defaults, "different_between_runs": mismatches}


# ---- the report: flagged lines only -------------------------------------------------

def render(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# Specify eval: {result['prompt']} on {result['dataset']}", "",
        f"- Writer {result['writer_model']}, checker {result['checker_model']} (`{result['checker_prompt']}`)",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}. Specs written: {s['specs_written']} of {s['features']}",
        f"- **Sections complete: {s['sections_complete']} of {s['sections_total']} ({pct(s['sections_complete'] / s['sections_total'] if s['sections_total'] else None)})**",
        f"- Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']} as the writer left the specs, {s['final_checks_passed']} of {s['final_checks_total']} after the demotion",
        f"- **`evidence` lines supported (checker), before the demotion: {s['evidence_lines_supported']} of {s['evidence_lines_read']} read ({pct(s['supported_share'])})**, "
        f"{s['evidence_lines_unread']} not read, {s['evidence_lines']} written as evidence in all",
        f"- **Unlabelled proposals, before the demotion: {s['unlabelled_proposals']}** (an `evidence` line whose citations don't support it). "
        f"All {s['demoted']} flagged by the checker were then demoted to proposals, none dropped",
        f"- Feature lines (restate the accepted feature, need no confirmation): {s['feature_lines']}",
        f"- **Proposals per feature, after the demotion: {s['proposals_per_feature']}** ({s['proposed_lines']} lines)",
        f"- **Decisions per feature: {s['decisions_per_feature']}** (aim {DECISION_AIM} or fewer; the most any feature had: {s['decisions_max']}; "
        f"{s['feature_runs_over_aim']} of {s['specs_written']} specs over the aim). Defaults: {s['defaults']} lines in all. "
        f"Set by code: {s['questions']} questions (open items), {s['checks']} checks (demoted lines)",
        f"- **Weight flags: {len(result['weight_flags']['defaults_that_name_a_trade_off'])} defaults that name a trade-off, "
        f"{len(result['weight_flags']['different_between_runs'])} lines weighted differently between the two runs**",
        f"- **Cost: ${s['cost_usd']:.4f}** (writer and checker)", "",
        "Only flagged lines are listed below.", "",
    ]
    if result.get("stopped"):
        lines[2:2] = [f"- **INCOMPLETE: {result['stopped']}**"]
    wf = result["weight_flags"]
    if wf["defaults_that_name_a_trade_off"] or wf["different_between_runs"]:
        lines += ["## Weight flags", "", "Defaults whose words name a trade-off (a cancel, fallback, retry, limit or permission). Each may be fine: you decide.", ""]
        lines += [f"- run {f['run']}, `{f['feature_id']}.{f['ref']}` (matched \"{f['term']}\"): {f['text']} Writer's reason: {f['rationale']}"
                  for f in wf["defaults_that_name_a_trade_off"]]
        if wf["different_between_runs"]:
            lines += ["", "The same line in both runs of a feature, weighted differently:", ""]
            lines += [f"- {f['feature_id']}: run 1 `{f['run1_ref']}` {f['run1_weight']}, run 2 `{f['run2_ref']}` {f['run2_weight']} ({f['alike']:.0%} alike): {f['text']}"
                      for f in wf["different_between_runs"]]
        lines.append("")
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        lines += [f"## Run {n}", "",
                  f"- Sections complete {sc['sections_complete']} of {sc['sections_total']}; code checks {sc['code_checks_passed']} of {sc['code_checks_total']}; "
                  f"evidence lines supported {sc['evidence_lines_supported']} of {sc['evidence_lines_read']}; demoted {sc['demoted']}; "
                  f"proposals per feature {sc['proposals_per_feature']}; decisions per feature {sc['decisions_per_feature']} {sc['decisions_by_feature']}; "
                  f"questions {sc['questions']}, checks {sc['checks']}; ${r['usage']['cost_usd']:.4f}"]
        for fid, msg in r["errors"].items():
            lines.append(f"- NO SPEC for {fid}: {msg}")
        for fid in sc["features_over_aim"]:
            lines.append(f"- {fid}: {sc['decisions_by_feature'][fid]} decisions, over the aim of {DECISION_AIM}")
        for rec in r["records"]:
            for name, parts in rec["sections_incomplete"].items():
                lines.append(f"- {rec['feature_id']}: section `{name}` has empty parts: {', '.join(parts)}")
            for c in rec["code_checks"]:
                if not c["passed"] and c["name"] != "sections_present":
                    lines += [f"- {rec['feature_id']}: check `{c['name']}` failed: {p}" for p in c["problems"]]
        lines += [f"- After the demotion, `{c['name']}` failed for {rec['feature_id']}: {p}" for rec in r["finals"] for c in rec["code_checks"] if not c["passed"] for p in c["problems"]]
        flagged = [f for f in r["citations"]["findings"] if not f["supported"]]
        if flagged:
            lines += ["", "Unlabelled proposals the checker flagged (each is now a `proposed` decision, with this reason as its rationale):", ""]
            lines += [f"- `{f['ref']}`: {f['text']} [{', '.join(f['evidence_ids'])}]. Checker: {f['reason']}" for f in flagged]
        if r["citations"]["unchecked"]:
            lines += ["", "Evidence lines nobody read (a checker batch failed): " + ", ".join(f"`{u}`" for u in r["citations"]["unchecked"])]
        lines.append("")
    return "\n".join(lines) + "\n"


# ---- running -------------------------------------------------------------------------

def run_once(features: list[Feature], problems: dict[str, list[StoredProblem]], evidence: list[Evidence], args) -> dict:
    evidence_by_id = {e.id: e for e in evidence}
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0

    specs, allowed, errors = spec_stage.write_specs(features, problems, evidence_by_id, prompt_version=args.prompt, workers=args.workers)
    by_id = {f.id: f for f in features}
    records = [spec_record(sp, by_id[sp.feature_id], evidence_by_id, allowed[sp.feature_id]) for sp in specs]  # as the writer left them
    # The checker reads every evidence line, then each line it doesn't support becomes a proposal. The report is the measurement.
    final_specs, report = spec_stage.verify_specs(specs, evidence_by_id, CostBudget(args.max_cost), workers=args.workers)
    finals = [final_record(sp, by_id[sp.feature_id], evidence_by_id, allowed[sp.feature_id]) for sp in final_specs]
    citations = report.model_dump(mode="json", exclude={"batches": {"__all__": {"steps"}}})
    return {
        "specs": [sp.model_dump(mode="json") for sp in final_specs], "specs_before": [sp.model_dump(mode="json") for sp in specs],
        "errors": errors, "records": records, "finals": finals, "citations": citations,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "score": score_run([f.id for f in features], records, finals, errors, citations),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the Specify stage: sections, code checks, citation checker.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--prompt", default=settings.specify_prompt, choices=spec_stage.available_prompts())
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for the citation checker, per run, in dollars")
    p.add_argument("--workers", type=int, default=settings.critic_workers)
    return p


def main() -> None:
    args = build_parser().parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real models.")
    folder = DATASETS_DIR / args.dataset
    if not folder.is_dir():
        sys.exit(f"No dataset at {folder}")
    features, problems = load_inputs(args.dataset)
    evidence_dir = DATASETS_DIR / json.loads((folder / "accepted_features.json").read_text(encoding="utf-8"))["evidence_dataset"]
    evidence = load_evidence(evidence_dir)
    print(f"{dataset_description(evidence_dir)}\n{len(evidence)} evidence items, {len(features)} accepted features. Writing {args.runs} run(s) of specs...")

    runs, stopped = [], None
    for n in range(1, args.runs + 1):
        try:
            run = run_once(features, problems, evidence, args)
        except Exception as exc:  # e.g. the API account ran out of credit: keep the runs that did finish, they cost money
            stopped = f"run {n} failed: {type(exc).__name__}: {str(exc)[:200]}"
            print(f"  {stopped}")
            break
        runs.append(run)
        sc = run["score"]
        print(f"  run {n}: specs {sc['specs_written']}/{sc['features']}, sections {sc['sections_complete']}/{sc['sections_total']}, checks {sc['code_checks_passed']}/{sc['code_checks_total']},"
              f" evidence lines supported {sc['evidence_lines_supported']}/{sc['evidence_lines_read']}, unlabelled {len(sc['unlabelled_proposals'])} (demoted {sc['demoted']}),"
              f" proposals per feature {sc['proposals_per_feature']}, decisions per feature {sc['decisions_per_feature']},"
              f" questions {sc['questions']}, checks {sc['checks']}, ${run['usage']['cost_usd']:.2f}")
    if not runs:
        sys.exit(f"No run finished. {stopped}")
    result = {
        "stopped": stopped,
        "dataset": args.dataset, "prompt": args.prompt, "writer_model": settings.model_main, "checker_model": settings.model_deep,
        "checker_prompt": settings.citation_checker_prompt,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "features": [f.id for f in features], "summary": summarize(runs), "runs": runs, "weight_flags": weight_flags(runs),
    }

    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_{args.dataset}_{args.prompt}_{settings.model_main}_specify"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = render(result)
    with_ext(stem, ".md").write_text(report, encoding="utf-8")
    for n, run in enumerate(runs, start=1):  # the specs themselves, as the file a PM would read
        md = "\n\n".join(spec_stage.render_markdown(FeatureSpec.model_validate(sp)) for sp in run["specs"])
        with_ext(stem, f"_run{n}.specs.md").write_text(md, encoding="utf-8")
    print(report)
    print(f"Saved to {stem}.json and .md")


if __name__ == "__main__":
    main()
