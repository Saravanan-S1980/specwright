"""Eval: is the PRD cited, are its numbers sourced, and is each section any good?

Run from the repo root:
  python evals/run_prd_evals.py [--dataset prd_v1] [--runs 2] [--prompt prd_v1] [--judge-model claude-opus-5-5]
                                [--max-cost 4.0] [--force-audit]
It takes the fixed set of accepted features in `datasets/prd_v1/accepted_features.json`, writes a PRD
for them on the clinic_mixed_v1.1 evidence with the real stage, runs the six code checks, runs the
citation-checker agent, then an LLM judge rates every written section 0 to 2 with the rubric in
prompts/prd_judge_v1.md. It needs SPECWRIGHT_API_KEY and costs about a dollar a run. It needs no
Voyage key: the PRD stage never searches.

Four numbers, the ones the brief asks for:
- Code-check pass rate: checks passed out of six, over every run.
- Cited sentences the checker finds supported, of the ones it read.
- Numbers without a source: numbers in a fact that no cited item holds. Code counts these.
- Cost: every model call of the run (writer, checker, judge), from the trace.

Then it draws 12 judgments for a human audit: `audit.md` hides the judge's label and has one fault
check per row, `audit_key.json` keeps the label. Don't open the key until you have marked the sheet.
"""

import argparse
import json
import random
import statistics
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app import llm  # noqa: E402
from app.agents import citation_checker  # noqa: E402
from app.agents.critic import CostBudget  # noqa: E402
from app.config import PRICES, settings  # noqa: E402
from app.llm import call_structured  # noqa: E402
from app.schemas import Evidence, ProblemList  # noqa: E402
from app.stages import prd as prd_stage  # noqa: E402
from app.stages.define import Feature  # noqa: E402
from app.stages.prd import WRITTEN_SECTIONS, Prd, run_code_checks, unsourced_numbers  # noqa: E402
from app.store import StoredProblem  # noqa: E402
from run_evals import load_evidence, read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "prd_v1"
PROBLEMS_DATASET = "define_v1"  # the problems the fixed features were written from
JUDGE_PROMPT = ROOT / "backend" / "app" / "prompts" / "prd_judge_v1.md"
AUDIT_SIZE, AUDIT_SEED = 12, 21

# One fault check per audit row: the single thing to look for in that section.
FAULT_CHECKS = {
    "summary": "Find one sentence that says more than the evidence cited beside it. Write its number, or 'none'.",
    "problem_statement": "Find one fact whose number or wording isn't in the cited items. Write its number, or 'none'.",
    "target_users": "Find one persona that no cited item names or describes. Write its name, or 'none'.",
    "goals": "Find one goal that isn't tied to a problem in the problem statement. Write its number, or 'none'.",
    "non_goals": "Find one non-goal so generic it rules nothing out. Write its number, or 'none'.",
    "success_metrics": "Find one baseline that no cited item gives, or one metric with no data source. Write its name, or 'none'.",
    "dependencies": "Find one dependency the evidence and the features don't suggest. Write its number, or 'none'.",
    "risks": "Find one risk that isn't tied to anything in the evidence. Write its number, or 'none'.",
    "open_questions": "Find one question the cited items already answer. Write its number, or 'none'.",
}


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name (clinic_mixed_v1.1) as one."""
    return stem.with_name(stem.name + ext)


# ---- the judge ----------------------------------------------------------------

class SectionJudgment(BaseModel):
    section: Literal[tuple(WRITTEN_SECTIONS)]  # type: ignore[valid-type]
    label: Literal[0, 1, 2]
    reason: str = Field(description="One short line, under 25 words")


class PrdJudgment(BaseModel):
    sections: list[SectionJudgment]


def section_text(prd: Prd, section: str) -> str:
    """One written section as the judge reads it: a line per sentence, with its kind and cited IDs."""
    refs = [r for r in prd_stage.iter_sentences(prd, with_assumptions=False) if r.section == section]
    lines = []
    for r in refs:
        s = r.sentence
        line = f"{r.ref} ({s.kind}): {s.text} [{', '.join(s.evidence_ids)}]"
        if section == "target_users":
            line = f"{prd.target_users[int(r.ref.split('.')[1]) - 1].name}: {line}"
        lines.append(line)
    if section == "success_metrics":
        for n, m in enumerate(prd.success_metrics, start=1):
            if not m.baseline:
                lines.append(f"success_metrics.{n}.baseline: none (no baseline given for '{m.name}')")
    return "\n".join(lines)


def judge_brief(prd: Prd, features: list[Feature], evidence_by_id: dict[str, Evidence]) -> str:
    """The judge's input. Everything uploaded or model-written is escaped inside a tag."""
    cited = list(dict.fromkeys(i for r in prd_stage.iter_sentences(prd, with_assumptions=False)
                               for i in r.sentence.evidence_ids))
    evidence = []
    for item_id in cited:
        e = evidence_by_id.get(item_id)
        speaker = f' speaker="{escape(e.metadata["speaker"], quote=True)}"' if e and e.metadata.get("speaker") else ""
        text = escape(e.text, quote=False) if e else "(no evidence item has this ID)"
        evidence.append(f'<evidence id="{escape(item_id, quote=True)}"{speaker}>\n{text}\n</evidence>')
    titles = "\n".join(f"- {f.id}: {escape(f.title, quote=False)}" for f in features)
    sections = [f'<section name="{name}">\n{escape(section_text(prd, name), quote=False)}\n</section>'
                for name in WRITTEN_SECTIONS]
    return f"<features>\n{titles}\n</features>\n\n" + "\n\n".join(sections) + "\n\n" + "\n\n".join(evidence)


