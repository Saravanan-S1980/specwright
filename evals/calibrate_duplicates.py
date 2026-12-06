"""Pick the near-duplicate threshold from the clinic datasets, and re-check it on the second domain.

Run from the repo root:  python evals/calibrate_duplicates.py [--sample 40]

A threshold is a trade between two mistakes, so we measure both:
- False flags: items that are NOT copies but score high anyway. We take every
  searchable item in a dataset and find its closest neighbour among the others.
  In a ticket export that neighbour is usually another ticket about the same
  problem, which is the hardest honest test: same topic, different words.
  For the mixed dataset only items from other files count, because that is
  what the upload check compares (items in the same file are not compared).
  We also compare the two ticket exports with each other.
- Missed copies: we make copies of real items with small edits (a re-export, a
  forwarded email, a trimmed paste, a few reworded words) and see what
  similarity they score against the original.

The copies are synthetic, made by simple string edits with a fixed seed. That
is a limit: real duplicates are messier. It needs VOYAGE_API_KEY; embeddings
are cached in .cache/embeddings, so a re-run is free.
"""

import argparse
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app.config import settings  # noqa: E402
from app.retrieval.duplicates import comparison_texts  # noqa: E402
from app.retrieval.embed import Embedder  # noqa: E402
from app.retrieval.index import normalise  # noqa: E402
from run_evals import DATASETS_DIR, load_evidence  # noqa: E402

DATASETS = ["clinic_tickets_v1", "clinic_tickets_v2", "clinic_mixed_v1.1"]
# Session 25: the threshold was chosen on the clinic data above. This second domain is measured on its own,
# after the clinic numbers, so adding it can't change them.
SECOND_DOMAIN = "expense_mixed_v1"
CHECK_THRESHOLDS = (0.90, 0.93, 0.95)
RESULTS_DIR = ROOT / "evals" / "results"
THRESHOLDS = [round(0.80 + 0.01 * i, 2) for i in range(0, 20)]  # 0.80 .. 0.99
SEED = 20261201

# A tiny synonym table for the "reworded" edit: the same sentence, three words changed.
SYNONYMS = {
    "appointment": "visit", "visit": "appointment", "reminder": "notification",
    "charged": "billed", "patient": "customer", "booked": "scheduled", "booking": "scheduling",
    "app": "application", "late": "delayed", "wrong": "incorrect", "cancel": "cancel out of",
    "error": "problem", "payment": "charge", "doctor": "physician", "confusing": "unclear",
}


def edit_new_id(text: str, rng: random.Random) -> str:
    return text  # a re-export: same words, only the ID differs (and the ID isn't embedded)


def edit_case_punct(text: str, rng: random.Random) -> str:
    return re.sub(r"[^\w\s]", "", text.lower())


def edit_forwarded(text: str, rng: random.Random) -> str:
    return f"FWD: {text}\n\nSent from my phone"


def edit_trimmed(text: str, rng: random.Random) -> str:
    words = text.split()
    return " ".join(words[: max(4, int(len(words) * 0.75))])


def edit_reworded(text: str, rng: random.Random) -> str:
    words = text.split()
    swappable = [i for i, w in enumerate(words) if w.lower().strip(".,!?") in SYNONYMS]
    for i in rng.sample(swappable, min(3, len(swappable))):
        core = words[i].strip(".,!?")
        words[i] = words[i].replace(core, SYNONYMS[core.lower()])
    return " ".join(words)


EDITS = {
    "re-export (new ID)": edit_new_id,
    "lowercase, no punctuation": edit_case_punct,
    "forwarded (FWD: and signature)": edit_forwarded,
    "trimmed (last quarter cut)": edit_trimmed,
    "reworded (up to 3 synonyms)": edit_reworded,
}


def embed(embedder: Embedder, texts: list[str]) -> np.ndarray:
    return normalise(embedder.embed(texts, input_type="document"))


def neighbour_scores(vectors: np.ndarray, texts: list[str], files: list[str] | None) -> np.ndarray:
    """Each item's best cosine similarity to a *different-text* item (from another file, if `files` is given).

    Pairs with word-for-word identical text are left out. Those are the
    templated tickets that appear many times in the clinic exports. They score
    1.0 whatever the threshold, so they can't tell us where to put it; they are
    counted separately.
    """
    sims = vectors @ vectors.T
    np.fill_diagonal(sims, -1.0)
    same_text = np.array([[a == b for b in texts] for a in texts])
    sims = np.where(same_text, -1.0, sims)
    if files is not None:
        same_file = np.array([[a == b for b in files] for a in files])
        sims = np.where(same_file, -1.0, sims)
    return sims.max(axis=1)


def percentile_row(values: np.ndarray) -> str:
    p = np.percentile(values, [50, 90, 99, 100])
    return f"median {p[0]:.3f}, p90 {p[1]:.3f}, p99 {p[2]:.3f}, max {p[3]:.3f}"


