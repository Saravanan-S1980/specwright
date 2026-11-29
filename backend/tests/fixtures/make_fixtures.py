"""Regenerate the binary fixtures (.docx, .pdf, .xlsx). Run: python tests/fixtures/make_fixtures.py

Kept so nobody has to trust a binary blob: this is exactly how they were made.
All content is about CareSlot, a fictional clinic booking app.
"""

from datetime import date, datetime
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent

doc = Document()
doc.add_heading("Family accounts requirements", level=1)
doc.add_heading("Goal", level=2)
doc.add_paragraph("A parent can book and manage appointments for several children.")
doc.add_heading("Scope", level=2)
doc.add_paragraph("Each child gets a profile under the parent's login.")
doc.add_paragraph("Reminders go to the parent, not the child.")
doc.save(HERE / "requirements.docx")

c = canvas.Canvas(str(HERE / "sop.pdf"), pagesize=A4)
y = 800
for line in [
    "Front desk check-in",
    "",
    "1. Greet the patient and ask for their name.",
    "2. Find the booking in CareSlot.",
    "3. Mark the patient as arrived.",
    "",
    "Walk-ins",
    "",
    "Offer the next free slot and book it in CareSlot.",
]:
    c.drawString(60, y, line)
    y -= 20
c.save()


# ---- Excel: tickets, an idea backlog, and a one-cell idea ----

# Ticket export. The first sheet is a cover note (no ID/body columns), so the parser
# must skip it. Ticket numbers are real numbers and dates are real dates on purpose:
# Excel stores them as numbers and datetimes, and the parser has to turn them to text.
wb = Workbook()
cover = wb.active
cover.title = "Read me"
cover["A1"] = "CareSlot helpdesk export, March"
tickets = wb.create_sheet("March tickets")
tickets.append(["Ticket", "Subject", "Message", "Opened", "Priority"])
tickets.append([1001, "No reminder", "My reminder came after the visit.", datetime(2026, 3, 4), 2])
tickets.append([None, None, None, None, None])  # blank row
tickets.append([1002, "Wrong name", "Receptionist called my name, not my son's.", datetime(2026, 3, 5, 9, 30), 1])
tickets.append([1003, "Empty one", None, datetime(2026, 3, 6), 3])  # no body: skipped
wb.save(HERE / "tickets.xlsx")

# Idea backlog: one idea per row, optional votes/date/submitted_by kept as metadata.
wb = Workbook()
ws = wb.active
ws.title = "Backlog"
ws.append(["Title", "Description", "Submitted by", "Votes", "Date"])
ws.append(["Voice booking", "Let patients book by talking to the app.", "Maya", 12, date(2026, 2, 1)])
ws.append(["Family view", "One screen with every family member's visits.", "Dev", 7, date(2026, 2, 9)])
ws.append([None, None, None, None, None])
ws.append(["Dark mode", None, "Sana", 3, date(2026, 2, 11)])   # title only: still an idea
wb.save(HERE / "ideas.xlsx")
(HERE / "ideas.csv").write_text(
    "idea,submitted_by,votes\n"
    "Show wait time on the booking screen,Rohan,5\n"
    "\"Text me when a slot opens, not an email\",Asha,9\n",
    encoding="utf-8",
)

wb = Workbook()
wb.active["A1"] = "Let patients reschedule from the reminder text."
wb.save(HERE / "idea_single_cell.xlsx")

# ---- Meeting notes as Word and PDF: speaker turns must survive ----

MEETING = [
    ("Asha", "Support saw double bookings again this week."),
    ("Dev", "That is the slot lock. I will have a fix by Friday."),
    ("Asha", "Can we also tell patients when it happens?"),
]
doc = Document()
doc.add_heading("Product sync, 12 March", level=1)
for who, said in MEETING:
    doc.add_paragraph(f"{who}: {said}")
doc.save(HERE / "meeting.docx")

c = canvas.Canvas(str(HERE / "meeting.pdf"), pagesize=A4)
y = 800
for who, said in MEETING:
    c.drawString(60, y, f"{who}: {said}")
    y -= 20
c.save()
