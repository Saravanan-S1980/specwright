"""Pooled relevance labels for retrieval_v1, judged by the main model.

Why pool? The answer key lists the items that *prove* a problem, not every item
*about* it, so search results that were right got marked wrong (ADR 0016).
Pooling is how search benchmarks like TREC handle this: run every system,
collect what they return, and judge that pool. An item no system returned
can't change any system's precision, so it doesn't need a label.

Steps:
1. For each question, take the top 10 from every configuration we measure
   (4 modes, both rerankers, both chunkings) and remove duplicates.
2. Ask the judge to label each (question, item) pair 0, 1 or 2 with a reason.
   One question per call. Items are sorted by ID, so the judge can't see which
   mode returned an item or at what rank.
3. Save evals/datasets/retrieval_v1/qrels.json, then draw 30 random judgments
   into audit.md for a human to check (see audit_agreement.py).

Run from the repo root:
  python evals/label_relevance.py            # label what's missing, then write audit.md
  python evals/label_relevance.py --audit-only

Needs VOYAGE_API_KEY (to run the searches) and SPECWRIGHT_API_KEY (the judge).
Questions already labelled with the same pool are skipped, so a re-run after a
crash picks up where it stopped.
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
from run_evals import load_evidence, read_trace_since, usage_and_cost  # noqa: E402

DATASET_DIR = ROOT / "evals" / "datasets" / "retrieval_v1"
QRELS_PATH = DATASET_DIR / "qrels.json"
AUDIT_PATH = DATASET_DIR / "audit.md"
PROMPT_NAME = "relevance_judge_v1"
PROMPT_PATH = ROOT / "backend" / "app" / "prompts" / f"{PROMPT_NAME}.md"

POOL_DEPTH = 10
RERANK_MODELS = ["rerank-2.5", "rerank-3"]
AUDIT_SIZE = 30
AUDIT_SEED = 1515  # fixed, so the same 30 come out every time


# ---- What the judge returns ----

class Judgment(BaseModel):
    id: str = Field(description="The item's id, copied from its tag")
    label: Literal[0, 1, 2] = Field(description="0 not relevant, 1 partly relevant, 2 clearly relevant")
    reason: str = Field(description="One short line naming what the item is about")


class Judgments(BaseModel):
    judgments: list[Judgment]


# ---- Pooling ----

def configurations() -> list[tuple[Chunking, Mode, str | None]]:
    """Every (chunking, mode, reranker) the re-measure will report."""
    out = []
    for chunking in Chunking:
        for mode in (Mode.keyword, Mode.vector, Mode.hybrid):
            out.append((chunking, mode, None))
        for model in RERANK_MODELS:
            out.append((chunking, Mode.hybrid_rerank, model))
    return out


def build_pools(evidence: list[Evidence], questions: list[dict], embedder: Embedder,
                depth: int = POOL_DEPTH) -> dict[str, list[str]]:
    """Question id -> sorted, de-duplicated item ids from every configuration's top `depth`."""
    pools: dict[str, set[str]] = {q["id"]: set() for q in questions}
    indexes = {c: EvidenceIndex(evidence, embedder, chunking=c) for c in Chunking}
    for chunking, mode, rerank_model in configurations():
        if rerank_model:
            embedder.rerank_model = rerank_model
        print(f"pooling {chunking.value} / {mode.value} {rerank_model or ''}", flush=True)
        for q in questions:
            for hit in indexes[chunking].search(q["question"], k=depth, mode=mode):
                pools[q["id"]].add(hit.evidence.id)
    # Sorting by ID hides rank and mode from the judge.
    return {qid: sorted(ids) for qid, ids in pools.items()}


# ---- Judging ----

def render_item(e: Evidence) -> str:
    # Escape so an item can't close its own tag or open a fake one.
    attrs = {"id": e.id, "type": e.source_type.value, "source": e.metadata.get("source", ""),
             "speaker": e.metadata.get("speaker", "")}
    attr_text = " ".join(f'{k}="{html.escape(v, quote=True)}"' for k, v in attrs.items() if v)
    body = f"{e.title}\n{e.text}" if e.title else e.text
    return f"<item {attr_text}>\n{html.escape(body, quote=False)}\n</item>"