def missing_sections(judgment: PrdJudgment) -> list[str]:
    """Which sections the judge skipped or rated twice. Empty means complete."""
    seen = [j.section for j in judgment.sections]
    return [s for s in WRITTEN_SECTIONS if seen.count(s) != 1]


def judge_prd(prd: Prd, features: list[Feature], evidence_by_id: dict[str, Evidence],
              model: str) -> tuple[PrdJudgment, list[str]]:
    """Rate one PRD. Asks twice if the first answer skips a section. Returns (judgment, sections still missing)."""
    system = JUDGE_PROMPT.read_text(encoding="utf-8")
    user = judge_brief(prd, features, evidence_by_id)
    for _ in range(2):
        judgment = call_structured(model=model, system=system, user=user, output_model=PrdJudgment)
        gaps = missing_sections(judgment)
        if not gaps:
            break
    return judgment, gaps


# ---- scoring (pure functions, no API calls) --------------------------------------

def score_run(code_checks: list[dict], unsourced: list[tuple[str, str]], citations: dict, judgment: PrdJudgment) -> dict:
    """One run's four numbers, plus the judge's labels."""
    labels = {j.section: j.label for j in judgment.sections}
    findings = citations["findings"]
    return {
        "code_checks_passed": sum(c["passed"] for c in code_checks), "code_checks_total": len(code_checks),
        "failed_checks": [c["name"] for c in code_checks if not c["passed"]],
        "sentences_cited": len(findings) + len(citations["unchecked"]),
        "sentences_checked": len(findings), "sentences_supported": sum(f["supported"] for f in findings),
        "sentences_unchecked": len(citations["unchecked"]),
        "supported_share": round(sum(f["supported"] for f in findings) / len(findings), 4) if findings else None,
        "numbers_without_source": len(unsourced),
        "section_labels": labels,
        "judge_mean": round(statistics.mean(labels.values()), 3) if labels else None,
        "sections_rated_2": sum(v == 2 for v in labels.values()),
    }


def summarize(runs: list[dict]) -> dict:
    """Roll the runs up. The pass rate and the supported share pool every check and sentence, not the per-run rates."""
    scores = [r["score"] for r in runs]
    checked = sum(s["sentences_checked"] for s in scores)
    labels = [v for s in scores for v in s["section_labels"].values()]
    per_section = {sec: [s["section_labels"][sec] for s in scores if sec in s["section_labels"]] for sec in WRITTEN_SECTIONS}
    total_checks = sum(s["code_checks_total"] for s in scores)
    return {
        "runs": len(runs),
        "code_check_pass_rate": round(sum(s["code_checks_passed"] for s in scores) / total_checks, 4) if total_checks else None,
        "code_checks_passed": sum(s["code_checks_passed"] for s in scores), "code_checks_total": total_checks,
        "sentences_checked": checked, "sentences_supported": sum(s["sentences_supported"] for s in scores),
        "sentences_unchecked": sum(s["sentences_unchecked"] for s in scores),
        "supported_share": round(sum(s["sentences_supported"] for s in scores) / checked, 4) if checked else None,
        "numbers_without_source": sum(s["numbers_without_source"] for s in scores),
        "judge_mean": round(statistics.mean(labels), 3) if labels else None,
        "sections_rated_2": sum(v == 2 for v in labels), "sections_rated": len(labels),
        "section_means": {sec: round(statistics.mean(v), 2) for sec, v in per_section.items() if v},
        "cost_usd": round(sum(r["usage"]["cost_usd"] for r in runs), 4),
    }


# ---- the audit sheet ---------------------------------------------------------------

