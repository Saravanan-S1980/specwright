"""Pick the right parser from the file extension and an explicit source_type.

No guessing here. stages/classify.py fills in source_type when the user
doesn't; this module just obeys it.
"""

from app.ingest.document import parse_document
from app.ingest.idea import parse_idea
from app.ingest.tickets import parse_tickets_csv
from app.ingest.transcript import parse_transcript
from app.schemas import Evidence, SourceType


class UnsupportedInputError(ValueError):
    """The extension doesn't fit the declared source type."""


# Which extensions each source type accepts.
ALLOWED: dict[SourceType, tuple[str, ...]] = {
    SourceType.ticket: (".csv",),
    SourceType.transcript: (".txt", ".md", ".vtt"),
    SourceType.interview: (".txt", ".md", ".vtt"),
    SourceType.sop: (".md", ".txt", ".docx", ".pdf"),
    SourceType.requirement: (".md", ".txt", ".docx", ".pdf"),
    SourceType.idea: (".txt", ".md"),
}


# Every extension at least one source type accepts. The classifier runs before we
# know the type, so it uses this to reject files nobody can parse.
SUPPORTED_EXTENSIONS = tuple(sorted({e for exts in ALLOWED.values() for e in exts}))


def _ext(filename: str) -> str:
    return "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""


def parse_file(
    filename: str, data: bytes, source_type: SourceType, file_index: int = 1
) -> list[Evidence]:
    """Parse one uploaded file. file_index is its position among the project's files
    (1 for the first), and becomes the number in IDs like M01-T014."""
    ext = _ext(filename)
    if ext not in ALLOWED[source_type]:
        raise UnsupportedInputError(
            f"A {source_type.value} can't be a {ext or 'extensionless'} file. "
            f"Accepted: {', '.join(ALLOWED[source_type])}"
        )

    if source_type is SourceType.ticket:
        return parse_tickets_csv(data.decode("utf-8-sig"))
    if source_type in (SourceType.transcript, SourceType.interview):
        return parse_transcript(
            data.decode("utf-8-sig"),
            file_index=file_index,
            filename=filename,
            source_type=source_type,
        )
    if source_type is SourceType.idea:
        return parse_idea(data.decode("utf-8-sig"), file_index=file_index, filename=filename)
    return parse_document(
        data, file_index=file_index, filename=filename, source_type=source_type
    )
