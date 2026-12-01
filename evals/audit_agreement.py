"""How often does the judge agree with a human? Reads the verdicts in audit.md.

A model-made label set is only as good as its agreement with a person. This
script compares your verdicts with the judge's labels three ways:

- exact agreement:   same label (0, 1 or 2) on the same pair
- relevant agreement: same answer to "is it a 2?", which is all precision@5 uses
- Cohen's kappa on that yes/no answer: agreement after taking out what two
  raters would reach by chance. 1.0 is perfect, 0 is no better than chance.
  Rough reading: above 0.6 is substantial, above 0.8 is near perfect.

Run from the repo root after filling in the last column of the audit sheet:
  python evals/audit_agreement.py                   # v1: audit.md (judge labels shown on the sheet)
  python evals/audit_agreement.py --labels v2       # v2: audit_v2.md, judge labels read from audit_v2_key.json

The v2 sheet hides the judge's label so you decide first. This script joins
your verdicts to the key by row number, and also reports agreement separately
for rows whose label changed from v1 (or is new) and rows that didn't.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT / "evals" / "datasets" / "retrieval_v1"
AUDIT_PATH = DATASET_DIR / "audit.md"
AUDIT_V2_PATH = DATASET_DIR / "audit_v2.md"
AUDIT_V2_KEY_PATH = DATASET_DIR / "audit_v2_key.json"
RELEVANT = 2


def parse_audit(text: str, key: dict[int, dict] | None = None) -> list[dict]:
    """Read table rows into dicts. Rows with an empty verdict come back with verdict None.

    Two layouts: v1 has the judge's label in column 5 (7 columns); v2 has no
    judge column (5 columns) and the judge's label comes from `key`, which maps
    row number to its entry in audit_v2_key.json.
    """
    rows = []
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("| #") or line.startswith("| ---"):
            continue
        # Split on pipes that aren't escaped (item text may hold "\|").
        cells = [c.strip() for c in _split_row(line)]
        if len(cells) not in (5, 7) or not cells[0].isdigit():
            continue
        verdict = cells[-1]
        n = int(cells[0])
        entry = (key or {}).get(n)
        rows.append({
            "n": n,
            "question": cells[1],
            "item": cells[2],
            "judge": int(cells[4]) if len(cells) == 7 else (entry["judge_label"] if entry else None),
            "kind": entry["drawn_as"] if entry else None,
            "verdict": int(verdict) if verdict in {"0", "1", "2"} else None,
            "raw_verdict": verdict,
        })
    return rows


def _split_row(line: str) -> list[str]:
    cells, current, i = [], "", 1  # skip the leading pipe
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            current += "|"
            i += 2
            continue
        if ch == "|":
            cells.append(current)
            current = ""
        else:
            current += ch
        i += 1
    return cells


def cohens_kappa(a: list[bool], b: list[bool]) -> float | None:
    """Kappa for two raters giving yes/no answers to the same items."""
    n = len(a)
    if n == 0:
        return None
    observed = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    # Chance agreement: both say yes by chance, plus both say no by chance.
    expected = pa * pb + (1 - pa) * (1 - pb)
    if expected == 1.0:
        return None  # both raters gave one answer to everything: kappa is undefined
    return (observed - expected) / (1 - expected)


def agreement(rows: list[dict]) -> dict:
    # A row needs both your verdict and the judge's label (v2 rows have no label without the key).
    done = [r for r in rows if r["verdict"] is not None and r["judge"] is not None]
    judge_rel = [r["judge"] == RELEVANT for r in done]
    human_rel = [r["verdict"] == RELEVANT for r in done]
    confusion = {(j, h): 0 for j in range(3) for h in range(3)}
    for r in done:
        confusion[(r["judge"], r["verdict"])] += 1
    kappa = cohens_kappa(judge_rel, human_rel)
    strata = {}
    for kind in sorted({r["kind"] for r in done if r["kind"]}):
        part = [r for r in done if r["kind"] == kind]
        strata[kind] = {"rows": len(part),
                        "relevant_agreement": sum((r["judge"] == RELEVANT) == (r["verdict"] == RELEVANT)
                                                  for r in part) / len(part)}
    return {
        "strata": strata,
        "filled": len(done),
        "total": len(rows),
        "unreadable": [r["n"] for r in rows if r["verdict"] is None and r["raw_verdict"]],
        "exact": sum(r["judge"] == r["verdict"] for r in done) / len(done) if done else None,
        "relevant": sum(x == y for x, y in zip(judge_rel, human_rel)) / len(done) if done else None,
        "kappa": round(kappa, 3) if kappa is not None else None,
        "confusion": confusion,
        "disagreements": [r for r in done if r["judge"] != r["verdict"]],
    }


def render(result: dict) -> str:
    if not result["filled"]:
        return "No verdicts yet. Fill in the last column of the audit sheet with 0, 1 or 2."
    pct = lambda x: f"{x:.0%}"  # noqa: E731
    lines = [
        f"Verdicts: {result['filled']} of {result['total']}",
        f"Exact agreement (0/1/2):      {pct(result['exact'])}",
        f"Agreement on 'is it a 2?':    {pct(result['relevant'])}",
        f"Cohen's kappa on 'is it a 2?': {result['kappa']}",
        "",
        "Rows = judge, columns = you",
        "        you 0  you 1  you 2",
    ]
    for j in range(3):
        lines.append(f"judge {j}  " + "  ".join(f"{result['confusion'][(j, h)]:5d}" for h in range(3)))
    if result["strata"]:
        lines.append("\nAgreement on 'is it a 2?' by how the row was drawn:")
        for kind, st in result["strata"].items():
            lines.append(f"  {kind}: {st['relevant_agreement']:.0%} ({st['rows']} rows)")
    if result["unreadable"]:
        lines.append(f"\nUnreadable verdicts in rows {result['unreadable']} (use 0, 1 or 2).")
    if result["disagreements"]:
        lines.append("\nDisagreements:")
        for r in result["disagreements"]:
            lines.append(f"  #{r['n']} {r['item']}: judge {r['judge']}, you {r['verdict']} ({r['question']})")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Agreement between the judge and your audit verdicts.")
    parser.add_argument("--labels", choices=["v1", "v2"], default="v1")
    parser.add_argument("--audit", type=Path, default=None, help="sheet to read (default: the label set's sheet)")
    parser.add_argument("--key", type=Path, default=None, help="judge-label key for a v2 sheet")
    args = parser.parse_args()
    audit = args.audit or (AUDIT_V2_PATH if args.labels == "v2" else AUDIT_PATH)
    if not audit.exists():
        sys.exit(f"{audit} not found. Run evals/label_relevance.py first.")
    key = None
    if args.labels == "v2":
        key = {r["n"]: r for r in json.loads((args.key or AUDIT_V2_KEY_PATH).read_text(encoding="utf-8"))["rows"]}
    print(render(agreement(parse_audit(audit.read_text(encoding="utf-8"), key))))


if __name__ == "__main__":
    main()