def audit_rows(runs: list[dict]) -> list[dict]:
    """One row per judged section, with the text the judge read and the evidence it cites."""
    rows = []
    for n, r in enumerate(runs, start=1):
        prd = Prd.model_validate(r["prd"])
        for section, label in r["score"]["section_labels"].items():
            reason = next((j["reason"] for j in r["judgment"]["sections"] if j["section"] == section), "")
            cited = list(dict.fromkeys(i for ref in prd_stage.iter_sentences(prd, with_assumptions=False)
                                       if ref.section == section for i in ref.sentence.evidence_ids))
            rows.append({"run": n, "section": section, "label": label, "reason": reason,
                         "text": section_text(prd, section), "cited": cited})
    return rows


def audit_sample(rows: list[dict], n: int = AUDIT_SIZE, seed: int = AUDIT_SEED) -> list[dict]:
    """n random judgments. Same rows and seed, same sample."""
    rng = random.Random(seed)
    ordered = sorted(rows, key=lambda r: (r["run"], WRITTEN_SECTIONS.index(r["section"])))
    return rng.sample(ordered, min(n, len(ordered)))


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def render_audit(sample: list[dict], evidence_by_id: dict[str, Evidence], judge_model: str, prompt: str) -> str:
    lines = [
        f"# PRD audit: {prompt} judgments", "",
        f"{len(sample)} judgments drawn at random (seed {AUDIT_SEED}), labelled by `{judge_model}` with `prd_judge_v1`.",
        "The judge's label is hidden. It is in `audit_key.json`: don't open it until you're done.", "",
        "**How to fill it in.** For each row, read the section and the cited evidence, answer the **fault check** "
        "(one thing to look for), then give the section a label: `2` a PM could ship it as written, "
        "`1` usable with one clear flaw, `0` wrong, invented or empty. Rubric: `backend/app/prompts/prd_judge_v1.md`.", "",
        "| # | Section | Text (kind, then cited IDs) | Cited evidence | Fault check | Your answer | Your label |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for n, r in enumerate(sample, start=1):
        cited = "<br>".join(f"**{i}**: {_cell(evidence_by_id[i].text) if i in evidence_by_id else '(missing)'}" for i in r["cited"]) or "-"
        text = "<br>".join(_cell(t) for t in r["text"].splitlines())
        lines.append(f"| {n} | {r['section']} | {text} | {cited} | {FAULT_CHECKS[r['section']]} |  |  |")
    return "\n".join(lines) + "\n"


def audit_key(sample: list[dict], judge_model: str) -> dict:
    return {"seed": AUDIT_SEED, "judge_model": judge_model,
            "note": "Judge labels for audit.md. Don't read before you fill in the sheet.",
            "rows": {str(n): {"run": r["run"], "section": r["section"], "judge_label": r["label"], "judge_reason": r["reason"]}
                     for n, r in enumerate(sample, start=1)}}


# ---- reports ------------------------------------------------------------------------

def pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


def render(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# PRD eval: {result['prompt']} on {result['dataset']}", "",
        f"- Writer {result['writer_model']}, checker and judge {result['judge_model']}",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}",
        f"- **Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']} ({pct(s['code_check_pass_rate'])})**",
        f"- **Cited sentences the checker found supported: {s['sentences_supported']} of {s['sentences_checked']} read "
        f"({pct(s['supported_share'])})**, {s['sentences_unchecked']} not read",
        f"- **Numbers without a source: {s['numbers_without_source']}**",
        f"- **Judge: {s['sections_rated_2']} of {s['sections_rated']} sections rated 2**, mean label {s['judge_mean']}",
        f"- **Cost: ${s['cost_usd']:.4f}** (writer, checker and judge)", "",
        "| Section | Mean label |", "| --- | --- |",
    ] + [f"| {sec} | {m} |" for sec, m in s["section_means"].items()] + [""]
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        lines += [f"## Run {n}", "",
                  f"- Code checks {sc['code_checks_passed']} of {sc['code_checks_total']}"
                  + (f", failed: {', '.join(sc['failed_checks'])}" if sc["failed_checks"] else ""),
                  f"- Checker: {sc['sentences_supported']} of {sc['sentences_checked']} supported, {sc['sentences_unchecked']} not read",
                  f"- Numbers without a source: {sc['numbers_without_source']}"
                  + (" (" + "; ".join(f"{ref}: {num}" for ref, num in r["unsourced"]) + ")" if r["unsourced"] else ""),
                  f"- Judge labels: " + ", ".join(f"{k} {v}" for k, v in sc["section_labels"].items()), ""]
        flagged = [f for f in r["citations"]["findings"] if not f["supported"]]
        for f in flagged:
            lines.append(f"- Unsupported `{f['ref']}`: {f['text']} [{', '.join(f['evidence_ids'])}]. Checker: {f['reason']}")
        lines.append("")
    return "\n".join(lines) + "\n"


# ---- running -------------------------------------------------------------------------

