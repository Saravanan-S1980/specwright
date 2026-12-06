"""Pooled relevance labels for retrieval_v1, judged by the main model.

Why pool? The answer key lists the items that *prove* a problem, not every item
*about* it, so search results that were right got marked wrong (ADR 0016).
Pooling is how search benchmarks like TREC handle this: run every system,
collect what they return, and judge that pool. An item no system returned
can't change any system's precision, so it doesn't need a label.

Steps:
1. For each question, take the top 10 from every configuration we measure
   (4 modes, both rerankers, every chunking) and remove duplicates.
2. Ask the judge to label each (question, item) pair 0, 1 or 2 with a reason.
   One question per call. Items are sorted by ID, so the judge can't see which
   mode returned an item or at what rank.
3. Save the labels, then draw random judgments for a human to check.

Two label sets (never compare numbers across them):
  v1  Session 15b. plain + qa chunking, rubric relevance_judge_v1, qrels.json,
      30-row audit.md that shows the judge's label next to each row.
      Frozen: it's audited, so don't re-run it.
  v2  Session 15c. plain + qa + contextual chunking, rubric v2, qrels_v2.json,
      a 20-row audit that hides the judge's label (audit_v2.md) and keeps it in
      audit_v2_key.json, with at least 8 rows whose label changed from v1 or is new.

Run from the repo root:
  python evals/label_relevance.py                 # v2: label what's missing, then draw the audit
  python evals/label_relevance.py --audit-only    # only redraw the audit files
  python evals/label_relevance.py --labels v1     # reproduce v1 (resets its audit status!)

Needs VOYAGE_API_KEY (to run the searches) and SPECWRIGHT_API_KEY (the judge).
Only pairs with no label yet are judged (Session 17), so a re-run after a crash
picks up where it stopped, and a bigger pool costs only its new pairs. Every
question's pool always includes its answer-key items.
"""

import argparse
import html
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app import llm  # noqa: E402
from app.config import settings  # noqa: E402
from app.retrieval.chunks import Chunking  # noqa: E402
from app.retrieval.embed import Embedder  # noqa: E402
from app.retrieval.index import EvidenceIndex, Mode  # noqa: E402
from app.schemas import Evidence  # noqa: E402
import audit_agreement  # noqa: E402
from run_evals import dataset_description, dataset_tag, load_evidence, read_trace_since, usage_and_cost  # noqa: E402

DATASET_DIR = ROOT / "evals" / "datasets" / "retrieval_v1"
PROMPTS_DIR = ROOT / "backend" / "app" / "prompts"

POOL_DEPTH = 10
RERANK_MODELS = ["rerank-2.5", "rerank-3"]

# v1 (Session 15b): the original labels, audited by the owner. Frozen.
QRELS_PATH = DATASET_DIR / "qrels.json"
AUDIT_PATH = DATASET_DIR / "audit.md"
PROMPT_NAME = "relevance_judge_v1"
AUDIT_SIZE = 30
AUDIT_SEED = 1515  # fixed, so the same 30 come out every time

# v2 (Session 15c): re-judged with rubric v2 over a bigger pool.
QRELS_V2_PATH = DATASET_DIR / "qrels_v2.json"
AUDIT_V2_PATH = DATASET_DIR / "audit_v2.md"
AUDIT_V2_KEY_PATH = DATASET_DIR / "audit_v2_key.json"
PROMPT_NAME_V2 = "relevance_judge_v2"
PROMPT_NAME_V3 = "relevance_judge_v3"  # v3 takes the product from a <dataset> line. For labels on a new dataset (Session 25).
AUDIT_V2_SIZE = 20
AUDIT_V2_SEED = 1520  # a new seed, so the sample isn't v1's
AUDIT_V2_MIN_CHANGED = 8  # at least this many rows are labels that changed from v1, or are new
AUDIT_V2_CHANGED_ROWS = 10  # we draw this many (half the sheet), which satisfies the minimum

# Top-up audit: the first v2 audit drew no pair whose label moved from v1, so
# the rubric v2 rule went untested. This draws only from the changed pairs.
AUDIT_TOPUP_PATH = DATASET_DIR / "audit_v2_topup.md"
AUDIT_TOPUP_KEY_PATH = DATASET_DIR / "audit_v2_topup_key.json"
AUDIT_TOPUP_SIZE = 8
AUDIT_TOPUP_SEED = 1521

V1_CHUNKINGS = (Chunking.plain, Chunking.qa)


# ---- What the judge returns ----

