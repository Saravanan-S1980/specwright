"""Typed data that flows between pipeline stages.

Every stage reads and writes these models instead of free text. That's what
makes outputs checkable: an eval can count Problems, verify that every
evidence_id exists, and so on.
"""

from enum import Enum

from pydantic import BaseModel, Field, computed_field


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


# ---- Stage 3: features (Session 19) ----------------------------------------

class UserStory(BaseModel):
    """One user story, backed by evidence."""

    story: str = Field(description="'As a <persona>, I want <goal>, so that <benefit>.'")
    evidence_ids: list[str] = Field(
        min_length=1, description="IDs of the Evidence items that show this persona wants this"
    )
    # Session 19, define_v2. Empty when the "so that" comes from the cited items.
    assumption: str | None = Field(
        default=None,
        description="Set only when the 'so that' is NOT in the cited items: one line saying what is assumed",
    )


class AcceptanceCriterion(BaseModel):
    """One Given/When/Then check. A tester should be able to pass or fail it without asking anyone."""

    given: str = Field(description="The starting state, with concrete values")
    when: str = Field(description="One action or event")
    then: str = Field(description="What an observer can see or measure afterwards, with numbers where they matter")


class FeatureDraft(BaseModel):
    """What Claude writes for one problem. Code adds the ID, the RICE score and the review."""

    title: str = Field(description="Short feature name, under 10 words, naming the capability and not the pain")
    user_stories: list[UserStory] = Field(min_length=1)
    acceptance_criteria: list[AcceptanceCriterion] = Field(min_length=1)
    edge_cases: list[str] = Field(description="Situations that could break the feature, one line each")
    out_of_scope: list[str] = Field(description="Things this feature deliberately does not do, one line each")


class FeatureStatus(str, Enum):
    """Where a feature stands in the PM's review (Session 20). Only `accepted` features reach the PRD."""

    draft = "draft"  # written by the model, not reviewed yet
    accepted = "accepted"
    rejected = "rejected"  # needs a one-line reason


class Rice(BaseModel):
    """RICE prioritization: Reach x Impact x Confidence / Effort. Effort is the user's call."""

    reach: int = Field(description="Number of evidence items that show the problem")
    impact: float = Field(description="0.5 low, 1 medium, 2 high, 3 critical, from the (critic-adjusted) severity")
    confidence: float = Field(description="0 to 1: the critic's verdict times how widely the evidence is spread")
    effort: float | None = Field(default=None, description="Person-months. Left empty for the user to fill in")
    notes: list[str] = Field(default_factory=list, description="How each number was worked out")

    # computed_field puts the score in the JSON too, so an API caller sees it update when Effort is set.
    @computed_field
    @property
    def score(self) -> float | None:
        """None until the user sets effort."""
        if not self.effort or self.effort <= 0:
            return None
        return round(self.reach * self.impact * self.confidence / self.effort, 2)
