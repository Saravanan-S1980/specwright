"""Build expense_mixed_v1 (the fictional Ledgerly app): files, manifest and answer key.

Run from the repo root:  python evals/datasets/expense_mixed_v1/generate.py

The content is hand-written in the content_*.py files with hidden {P1}-style
tags. This script:
  1. strips the tags and writes clean files into files/,
  2. writes manifest.json (file name -> source type, in ingest order),
  3. parses the clean files with the real router, finds each tagged item, and
     writes planted_problems.json with the evidence IDs the pipeline will see.

Building the key from the real parsers means the IDs in the answer key can't
drift away from what the pipeline produces.
"""

import csv
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "backend"))

from content_conversations import (  # noqa: E402
    INTERVIEW_CARLOS, INTERVIEW_HANNAH, INTERVIEW_MEERA, INTERVIEW_TOMASZ,
    MEETING_ESCALATION, MEETING_PRODUCT_SYNC,
)
from content_docs import IDEAS, REQUIREMENTS, SOP  # noqa: E402
from content_tickets import TICKETS  # noqa: E402

from app.ingest.router import parse_file  # noqa: E402
from app.schemas import SourceType  # noqa: E402

TAG = re.compile(r"\s*\{([A-Z0-9,]+)\}\s*$")

PROBLEMS = {
    "P1": ("Approvals stall: approvers get one email and no reminder or escalation", "high"),
    "P2": ("Receipt photos fail to upload or are rejected as unreadable", "high"),
    "P3": ("No delegate: claims freeze when the approver is away", "critical"),
    "P4": ("Foreign-currency claims convert at the submission-date rate, not the payment date", "high"),
    "P5": ("Cost center is free text, so finance recodes claims by hand", "medium"),
    "P6": ("Mobile app logs users out and loses the draft claim", "medium"),
    "P7": ("Finance re-keys approved claims into the accounting system by hand every Friday", "medium"),
    "P8": ("Reimbursements are paid to an old or closed bank account", "high"),
    "P9": ("No warning about the policy limit until after the claim is submitted", "low"),
    "P10": ("One receipt can't be split across projects or cost centers", "medium"),
}
# One line on the product, read by the eval judges (Session 25, ADR 0035).
DESCRIPTION = ("A B2B expense-approval app (the fictional Ledgerly): employees file expense claims with receipts, "
               "approvers approve them, and a finance admin reviews and pays them.")
RED_HERRINGS = {
    "RH1": "One customer's VP wants approvals by WhatsApp voice note (product sync only)",
    "RH2": "One finance controller wants a printable monthly PDF ledger book (escalation review only)",
}

# (file name, source type) in ingest order. The position is the file number.
FILES = [
    ("01_interview_meera.txt", SourceType.interview),
    ("02_interview_carlos.txt", SourceType.interview),
    ("03_interview_hannah.txt", SourceType.interview),
    ("04_interview_tomasz.txt", SourceType.interview),
    ("05_idea_policy_warning.txt", SourceType.idea),
    ("06_idea_split_receipts.txt", SourceType.idea),
    ("07_meeting_product_sync.md", SourceType.transcript),
    ("08_meeting_support_escalation.md", SourceType.transcript),
    ("09_requirements_delegated_approval.md", SourceType.requirement),
    ("10_sop_finance_close.md", SourceType.sop),
    ("11_tickets.csv", SourceType.ticket),
]
TEXTS = {
    "01_interview_meera.txt": INTERVIEW_MEERA,
    "02_interview_carlos.txt": INTERVIEW_CARLOS,
    "03_interview_hannah.txt": INTERVIEW_HANNAH,
    "04_interview_tomasz.txt": INTERVIEW_TOMASZ,
    "05_idea_policy_warning.txt": IDEAS["idea_policy_warning.txt"],
    "06_idea_split_receipts.txt": IDEAS["idea_split_receipts.txt"],
    "07_meeting_product_sync.md": MEETING_PRODUCT_SYNC,
    "08_meeting_support_escalation.md": MEETING_ESCALATION,
    "09_requirements_delegated_approval.md": REQUIREMENTS,
    "10_sop_finance_close.md": SOP,
}


