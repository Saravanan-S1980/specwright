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
from app.store import DuplicateEvidenceError, EvidenceStore, disambiguate_tickets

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
    # Remember where each item came from, so a citation can name the file.
    evidence = [
        e.model_copy(update={"metadata": {"source": filename, "file_index": str(file_index),
                                          **e.metadata}})
        for e in evidence
    ]
    return digest, file_index, evidence


def commit_upload(
    store: EvidenceStore, project_id: str, filename: str, source_type: SourceType,
    digest: str, file_index: int, evidence: list[Evidence],
) -> None:
    """Store parsed evidence. Raises DuplicateEvidenceError (and stores nothing) on an ID clash."""
    store.add_file(project_id, evidence, file_index=file_index, filename=filename,
                   source_type=source_type, sha256=digest)
