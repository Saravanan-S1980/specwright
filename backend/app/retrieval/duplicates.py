"""Near-duplicate detection: is this new item a copy of one we already have?

The exact-file check (a SHA-256 of the bytes) only catches the same file twice.
It misses the common case: a second export of the same help desk, a pasted
ticket with a new ID, a forwarded email with "FWD:" on top. Counting those twice
inflates a problem's frequency, and frequency is how problems get ranked.

How it works: embed each new item, compare it with every existing item by
cosine similarity, and flag the item when its best match is at or above a
threshold. We flag and report, never reject. Two people can report the same
problem in near-identical words, and that is real evidence. The PM decides.

What we compare is the `qa` chunk text (a transcript answer together with its
question), not the bare text and not the contextualized text. Bare "Yes, every
time." would match every other "Yes, every time." in the project. The context
notes come from a model call we don't want to make just to check for copies.

Items inside the same upload are not compared with each other: a ticket export
that holds the same complaint forty times is telling us something true.

The threshold comes from the clinic datasets. See
docs/decisions/0021-near-duplicate-threshold.md.
"""

from dataclasses import dataclass

import numpy as np

from app.retrieval.chunks import Chunking, make_chunks
from app.retrieval.embed import Embedder
from app.retrieval.index import normalise
from app.schemas import Evidence


@dataclass
class NearDuplicate:
    id: str  # the new item
    duplicate_of: str  # the existing item it matches best
    similarity: float  # cosine similarity, 1.0 = same direction

    def as_dict(self) -> dict:
        return {"id": self.id, "duplicate_of": self.duplicate_of,
                "similarity": round(self.similarity, 4)}


def comparison_texts(evidence: list[Evidence]) -> tuple[list[str], list[str]]:
    """(item ids, texts to compare), for the items that are searchable at all.

    Interviewer turns and one-word answers have no chunk, so they are never
    flagged: "No." matching "No." is not a duplicate.
    """
    chunks = make_chunks(evidence, Chunking.qa)
    return [evidence[c.evidence_index].id for c in chunks], [c.text for c in chunks]


def similarity_matrix(embedder: Embedder, new: list[Evidence], existing: list[Evidence]):
    """(new ids, existing ids, matrix[new, existing] of cosine similarities)."""
    new_ids, new_texts = comparison_texts(new)
    old_ids, old_texts = comparison_texts(existing)
    if not new_ids or not old_ids:
        return new_ids, old_ids, np.zeros((len(new_ids), len(old_ids)), dtype=np.float32)
    a = normalise(embedder.embed(new_texts, input_type="document"))
    b = normalise(embedder.embed(old_texts, input_type="document"))
    return new_ids, old_ids, a @ b.T


def find_near_duplicates(
    embedder: Embedder, new: list[Evidence], existing: list[Evidence], threshold: float
) -> list[NearDuplicate]:
    """The new items whose best match among `existing` scores at or above `threshold`."""
    new_ids, old_ids, sims = similarity_matrix(embedder, new, existing)
    if not new_ids or not old_ids:
        return []  # e.g. the project so far holds only interviewer turns, which aren't searchable
    found = []
    for row, item_id in enumerate(new_ids):
        best = int(np.argmax(sims[row]))
        if sims[row, best] >= threshold:
            found.append(NearDuplicate(item_id, old_ids[best], float(sims[row, best])))
    return found