class Judgment(BaseModel):
    id: str = Field(description="The item's id, copied from its tag")
    label: Literal[0, 1, 2] = Field(description="0 not relevant, 1 partly relevant, 2 clearly relevant")
    reason: str = Field(description="One short line naming what the item is about")


class Judgments(BaseModel):
    judgments: list[Judgment]


# ---- Pooling ----

def configurations(chunkings: tuple[Chunking, ...] = tuple(Chunking)) -> list[tuple[Chunking, Mode, str | None]]:
    """Every (chunking, mode, reranker) the re-measure will report."""
    out = []
    for chunking in chunkings:
        for mode in (Mode.keyword, Mode.vector, Mode.hybrid):
            out.append((chunking, mode, None))
        for model in RERANK_MODELS:
            out.append((chunking, Mode.hybrid_rerank, model))
    return out


def build_pools(evidence: list[Evidence], questions: list[dict], embedder: Embedder,
                depth: int = POOL_DEPTH,
                chunkings: tuple[Chunking, ...] = tuple(Chunking)) -> dict[str, list[str]]:
    """Question id -> sorted, de-duplicated item ids from every configuration's top `depth`."""
    # Always pool the answer key (Session 17). The answer key lists the items that
    # prove a problem. If no search configuration happens to return one, it would
    # never get a label, and the pooled score could not tell "found it" from "never judged".
    pools: dict[str, set[str]] = {q["id"]: set(q.get("relevant_ids", [])) for q in questions}
    indexes = {c: EvidenceIndex(evidence, embedder, chunking=c) for c in chunkings}
    for chunking, mode, rerank_model in configurations(chunkings):
        if rerank_model:
            embedder.rerank_model = rerank_model
        print(f"pooling {chunking.value} / {mode.value} {rerank_model or ''}", flush=True)
        for q in questions:
            for hit in indexes[chunking].search(q["question"], k=depth, mode=mode):
                pools[q["id"]].add(hit.evidence.id)
    # Sorting by ID hides rank and mode from the judge.
    return {qid: sorted(ids) for qid, ids in pools.items()}


# ---- Judging ----

def new_pairs(labelled: dict, pool: list[str]) -> list[str]:
    """The pooled item IDs that have no label yet, in pool order."""
    return [i for i in pool if i not in labelled]


def render_item(e: Evidence) -> str:
    # Escape so an item can't close its own tag or open a fake one.
    attrs = {"id": e.id, "type": e.source_type.value, "source": e.metadata.get("source", ""),
             "speaker": e.metadata.get("speaker", "")}
    attr_text = " ".join(f'{k}="{html.escape(v, quote=True)}"' for k, v in attrs.items() if v)
    body = f"{e.title}\n{e.text}" if e.title else e.text
    return f"<item {attr_text}>\n{html.escape(body, quote=False)}\n</item>"


def judge_message(question: str, items: list[Evidence], domain: str = "") -> str:
    """The judge's input. `domain` is the one-line dataset description (Session 25): relevance_judge_v3 reads it."""
    rendered = "\n\n".join(render_item(e) for e in items)
    return (dataset_tag(domain) + f"<question>{html.escape(question, quote=False)}</question>\n\n"
            f"Label each of these {len(items)} items.\n\n{rendered}")


def judge_question(question: str, items: list[Evidence], model: str,
                   prompt_name: str = PROMPT_NAME, domain: str = "") -> dict[str, dict]:
    """Label every item for one question. Returns item id -> {label, reason}.

    If the judge skips or invents items, ask once more for just the missing
    ones, then fail loudly rather than save a partial pool.
    """
    system = (PROMPTS_DIR / f"{prompt_name}.md").read_text(encoding="utf-8")
    labels: dict[str, dict] = {}
    todo = list(items)
    for _ in range(2):
        out = llm.call_structured(model, system, judge_message(question, todo, domain), Judgments)
        wanted = {e.id for e in todo}
        for j in out.judgments:
            if j.id in wanted and j.id not in labels:
                labels[j.id] = {"label": j.label, "reason": j.reason}
        todo = [e for e in todo if e.id not in labels]
        if not todo:
            return labels
    raise RuntimeError(f"judge left {len(todo)} items unlabelled for {question!r}")


# ---- Files ----

def load_qrels(path: Path = QRELS_PATH) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_qrels(qrels: dict, path: Path = QRELS_PATH) -> None:
    path.write_text(json.dumps(qrels, indent=2) + "\n", encoding="utf-8")