def strip_tags(text: str) -> tuple[str, list[tuple[str, list[str]]]]:
    """Return the clean text and (clean line, tags) for every tagged line."""
    clean, tagged = [], []
    for line in text.splitlines():
        m = TAG.search(line)
        if m:
            line = TAG.sub("", line)
            tagged.append((line, m[1].split(",")))
        clean.append(line)
    return "\n".join(clean) + "\n", tagged


def snippet(line: str) -> str:
    """The part of a line the parser keeps: no 'Speaker:' label, no '3.' number."""
    line = re.sub(r"^\s*(\d+[.)]|[-*])\s+", "", line.strip())
    line = re.sub(r"^[A-Z][A-Za-z ]{0,30}:\s+", "", line)
    return " ".join(line.split())


def write_tickets(path: Path) -> list[tuple[str, list[str]]]:
    start = datetime(2026, 3, 2, 8, 0)
    tagged = []
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticket_id", "created_at", "channel", "subject", "body"])
        for i, (channel, subject, body, tags) in enumerate(TICKETS, start=1):
            tid = f"T-{i:03d}"
            when = (start + timedelta(hours=7 * i + (i * 13) % 5)).strftime("%Y-%m-%dT%H:%M")
            w.writerow([tid, when, channel, subject, body])
            if tags:
                tagged.append((tid, tags))
    return tagged


def main() -> None:
    files_dir = HERE / "files"
    files_dir.mkdir(exist_ok=True)

    tagged_by_file: dict[str, list[tuple[str, list[str]]]] = {}
    for name, _ in FILES:
        if name in TEXTS:
            clean, tagged = strip_tags(TEXTS[name])
            (files_dir / name).write_text(clean, encoding="utf-8")
            tagged_by_file[name] = tagged
    ticket_tags = write_tickets(files_dir / "11_tickets.csv")

    # Parse everything the way the pipeline will, and look up each tagged item.
    all_evidence, ids_by_tag = [], {}
    for index, (name, stype) in enumerate(FILES, start=1):
        evidence = parse_file(name, (files_dir / name).read_bytes(), stype, file_index=index)
        all_evidence += evidence
        if name == "11_tickets.csv":
            for tid, tags in ticket_tags:
                for t in tags:
                    ids_by_tag.setdefault(t, []).append(tid)
            continue
        for line, tags in tagged_by_file[name]:
            want = snippet(line)
            hits = [e for e in evidence if want in e.text or e.text in want]
            if len(hits) != 1:
                raise SystemExit(f"{name}: expected one match for {want[:50]!r}, got {len(hits)}")
            for t in tags:
                ids_by_tag.setdefault(t, []).append(hits[0].id)

    type_of = {e.id: e.source_type.value for e in all_evidence}
    planted = []
    for pid, (title, severity) in PROBLEMS.items():
        ids = ids_by_tag[pid]
        planted.append({
            "id": pid, "title": title, "severity": severity,
            "expected_count": len(ids),
            "source_types": sorted({type_of[i] for i in ids}),
            "evidence_ids": ids,
        })
    herrings = [
        {"id": rid, "title": title, "evidence_ids": ids_by_tag[rid]}
        for rid, title in RED_HERRINGS.items()
    ]
    key = {
        "dataset": "expense_mixed_v1",
        "total_evidence": len(all_evidence),
        "problems": planted,
        "red_herrings": herrings,
    }
    (HERE / "planted_problems.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    (HERE / "manifest.json").write_text(
        json.dumps({"dataset": "expense_mixed_v1",
                    "description": DESCRIPTION,
                    "files": [{"file": n, "source_type": t.value} for n, t in FILES]}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{len(all_evidence)} evidence items, {len(planted)} planted problems")
    for p in planted:
        print(f"  {p['id']:>3}  {p['expected_count']:>2} items  {', '.join(p['source_types'])}")


if __name__ == "__main__":
    main()