def second_domain_section(embedder: Embedder, sample: int) -> list[str]:
    """Re-check the chosen threshold on a dataset it was not calibrated on. Same two measures, reported alone."""
    rng = random.Random(SEED + 1)
    evidence = load_evidence(DATASETS_DIR / SECOND_DOMAIN)
    ids, texts = comparison_texts(evidence)
    by_id = {e.id: e for e in evidence}
    files = [by_id[i].metadata.get("source", "tickets") for i in ids]
    vectors = embed(embedder, texts)
    negative = neighbour_scores(vectors, texts, files)  # items in other files, like the upload check
    picks = rng.sample(range(len(ids)), min(sample, len(ids)))
    positives = {}
    for edit, fn in EDITS.items():
        vecs = embed(embedder, [fn(texts[i], rng) for i in picks])
        positives[edit] = np.array([float(vecs[n] @ vectors[i]) for n, i in enumerate(picks)])
    top = np.sort(negative)[::-1][:5]
    lines = ["", f"## Second domain: {SECOND_DOMAIN} (Session 25)", "",
             f"Not used to pick the threshold. {len(ids)} searchable items, compared with items in other files. "
             f"Copies are the same five string edits of {len(picks)} items (seed {SEED + 1}).", "",
             f"- **Non-copies**: {percentile_row(negative)}",
             "- Five highest: " + ", ".join(f"{x:.3f}" for x in top), "",
             "| Threshold | Non-copies flagged (of " + str(len(negative)) + ") | " + " | ".join(positives) + " |",
             "| --- | --- | " + " | ".join("---" for _ in positives) + " |"]
    for t in CHECK_THRESHOLDS:
        lines.append(f"| {t:.2f} | {int((negative >= t).sum())} | " + " | ".join(f"{np.mean(v >= t):.0%}" for v in positives.values()) + " |")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=40, help="items copied per dataset and edit")
    args = parser.parse_args()
    rng = random.Random(SEED)
    embedder = Embedder()

    per_dataset: dict[str, dict] = {}
    for name in DATASETS:
        evidence = load_evidence(DATASETS_DIR / name)
        ids, texts = comparison_texts(evidence)
        by_id = {e.id: e for e in evidence}
        # Ingest tags each file's items with metadata["source"]. Tickets carry none: one export, one file.
        files = [by_id[i].metadata.get("source", "tickets") for i in ids]
        # Ticket exports are a single file, so compare every item with every other one.
        multi_file = len(set(files)) > 1
        vectors = embed(embedder, texts)
        per_dataset[name] = {
            "ids": ids, "texts": texts, "vectors": vectors,
            "negative": neighbour_scores(vectors, texts, files if multi_file else None),
            "scope": "items in other files" if multi_file else "any other item",
            "twins": sum(1 for t in texts if texts.count(t) > 1),
        }
        print(f"{name}: {len(ids)} searchable items", flush=True)

    # Two exports of the same help desk: v1 items against v2 items.
    v1, v2 = per_dataset["clinic_tickets_v1"], per_dataset["clinic_tickets_v2"]
    cross_sims = v1["vectors"] @ v2["vectors"].T
    v2_texts = set(v2["texts"])
    cross_sims[[t in v2_texts for t in v1["texts"]]] = -1.0  # skip v1 items that have a word-for-word twin in v2
    cross = cross_sims.max(axis=1)
    cross = cross[cross > -1.0]

    positives: dict[str, list[float]] = {edit: [] for edit in EDITS}
    for name, d in per_dataset.items():
        picks = rng.sample(range(len(d["ids"])), min(args.sample, len(d["ids"])))
        for edit, fn in EDITS.items():
            edited = [fn(d["texts"][i], rng) for i in picks]
            vecs = embed(embedder, edited)
            # Similarity to the original (the copy's source), not to its best match.
            positives[edit] += [float(vecs[n] @ d["vectors"][i]) for n, i in enumerate(picks)]

    mixed = per_dataset["clinic_mixed_v1.1"]["negative"]
    # The ticket exports are templated: even different-text neighbours differ by a word or two.
    tickets = np.concatenate([v1["negative"], v2["negative"], cross])
    lines = [f"# Near-duplicate threshold calibration ({datetime.now(timezone.utc):%Y-%m-%d})", "",
             f"Embedding model `{embedder.model}`. Copies are synthetic string edits of {args.sample} "
             f"items per dataset (seed {SEED}).", "",
             "## Closest neighbour of items that are not copies", "",
             "The hardest honest test: each item's most similar item with different text.", ""]
    for name, d in per_dataset.items():
        lines.append(f"- **{name}** ({len(d['ids'])} items, compared with {d['scope']}): {percentile_row(d['negative'])}")
    lines.append(f"- **clinic_tickets_v1 against clinic_tickets_v2** (two exports, {len(cross)} items): {percentile_row(cross)}")
    lines += ["", "Pairs with word-for-word identical text are left out of those numbers. They score 1.0 "
              "at any threshold, so they would be flagged whatever we pick:", ""]
    for name, d in per_dataset.items():
        lines.append(f"- **{name}**: {d['twins']} of {len(d['ids'])} items have an identical-text twin in the same dataset")
    lines += ["", "## Similarity of edited copies to their original", ""]
    for edit, scores in positives.items():
        lines.append(f"- **{edit}** (n={len(scores)}): {percentile_row(np.array(scores))}")
    lines += ["", "## What each threshold does", "",
              "Left: how many non-copies get flagged (lower is better). Right: how many copies get caught (higher is better).", "",
              f"| Threshold | Mixed non-copies flagged (of {len(mixed)}) | Ticket non-copies flagged (of {len(tickets)}) | "
              + " | ".join(positives) + " |",
              "| --- | --- | --- | " + " | ".join("---" for _ in positives) + " |"]
    for t in THRESHOLDS:
        caught = [f"{np.mean(np.array(s) >= t):.0%}" for s in positives.values()]
        lines.append(f"| {t:.2f} | {int((mixed >= t).sum())} | {int((tickets >= t).sum())} | "
                     + " | ".join(caught) + " |")
    top = np.sort(mixed)[::-1][:5]
    lines += ["", "Five highest scores among the mixed non-copies: " + ", ".join(f"{x:.3f}" for x in top) + ".",
              "", f"Current setting: `duplicate_threshold = {settings.duplicate_threshold}`."]
    lines += second_domain_section(embedder, args.sample)
    report = "\n".join(lines) + "\n"
    print(report)
    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"{datetime.now(timezone.utc):%Y-%m-%dT%H-%M-%SZ}_duplicate_threshold.md"
    out.write_text(report, encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