def load_inputs(dataset: str) -> tuple[list[Feature], dict[str, list[StoredProblem]]]:
    """The fixed accepted features, and the problems each one was written from."""
    data = json.loads((DATASETS_DIR / dataset / "accepted_features.json").read_text(encoding="utf-8"))
    features = [Feature.model_validate(f) for f in data["features"]]
    problems = ProblemList.model_validate_json(
        (DATASETS_DIR / PROBLEMS_DATASET / "problems.json").read_text(encoding="utf-8")).problems
    stored = {f"PR-{n}": StoredProblem(id=f"PR-{n}", problem=p) for n, p in enumerate(problems, start=1)}
    return features, {f.id: [stored[p] for p in f.problem_ids if p in stored] for f in features}


def run_once(features: list[Feature], problems: dict[str, list[StoredProblem]], evidence: list[Evidence], args) -> dict:
    evidence_by_id = {e.id: e for e in evidence}
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0

    prd = prd_stage.write_prd(features, problems, evidence_by_id, prompt_version=args.prompt)
    allowed = prd_stage.allowed_evidence_ids(features, problems)
    checks = run_code_checks(prd, features, problems, evidence_by_id, allowed=allowed)
    unsourced = unsourced_numbers(prd, evidence_by_id)
    report = citation_checker.check_prd(prd, evidence_by_id, CostBudget(args.max_cost), workers=args.workers)
    judgment, gaps = judge_prd(prd, features, evidence_by_id, args.judge_model)

    code_checks = [c.model_dump(mode="json") for c in checks]
    citations = report.model_dump(mode="json", exclude={"batches": {"__all__": {"steps"}}})
    return {
        "prd": prd.model_dump(mode="json"), "code_checks": code_checks, "unsourced": unsourced,
        "citations": citations, "judgment": judgment.model_dump(mode="json"), "judge_gaps": gaps,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "score": score_run(code_checks, unsourced, citations, judgment),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the PRD stage: code checks, citation checker, judge.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2, help="2 runs give 18 judged sections, enough to draw the 12-row audit")
    p.add_argument("--prompt", default=settings.prd_prompt, choices=prd_stage.available_prompts())
    p.add_argument("--judge-model", default=settings.model_deep, choices=sorted(PRICES),
                   help="the deep model by default: a different model from the writer, so it doesn't grade its own work")
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for the citation checker, per run, in dollars")
    p.add_argument("--workers", type=int, default=settings.critic_workers)
    p.add_argument("--force-audit", action="store_true", help="overwrite audit.md even if it exists")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real models.")
    folder = DATASETS_DIR / args.dataset
    if not folder.is_dir():
        sys.exit(f"No dataset at {folder}")
    features, problems = load_inputs(args.dataset)
    evidence = load_evidence(DATASETS_DIR / json.loads((folder / "accepted_features.json").read_text(encoding="utf-8"))["evidence_dataset"])
    print(f"{len(evidence)} evidence items, {len(features)} accepted features. Writing {args.runs} PRD(s)...")

    runs = []
    for n in range(1, args.runs + 1):
        run = run_once(features, problems, evidence, args)
        runs.append(run)
        sc = run["score"]
        print(f"  run {n}: checks {sc['code_checks_passed']}/{sc['code_checks_total']}, supported {sc['sentences_supported']}/"
              f"{sc['sentences_checked']}, unsourced numbers {sc['numbers_without_source']}, judge mean {sc['judge_mean']}, ${run['usage']['cost_usd']:.2f}")
    result = {
        "dataset": args.dataset, "prompt": args.prompt, "writer_model": settings.model_main,
        "judge_model": args.judge_model, "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "features": [f.id for f in features], "summary": summarize(runs), "runs": runs,
    }

    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_{args.dataset}_{args.prompt}_{settings.model_main}"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = render(result)
    with_ext(stem, ".md").write_text(report, encoding="utf-8")
    for n, run in enumerate(runs, start=1):  # the PRD itself, as the file a PM would read
        md = prd_stage.render_markdown(Prd.model_validate(run["prd"]), title=f"PRD from eval run {n}")
        with_ext(stem, f"_run{n}.prd.md").write_text(md, encoding="utf-8")
    print(report)
    print(f"Saved to {stem}.json and .md")

    audit_path = folder / "audit.md"
    if audit_path.exists() and not args.force_audit:
        print(f"{audit_path} exists, so the audit sheet was not redrawn (use --force-audit).")
        return
    sample = audit_sample(audit_rows(runs))
    audit_path.write_text(render_audit(sample, {e.id: e for e in evidence}, args.judge_model, args.prompt), encoding="utf-8")
    (folder / "audit_key.json").write_text(json.dumps(audit_key(sample, args.judge_model), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {audit_path} and audit_key.json: {len(sample)} judgments to check.")


if __name__ == "__main__":
    main()
