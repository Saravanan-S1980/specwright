"""Tests for the transcript, document, idea parsers and the router.

Fixtures are tiny CareSlot files in tests/fixtures/ (the .docx and .pdf are
made by make_fixtures.py).
"""

from pathlib import Path

import pytest

from app.ingest.document import DocumentParseError, parse_document
from app.ingest.idea import parse_idea
from app.ingest.router import UnsupportedInputError, parse_file
from app.ingest.transcript import parse_transcript
from app.schemas import SourceType

FIX = Path(__file__).parent / "fixtures"


def read(name: str) -> bytes:
    return (FIX / name).read_bytes()


# ---- transcripts ----

def test_txt_transcript_one_evidence_per_turn_with_speaker():
    ev = parse_transcript(read("interview.txt").decode(), file_index=1, filename="interview.txt",
                          source_type=SourceType.interview)
    assert [e.id for e in ev] == ["M01-T001", "M01-T002", "M01-T003", "M01-T004"]
    assert ev[1].metadata["speaker"] == "Priya"
    # a wrapped line joins its turn
    assert ev[1].text.endswith("already started.")
    assert ev[1].source_type is SourceType.interview
    assert ev[1].metadata["source"] == "interview.txt"


def test_vtt_drops_timestamps_and_reads_voice_tags():
    ev = parse_transcript(read("meeting.vtt").decode(), file_index=2, filename="meeting.vtt")
    assert [e.id for e in ev] == ["M02-T001", "M02-T002"]
    assert ev[0].metadata["speaker"] == "Asha"
    assert ev[0].text == "Support saw double bookings again this week."
    assert "-->" not in " ".join(e.text for e in ev)


def test_unlabelled_lines_become_one_turn_per_paragraph():
    ev = parse_transcript("First paragraph\nstill first.\n\nSecond one.", file_index=1, filename="n.txt")
    assert [e.text for e in ev] == ["First paragraph still first.", "Second one."]
    assert "speaker" not in ev[0].metadata


def test_sentence_with_colon_is_not_a_speaker():
    ev = parse_transcript("Note that the real issue is the lock: it times out.", file_index=1, filename="n.txt")
    assert "speaker" not in ev[0].metadata


# ---- documents ----

def test_markdown_sop_numbers_steps_and_tracks_heading():
    ev = parse_document(read("sop.md"), file_index=2, filename="sop.md")
    assert ev[0].id == "D02-P001"
    assert ev[0].metadata["heading"] == "Opening"
    steps = [e for e in ev if e.metadata["heading"] == "Check-in"]
    assert len(steps) == 3
    assert steps[1].text.startswith("2.")


def test_docx_uses_heading_styles():
    ev = parse_document(read("requirements.docx"), file_index=1, filename="requirements.docx",
                        source_type=SourceType.requirement)
    assert len(ev) == 3
    assert ev[0].metadata["heading"] == "Goal"
    assert ev[2].metadata["heading"] == "Scope"
    assert ev[0].source_type is SourceType.requirement


def test_pdf_splits_steps_and_finds_headings():
    ev = parse_document(read("sop.pdf"), file_index=3, filename="sop.pdf")
    assert ev[0].id == "D03-P001"
    assert [e.metadata.get("heading") for e in ev] == ["Front desk check-in"] * 3 + ["Walk-ins"]
    assert "Mark the patient as arrived" in ev[2].text


def test_broken_pdf_raises_clear_error():
    with pytest.raises(DocumentParseError):
        parse_document(b"not a pdf", file_index=1, filename="x.pdf")


def test_unsupported_document_extension():
    with pytest.raises(DocumentParseError):
        parse_document(b"x", file_index=1, filename="x.rtf")


# ---- ideas ----

def test_idea_is_single_evidence():
    [e] = parse_idea(read("idea.txt").decode(), file_index=1, filename="idea.txt")
    assert e.id == "I01"
    assert e.text == "Let patients join a waitlist when a slot is full."
    assert e.source_type is SourceType.idea


def test_blank_idea_gives_nothing():
    assert parse_idea("  \n ") == []


# ---- router ----

@pytest.mark.parametrize(
    ("name", "stype", "first_id"),
    [
        ("tickets.csv", SourceType.ticket, "T-1"),
        ("interview.txt", SourceType.interview, "M01-T001"),
        ("meeting.vtt", SourceType.transcript, "M01-T001"),
        ("sop.md", SourceType.sop, "D01-P001"),
        ("sop.pdf", SourceType.sop, "D01-P001"),
        ("requirements.docx", SourceType.requirement, "D01-P001"),
        ("idea.txt", SourceType.idea, "I01"),
    ],
)
def test_router_picks_parser(name, stype, first_id):
    ev = parse_file(name, read(name), stype)
    assert ev[0].id == first_id
    assert ev[0].source_type is stype


def test_router_rejects_mismatched_extension():
    with pytest.raises(UnsupportedInputError, match="can't be a .pdf"):
        parse_file("interview.pdf", b"x", SourceType.interview)
