"""FastAPI entry point.

Upload any supported file (tickets, interviews, meeting notes, SOPs, requirements,
ideas), get Evidence back, then synthesize it into a ranked problem list. Storage
is an in-memory store until Postgres arrives.
"""

import hashlib

from fastapi import FastAPI, Form, HTTPException, UploadFile

from app.config import settings
from app.ingest.document import DocumentParseError
from app.ingest.idea import IdeaParseError
from app.ingest.preview import text_head
from app.ingest.router import SUPPORTED_EXTENSIONS, UnsupportedInputError, _ext, parse_file
from app.ingest.spreadsheet import OLD_XLS_MESSAGE, SpreadsheetParseError
from app.ingest.tickets import TicketParseError
from app.llm import StructuredOutputError
from app.schemas import Evidence, ProblemList, SourceType
from app.stages.classify import classify
from app.stages.synthesize import synthesize
from app.store import DuplicateEvidenceError, EvidenceStore, disambiguate_tickets

app = FastAPI(title="Specwright", version="0.1.0")

# project_id -> evidence list, plus the per-project file counter. Lost on restart.
EVIDENCE = EvidenceStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _reject_repeat(project_id: str, raw: bytes) -> str:
    """Return the file's SHA-256, or raise 409 if these exact bytes are already stored.

    A hash of the bytes catches the same file uploaded twice, whatever it is
    called. Edited files hash differently, so they still go through.
    """
    digest = hashlib.sha256(raw).hexdigest()
    earlier = EVIDENCE.find_by_hash(project_id, digest)
    if earlier is not None:
        raise HTTPException(
            409, f"This exact file is already in project {project_id!r} as file {earlier}. "
                 "Uploading it again would double-count its evidence."
        )
    return digest


def _ingest(project_id: str, filename: str, raw: bytes, source_type: SourceType) -> dict:
    """Parse one file and store its evidence. Shared by /tickets and /documents."""
    digest = _reject_repeat(project_id, raw)
    # Peek at the file number, parse with it, and only commit if everything worked.
    # A file that fails to parse doesn't use a number up.
    file_index = EVIDENCE.next_file_index(project_id)
    try:
        evidence = parse_file(filename, raw, source_type, file_index=file_index)
    except (
        UnsupportedInputError, TicketParseError, IdeaParseError, SpreadsheetParseError,
        DocumentParseError, UnicodeDecodeError,
    ) as exc:
        raise HTTPException(422, str(exc)) from exc
    if not evidence:
        raise HTTPException(422, f"No evidence found in {filename!r}.")

    if source_type is SourceType.ticket:
        evidence = disambiguate_tickets(evidence, EVIDENCE.ids(project_id), file_index)
    # Remember where each item came from, so a citation can name the file.
    evidence = [
        e.model_copy(update={"metadata": {"source": filename, "file_index": str(file_index),
                                          **e.metadata}})
        for e in evidence
    ]
    try:
        EVIDENCE.add_file(project_id, evidence, file_index=file_index, filename=filename,
                          source_type=source_type, sha256=digest)
    except DuplicateEvidenceError as exc:
        raise HTTPException(409, str(exc)) from exc  # 409: clashes with what's already stored

    return {
        "project_id": project_id,
        "file_index": file_index,
        "source_type": source_type.value,
        "added": len(evidence),
        "total": len(EVIDENCE[project_id]),
        "preview": [e.model_dump() for e in evidence[:3]],
    }


async def _read_upload(file: UploadFile) -> bytes:
    raw = await file.read()
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(413, "File too large for the demo (5 MB max)")
    return raw


@app.post("/projects/{project_id}/tickets")
async def upload_tickets(project_id: str, file: UploadFile) -> dict:
    raw = await _read_upload(file)
    return _ingest(project_id, file.filename or "tickets.csv", raw, SourceType.ticket)


@app.post("/projects/{project_id}/documents")
async def upload_document(
    project_id: str, file: UploadFile, source_type: SourceType | None = Form(default=None)
) -> dict:
    """Upload any supported file. If the caller doesn't say what it is, Haiku decides."""
    raw = await _read_upload(file)
    filename = file.filename or "upload"
    _reject_repeat(project_id, raw)  # before classifying, so a repeat costs no model call

    reason = None
    classified_by = "caller"
    if source_type is None:
        if _ext(filename) == ".xls":
            raise HTTPException(422, OLD_XLS_MESSAGE)
        if _ext(filename) not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                422, f"Unsupported file type. Accepted: {', '.join(SUPPORTED_EXTENSIONS)}"
            )
        try:
            result = classify(filename, text_head(filename, raw))
        except DocumentParseError as exc:
            raise HTTPException(422, str(exc)) from exc
        except StructuredOutputError as exc:
            raise HTTPException(
                502, f"The model couldn't classify this file. Pass source_type yourself: {exc}"
            ) from exc
        source_type, reason, classified_by = result.source_type, result.reason, "model"

    response = _ingest(project_id, filename, raw, source_type)
    return {**response, "classified_by": classified_by, "reason": reason}


@app.get("/projects/{project_id}/files")
def list_files(project_id: str) -> list[dict]:
    return EVIDENCE.files(project_id)


@app.delete("/projects/{project_id}/files/{file_index}")
def delete_file(project_id: str, file_index: int) -> dict:
    """Remove a file's evidence. Its file number is never given to another file."""
    try:
        removed = EVIDENCE.delete_file(project_id, file_index)
    except KeyError as exc:
        raise HTTPException(404, f"No file {file_index} in project {project_id!r}") from exc
    return {"removed": removed}


@app.get("/projects/{project_id}/evidence")
def list_evidence(project_id: str) -> list[Evidence]:
    return EVIDENCE.get(project_id, [])


@app.post("/projects/{project_id}/synthesize")
def synthesize_project(project_id: str) -> ProblemList:
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")
    try:
        return synthesize(evidence)
    except StructuredOutputError as exc:
        # 502: an upstream service (the model) gave us something unusable.
        raise HTTPException(502, f"The model didn't return a valid problem list: {exc}") from exc