def audit_sample(qrels: dict, n: int = AUDIT_SIZE, seed: int = AUDIT_SEED) -> list[tuple[str, str]]:
    """n random (question id, item id) pairs. Same seed, same sample."""
    pairs = sorted((qid, iid) for qid, q in qrels["questions"].items() for iid in q["labels"])
    return random.Random(seed).sample(pairs, min(n, len(pairs)))


def _cell(text: str) -> str:
    """Make text safe for one markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def render_audit(qrels: dict, questions: dict[str, str], evidence: dict[str, Evidence]) -> str:
    lines = [
        "# Relevance audit: retrieval_v1 pooled labels",
        "",
        f"{AUDIT_SIZE} judgments drawn at random (seed {AUDIT_SEED}) from `qrels.json`, "
        f"labelled by `{qrels['judge_model']}` with `{qrels['prompt']}`.",
        "",
        "**How to fill it in.** Read the question and the item, then write your own label in "
        "the last column: `0` not relevant, `1` partly relevant, `2` clearly relevant (the item "
        "itself answers the question). Decide before you read the judge's label if you can. "
        "Leave the rest of the row alone. Then run:",
        "",
        "```bash",
        "python evals/audit_agreement.py",
        "```",
        "",
        "| # | Question | Item | Item text | Judge | Judge's reason | Your verdict |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for n, (qid, iid) in enumerate(audit_sample(qrels), start=1):
        e = evidence[iid]
        j = qrels["questions"][qid]["labels"][iid]
        speaker = f" ({e.metadata['speaker']})" if e.metadata.get("speaker") else ""
        lines.append(f"| {n} | {qid}: {_cell(questions[qid])} | {_cell(iid + speaker)} | {_cell(e.text)} "
                     f"| {j['label']} | {_cell(j['reason'])} |  |")
    return "\n".join(lines) + "\n"


# ---- The v2 audit: judge's label hidden, changed labels over-sampled ----

def changed_or_new(qrels: dict, old: dict) -> dict[tuple[str, str], str]:
    """Pairs whose label differs from v1 ("changed") or that v1 never judged ("new")."""
    out = {}
    for qid, q in sorted(qrels["questions"].items()):
        before = old.get("questions", {}).get(qid, {}).get("labels", {})
        for iid, j in sorted(q["labels"].items()):
            if iid not in before:
                out[(qid, iid)] = "new"
            elif before[iid]["label"] != j["label"]:
                out[(qid, iid)] = "changed"
    return out


def audit_sample_v2(qrels: dict, old: dict, n: int = AUDIT_V2_SIZE, seed: int = AUDIT_V2_SEED,
                    changed_rows: int = AUDIT_V2_CHANGED_ROWS) -> list[tuple[str, str]]:
    """n (question id, item id) pairs, with `changed_rows` of them changed-or-new labels.

    Why weight it? Most v2 labels equal v1's, and v1 is already audited. The pairs
    worth a human's time are the ones the new rubric or the new pool touched.
    The result is shuffled, so the sheet doesn't show which rows are which.
    """
    changed = sorted(changed_or_new(qrels, old))
    same = sorted(set((qid, iid) for qid, q in qrels["questions"].items() for iid in q["labels"])
                  - set(changed))
    rng = random.Random(seed)
    picked = rng.sample(changed, min(changed_rows, len(changed), n))
    picked += rng.sample(same, min(n - len(picked), len(same)))
    if len(picked) < n:  # not enough unchanged pairs: top up from the changed ones
        left = [p for p in changed if p not in picked]
        picked += rng.sample(left, min(n - len(picked), len(left)))
    rng.shuffle(picked)
    return picked


def audit_sample_changed(qrels: dict, old: dict, n: int = AUDIT_TOPUP_SIZE,
                         seed: int = AUDIT_TOPUP_SEED) -> list[tuple[str, str]]:
    """n pairs chosen at random from those whose label differs from v1 (not the new ones)."""
    changed = sorted(p for p, kind in changed_or_new(qrels, old).items() if kind == "changed")
    return random.Random(seed).sample(changed, min(n, len(changed)))


def render_audit_v2(sample: list[tuple[str, str]], qrels: dict, questions: dict[str, str],
                    evidence: dict[str, Evidence]) -> str:
    """The sheet for the human: question, item, an empty verdict. No judge label."""
    lines = [
        "# Relevance audit v2: retrieval_v1 pooled labels (rubric v2)",
        "",
        f"{len(sample)} judgments drawn at random (seed {AUDIT_V2_SEED}) from `qrels_v2.json`, "
        f"labelled by `{qrels['judge_model']}` with `{qrels['prompt']}`. At least {AUDIT_V2_MIN_CHANGED} rows "
        f"are labels that changed from v1 or that v1 never judged.",
        "",
        "The judge's labels are **not** on this sheet, so you decide first. They live in "
        "`audit_v2_key.json`; don't open it until you're done.",
        "",
        "**How to fill it in.** Read the question and the item, then write your own label in the last "
        "column: `0` not relevant, `1` partly relevant, `2` clearly relevant (the item itself answers "
        "the question). Judge from the point of view of the person the question asks about. Then run:",
        "",
        "```bash",
        "python evals/audit_agreement.py --labels v2",
        "```",
        "",
        "| # | Question | Item | Item text | Your verdict |",
        "| --- | --- | --- | --- | --- |",
    ]
    for n, (qid, iid) in enumerate(sample, start=1):
        e = evidence[iid]
        speaker = f" ({e.metadata['speaker']})" if e.metadata.get("speaker") else ""
        body = f"{e.title}\n{e.text}" if e.title else e.text  # what the judge saw
        lines.append(f"| {n} | {qid}: {_cell(questions[qid])} | {_cell(iid + speaker)} | {_cell(body)} |  |")
    return "\n".join(lines) + "\n"


def audit_key_v2(sample: list[tuple[str, str]], qrels: dict, old: dict) -> dict:
    kinds = changed_or_new(qrels, old)
    rows = []
    for n, (qid, iid) in enumerate(sample, start=1):
        j = qrels["questions"][qid]["labels"][iid]
        before = old.get("questions", {}).get(qid, {}).get("labels", {}).get(iid)
        rows.append({"n": n, "question_id": qid, "item_id": iid, "judge_label": j["label"],
                     "judge_reason": j["reason"], "v1_label": before["label"] if before else None,
                     "drawn_as": kinds.get((qid, iid), "unchanged")})
    return {"seed": AUDIT_V2_SEED, "note": "Judge labels for audit_v2.md. Don't read before you fill in the sheet.",
            "rows": rows}


def changes_vs_v1(qrels: dict, old: dict) -> dict:
    """How much did the new rubric and the bigger pool move the labels?"""
    kinds = changed_or_new(qrels, old)
    both = [(qid, iid) for qid, q in qrels["questions"].items() for iid in q["labels"]
            if iid in old.get("questions", {}).get(qid, {}).get("labels", {})]
    rel = lambda labels, iid: labels[iid]["label"] >= 2  # noqa: E731
    flipped = [(qid, iid) for qid, iid in both
               if rel(qrels["questions"][qid]["labels"], iid) != rel(old["questions"][qid]["labels"], iid)]
    return {
        "pairs_v2": sum(len(q["labels"]) for q in qrels["questions"].values()),
        "pairs_in_both": len(both),
        "label_changed": sum(k == "changed" for k in kinds.values()),
        "new_pairs": sum(k == "new" for k in kinds.values()),
        "relevant_flipped": len(flipped),
        "became_relevant": sum(qrels["questions"][q]["labels"][i]["label"] >= 2 for q, i in flipped),
        "stopped_being_relevant": sum(old["questions"][q]["labels"][i]["label"] >= 2 for q, i in flipped),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Pool, judge and write retrieval_v1 qrels.")
    parser.add_argument("--labels", choices=["v1", "v2"], default="v2",
                        help="v2 (default): Session 15c. v1: Session 15b, frozen and audited.")
    parser.add_argument("--audit-only", action="store_true", help="only rewrite the audit files")
    parser.add_argument("--topup", action="store_true",
                        help="only draw the top-up audit: 8 pairs whose label changed from v1")
    parser.add_argument("--force", action="store_true", help="overwrite an audit sheet that holds verdicts")
    parser.add_argument("--model", default=settings.model_main)
    parser.add_argument("--judge-prompt", choices=[PROMPT_NAME, PROMPT_NAME_V2, PROMPT_NAME_V3], default=None,
                        help="default: the rubric that made the chosen label set (v1 or v2). Use v3 for a dataset that is not a clinic")
    args = parser.parse_args()
    v2 = args.labels == "v2"
    qrels_path = QRELS_V2_PATH if v2 else QRELS_PATH
    prompt_name = args.judge_prompt or (PROMPT_NAME_V2 if v2 else PROMPT_NAME)
    chunkings = tuple(Chunking) if v2 else V1_CHUNKINGS

    data = json.loads((DATASET_DIR / "questions.json").read_text(encoding="utf-8"))
    evidence = load_evidence(ROOT / "evals" / "datasets" / data["built_on"])
    domain = dataset_description(ROOT / "evals" / "datasets" / data["built_on"])
    by_id = {e.id: e for e in evidence}
    questions = {q["id"]: q["question"] for q in data["questions"]}

    if args.topup:
        qrels, old = load_qrels(QRELS_V2_PATH), load_qrels(QRELS_PATH)
        if AUDIT_TOPUP_PATH.exists() and not args.force and any(
                r["verdict"] is not None for r in audit_agreement.parse_audit(AUDIT_TOPUP_PATH.read_text(encoding="utf-8"))):
            sys.exit(f"{AUDIT_TOPUP_PATH.name} already holds verdicts. Use --force to overwrite it.")
        sample = audit_sample_changed(qrels, old)
        AUDIT_TOPUP_PATH.write_text(render_audit_v2(sample, qrels, questions, by_id), encoding="utf-8")
        AUDIT_TOPUP_KEY_PATH.write_text(json.dumps(audit_key_v2(sample, qrels, old), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {AUDIT_TOPUP_PATH.name} and {AUDIT_TOPUP_KEY_PATH.name}")
        return

    if not args.audit_only:
        if not settings.voyage_api_key or not settings.api_key:
            sys.exit("Needs VOYAGE_API_KEY and SPECWRIGHT_API_KEY.")
        pools = build_pools(evidence, data["questions"], Embedder(), chunkings=chunkings)
        qrels = load_qrels(qrels_path) or {"questions": {}}
        qrels.update({
            "dataset": data["dataset"], "built_on": data["built_on"],
            "judge_model": args.model, "prompt": prompt_name,
            "pool": {"depth": POOL_DEPTH, "configurations": [
                f"{c.value}/{m.value}" + (f"/{r}" if r else "") for c, m, r in configurations(chunkings)]},
            "relevant_label": 2,
            # Flipped to "audited" by hand once the audit is done and agreement is acceptable.
            "status": qrels.get("status", "pending_human_audit"),
        })
        if v2:
            qrels["compared_to"] = "qrels.json"
        rejudged = False
        trace_offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
        for qid, ids in pools.items():
            done = qrels["questions"].get(qid, {"labels": {}})
            new_ids = new_pairs(done["labels"], ids)
            if not new_ids:
                continue  # every pair in this pool already has a label
            # Judge only the pairs we have no label for. Re-judging old pairs would
            # cost money and could flip labels a human has already audited.
            print(f"judging {qid}: {len(new_ids)} new of {len(ids)} items", flush=True)
            labels = judge_question(questions[qid], [by_id[i] for i in new_ids], args.model, prompt_name, domain)
            if not rejudged:
                # The new labels haven't been audited, so the file is no longer fully audited.
                rejudged = True
                qrels["status"] = "pending_human_audit"
            qrels["questions"][qid] = {"question": questions[qid],
                                       "labels": {**done["labels"], **labels}}
            save_qrels(qrels, qrels_path)  # after every question, so a crash loses at most one
        qrels["labelled_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if v2:
            qrels["changes_vs_v1"] = changes_vs_v1(qrels, load_qrels(QRELS_PATH))
        save_qrels(qrels, qrels_path)
        usage = usage_and_cost(read_trace_since(trace_offset))
        print(f"judge usage this run: {usage}")

    qrels = load_qrels(qrels_path)
    if v2:
        old = load_qrels(QRELS_PATH)
        sheet = AUDIT_V2_PATH
        if sheet.exists() and not args.force and any(
                r["verdict"] is not None for r in audit_agreement.parse_audit(sheet.read_text(encoding="utf-8"))):
            sys.exit(f"{sheet.name} already holds verdicts. Use --force to overwrite it.")
        sample = audit_sample_v2(qrels, old)
        sheet.write_text(render_audit_v2(sample, qrels, questions, by_id), encoding="utf-8")
        AUDIT_V2_KEY_PATH.write_text(json.dumps(audit_key_v2(sample, qrels, old), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {sheet.relative_to(ROOT)} and {AUDIT_V2_KEY_PATH.relative_to(ROOT)}")
    else:
        AUDIT_PATH.write_text(render_audit(qrels, questions, by_id), encoding="utf-8")
        print(f"wrote {AUDIT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
