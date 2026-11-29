"""Regenerate the binary fixtures (.docx, .pdf). Run: python tests/fixtures/make_fixtures.py

Kept so nobody has to trust a binary blob: this is exactly how they were made.
All content is about CareSlot, a fictional clinic booking app.
"""

from pathlib import Path

from docx import Document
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
