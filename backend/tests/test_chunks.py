"""Tests for app/retrieval/chunks.py: what the index holds for each item."""

from app.retrieval.chunks import Chunking, is_interviewer, is_question, make_chunks
from app.schemas import Evidence, SourceType


def turn(id_: str, speaker: str, text: str, source: str = "01_interview.txt",
         kind: SourceType = SourceType.interview) -> Evidence:
    return Evidence(id=id_, source_type=kind, text=text,
                    metadata={"source": source, "speaker": speaker})


INTERVIEW = [
    turn("M01-T001", "Interviewer", "What happens when you book for your mother?"),
    turn("M01-T002", "Ananya", "I have to log out and log in as her every single time."),
    turn("M01-T003", "Interviewer", "And then?"),
    turn("M01-T004", "Ananya", "No."),
    turn("M01-T005", "Ananya", "The reminder goes to her phone, which she never checks."),
]


def by_id(chunks, evidence):
    return {evidence[c.evidence_index].id: c.text for c in chunks}


def test_answer_carries_the_question_before_it():
    got = by_id(make_chunks(INTERVIEW), INTERVIEW)
    assert got["M01-T002"] == ("Q: What happens when you book for your mother?\n"
                               "A: I have to log out and log in as her every single time.")


def test_interviewer_and_short_turns_are_not_searchable():
    got = by_id(make_chunks(INTERVIEW), INTERVIEW)
    assert "M01-T001" not in got  # interviewer
    assert "M01-T003" not in got  # interviewer
    assert "M01-T004" not in got  # "No." is under 4 words


def test_a_speakers_own_follow_up_gets_no_question():
    # T005 follows T004, both Ananya: her own words aren't a question to her.
    assert by_id(make_chunks(INTERVIEW), INTERVIEW)["M01-T005"].startswith("The reminder")


def test_plain_chunking_keeps_everything_as_is():
    chunks = make_chunks(INTERVIEW, Chunking.plain)
    assert [c.text for c in chunks] == [e.text for e in INTERVIEW]


def test_non_transcript_items_are_untouched():
    items = [Evidence(id="T-001", source_type=SourceType.ticket, text="Hi"),
             Evidence(id="D01-P001", source_type=SourceType.sop, text="Step", title="Intake")]
    # Short tickets stay searchable: the 4-word rule is only for speaker turns.
    assert [c.text for c in make_chunks(items)] == ["Hi", "Intake\nStep"]


def test_meeting_question_needs_a_question_mark():
    meeting = [
        turn("M07-T001", "Maya", "Reminders are late again?", source="07.md", kind=SourceType.transcript),
        turn("M07-T002", "Dev", "We send them in one big batch every hour.", source="07.md", kind=SourceType.transcript),
        turn("M07-T003", "Maya", "Let us look at the waitlist next week.", source="07.md", kind=SourceType.transcript),
        turn("M07-T004", "Dev", "The front desk keeps a paper notebook.", source="07.md", kind=SourceType.transcript),
    ]
    got = by_id(make_chunks(meeting), meeting)
    assert got["M07-T002"].startswith("Q: Reminders are late again?")
    assert got["M07-T004"] == "The front desk keeps a paper notebook."


def test_question_never_crosses_files():
    items = [turn("M01-T001", "Interviewer", "Anything else to add?", source="a.txt"),
             turn("M02-T001", "Walter", "My eyes are not what they were.", source="b.txt")]
    assert by_id(make_chunks(items), items)["M02-T001"] == "My eyes are not what they were."


def test_interviewer_labels_and_questions():
    assert is_interviewer(turn("x", "Lead Interviewer", "hi there"))
    assert is_interviewer(turn("x", "Moderator (Sam)", "hi there"))
    assert not is_interviewer(turn("x", "Maya", "hi there"))
    assert is_question(turn("x", "Interviewer", "That sounds stressful."))
    assert is_question(turn("x", "Maya", "Who owns it?"))
    assert not is_question(turn("x", "Maya", "Do it."))
