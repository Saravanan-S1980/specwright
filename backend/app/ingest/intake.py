"""Take one uploaded file in: reject repeats, parse it, tag it, store it.

This was the body of the FastAPI upload route. It moved here so the MCP server
can load evidence the same way the API does, with the same rules (no exact
repeats, unique IDs, every item knows its source file). The route turns these
errors into HTTP codes; the MCP server turns them into tool errors.
"""

import hashlib

from app.ingest.document import DocumentParseError
from app.ingest.idea import IdeaParseError
from app.ingest.router import UnsupportedInputError, parse_file
from app.ingest.spreadsheet import SpreadsheetParseError
from app.ingest.tickets import TicketParseError
from app.schemas import Evidence, SourceType
from app.store import DuplicateEvidenceError, EvidenceStore, StaleReport, disambiguate_tickets

# A file we can't read. The API answers 422 (the caller sent something unusable).
PARSE_ERRORS = (
    UnsupportedInputError, TicketParseError, IdeaParseError, SpreadsheetParseError,
    DocumentParseError, UnicodeDecodeError,
)


class RepeatUploadError(ValueError):
    """These exact bytes are already stored in the project."""


class NoEvidenceError(ValueError):
    """The file parsed but held nothing to store."""


# 409: the file clashes with what's already stored.
CONFLICT_ERRORS = (RepeatUploadError, DuplicateEvidenceError)


def reject_repeat(store: EvidenceStore, project_id: str, raw: bytes) -> str:
    """Return the file's SHA-256, or raise if these exact bytes are already stored.

    A hash of the bytes catches the same file uploaded twice, whatever it is
    called. Edited files hash differently, so they still go through.
    """
    digest = hashlib.sha256(raw).hexdigest()
    earlier = store.find_by_hash(project_id, digest)
    if earlier is not None:
        raise RepeatUploadError(
            f"This exact file is already in project {project_id!r} as file {earlier}. "
            "Uploading it again would double-count its evidence."
        )
    return digest


def parse_upload(
    store: EvidenceStore, project_id: str, filename: str, raw: bytes, source_type: SourceType
) -> tuple[str, int, list[Evidence]]:
    """Parse a file into evidence ready to store. Changes nothing in the store.

    Returns (sha256, file number, evidence). The caller checks the evidence
    (for example for near-duplicates) and then calls `commit_upload`. Peeking at
    the file number first means a file that fails here doesn't use a number up.
    """
    digest = reject_repeat(store, project_id, raw)
    file_index = store.next_file_index(project_id)
    evidence = parse_file(filename, raw, source_type, file_index=file_index)
    if not evidence:
        raise NoEvidenceError(f"No evidence found in {filename!r}.")
    if source_type is SourceType.ticket:
        evidence = disambiguate_tickets(evidence, store.ids(project_id), file_index)
    return digest, file_index, _tag_source(evidence, filename, file_index)


def _tag_source(evidence: list[Evidence], filename: str, file_index: int) -> list[Evidence]:
    """Remember where each item came from, so a citation can name the file."""
    return [
        e.model_copy(update={"metadata": {"source": filename, "file_index": str(file_index),
                                          **e.metadata}})
        for e in evidence
    ]


def reparse_upload(
    store: EvidenceStore, project_id: str, file_index: int, source_type: SourceType
) -> tuple[list[Evidence], StaleReport]:
    """Parse a stored file again as another type and swap its evidence. Raises KeyError if the file is unknown.

    Returns the new evidence and the problems and features whose citations broke (marked stale).

    This is for a wrong detected type: the model called a Word meeting a "sop", the
    user says "transcript". The file keeps its number; its IDs change with the type
    (D01-P001 becomes M01-T001). If the new type can't parse the file, nothing changes.
    """
    record = store.file_record(project_id, file_index)
    if record.get("raw") is None:
        raise NoEvidenceError("This file's original bytes weren't kept, so it can't be re-parsed.")
    filename = record["filename"]
    evidence = parse_file(filename, record["raw"], source_type, file_index=file_index)
    if not evidence:
        raise NoEvidenceError(f"No evidence found in {filename!r} as a {source_type.value}.")
    if source_type is SourceType.ticket:
        other_ids = store.ids(project_id) - set(record["ids"])
        evidence = disambiguate_tickets(evidence, other_ids, file_index)
    evidence = _tag_source(evidence, filename, file_index)
    stale = store.replace_file(project_id, file_index, evidence, source_type)
    return evidence, stale


def commit_upload(
    store: EvidenceStore, project_id: str, filename: str, source_type: SourceType,
    digest: str, file_index: int, evidence: list[Evidence], raw: bytes | None = None,
) -> None:
    """Store parsed evidence. Raises DuplicateEvidenceError (and stores nothing) on an ID clash."""
    store.add_file(project_id, evidence, file_index=file_index, filename=filename,
                   source_type=source_type, sha256=digest, raw=raw)
