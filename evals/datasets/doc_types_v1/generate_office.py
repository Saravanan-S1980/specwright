"""Add the three Office-format files to doc_types_v1 and register their labels.

Session 13: real teams keep ticket exports and idea backlogs in Excel and meeting
minutes in Word. All content is about CareSlot, a fictional clinic booking app.

Run from the repo root:  python evals/datasets/doc_types_v1/generate_office.py
"""

import json
from datetime import date, datetime
from pathlib import Path

from docx import Document
from openpyxl import Workbook

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"

NEW_LABELS = {
    "helpdesk_export_q1.xlsx": "ticket",
    "feature_backlog.xlsx": "idea",
    "weekly_sync_minutes.docx": "transcript",
}


def build_tickets() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Tickets"
    ws.append(["Ticket ID", "Subject", "Message", "Opened", "Channel"])
    rows = [
        (4101, "Reminder late", "Got the reminder text AFTER my appointment. Missed it.", datetime(2026, 3, 2), "email"),
        (4102, "Cant cancel", "I press cancel and nothing happens, then I get charged anyway", datetime(2026, 3, 2), "chat"),
        (4103, "Wrong patient", "Clinic called my name but the visit was for my daughter", datetime(2026, 3, 3), "phone"),
        (4104, "Double booked", "Two people in my slot, the other one had been waiting since 9", datetime(2026, 3, 4), "email"),
        (4105, "Login loop", "Keeps asking me to sign in again every time I open the app", datetime(2026, 3, 5), "chat"),
    ]
    for r in rows:
        ws.append(list(r))
    wb.save(FILES / "helpdesk_export_q1.xlsx")


def build_ideas() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Backlog"
    ws.append(["Idea", "Submitted by", "Votes", "Date"])
    for r in [
        ("Let patients reschedule straight from the reminder text", "Maya", 14, date(2026, 1, 12)),
        ("Show expected wait time on the booking screen", "Rohan", 9, date(2026, 1, 20)),
        ("Family view: one screen with everyone's appointments", "Dev", 11, date(2026, 2, 2)),
        ("Dark mode for the evening crowd", "Sana", 4, date(2026, 2, 6)),
        ("Voice booking for older patients", "Asha", 6, date(2026, 2, 14)),
    ]:
        ws.append(list(r))
    wb.save(FILES / "feature_backlog.xlsx")


def build_minutes() -> None:
    doc = Document()
    doc.add_heading("Weekly sync, 19 March", level=1)
    for who, said in [
        ("Maya", "Reminders first. The time zone bug is hitting about one in ten patients."),
        ("Dev", "I can ship the fix this sprint, but batching is the bigger job."),
        ("Asha", "Support will take the calls until then. We need a script to read out."),
        ("Maya", "Fine. Sana, can you draft it?"),
        ("Sana", "Yes, by Thursday."),
    ]:
        doc.add_paragraph(f"{who}: {said}")
    doc.save(FILES / "weekly_sync_minutes.docx")


def main() -> None:
    build_tickets()
    build_ideas()
    build_minutes()
    path = HERE / "labels.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["labels"] = dict(sorted({**data["labels"], **NEW_LABELS}.items()))
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"doc_types_v1 now has {len(data['labels'])} files")


if __name__ == "__main__":
    main()
