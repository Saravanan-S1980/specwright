"""Eval: does the Specify stage write complete specs, and does every `evidence` line hold up?

Run from the repo root:
  python evals/run_specify_evals.py [--dataset prd_v1] [--runs 2] [--prompt specify_v1] [--max-cost 4.0]
It takes the fixed set of accepted features in `datasets/prd_v1/accepted_features.json` (the newest accepted set), writes
one spec per feature on the clinic_mixed_v1.1 evidence with the real stage, runs the five code checks, then the citation
checker agent reads every `evidence` line against the items it cites. Needs SPECWRIGHT_API_KEY, no Voyage key.

Numbers it reports:
- Sections complete: of the six sections of every feature, how many have every part filled in. Code counts these.
- `evidence` lines supported: of the lines the checker read, the share it found supported (the Opus citation checker).
- **Unlabelled proposals**: `evidence` lines whose citations don't support them. This is the failure that matters:
  a decision wearing the label of a finding. Three kinds, all counted: the checker found the cited items don't say it,
  the line cites nothing, or it cites an ID that doesn't exist or wasn't shown.
- Proposals per feature: `proposed` lines per spec. Each is a decision a PM has to make, so fewer is less work to review.
- Cost: every model call of the run (writer and checker), from the call trace.

The report shows only flagged lines (the owner's rule for audits, ADR 0027). The JSON keeps every spec and finding.
"""

import argparse
import json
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

def spec_record(spec: FeatureSpec, feature: Feature, evidence_by_id: dict[str, Evidence], allowed: list[str]) -> dict:
    """What one spec scores: its checks, which sections are complete, its lines by basis, and its evidence lines that are broken before any model reads them."""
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
        "proposed_lines": sum(l.item.basis == "proposed" for l in lines),
        "broken_evidence_lines": broken,
    }


def score_run(feature_ids: list[str], records: list[dict], errors: dict[str, str], citations: dict) -> dict:
    """One run's numbers. A feature with no spec (its call failed) counts all six sections as incomplete."""
    findings = citations["findings"]
    unsupported = [f["ref"] for f in findings if not f["supported"]]
    broken = [f"{r['feature_id']}.{ref}" for r in records for ref in r["broken_evidence_lines"]]
    # A line the checker found unsupported and that was also broken (cites a bad ID) is one failure, not two.
    unlabelled = list(dict.fromkeys(unsupported + broken))
    checks = [c for r in records for c in r["code_checks"]]
    written = len(records)
    return {
        "features": len(feature_ids), "specs_written": written, "spec_errors": sorted(errors),
        "sections_total": len(feature_ids) * len(SECTIONS),
        "sections_complete": sum(len(r["sections_complete"]) for r in records),
        "code_checks_passed": sum(c["passed"] for c in checks), "code_checks_total": len(checks),
        "failed_checks": [f"{r['feature_id']}: {c['name']}" for r in records for c in r["code_checks"] if not c["passed"]],
        "evidence_lines": sum(r["evidence_lines"] for r in records),
        "evidence_lines_read": len(findings), "evidence_lines_supported": len(findings) - len(unsupported),
        "evidence_lines_unread": len(citations["unchecked"]),
        "supported_share": round((len(findings) - len(unsupported)) / len(findings), 4) if findings else None,
        "unlabelled_proposals": unlabelled, "unlabelled_flagged_by_checker": len(unsupported), "unlabelled_broken": len(broken),
        "proposed_lines": sum(r["proposed_lines"] for r in records),
        "proposals_per_feature": round(sum(r["proposed_lines"] for r in records) / written, 2) if written else None,
    }


def summarize(runs: list[dict]) -> dict:
    """Pool the runs. Shares pool every line, not the per-run shares."""
    s = [r["score"] for r in runs]
    read = sum(x["evidence_lines_read"] for x in s)
    written = sum(x["specs_written"] for x in s)
    total_checks = sum(x["code_checks_total"] for x in s)
    return {
        "runs": len(runs), "specs_written": written, "features": sum(x["features"] for x in s),
        "sections_complete": sum(x["sections_complete"] for x in s), "sections_total": sum(x["sections_total"] for x in s),
        "code_checks_passed": sum(x["code_checks_passed"] for x in s), "code_checks_total": total_checks,
        "evidence_lines": sum(x["evidence_lines"] for x in s), "evidence_lines_read": read,
        "evidence_lines_supported": sum(x["evidence_lines_supported"] for x in s),
        "evidence_lines_unread": sum(x["evidence_lines_unread"] for x in s),
        "supported_share": round(sum(x["evidence_lines_supported"] for x in s) / read, 4) if read else None,
        "unlabelled_proposals": sum(len(x["unlabelled_proposals"]) for x in s),
        "proposed_lines": sum(x["proposed_lines"] for x in s),
        "proposals_per_feature": round(sum(x["proposed_lines"] for x in s) / written, 2) if written else None,
        "cost_usd": round(sum(r["usage"]["cost_usd"] for r in runs), 4),
    }


