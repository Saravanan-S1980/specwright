"""Tests for Excel tickets, Excel/CSV idea backlogs, and Word/PDF meeting notes.

The fixtures are built by tests/fixtures/make_fixtures.py.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

import io

from app.ingest.idea import IdeaParseError
from app.ingest.preview import text_head
from app.ingest.router import SUPPORTED_EXTENSIONS, UnsupportedInputError, parse_file
from app.ingest.spreadsheet import SpreadsheetParseError
from app.ingest.tickets import TicketParseError
from app.main import EVIDENCE, app
from app.schemas import SourceType

FIX = Path(__file__).parent / "fixtures"
client = TestClient(app)


def read(name: str) -> bytes:
    return (FIX / name).read_bytes()


def workbook_bytes(*sheets: tuple[str, list[list]]) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows in sheets:
        ws = wb.create_sheet(title)
        for r in rows:
            ws.append(r)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


# ---- Excel tickets ----

def test_xlsx_tickets_skip_cover_sheet_blank_rows_and_empty_bodies():
    ev = parse_file("tickets.xlsx", read("tickets.xlsx"), SourceType.ticket)
    assert [e.id for e in ev] == ["1001", "1002"]  # 1003 has no body, the blank row has nothing
    assert ev[0].title == "No reminder"
    assert ev[0].metadata["sheet"] == "March tickets"


def test_xlsx_numbers_and_dates_become_plain_text():
    ev = parse_file("tickets.xlsx", read("tickets.xlsx"), SourceType.ticket)
    assert ev[0].id == "1001"  # not "1001.0"
    assert ev[0].metadata["Opened"] == "2026-03-04"  # not "2026-03-04 00:00:00"
    assert ev[0].metadata["Priority"] == "2"
    assert ev[1].metadata["Opened"] == "2026-03-05 09:30:00"


def test_xlsx_tickets_use_the_same_aliases_as_csv():
    data = workbook_bytes(("Sheet1", [["case_id", "content"], ["C-1", "Cannot cancel"]]))
    assert [e.id for e in parse_file("t.xlsx", data, SourceType.ticket)] == ["C-1"]


def test_xlsx_without_ticket_columns_names_the_sheets_it_checked():
    data = workbook_bytes(("Notes", [["colour"], ["red"]]), ("Other", [["x"], ["y"]]))
    with pytest.raises(TicketParseError, match="Notes, Other"):
        parse_file("t.xlsx", data, SourceType.ticket)


def test_corrupt_xlsx_is_a_clear_error():
    with pytest.raises(SpreadsheetParseError, match="Could not read .xlsx"):
        parse_file("t.xlsx", b"not a zip", SourceType.ticket)


def test_old_xls_is_rejected_with_a_message_asking_for_xlsx():
    for kind in (SourceType.ticket, SourceType.idea):
        with pytest.raises(UnsupportedInputError, match=r"\.xlsx"):
            parse_file("old.xls", b"x", kind)


# ---- idea backlogs ----

def test_xlsx_idea_backlog_one_evidence_per_row_with_metadata():
    ev = parse_file("ideas.xlsx", read("ideas.xlsx"), SourceType.idea, file_index=3)
    assert [e.id for e in ev] == ["I03-R001", "I03-R002", "I03-R003"]
    assert ev[0].text == "Let patients book by talking to the app."
    assert ev[0].title == "Voice booking"
    assert ev[0].metadata["submitted_by"] == "Maya"
    assert ev[0].metadata["votes"] == "12"
    assert ev[0].metadata["date"] == "2026-02-01"
    assert ev[0].metadata["sheet"] == "Backlog"
    assert all(e.source_type is SourceType.idea for e in ev)


def test_title_only_row_is_still_an_idea():
    ev = parse_file("ideas.xlsx", read("ideas.xlsx"), SourceType.idea, file_index=3)
    assert ev[2].text == "Dark mode" and ev[2].title is None


def test_csv_idea_backlog_with_an_idea_column():
    ev = parse_file("ideas.csv", read("ideas.csv"), SourceType.idea, file_index=2)
    assert [e.id for e in ev] == ["I02-R001", "I02-R002"]
    assert ev[1].text == "Text me when a slot opens, not an email"  # a comma inside quotes
    assert ev[1].metadata["submitted_by"] == "Asha"


def test_single_cell_sheet_is_one_idea():
    ev = parse_file("idea.xlsx", read("idea_single_cell.xlsx"), SourceType.idea, file_index=4)
    assert [e.id for e in ev] == ["I04-R001"]
    assert ev[0].text == "Let patients reschedule from the reminder text."


def test_a_real_backlog_beats_a_stray_cell_on_an_earlier_sheet():
    data = workbook_bytes(("Cover", [["Backlog 2026"]]), ("Ideas", [["Idea"], ["Dark mode"]]))
    ev = parse_file("b.xlsx", data, SourceType.idea)
    assert [e.text for e in ev] == ["Dark mode"]


def test_table_without_an_idea_column_is_rejected():
    with pytest.raises(IdeaParseError, match="idea column"):
        parse_file("i.csv", b"colour,size\nred,big\n", SourceType.idea)


# ---- Word and PDF meeting notes ----

@pytest.mark.parametrize("name", ["meeting.docx", "meeting.pdf"])
def test_word_and_pdf_meetings_keep_speaker_turns(name):
    ev = parse_file(name, read(name), SourceType.transcript, file_index=3)
    speakers = [e.metadata.get("speaker") for e in ev]
    assert speakers == ["Asha", "Dev", "Asha"]
    assert ev[0].id == "M03-T001"
    assert ev[0].text == "Support saw double bookings again this week."


def test_word_headings_are_not_turns():
    ev = parse_file("meeting.docx", read("meeting.docx"), SourceType.transcript)
    assert "Product sync" not in " ".join(e.text for e in ev)


def test_interviews_accept_docx_too():
    ev = parse_file("meeting.docx", read("meeting.docx"), SourceType.interview)
    assert ev[0].source_type is SourceType.interview


# ---- preview and routes ----

def test_xlsx_preview_looks_like_csv_and_is_capped():
    head = text_head("tickets.xlsx", read("tickets.xlsx"))
    assert "Ticket,Subject,Message" in head and "1001,No reminder" in head
    big = workbook_bytes(("S", [["id", "body"]] + [[i, "x" * 50] for i in range(500)]))
    assert len(text_head("big.xlsx", big)) == 2000


def test_xlsx_is_a_supported_extension_and_xls_is_not():
    assert ".xlsx" in SUPPORTED_EXTENSIONS and ".xls" not in SUPPORTED_EXTENSIONS


def test_route_stores_an_xlsx_backlog_with_the_callers_type():
    EVIDENCE.clear()
    r = client.post("/projects/p/documents", files={"file": ("ideas.xlsx", read("ideas.xlsx"))},
                    data={"source_type": "idea"})
    assert r.status_code == 200, r.text
    assert [e.id for e in EVIDENCE["p"]] == ["I01-R001", "I01-R002", "I01-R003"]


def test_route_rejects_xls_before_calling_the_model():
    EVIDENCE.clear()
    r = client.post("/projects/p/documents", files={"file": ("old.xls", b"x")})
    assert r.status_code == 422 and ".xlsx" in r.json()["detail"]


def test_header_matching_ignores_case_spaces_and_underscores():
    data = workbook_bytes(("S", [["TICKET", "Message"], ["A-1", "Broken"]]))
    assert parse_file("t.xlsx", data, SourceType.ticket)[0].id == "A-1"


# ---- Word tables (Session 17) ----

def docx_with_table(rows, before="Intro paragraph.", heading="Open issues"):
    from docx import Document
    doc = Document()
    doc.add_heading(heading, level=1)
    doc.add_paragraph(before)
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            table.cell(r, c).text = text
    doc.add_paragraph("Closing paragraph.")
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def test_word_table_rows_become_one_item_each_in_page_order():
    data = docx_with_table([["Step", "Owner"], ["Call the patient", "Front desk"], ["Log the call", "Nurse"]])
    ev = parse_file("sop.docx", data, SourceType.sop, file_index=2)
    assert [e.text for e in ev] == [
        "Intro paragraph.",
        "Step: Call the patient; Owner: Front desk",
        "Step: Log the call; Owner: Nurse",
        "Closing paragraph.",
    ]
    assert ev[1].id == "D02-P002" and ev[1].metadata["heading"] == "Open issues"


def test_word_table_skips_empty_cells_and_rows():
    data = docx_with_table([["Issue", "Notes"], ["Double booking", ""], ["", ""]])
    ev = parse_file("sop.docx", data, SourceType.sop)
    assert [e.text for e in ev][1:-1] == ["Issue: Double booking"]


def test_a_one_row_word_table_has_no_header():
    data = docx_with_table([["Note", "from Asha"]])
    ev = parse_file("sop.docx", data, SourceType.sop)
    assert "Note | from Asha" in [e.text for e in ev]


def test_word_table_in_meeting_notes_adds_rows_to_the_text():
    from docx import Document
    doc = Document()
    doc.add_paragraph("Asha: Support saw double bookings.")
    table = doc.add_table(rows=2, cols=2)
    for (r, c), text in {(0, 0): "Action", (0, 1): "Owner", (1, 0): "Fix the queue", (1, 1): "Dev"}.items():
        table.cell(r, c).text = text
    out = io.BytesIO()
    doc.save(out)
    from app.ingest.document import extract_text
    text = extract_text("m.docx", out.getvalue())
    assert "Action: Fix the queue; Owner: Dev" in text