def judge_message(question: str, items: list[Evidence]) -> str:
    rendered = "\n\n".join(render_item(e) for e in items)
    return (f"<question>{html.escape(question, quote=False)}</question>\n\n"
            f"Label each of these {len(items)} items.\n\n{rendered}")


def judge_question(question: str, items: list[Evidence], model: str) -> dict[str, dict]:
    """Label every item for one question. Returns item id -> {label, reason}.

    If the judge skips or invents items, ask once more for just the missing
    ones, then fail loudly rather than save a partial pool.
    """
    system = PROMPT_PATH.read_text(encoding="utf-8")
    labels: dict[str, dict] = {}
    todo = list(items)
    for _ in range(2):
        out = llm.call_structured(model, system, judge_message(question, todo), Judgments)
        wanted = {e.id for e in todo}
        for j in out.judgments:
            if j.id in wanted and j.id not in labels:
                labels[j.id] = {"label": j.label, "reason": j.reason}
        todo = [e for e in todo if e.id not in labels]
        if not todo:
            return labels
    raise RuntimeError(f"judge left {len(todo)} items unlabelled for {question!r}")


# ---- Files ----

def load_qrels() -> dict:
    if QRELS_PATH.exists():
        return json.loads(QRELS_PATH.read_text(encoding="utf-8"))
    return {}


def save_qrels(qrels: dict) -> None:
    QRELS_PATH.write_text(json.dumps(qrels, indent=2) + "\n", encoding="utf-8")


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


def main() -> None:
    parser = argparse.ArgumentParser(description="Pool, judge and write retrieval_v1 qrels.")
    parser.add_argument("--audit-only", action="store_true", help="only rewrite audit.md")
    parser.add_argument("--model", default=settings.model_main)
    args = parser.parse_args()

    data = json.loads((DATASET_DIR / "questions.json").read_text(encoding="utf-8"))
    evidence = load_evidence(ROOT / "evals" / "datasets" / data["built_on"])
    by_id = {e.id: e for e in evidence}
    questions = {q["id"]: q["question"] for q in data["questions"]}

    if not args.audit_only:
        if not settings.voyage_api_key or not settings.api_key:
            sys.exit("Needs VOYAGE_API_KEY and SPECWRIGHT_API_KEY.")
        pools = build_pools(evidence, data["questions"], Embedder())
        qrels = load_qrels() or {"questions": {}}
        qrels.update({
            "dataset": data["dataset"], "built_on": data["built_on"],
            "judge_model": args.model, "prompt": PROMPT_NAME,
            "pool": {"depth": POOL_DEPTH, "configurations": [
                f"{c.value}/{m.value}" + (f"/{r}" if r else "") for c, m, r in configurations()]},
            "relevant_label": 2,
            # Flipped to "audited" by hand once the audit is done and agreement is acceptable.
            "status": qrels.get("status", "pending_human_audit"),
        })
        rejudged = False
        trace_offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
        for qid, ids in pools.items():
            done = qrels["questions"].get(qid)
            if done and sorted(done["labels"]) == ids:
                continue  # already judged this exact pool
            print(f"judging {qid}: {len(ids)} items", flush=True)
            labels = judge_question(questions[qid], [by_id[i] for i in ids], args.model)
            if not rejudged:
                # New labels haven't been audited, so the old audit no longer covers the file.
                rejudged = True
                qrels["status"] = "pending_human_audit"
                qrels.pop("audit", None)
            qrels["questions"][qid] = {"question": questions[qid],
                                       "labels": {i: labels[i] for i in ids}}
            save_qrels(qrels)  # after every question, so a crash loses at most one
        qrels["labelled_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        save_qrels(qrels)
        usage = usage_and_cost(read_trace_since(trace_offset))
        print(f"judge usage this run: {usage}")

    qrels = load_qrels()
    AUDIT_PATH.write_text(render_audit(qrels, questions, by_id), encoding="utf-8")
    print(f"wrote {AUDIT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
