"""Typed data that flows between pipeline stages.

Every stage reads and writes these models instead of free text. That's what
makes outputs checkable: an eval can count Problems, verify that every
evidence_id exists, and so on.
"""

from enum import Enum

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    ticket = "ticket"
    interview = "interview"
    sop = "sop"
    idea = "idea"
    transcript = "transcript"
    requirement = "requirement"


class Evidence(BaseModel):
    """One citable unit of input: a ticket, an interview answer, an SOP step."""

    id: str = Field(description="Stable ID, e.g. 'T-0042'. Citations point here.")
    source_type: SourceType
    text: str = Field(min_length=1)
    title: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Kind(str, Enum):
    """How a problem was found. `latent` ones live in the process, not in complaints."""

    voiced = "voiced"  # users or staff complain about it
    latent = "latent"  # found in how the work is done (an SOP step, a workaround)


class Variant(BaseModel):
    """One flavour of a problem: a different cause or channel, same user pain.

    Example: the problem is "late reminders"; the variants are "SMS arrives
    after the visit" and "wrong time zone". An engineer sees separate causes,
    a PM sees one problem.
    """

    title: str = Field(description="Short name of this variant, under 12 words")
    evidence_ids: list[str] = Field(
        min_length=1, description="IDs of the Evidence items that show this variant"
    )


class Problem(BaseModel):
    """A user problem found in the evidence. Stage 2 output."""

    title: str = Field(description="Short name of the problem, under 12 words")
    description: str = Field(description="What goes wrong and for whom, 1-3 sentences")
    persona: str = Field(description="Who is affected, e.g. 'patient booking for a parent'")
    severity: Severity
    evidence_ids: list[str] = Field(
        min_length=1, description="IDs of the Evidence items that show this problem"
    )
    # Optional so output from older prompts (no kind) stays valid. Only v4 and
    # later prompts ask for it.
    kind: Kind | None = Field(
        default=None,
        description="voiced if users or staff complain about it, latent if found in the process",
    )
    # Optional so v1 output (no variants) stays valid. A variant's IDs are a
    # subset of evidence_ids, so frequency still counts every ticket once.
    variants: list[Variant] = Field(
        default_factory=list,
        description="Different causes or channels of this one problem, if the tickets show several",
    )

    @property
    def frequency(self) -> int:
        return len(self.evidence_ids)


class ProblemList(BaseModel):
    problems: list[Problem]


class SearchResult(BaseModel):
    rank: int
    # What the score means depends on the search mode. For the default
    # (hybrid + rerank) it is the reranker's relevance, 0 to 1.
    score: float
    evidence: Evidence


class SearchResponse(BaseModel):
    query: str
    mode: str
    chunking: str  # what the project is configured to use, once every file is upgraded
    # File number -> the chunking search used for that file in this response. A file
    # still being upgraded says "qa"; the rest say "contextual".
    file_chunking: dict[int, str] = Field(default_factory=dict)
    results: list[SearchResult]
