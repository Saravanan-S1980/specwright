"""Eval: is the PRD cited, are its numbers sourced, and is each section any good?

Run from the repo root:
  python evals/run_prd_evals.py [--dataset prd_v1] [--runs 2] [--prompt prd_v1] [--judge-model claude-opus-5-5]
                                [--max-cost 4.0] [--force-audit]
It takes the fixed set of accepted features in `datasets/prd_v1/accepted_features.json`, writes a PRD
for them on the clinic_mixed_v1.1 evidence with the real stage, runs the
citation-checker agent, runs the fix loop, runs the seven code checks, then an LLM judge rates every written section 0 to 2 with the rubric in
prompts/prd_judge_v3.md. It needs SPECWRIGHT_API_KEY and costs about a dollar a run. It needs no
Voyage key: the PRD stage never searches.

Session 22 added the fix loop (`stages/prd_fix.py`): flagged sentences go back to the writer for up to two
rounds and only the rewritten ones are read again. Everything below scores the PRD AFTER the loop, which is
the one a PM gets, and the report also shows the supported count at each round and what the loop cost.

Numbers the brief asks for:
- Code-check pass rate: checks passed out of seven, over every run.
- Cited sentences the checker finds supported, of the ones it read, at the start and after each round.
- Numbers without a source: numbers in a fact that no cited item holds. Code counts these.
- Cost: every model call of the run (writer, checker, fixer, judge), from the trace, and the loop's share of it.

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
from app.stages.prd_fix import run_fix_loop  # noqa: E402
from app.stages.define import Feature  # noqa: E402
from app.stages.prd import WRITTEN_SECTIONS, Prd, run_code_checks, unsourced_numbers  # noqa: E402
from app.store import StoredProblem  # noqa: E402
from run_evals import dataset_description, dataset_tag, load_evidence, read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "prd_v1"
PROBLEMS_DATASET = "define_v1"  # the problems the fixed features were written from
DEFAULT_JUDGE_PROMPT = "prd_judge_v3"  # v2 = v1 + "awkward sentences count against a section" (Session 22); v3 takes the product from a <dataset> line (Session 25)
JUDGE_PROMPT = ROOT / "backend" / "app" / "prompts" / f"{DEFAULT_JUDGE_PROMPT}.md"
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


def judge_brief(prd: Prd, features: list[Feature], evidence_by_id: dict[str, Evidence], domain: str = "") -> str:
    """The judge's input. Everything uploaded or model-written is escaped inside a tag.

    `domain` is the one-line dataset description from the dataset's manifest. It opens the brief.
    """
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
    return dataset_tag(domain) + f"<features>\n{titles}\n</features>\n\n" + "\n\n".join(sections) + "\n\n" + "\n\n".join(evidence)


def missing_sections(judgment: PrdJudgment) -> list[str]:
    """Which sections the judge skipped or rated twice. Empty means complete."""
    seen = [j.section for j in judgment.sections]
    return [s for s in WRITTEN_SECTIONS if seen.count(s) != 1]


def judge_prd(prd: Prd, features: list[Feature], evidence_by_id: dict[str, Evidence],
              model: str, prompt: Path = JUDGE_PROMPT, domain: str = "") -> tuple[PrdJudgment, list[str]]:
    """Rate one PRD. Asks twice if the first answer skips a section. Returns (judgment, sections still missing)."""
    system = prompt.read_text(encoding="utf-8")
    user = judge_brief(prd, features, evidence_by_id, domain)
    for _ in range(2):
        judgment = call_structured(model=model, system=system, user=user, output_model=PrdJudgment)
        gaps = missing_sections(judgment)
        if not gaps:
            break
    return judgment, gaps


# ---- scoring (pure functions, no API calls) --------------------------------------

def score_run(code_checks: list[dict], unsourced: list[tuple[str, str]], citations: dict, judgment: PrdJudgment,
              judgment_before: PrdJudgment | None = None) -> dict:
    """One run's numbers, plus the judge's labels for the PRD after the fix loop and, if given, before it."""
    labels = {j.section: j.label for j in judgment.sections}
    before = {j.section: j.label for j in judgment_before.sections} if judgment_before else {}
    findings = citations["findings"]
    # Supported sentences at the start and after each fix round. With no rounds the PRD was never flagged.
    rounds = citations.get("rounds", [])
    supported_now = sum(f["supported"] for f in findings)
    supported_by_round = ([rounds[0]["supported_before"]] + [r["supported_after"] for r in rounds]) if rounds else [supported_now]
    checked_by_round = ([rounds[0]["checked_before"]] + [r["checked_after"] for r in rounds]) if rounds else [len(findings)]
    return {
        "fix_rounds": len(rounds), "supported_by_round": supported_by_round, "checked_by_round": checked_by_round,
        "corrections_applied": sum(c["applied"] for r in rounds for c in r["corrections"]),
        "corrections_refused": sum(not c["applied"] for r in rounds for c in r["corrections"]),
        "claims_moved": sum(len(c.get("moved_to_confirm", [])) for r in rounds for c in r["corrections"] if c["applied"]),
        "still_flagged": [f["ref"] for f in findings if not f["supported"]],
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
        # The same judge on the PRD as the writer first wrote it, so the loop's effect isn't mixed up with writer variance.
        "section_labels_before": before,
        "judge_mean_before": round(statistics.mean(before.values()), 3) if before else None,
        "sections_rated_2_before": sum(v == 2 for v in before.values()),
    }


def summarize(runs: list[dict]) -> dict:
    """Roll the runs up. The pass rate and the supported share pool every check and sentence, not the per-run rates."""
    scores = [r["score"] for r in runs]
    checked = sum(s["sentences_checked"] for s in scores)
    labels = [v for s in scores for v in s["section_labels"].values()]
    labels_before = [v for s in scores for v in s.get("section_labels_before", {}).values()]
    per_section = {sec: [s["section_labels"][sec] for s in scores if sec in s["section_labels"]] for sec in WRITTEN_SECTIONS}
    total_checks = sum(s["code_checks_total"] for s in scores)
    # Pool each round across runs. A run that stopped early (nothing flagged) keeps its last count for later rounds.
    longest = max((len(s["supported_by_round"]) for s in scores), default=1)

    def pooled(key: str) -> list[int]:
        return [sum(s[key][min(n, len(s[key]) - 1)] for s in scores) for n in range(longest)]

    return {
        "runs": len(runs),
        "supported_by_round": pooled("supported_by_round"), "checked_by_round": pooled("checked_by_round"),
        "corrections_applied": sum(s["corrections_applied"] for s in scores),
        "corrections_refused": sum(s["corrections_refused"] for s in scores),
        "claims_moved": sum(s["claims_moved"] for s in scores),
        "still_flagged": sum(len(s["still_flagged"]) for s in scores),
        "loop_cost_usd": round(sum(r["loop_usage"]["cost_usd"] for r in runs), 4),
        "loop_api_calls": sum(r["loop_usage"]["api_calls"] for r in runs),
        "code_check_pass_rate": round(sum(s["code_checks_passed"] for s in scores) / total_checks, 4) if total_checks else None,
        "code_checks_passed": sum(s["code_checks_passed"] for s in scores), "code_checks_total": total_checks,
        "sentences_checked": checked, "sentences_supported": sum(s["sentences_supported"] for s in scores),
        "sentences_unchecked": sum(s["sentences_unchecked"] for s in scores),
        "supported_share": round(sum(s["sentences_supported"] for s in scores) / checked, 4) if checked else None,
        "numbers_without_source": sum(s["numbers_without_source"] for s in scores),
        "judge_mean": round(statistics.mean(labels), 3) if labels else None,
        "sections_rated_2": sum(v == 2 for v in labels), "sections_rated": len(labels),
        "judge_mean_before": round(statistics.mean(labels_before), 3) if labels_before else None,
        "sections_rated_2_before": sum(v == 2 for v in labels_before), "sections_rated_before": len(labels_before),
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
        f"- Writer {result['writer_model']}, checker and judge {result['judge_model']} (rubric `{result.get('judge_prompt', 'prd_judge_v1')}`, fixer `{result.get('fix_prompt', '-')}`, checker `{result.get('checker_prompt', 'citation_checker_v1')}`)",
        f"- Run at: {result['timestamp']}. Features: {', '.join(result['features'])}. Runs: {s['runs']}",
        f"- **Code checks passed: {s['code_checks_passed']} of {s['code_checks_total']} ({pct(s['code_check_pass_rate'])})**",
        f"- **Cited sentences the checker found supported, after the fix loop: {s['sentences_supported']} of {s['sentences_checked']} read "
        f"({pct(s['supported_share'])})**, {s['sentences_unchecked']} not read",
        "- **Supported per round (round 0 is before any fix): " + ", ".join(
            f"{n}: {sup} of {chk}" for n, (sup, chk) in enumerate(zip(s["supported_by_round"], s["checked_by_round"]))) + "**",
        f"- Fix loop: {s['corrections_applied']} corrections applied, {s['corrections_refused']} refused, "
        f"{s['claims_moved']} claims moved to Choices to confirm, {s['still_flagged']} sentences still flagged at the end. **Loop cost ${s['loop_cost_usd']:.4f}** ({s['loop_api_calls']} calls)",
        f"- **Numbers without a source: {s['numbers_without_source']}**",
        f"- **Judge, after the loop: {s['sections_rated_2']} of {s['sections_rated']} sections rated 2**, mean label {s['judge_mean']}",
        f"- **Judge, before the loop (same PRDs, as first written): {s['sections_rated_2_before']} of {s['sections_rated_before']} rated 2**, mean label {s['judge_mean_before']}",
        "- _Don't use the judge's section labels to decide anything: at this sample size they moved on sections whose text the loop never "
        "touched (ADR 0028). Read the corrections below instead._",
        f"- **Cost: ${s['cost_usd']:.4f}** (writer, checker and judge)", "",
        "| Section | Mean label |", "| --- | --- |",
    ] + [f"| {sec} | {m} |" for sec, m in s["section_means"].items()] + [""]
    for n, r in enumerate(result["runs"], start=1):
        sc = r["score"]
        lines += [f"## Run {n}", "",
                  f"- Code checks {sc['code_checks_passed']} of {sc['code_checks_total']}"
                  + (f", failed: {', '.join(sc['failed_checks'])}" if sc["failed_checks"] else ""),
                  f"- Checker: {sc['sentences_supported']} of {sc['sentences_checked']} supported, {sc['sentences_unchecked']} not read",
                  f"- Supported per round: " + " -> ".join(f"{a} of {b}" for a, b in zip(sc["supported_by_round"], sc["checked_by_round"]))
                  + f". Loop cost ${r['loop_usage']['cost_usd']:.4f}",
                  f"- Numbers without a source: {sc['numbers_without_source']}"
                  + (" (" + "; ".join(f"{ref}: {num}" for ref, num in r["unsourced"]) + ")" if r["unsourced"] else ""),
                  f"- Judge labels after: " + ", ".join(f"{k} {v}" for k, v in sc["section_labels"].items()),
                  f"- Judge labels before: " + ", ".join(f"{k} {v}" for k, v in sc.get("section_labels_before", {}).items()), ""]
        for rd in r["citations"].get("rounds", []):
            lines.append(f"### Round {rd['round']}: {len(rd['flagged'])} flagged, {rd['rechecked']} read again, "
                         f"{rd['supported_before']} of {rd['checked_before']} -> {rd['supported_after']} of {rd['checked_after']} supported")
            for c in rd["corrections"]:
                what = "corrected" if c["applied"] and c["action"] == "corrected" else "to open questions" if c["applied"] else "REFUSED"
                lines.append(f"- `{c['ref']}` {what}. Was: {c['before']} Checker: {c.get('flag_reason', '')}" + (f" Now: {c['after']}" if c["after"] else "")
                             + (f" Moved to Choices to confirm: {' | '.join(c['moved_to_confirm'])}" if c.get("moved_to_confirm") else "")
                             + (f" ({c['note']})" if c["note"] and not c["applied"] else ""))
            lines.append("")
        changed = [(k, sc["section_labels_before"][k], v) for k, v in sc["section_labels"].items()
                   if sc.get("section_labels_before", {}).get(k) not in (None, v)]
        if changed:
            lines.append("Judge labels that moved between before and after: " + ", ".join(f"{k} {a} -> {b}" for k, a, b in changed) + ".")
            lines.append("")
        flagged = [f for f in r["citations"]["findings"] if not f["supported"]]
        for f in flagged:
            lines.append(f"- Still unsupported `{f['ref']}`: {f['text']} [{', '.join(f['evidence_ids'])}]. Checker: {f['reason']}")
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
    allowed = prd_stage.allowed_evidence_ids(features, problems, evidence_by_id)
    budget = CostBudget(args.max_cost)  # one cap for the first read and every re-check, like the real route
    report = citation_checker.check_prd(prd, evidence_by_id, budget, workers=args.workers)
    prd_before = prd.model_copy(deep=True)  # as the writer wrote it, to judge before and after the loop
    loop_offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    prd, report = run_fix_loop(prd, report, evidence_by_id, allowed, budget, max_rounds=args.fix_rounds, workers=args.workers)
    loop_usage = usage_and_cost(read_trace_since(loop_offset))  # the fixer's calls and the re-checks, nothing else
    checks = run_code_checks(prd, features, problems, evidence_by_id, allowed=allowed)
    unsourced = unsourced_numbers(prd, evidence_by_id)
    judge_prompt = JUDGE_PROMPT.with_name(f"{args.judge_prompt}.md")
    domain = getattr(args, "domain", "")  # one line on the product, from the evidence dataset's manifest
    judgment, gaps = judge_prd(prd, features, evidence_by_id, args.judge_model, judge_prompt, domain)
    judgment_before, _ = judge_prd(prd_before, features, evidence_by_id, args.judge_model, judge_prompt, domain)

    code_checks = [c.model_dump(mode="json") for c in checks]
    citations = report.model_dump(mode="json", exclude={"batches": {"__all__": {"steps"}}})
    return {
        "prd": prd.model_dump(mode="json"), "prd_before": prd_before.model_dump(mode="json"),
        "judgment_before": judgment_before.model_dump(mode="json"), "code_checks": code_checks, "unsourced": unsourced,
        "citations": citations, "judgment": judgment.model_dump(mode="json"), "judge_gaps": gaps,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "loop_usage": loop_usage,
        "score": score_run(code_checks, unsourced, citations, judgment, judgment_before),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the PRD stage: code checks, citation checker, judge.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--runs", type=int, default=2, help="2 runs give 18 judged sections, enough to draw the 12-row audit")
    p.add_argument("--prompt", default=settings.prd_prompt, choices=prd_stage.available_prompts())
    p.add_argument("--judge-prompt", default=DEFAULT_JUDGE_PROMPT,
                   choices=sorted(x.stem for x in JUDGE_PROMPT.parent.glob("prd_judge_v*.md")), help="the rubric file")
    p.add_argument("--judge-model", default=settings.model_deep, choices=sorted(PRICES),
                   help="the deep model by default: a different model from the writer, so it doesn't grade its own work")
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for the citation checker, per run, in dollars")
    p.add_argument("--fix-rounds", type=int, default=settings.prd_fix_rounds, help="most rounds of the fix loop (0 turns it off)")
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
    evidence_dir = DATASETS_DIR / json.loads((folder / "accepted_features.json").read_text(encoding="utf-8"))["evidence_dataset"]
    evidence = load_evidence(evidence_dir)
    args.domain = dataset_description(evidence_dir)
    print(f"{len(evidence)} evidence items, {len(features)} accepted features. Writing {args.runs} PRD(s)...")

    runs = []
    for n in range(1, args.runs + 1):
        run = run_once(features, problems, evidence, args)
        runs.append(run)
        sc = run["score"]
        print(f"  run {n}: checks {sc['code_checks_passed']}/{sc['code_checks_total']}, supported by round {sc['supported_by_round']}"
              f" of {sc['checked_by_round']}, unsourced numbers {sc['numbers_without_source']}, judge mean {sc['judge_mean']}, ${run['usage']['cost_usd']:.2f}")
    result = {
        "dataset": args.dataset, "prompt": args.prompt, "writer_model": settings.model_main,
        "judge_model": args.judge_model, "judge_prompt": args.judge_prompt, "fix_prompt": settings.prd_fix_prompt, "checker_prompt": settings.citation_checker_prompt, "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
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
        before_md = prd_stage.render_markdown(Prd.model_validate(run["prd_before"]), title=f"PRD from eval run {n}, before the fix loop")
        with_ext(stem, f"_run{n}.before.prd.md").write_text(before_md, encoding="utf-8")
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