# ---- the report: flagged lines only -------------------------------------------------

def render(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# Specify eval: {result['prompt']} on {result['dataset']}", "",
        f"- Writer {result['writer_model']}, checker {result['checker_model']} (`{result['checker_prompt']}`)",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}. Specs written: {s['specs_written']} of {s['features']}",
        f"- **Sections complete: {s['sections_complete']} of {s['sections_total']} ({pct(s['sections_complete'] / s['sections_total'] if s['sections_total'] else None)})**",
        f"- Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']}",
        f"- **`evidence` lines supported (checker): {s['evidence_lines_supported']} of {s['evidence_lines_read']} read ({pct(s['supported_share'])})**, "
        f"{s['evidence_lines_unread']} not read, {s['evidence_lines']} written in all",
        f"- **Unlabelled proposals: {s['unlabelled_proposals']}** (an `evidence` line whose citations don't support it)",
        f"- **Proposals per feature: {s['proposals_per_feature']}** ({s['proposed_lines']} `proposed` lines)",
        f"- **Cost: ${s['cost_usd']:.4f}** (writer and checker)", "",
        "Only flagged lines are listed below.", "",
    ]
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        lines += [f"## Run {n}", "",
                  f"- Sections complete {sc['sections_complete']} of {sc['sections_total']}; code checks {sc['code_checks_passed']} of {sc['code_checks_total']}; "
                  f"evidence lines supported {sc['evidence_lines_supported']} of {sc['evidence_lines_read']}; proposals per feature {sc['proposals_per_feature']}; ${r['usage']['cost_usd']:.4f}"]
        for fid, msg in r["errors"].items():
            lines.append(f"- NO SPEC for {fid}: {msg}")
        for rec in r["records"]:
            for name, parts in rec["sections_incomplete"].items():
                lines.append(f"- {rec['feature_id']}: section `{name}` has empty parts: {', '.join(parts)}")
            for c in rec["code_checks"]:
                if not c["passed"] and c["name"] != "sections_present":
                    lines += [f"- {rec['feature_id']}: check `{c['name']}` failed: {p}" for p in c["problems"]]
        flagged = [f for f in r["citations"]["findings"] if not f["supported"]]
        if flagged:
            lines += ["", "Unlabelled proposals the checker flagged:", ""]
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
    records = [spec_record(sp, by_id[sp.feature_id], evidence_by_id, allowed[sp.feature_id]) for sp in specs]
    refs = [r for sp in specs for r in spec_stage.evidence_refs(sp)]
    # Lines that cite an ID that doesn't exist are already counted as broken, and the checker marks them unsupported too.
    report = citation_checker.check_refs(refs, evidence_by_id, CostBudget(args.max_cost), workers=args.workers)
    citations = report.model_dump(mode="json", exclude={"batches": {"__all__": {"steps"}}})
    return {
        "specs": [sp.model_dump(mode="json") for sp in specs], "errors": errors, "records": records, "citations": citations,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "score": score_run([f.id for f in features], records, errors, citations),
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

    runs = []
    for n in range(1, args.runs + 1):
        run = run_once(features, problems, evidence, args)
        runs.append(run)
        sc = run["score"]
        print(f"  run {n}: specs {sc['specs_written']}/{sc['features']}, sections {sc['sections_complete']}/{sc['sections_total']}, checks {sc['code_checks_passed']}/{sc['code_checks_total']},"
              f" evidence lines supported {sc['evidence_lines_supported']}/{sc['evidence_lines_read']}, unlabelled {len(sc['unlabelled_proposals'])},"
              f" proposals per feature {sc['proposals_per_feature']}, ${run['usage']['cost_usd']:.2f}")
    result = {
        "dataset": args.dataset, "prompt": args.prompt, "writer_model": settings.model_main, "checker_model": settings.model_deep,
        "checker_prompt": settings.citation_checker_prompt,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "features": [f.id for f in features], "summary": summarize(runs), "runs": runs,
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
