"""How often does the judge agree with a human? Reads the verdicts in audit.md.

A model-made label set is only as good as its agreement with a person. This
script compares your verdicts with the judge's labels three ways:

- exact agreement:   same label (0, 1 or 2) on the same pair
- relevant agreement: same answer to "is it a 2?", which is all precision@5 uses
- Cohen's kappa on that yes/no answer: agreement after taking out what two
  raters would reach by chance. 1.0 is perfect, 0 is no better than chance.
  Rough reading: above 0.6 is substantial, above 0.8 is near perfect.

Run from the repo root after filling in the last column of audit.md:
  python evals/audit_agreement.py [--audit path/to/audit.md]
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_PATH = ROOT / "evals" / "datasets" / "retrieval_v1" / "audit.md"
RELEVANT = 2


def parse_audit(text: str) -> list[dict]:
    """Read table rows into dicts. Rows with an empty verdict come back with verdict None."""
    rows = []
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("| #") or line.startswith("| ---"):
            continue
        # Split on pipes that aren't escaped (item text may hold "\|").
        cells = [c.strip() for c in _split_row(line)]
        if len(cells) < 7 or not cells[0].isdigit():
            continue
        verdict = cells[6]
        rows.append({
            "n": int(cells[0]),
            "question": cells[1],
            "item": cells[2],
            "judge": int(cells[4]),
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
    done = [r for r in rows if r["verdict"] is not None]
    judge_rel = [r["judge"] == RELEVANT for r in done]
    human_rel = [r["verdict"] == RELEVANT for r in done]
    confusion = {(j, h): 0 for j in range(3) for h in range(3)}
    for r in done:
        confusion[(r["judge"], r["verdict"])] += 1
    kappa = cohens_kappa(judge_rel, human_rel)
    return {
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
        return "No verdicts yet. Fill in the last column of audit.md with 0, 1 or 2."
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
    if result["unreadable"]:
        lines.append(f"\nUnreadable verdicts in rows {result['unreadable']} (use 0, 1 or 2).")
    if result["disagreements"]:
        lines.append("\nDisagreements:")
        for r in result["disagreements"]:
            lines.append(f"  #{r['n']} {r['item']}: judge {r['judge']}, you {r['verdict']} ({r['question']})")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Agreement between the judge and your audit verdicts.")
    parser.add_argument("--audit", type=Path, default=AUDIT_PATH)
    args = parser.parse_args()
    if not args.audit.exists():
        sys.exit(f"{args.audit} not found. Run evals/label_relevance.py first.")
    print(render(agreement(parse_audit(args.audit.read_text(encoding="utf-8")))))


if __name__ == "__main__":
    main()
