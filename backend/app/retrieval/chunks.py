"""What text the search index holds for each evidence item ("chunks").

Stored evidence never changes here. This module only decides what we embed and
keyword-index for an item, and which items are searchable at all.

Three strategies, so the eval can compare them:
- plain: every item, indexed as its own text. (Session 15.)
- qa:    transcript and interview turns get context, and noise is left out:
         * an answer is indexed as "Q: <the question before it> A: <the answer>",
           so "Yes, every time." carries the topic it answers.
         * interviewer turns aren't searchable: they ask about a topic, they
           aren't evidence of it.
         * turns under 4 words ("No.", "Will do.") aren't searchable.
         Left-out items stay in the project and stay citable by ID. They just
         never come back as search results.
- contextual: the same chunks as qa, each with a one or two sentence note on
         where it sits in its document, written by a model. The notes come from
         contextualize.py and are added in index.py, because they need an API call;
         this module stays plain code.
See docs/decisions/0017-qa-chunks-for-transcripts.md and
docs/decisions/0019-contextual-chunks.md.
"""

from dataclasses import dataclass
from enum import Enum

from app.schemas import Evidence, SourceType


class Chunking(str, Enum):
    plain = "plain"
    qa = "qa"
    contextual = "contextual"  # qa chunks plus a context line (added in index.py)


# Speaker labels that mean "the person asking", matched case-insensitively as
# a substring, so "Interviewer", "Lead interviewer" and "Moderator (Sam)" all count.
INTERVIEWER_LABELS = ("interviewer", "moderator", "facilitator")

# Turns shorter than this carry too little meaning to be a search result.
MIN_WORDS = 4

TURN_TYPES = {SourceType.interview, SourceType.transcript}


@dataclass
class Chunk:
    """One searchable unit: the item it points to and the text we index for it."""

    evidence_index: int  # position in the index's evidence list
    text: str


def plain_text(e: Evidence) -> str:
    """An item's own text, with its title (if any) on top."""
    return f"{e.title}\n{e.text}" if e.title else e.text


def is_turn(e: Evidence) -> bool:
    return e.source_type in TURN_TYPES


def is_interviewer(e: Evidence) -> bool:
    speaker = e.metadata.get("speaker", "").lower()
    return any(label in speaker for label in INTERVIEWER_LABELS)


def is_question(e: Evidence) -> bool:
    """Does this turn ask something the next turn might answer?

    Interviewer turns always count, even "That sounds stressful.", because the
    next turn replies to them. In meetings there's no interviewer, so a turn
    counts only when it ends with a question mark.
    """
    return is_interviewer(e) or e.text.rstrip().endswith("?")


def _same_file(a: Evidence, b: Evidence) -> bool:
    return a.metadata.get("source") == b.metadata.get("source")


def make_chunks(evidence: list[Evidence], chunking: Chunking = Chunking.qa) -> list[Chunk]:
    """Turn a project's evidence into searchable chunks.

    Assumes evidence is in file order (which ingest guarantees), so "the turn
    before" is the previous item in the list from the same file.

    `contextual` returns the same chunks as `qa`: which items are searchable and
    their Q+A text don't change. Only the context line on top is new.
    """
    chunking = Chunking(chunking)
    if chunking is Chunking.plain:
        return [Chunk(i, plain_text(e)) for i, e in enumerate(evidence)]

    chunks: list[Chunk] = []
    for i, e in enumerate(evidence):
        if not is_turn(e):
            chunks.append(Chunk(i, plain_text(e)))
            continue
        if is_interviewer(e) or len(e.text.split()) < MIN_WORDS:
            continue  # stays citable, just not searchable
        prev = evidence[i - 1] if i > 0 else None
        # Why check the speaker? A person's own follow-up sentence isn't a
        # question to themselves, so it shouldn't become their "Q".
        if (prev is not None and is_turn(prev) and _same_file(prev, e)
                and prev.metadata.get("speaker") != e.metadata.get("speaker")
                and is_question(prev)):
            chunks.append(Chunk(i, f"Q: {prev.text}\nA: {e.text}"))
        else:
            chunks.append(Chunk(i, plain_text(e)))
    return chunks
