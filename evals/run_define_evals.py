"""Eval: are the stories backed by evidence and the acceptance criteria testable?

Run from the repo root:
  python evals/run_define_evals.py [--dataset define_v1] [--problems 1,4,8] [--judge-model claude-opus-5-5]
                                   [--prompt define_v1] [--max-cost 4.0] [--force-audit]
It runs the real define stage (problem critic, writer, feature critic) on the 13 real
problems from the v4 synthesis run, then an LLM judge grades every story and every
criterion with the rubric in prompts/define_judge_v2.md. It needs SPECWRIGHT_API_KEY
and VOYAGE_API_KEY and costs a few dollars.

Two scores, one per question the brief asks:
- Stories:  how many are labelled 2 (the cited items show the persona, the goal and the benefit)
- Criteria: how many are labelled 2 (a tester could pass or fail it without asking)
Labels are 0, 1, 2, like the retrieval judge (ADR 0018). A third number checks the feature
critic against the judge: of the items the judge rates below 2, how many did the critic flag?

Then it draws 15 judgments for a human audit: `audit.md` hides the judge's label and
`audit_key.json` keeps it. Don't open the key until you have labelled the sheet.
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
from app.config import PRICES, settings  # noqa: E402
from app.llm import call_structured  # noqa: E402
from app.schemas import Evidence, Problem, ProblemList  # noqa: E402
from app.stages import define  # noqa: E402
from app.store import StoredProblem  # noqa: E402
from run_critic_evals import load_evidence_and_search  # noqa: E402
from run_evals import dataset_description, dataset_tag, read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
DEFAULT_DATASET = "define_v1"
EVIDENCE_DATASET = "clinic_mixed_v1.1"
JUDGE_PROMPT = ROOT / "backend" / "app" / "prompts" / "define_judge_v2.md"  # v2 takes the product from a <dataset> line (Session 25)
AUDIT_SIZE, AUDIT_STORIES, AUDIT_SEED = 15, 8, 19  # 8 stories and 7 criteria, same sample for the same run


def with_ext(stem: Path, ext: str) -> Path:
    """Add an extension without treating dots in the name (clinic_mixed_v1.1) as one."""
    return stem.with_name(stem.name + ext)


# ---- the judge -------------------------------------------------------------

class ItemJudgment(BaseModel):
    kind: Literal["story", "criterion"]
    number: int = Field(description="The story's or criterion's number in the message, starting at 1")
    label: Literal[0, 1, 2]
    reason: str = Field(description="One short line, under 20 words")


class FeatureJudgment(BaseModel):
    items: list[ItemJudgment]


def judge_brief(feature: "define.Feature", problem: Problem, evidence_by_id: dict[str, Evidence], domain: str = "") -> str:
    """The judge's input. Everything uploaded or model-written is escaped inside a tag.

    `domain` is the one-line dataset description from the dataset's manifest. It opens the brief.
    """
    cited = list(dict.fromkeys(i for s in feature.user_stories for i in s.evidence_ids))
    blocks = []
    for item_id in cited:
        e = evidence_by_id.get(item_id)
        speaker = f' speaker="{escape(e.metadata["speaker"], quote=True)}"' if e and e.metadata.get("speaker") else ""
        text = escape(e.text, quote=False) if e else "(no evidence item has this ID)"
        blocks.append(f'<evidence id="{escape(item_id, quote=True)}"{speaker}>\n{text}\n</evidence>')
    # define_v2 lets the writer label a "so that" it assumed. The judge sees the label, because the PM does.
    # The rubric itself is unchanged: a benefit that isn't in the cited items still can't earn a 2.
    stories = [f'<story number="{n}" cites="{escape(", ".join(s.evidence_ids), quote=True)}">\n'
               f"{escape(s.story, quote=False)}\n"
               + (f"The writer says the benefit is an assumption: {escape(s.assumption, quote=False)}\n" if s.assumption else "")
               + "</story>" for n, s in enumerate(feature.user_stories, start=1)]
    criteria = [f'<criterion number="{n}">\nGiven {escape(c.given, quote=False)}\nWhen {escape(c.when, quote=False)}\n'
                f"Then {escape(c.then, quote=False)}\n</criterion>" for n, c in enumerate(feature.acceptance_criteria, start=1)]
    return (dataset_tag(domain) + f"<problem>\n{escape(problem.title, quote=False)}: {escape(problem.description, quote=False)}\n</problem>\n\n"
            + "\n\n".join(blocks) + "\n\n" + "\n\n".join(stories) + "\n\n" + "\n\n".join(criteria))


def missing_items(judgment: FeatureJudgment, n_stories: int, n_criteria: int) -> list[str]:
    """Which stories or criteria the judge skipped or labelled twice. Empty means complete."""
    seen = [(i.kind, i.number) for i in judgment.items]
    wanted = [("story", n) for n in range(1, n_stories + 1)] + [("criterion", n) for n in range(1, n_criteria + 1)]
    return [f"{k} {n}" for k, n in wanted if seen.count((k, n)) != 1]


def judge_feature(feature: "define.Feature", problem: Problem, evidence_by_id: dict[str, Evidence],
                  model: str, domain: str = "") -> tuple[FeatureJudgment, list[str]]:
    """Grade one feature. Asks twice if the first answer skips an item. Returns (judgment, items still missing)."""
    system = JUDGE_PROMPT.read_text(encoding="utf-8")
    user = judge_brief(feature, problem, evidence_by_id, domain)
    n_s, n_c = len(feature.user_stories), len(feature.acceptance_criteria)
    for _ in range(2):
        judgment = call_structured(model=model, system=system, user=user, output_model=FeatureJudgment)
        gaps = missing_items(judgment, n_s, n_c)
        if not gaps:
            break
    return judgment, gaps


# ---- scoring (pure functions, no API calls) ---------------------------------

def score_judgments(rows: list[dict]) -> dict:
    """Roll labelled items up. Each row: kind, label, flagged (did the feature critic flag it?)."""
    out = {}
    for kind in ("story", "criterion"):
        mine = [r for r in rows if r["kind"] == kind]
        labels = [r["label"] for r in mine]
        below = [r for r in mine if r["label"] < 2]
        flagged = [r for r in mine if r["flagged"]]
        out[kind] = {
            "n": len(mine),
            "label_2": labels.count(2), "label_1": labels.count(1), "label_0": labels.count(0),
            "share_2": round(labels.count(2) / len(mine), 3) if mine else None,
            "mean_label": round(statistics.mean(labels), 3) if labels else None,
            # The feature critic against the judge: of items below 2, how many did the critic flag,
            # and of items the critic flagged, how many were below 2?
            # Stories the writer labelled as resting on an assumption (define_v2), and how the judge rated them.
            "assumed": sum(r.get("assumed", False) for r in mine),
            "assumed_label_2": sum(r.get("assumed", False) and r["label"] == 2 for r in mine),
            "below_2": len(below), "below_2_flagged": sum(r["flagged"] for r in below),
            "flagged": len(flagged), "flagged_rated_2": sum(r["label"] == 2 for r in flagged),
        }
    return out


def flatten(features: list[dict], judgments: dict[str, dict]) -> list[dict]:
    """One row per judged item, joined to what the feature critic said about it."""
    rows = []
    for f in features:
        j = judgments.get(f["id"])
        if not j:
            continue
        review = f["review"]
        unsupported = {x["story"] for x in review["story_findings"] if not x["supported"]}
        untestable = {x["criterion"] for x in review["criterion_findings"] if not x["testable"]}
        reviewed = review["outcome"] == "review"
        for item in j["items"]:
            text = (f["user_stories"][item["number"] - 1]["story"] if item["kind"] == "story" else
                    _criterion_text(f["acceptance_criteria"][item["number"] - 1]))
            flagged = item["number"] in (unsupported if item["kind"] == "story" else untestable)
            assumed = item["kind"] == "story" and bool(f["user_stories"][item["number"] - 1].get("assumption"))
            rows.append({"assumed": assumed, "feature": f["id"], "kind": item["kind"], "number": item["number"], "label": item["label"],
                         "reason": item["reason"], "text": text, "flagged": flagged and reviewed,
                         "cited": f["user_stories"][item["number"] - 1]["evidence_ids"] if item["kind"] == "story" else []})
    return rows


def _criterion_text(c: dict) -> str:
    return f"Given {c['given']} When {c['when']} Then {c['then']}"


# ---- the audit sheet -----------------------------------------------------------

def audit_sample(rows: list[dict], n: int = AUDIT_SIZE, n_stories: int = AUDIT_STORIES, seed: int = AUDIT_SEED) -> list[dict]:
    """n random judgments: n_stories stories and the rest criteria. Same rows and seed, same sample."""
    rng = random.Random(seed)
    key = lambda r: (r["feature"], r["kind"], r["number"])
    stories = sorted((r for r in rows if r["kind"] == "story"), key=key)
    criteria = sorted((r for r in rows if r["kind"] == "criterion"), key=key)
    picked = rng.sample(stories, min(n_stories, len(stories)))
    picked += rng.sample(criteria, min(n - len(picked), len(criteria)))
    rng.shuffle(picked)  # so the sheet doesn't list all the stories first
    return picked


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def render_audit(sample: list[dict], evidence_by_id: dict[str, Evidence], judge_model: str) -> str:
    lines = [
        "# Define audit: define_v1 judgments", "",
        f"{len(sample)} judgments drawn at random (seed {AUDIT_SEED}) from one run, labelled by `{judge_model}` with `define_judge_v2`.",
        "The judge's label is hidden. It is in `audit_key.json`: don't open it until you're done.", "",
        "**How to fill it in.** For a **story**, read the cited evidence and write `0`, `1` or `2`: "
        "`2` the cited items show this persona wants this for this reason, `1` on topic but part is a guess, "
        "`0` not supported. For a **criterion**, write `2` if a tester could pass or fail it without asking anyone, "
        "`1` if one thing is vague, `0` if it can't be checked. Rubric: `backend/app/prompts/define_judge_v2.md`.", "",
        "| # | Kind | Feature | Text | Cited evidence | Your verdict |", "| --- | --- | --- | --- | --- | --- |",
    ]
    for n, r in enumerate(sample, start=1):
        cited = "<br>".join(f"**{i}**: {_cell(evidence_by_id[i].text) if i in evidence_by_id else '(missing)'}"
                            for i in r["cited"]) or "-"
        lines.append(f"| {n} | {r['kind']} {r['number']} | {r['feature']} | {_cell(r['text'])} | {cited} |  |")
    return "\n".join(lines) + "\n"


def audit_key(sample: list[dict], judge_model: str) -> dict:
    return {"seed": AUDIT_SEED, "judge_model": judge_model,
            "note": "Judge labels for audit.md. Don't read before you fill in the sheet.",
            "rows": {str(n): {"feature": r["feature"], "kind": r["kind"], "number": r["number"],
                              "judge_label": r["label"], "judge_reason": r["reason"], "critic_flagged": r["flagged"]}
                     for n, r in enumerate(sample, start=1)}}


# ---- reports ------------------------------------------------------------------

def render(result: dict) -> str:
    s, u = result["score"], result["usage"]
    st, cr = s["story"], s["criterion"]

    def pct(x):
        return "-" if x is None else f"{x:.0%}"

    lines = [
        f"# Define eval: {result['prompt']} on {result['dataset']}", "",
        f"- Writer {result['writer_model']}, critics {result['critic_model']}, judge {result['judge_model']}",
        f"- Run at: {result['timestamp']}",
        f"- Features: {result['features']} written from {result['problems_selected']} problems, "
        f"{len(result['skipped'])} skipped" + (": " + "; ".join(f"{k['problem_id']} ({k['reason'][:60]})" for k in result["skipped"]) if result["skipped"] else ""),
        f"- **Stories judged supported (label 2): {st['label_2']} of {st['n']} ({pct(st['share_2'])})**, "
        f"partly {st['label_1']}, not {st['label_0']}, mean label {st['mean_label']}",
        f"- **Criteria judged testable (label 2): {cr['label_2']} of {cr['n']} ({pct(cr['share_2'])})**, "
        f"with a question {cr['label_1']}, not testable {cr['label_0']}, mean label {cr['mean_label']}",
        f"- Stories the writer labelled as assuming their benefit: {st['assumed']} of {st['n']}"
        + (f", {st['assumed_label_2']} of them still judged 2" if st["assumed"] else ""),
        f"- Feature critic against the judge, stories: flagged {st['below_2_flagged']} of the {st['below_2']} the judge rated below 2; "
        f"{st['flagged_rated_2']} of its {st['flagged']} flags were on stories the judge rated 2",
        f"- Feature critic against the judge, criteria: flagged {cr['below_2_flagged']} of the {cr['below_2']} the judge rated below 2; "
        f"{cr['flagged_rated_2']} of its {cr['flagged']} flags were on criteria the judge rated 2",
        f"- Citations removed from stories by code (not in the allowed evidence): {result['citations_removed']}",
        f"- Judge gaps (items it never labelled): {len(result['judge_gaps'])}",
        f"- Cost: ${u['cost_usd']:.4f} for {u['api_calls']} calls (writer, both critics, judge)", "",
        "| Feature | Problem | Stories (2/1/0) | Criteria (2/1/0) | Reach | Confidence | Critic flags |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    rows = result["rows"]
    for f in result["feature_summaries"]:
        mine = [r for r in rows if r["feature"] == f["id"]]
        tally = lambda k: "/".join(str(sum(r["label"] == v for r in mine if r["kind"] == k)) for v in (2, 1, 0))
        lines.append(f"| {f['id']} {f['title']} | {f['problem_ids'][0]} | {tally('story')} | {tally('criterion')} | "
                     f"{f['reach']} | {f['confidence']} | {f['flags']} |")
    return "\n".join(lines) + "\n"


# ---- running -------------------------------------------------------------------

def load_problems(dataset: str) -> list[StoredProblem]:
    problems = ProblemList.model_validate_json((DATASETS_DIR / dataset / "problems.json").read_text(encoding="utf-8")).problems
    return [StoredProblem(id=f"PR-{n}", problem=p) for n, p in enumerate(problems, start=1)]


def run_once(stored: list[StoredProblem], selected: list[StoredProblem], evidence: list[Evidence], search, args) -> dict:
    evidence_by_id = {e.id: e for e in evidence}
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    result = define.define_features(
        selected, stored, evidence, search, max_cost_usd=args.max_cost, workers=args.workers,
        define_prompt=args.prompt)
    features = [f.model_dump(mode="json") for f in result.features]
    problem_of = {s.id: s.problem for s in stored}

    judgments, gaps = {}, []
    for f in result.features:
        judgment, missing = judge_feature(f, problem_of[f.problem_ids[0]], evidence_by_id, args.judge_model,
                                         dataset_description(DATASETS_DIR / EVIDENCE_DATASET))
        judgments[f.id] = judgment.model_dump(mode="json")
        gaps += [f"{f.id} {m}" for m in missing]
        print(f"  judged {f.id}: {len(f.user_stories)} stories, {len(f.acceptance_criteria)} criteria")
    rows = flatten(features, judgments)

    # The define stage words this warning, so read the count back out of it.
    removed = sum(int(w.split()[0]) for f in result.features for w in f.warnings if "removed from the stories" in w)
    return {
        "dataset": args.dataset, "prompt": args.prompt, "writer_model": settings.model_main,
        "critic_model": settings.model_deep, "judge_model": args.judge_model,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "problems_selected": len(selected), "features": len(features),
        "skipped": [k.model_dump() for k in result.skipped],
        "citations_removed": removed, "judge_gaps": gaps,
        "usage": usage_and_cost(read_trace_since(offset)),  # every model call of this run, from the trace
        "score": score_judgments(rows), "rows": rows, "judgments": judgments,
        "feature_summaries": [summarize_feature(f) for f in features],
        "features_full": features,
    }


def summarize_feature(f: dict) -> dict:
    review = f["review"]
    if review["outcome"] == "review":
        flags = (f"{sum(not x['supported'] for x in review['story_findings'])} stories, "
                 f"{sum(not x['testable'] for x in review['criterion_findings'])} criteria")
    else:
        flags = f"not reviewed ({review['outcome']})"
    return {"id": f["id"], "title": f["title"], "problem_ids": f["problem_ids"], "reach": f["rice"]["reach"],
            "confidence": f["rice"]["confidence"], "flags": flags}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score the define stage with an LLM judge.")
    p.add_argument("--dataset", default=DEFAULT_DATASET)
    p.add_argument("--prompt", default=settings.define_prompt, choices=define.available_prompts())
    p.add_argument("--judge-model", default=settings.model_deep, choices=sorted(PRICES),
                   help="the deep model by default: a different model from the writer, so it doesn't grade its own work")
    p.add_argument("--problems", help="comma-separated problem numbers to define (default: all 13)")
    p.add_argument("--max-cost", type=float, default=settings.critic_max_cost_usd, help="cap for the critics, in dollars")
    p.add_argument("--workers", type=int, default=settings.critic_workers)
    p.add_argument("--force-audit", action="store_true", help="overwrite audit.md even if it exists")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if not settings.api_key or not settings.voyage_api_key:
        sys.exit("Set SPECWRIGHT_API_KEY and VOYAGE_API_KEY first. This eval calls the real models and the real search.")
    folder = DATASETS_DIR / args.dataset
    if not folder.is_dir():
        sys.exit(f"No dataset at {folder}")
    stored = load_problems(args.dataset)
    wanted = {f"PR-{int(n)}" for n in args.problems.split(",")} if args.problems else {s.id for s in stored}
    selected = [s for s in stored if s.id in wanted]

    print(f"Indexing {EVIDENCE_DATASET} for search (first run builds contextual chunks, a few minutes)...")
    evidence, search = load_evidence_and_search(EVIDENCE_DATASET)
    print(f"{len(evidence)} evidence items. Defining {len(selected)} problems...")
    result = run_once(stored, selected, evidence, search, args)

    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_{args.dataset}_{args.prompt}_{settings.model_main}"
    with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = render(result)
    with_ext(stem, ".md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {stem}.json and .md")

    audit_path = folder / "audit.md"
    if audit_path.exists() and not args.force_audit:
        print(f"{audit_path} exists, so the audit sheet was not redrawn (use --force-audit).")
        return
    evidence_by_id = {e.id: e for e in evidence}
    sample = audit_sample(result["rows"])
    audit_path.write_text(render_audit(sample, evidence_by_id, args.judge_model), encoding="utf-8")
    (folder / "audit_key.json").write_text(json.dumps(audit_key(sample, args.judge_model), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {audit_path} and audit_key.json: {len(sample)} judgments to check.")


if __name__ == "__main__":
    main()
