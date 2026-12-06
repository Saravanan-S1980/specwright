"""FastAPI entry point.

Upload any supported file (tickets, interviews, meeting notes, SOPs, requirements,
ideas), get Evidence back, then synthesize it into a ranked problem list, define
features, and review them. Everything is saved in a database (app/db.py), SQLite by default.

Every upload also feeds the project's search index (app/retrieval/projects.py),
which powers GET /projects/{id}/search and flags near-duplicates at upload.

Routes that wait on a model or Voyage (classify, the duplicate check) are `async`
so they can read the upload, but the blocking call itself runs in a worker thread
(`asyncio.to_thread`). Otherwise one slow call would freeze every other request.
"""

import asyncio
import threading
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Query, UploadFile

from app.agents.critic import Critique, critique_problems
from app.config import settings
from app.features import (
    FeatureEditError, FeatureNotFoundError, FeaturePatch, FeatureStore, HistoryEntry, NoAcceptedFeaturesError,
    define_and_save,
)
from app.ingest.intake import (
    CONFLICT_ERRORS, PARSE_ERRORS, NoEvidenceError, commit_upload, parse_upload, reject_repeat, reparse_upload,
)
from app.ingest.document import DocumentParseError
from app.ingest.preview import text_head
from app.ingest.router import SUPPORTED_EXTENSIONS, _ext
from app.ingest.spreadsheet import OLD_XLS_MESSAGE
from app.llm import StructuredOutputError
from app.decisions import Decision, DecisionLog
from app.designs import DesignNotFoundError, DesignRecord, DesignStore, NoAcceptedPrdError, write_and_save as design_and_save
from app.prds import PrdNotAcceptableError, PrdNotFoundError, PrdRecord, PrdStore, write_and_save
from app.retrieval.projects import ProjectSearch, SearchUnavailableError, UnknownProjectError
from pydantic import BaseModel, Field

from app.schemas import Evidence, ProblemList, SearchResponse, SearchResult, SourceType
from app.stages.classify import classify
from app.stages.define import Feature, FeatureResult, NoProblemsError, UnknownProblemError
from app.stages.synthesize import synthesize
from app.store import EvidenceStore, ProblemStore, StoredProblem

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Runs once when the server starts. Rebuilds the search index from the saved evidence in the background.

    The index is a copy held in memory (ADR 0022), so a restart empties it. Without this, files would
    show "indexing" and search would stay on the cheaper chunks until someone uploaded something.
    A thread, so the server answers requests straight away. `SEARCH` is looked up here, not at import time.
    """
    sync = threading.Thread(target=lambda: SEARCH.sync_all_quietly(), daemon=True, name="startup-sync")
    application.state.startup_sync = sync  # tests join it
    sync.start()
    yield


app = FastAPI(title="Specwright", version="0.1.0", lifespan=lifespan)

# Evidence, problem lists and features live in the database, so they survive a restart.
# The stores open it on first use, so importing this module never touches the disk.
EVIDENCE = EvidenceStore()

# The latest problem list per project, with IDs (PR-1, PR-2, ...). Features point at these.
PROBLEMS = ProblemStore()

# Features with their review status, edit history and stale flag (Session 20).
FEATURES = FeatureStore()

# Written PRDs, one row per version (Session 21).
PRDS = PrdStore()
# Written designs, one row per version (Session 23).
DESIGNS = DesignStore()
# The project's memory (Session 22): read from the feature history and the PRD acceptances.
DECISIONS = DecisionLog()

# One search index per project, built from EVIDENCE. Nothing calls Voyage until
# the first upload, so the app starts without a key.
SEARCH = ProjectSearch(EVIDENCE)

# The upload response lists at most this many near-duplicates. The count is always complete.
MAX_LISTED_DUPLICATES = 50


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _reject_repeat(project_id: str, raw: bytes) -> str:
    """Return the file's SHA-256, or raise 409 if these exact bytes are already stored."""
    try:
        return reject_repeat(EVIDENCE, project_id, raw)
    except CONFLICT_ERRORS as exc:
        raise HTTPException(409, str(exc)) from exc


def _ingest(
    project_id: str, filename: str, raw: bytes, source_type: SourceType,
    background: BackgroundTasks,
) -> dict:
    """Parse one file, store its evidence, and start indexing it. Shared by /tickets and /documents."""
    try:
        # Nothing is stored yet. A file that fails to parse doesn't use up a file number.
        digest, file_index, evidence = parse_upload(EVIDENCE, project_id, filename, raw, source_type)
    except PARSE_ERRORS + (NoEvidenceError,) as exc:
        raise HTTPException(422, str(exc)) from exc
    except CONFLICT_ERRORS as exc:
        raise HTTPException(409, str(exc)) from exc

    # Look for copies of what's already stored BEFORE storing, so a new item is
    # never compared with itself. A failed check must not fail the upload.
    duplicates, duplicate_error = [], None
    try:
        duplicates = SEARCH.near_duplicates(project_id, evidence)
    except Exception as exc:  # Voyage down, key missing, ...
        duplicate_error = f"{type(exc).__name__}: {exc}"

    try:
        commit_upload(EVIDENCE, project_id, filename, source_type, digest, file_index, evidence, raw)
    except CONFLICT_ERRORS as exc:
        raise HTTPException(409, str(exc)) from exc  # clashes with what's already stored

    # Index after the response is sent, in two passes (ADR 0022): qa chunks first, so
    # search works within seconds, then contextual chunks (a Haiku call per chunk,
    # minutes for a big file) swapped in when ready. A search never waits for pass 2.
    background.add_task(SEARCH.sync_quietly, project_id)

    return {
        "project_id": project_id,
        "file_index": file_index,
        "source_type": source_type.value,
        "added": len(evidence),
        "total": len(EVIDENCE[project_id]),
        "preview": [e.model_dump() for e in evidence[:3]],
        "near_duplicate_count": len(duplicates),
        "near_duplicates": [d.as_dict() for d in duplicates[:MAX_LISTED_DUPLICATES]],
        "near_duplicate_threshold": SEARCH.duplicate_threshold,
        "near_duplicate_error": duplicate_error,  # set when the check couldn't run
        "indexing": "started",
    }


async def _read_upload(file: UploadFile) -> bytes:
    raw = await file.read()
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(413, "File too large for the demo (5 MB max)")
    return raw


@app.post("/projects/{project_id}/tickets")
async def upload_tickets(project_id: str, file: UploadFile, background: BackgroundTasks) -> dict:
    raw = await _read_upload(file)
    return await asyncio.to_thread(
        _ingest, project_id, file.filename or "tickets.csv", raw, SourceType.ticket, background)


@app.post("/projects/{project_id}/documents")
async def upload_document(
    project_id: str, file: UploadFile, background: BackgroundTasks,
    source_type: SourceType | None = Form(default=None),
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
            result = await asyncio.to_thread(classify, filename, text_head(filename, raw))
        except DocumentParseError as exc:
            raise HTTPException(422, str(exc)) from exc
        except StructuredOutputError as exc:
            raise HTTPException(
                502, f"The model couldn't classify this file. Pass source_type yourself: {exc}"
            ) from exc
        source_type, reason, classified_by = result.source_type, result.reason, "model"

    response = await asyncio.to_thread(_ingest, project_id, filename, raw, source_type, background)
    return {**response, "classified_by": classified_by, "reason": reason}


def _file_entry(project_id: str, entry: dict, statuses: dict[int, dict]) -> dict:
    """One file as listed: the store's facts plus how far its search index has got."""
    return {**entry, **statuses.get(entry["file_index"],
                                    {"status": "indexing", "chunking": None, "error": None})}


@app.get("/projects/{project_id}/files")
def list_files(project_id: str) -> list[dict]:
    """Every file with its indexing state.

    status: "indexing" (building, or searchable and still being upgraded),
    "ready" (built with the configured chunking) or "failed" (see error; a file
    that failed its upgrade is still searchable with qa chunks, see chunking).
    """
    statuses = SEARCH.file_status(project_id)
    return [_file_entry(project_id, f, statuses) for f in EVIDENCE.files(project_id)]


class FileCorrection(BaseModel):
    source_type: SourceType


@app.patch("/projects/{project_id}/files/{file_index}")
async def correct_file(
    project_id: str, file_index: int, body: FileCorrection, background: BackgroundTasks
) -> dict:
    """Fix a wrong detected type: parse the stored file again as `source_type`.

    The file keeps its number but its evidence IDs change with the type. Any problem or
    feature that cited an old ID is marked stale, and the response lists them.
    """
    try:
        evidence, stale = reparse_upload(EVIDENCE, project_id, file_index, body.source_type)
    except KeyError as exc:
        raise HTTPException(404, f"No file {file_index} in project {project_id!r}") from exc
    except PARSE_ERRORS + (NoEvidenceError,) as exc:
        raise HTTPException(422, str(exc)) from exc
    except CONFLICT_ERRORS as exc:
        raise HTTPException(409, str(exc)) from exc
    SEARCH.drop_missing(project_id)  # the old items stop appearing in results at once
    background.add_task(SEARCH.sync_quietly, project_id)  # index the new ones
    entry = next(f for f in EVIDENCE.files(project_id) if f["file_index"] == file_index)
    return {**_file_entry(project_id, entry, SEARCH.file_status(project_id)),
            "added": len(evidence), "preview": [e.model_dump() for e in evidence[:3]],
            "stale_problems": stale.problems, "stale_features": stale.features}


@app.delete("/projects/{project_id}/files/{file_index}")
def delete_file(project_id: str, file_index: int) -> dict:
    """Remove a file's evidence. Its file number is never given to another file.

    Problems and features that cited it are marked stale and listed in the response.
    """
    try:
        removed, stale = EVIDENCE.delete_file(project_id, file_index)
    except KeyError as exc:
        raise HTTPException(404, f"No file {file_index} in project {project_id!r}") from exc
    SEARCH.drop_missing(project_id)  # the file's items stop appearing in search results now
    return {"removed": removed, "stale_problems": stale.problems, "stale_features": stale.features}


@app.get("/projects/{project_id}/evidence")
def list_evidence(project_id: str) -> list[Evidence]:
    return EVIDENCE.get(project_id, [])


@app.post("/projects/{project_id}/synthesize")
def synthesize_project(project_id: str) -> ProblemList:
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")
    try:
        result = synthesize(evidence)
    except StructuredOutputError as exc:
        # 502: an upstream service (the model) gave us something unusable.
        raise HTTPException(502, f"The model didn't return a valid problem list: {exc}") from exc
    # Remember the list so features can point at its problems by ID. This replaces
    # the previous list: PR-1 now means the first problem of this run (ADR 0024).
    PROBLEMS.replace(project_id, result.problems)
    return result


@app.get("/projects/{project_id}/problems")
def list_problems(project_id: str) -> list[StoredProblem]:
    """The problems from the last synthesize, each with the ID that POST /features takes."""
    return PROBLEMS.get(project_id)


class DefineRequest(BaseModel):
    problem_ids: list[str] = Field(min_length=1, description="IDs from GET /problems, e.g. ['PR-1', 'PR-4']")


@app.post("/projects/{project_id}/features")
async def define_project_features(project_id: str, body: DefineRequest) -> FeatureResult:
    """Turn the selected problems into features: stories, acceptance criteria, edge cases, RICE.

    Each problem is reviewed by the critic first (Opus), then written up (Sonnet), then the
    feature is reviewed (Opus). It takes a minute or two and costs a few cents per problem.
    A problem the critic drops comes back in `skipped`. Effort in `rice` is left for you to fill in.
    The features are saved as drafts. A problem whose feature you already reviewed or edited is
    skipped, so a second run can't overwrite your work.
    """
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")

    def search(query: str, k: int):
        return SEARCH.search(project_id, query, k)

    try:
        return await asyncio.to_thread(
            define_and_save, PROBLEMS, FEATURES, project_id, body.problem_ids, evidence, search)
    except NoProblemsError as exc:
        raise HTTPException(409, str(exc)) from exc
    except UnknownProblemError as exc:
        raise HTTPException(422, str(exc)) from exc
    except ValueError as exc:  # too many problems at once
        raise HTTPException(422, str(exc)) from exc


@app.get("/projects/{project_id}/features")
def list_project_features(project_id: str) -> list[Feature]:
    """Every feature in the project with its status (draft, accepted, rejected), stale flag and RICE."""
    return FEATURES.list_features(project_id)


@app.patch("/projects/{project_id}/features/{feature_id}")
def edit_feature(project_id: str, feature_id: str, body: FeaturePatch) -> Feature:
    """Edit a feature, or accept or reject it. Send only what changes.

    Title, stories, criteria, Effort and status can change. Setting Effort recomputes the RICE score.
    Status `rejected` needs a one-line `reason`. Every change is kept in the history
    (GET .../history): who (`changed_by`), when, the old value and the new one.
    """
    # Only look up the project's evidence IDs when stories are being edited: that's the one case that needs them.
    known = EVIDENCE.ids(project_id) if body.user_stories is not None else None
    try:
        return FEATURES.edit(project_id, feature_id, body, known)
    except FeatureNotFoundError as exc:
        raise HTTPException(404, f"No feature {feature_id!r} in project {project_id!r}") from exc
    except FeatureEditError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/projects/{project_id}/features/{feature_id}/history")
def feature_history(project_id: str, feature_id: str) -> list[HistoryEntry]:
    """Every change to one feature, oldest first: who, when, field, old value, new value."""
    try:
        return FEATURES.history(project_id, feature_id)
    except FeatureNotFoundError as exc:
        raise HTTPException(404, f"No feature {feature_id!r} in project {project_id!r}") from exc


# The checker's step-by-step trajectories are long and a reader doesn't need them.
_NO_TRAJECTORY = {"citations": {"batches": {"__all__": {"steps"}}}}


def _prd_json(record: PrdRecord) -> dict:
    return {**record.model_dump(mode="json", exclude=_NO_TRAJECTORY), "history": [
        h.model_dump(mode="json") for h in PRDS.history(record.project_id)]}


@app.post("/projects/{project_id}/prd")
async def write_project_prd(project_id: str) -> dict:
    """Write the PRD from the accepted features. Every factual sentence cites evidence IDs.

    Refuses with 409 if no feature is accepted: accept at least one first (PATCH .../features/{id}).
    The model writes the sections around the features, code copies the features into scope unchanged,
    Uncited choices are copied into the open questions under "Choices to confirm". Then the citation checker
    (Opus) reads each cited sentence against its evidence, and any sentence it flags goes back to the writer for
    up to two rounds (`citations.rounds` says what changed). Seven code checks run on the result.
    It takes a few minutes. Every run is saved as a new version, with the checks attached: a failed
    check doesn't stop the save, it is in `code_checks` and `citations` for you to read.
    Accept a version you are happy with: POST .../prd/{version}/accept.
    """
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")
    try:
        record = await asyncio.to_thread(write_and_save, PROBLEMS, FEATURES, PRDS, project_id, evidence)
    except NoAcceptedFeaturesError as exc:
        raise HTTPException(409, str(exc)) from exc
    except StructuredOutputError as exc:
        raise HTTPException(502, f"The model didn't return a valid PRD: {exc}") from exc
    return _prd_json(record)


@app.get("/projects/{project_id}/prd")
def get_project_prd(project_id: str) -> dict:
    """The latest PRD: the structured sections, the rendered `markdown`, both kinds of check, and `history` (every version)."""
    try:
        return _prd_json(PRDS.latest(project_id))
    except PrdNotFoundError as exc:
        raise HTTPException(404, f"No PRD for project {project_id!r} yet. POST /projects/{project_id}/prd first.") from exc


# The critic's step-by-step trajectories are long and a reader doesn't need them.
_NO_REVIEW_STEPS = {"review": {"reviews": {"__all__": {"steps"}}}}


def _design_json(record: DesignRecord) -> dict:
    return {**record.model_dump(mode="json", exclude=_NO_REVIEW_STEPS), "history": [
        h.model_dump(mode="json") for h in DESIGNS.history(record.project_id)]}


@app.post("/projects/{project_id}/design")
async def write_project_design(project_id: str) -> dict:
    """Design the product from the latest ACCEPTED PRD: screens, message templates and one flow per story.

    Refuses with 409 if no PRD version is accepted (POST .../prd/{version}/accept first). Every acceptance
    criterion has a surface: `screen` (a user sees it), `message` (the product sends an SMS, push or email) or
    `system` (nobody sees it). A criterion saved without one is classified here, and `uncertain_surfaces` lists the
    ones the model wasn't sure of. Sonnet writes the screens, the message templates (channel, trigger, timing, text)
    and a "Behind the scenes" note for each system criterion saying how to test it, then each feature's flows.
    Eight code checks run on the result. A failed check goes back to the writer for up to two rounds
    (`spec.fix_rounds` says what changed and whether it was kept). Then the design critic (Opus) reads each feature's
    screen and message criteria against its flows and templates and flags the ones a user couldn't satisfy
    (`review.flagged`). It takes a few minutes. Every run is saved as a new version, with the checks attached: a
    failed check doesn't stop the save. The `markdown` field is the export, with a Mermaid diagram for each flow.
    """
    try:
        record = await asyncio.to_thread(design_and_save, PRDS, DESIGNS, project_id)
    except NoAcceptedPrdError as exc:
        raise HTTPException(409, str(exc)) from exc
    except StructuredOutputError as exc:
        raise HTTPException(502, f"The model didn't return a valid design: {exc}") from exc
    return _design_json(record)


@app.get("/projects/{project_id}/design")
def get_project_design(project_id: str) -> dict:
    """The latest design: the screens and flows, the rendered `markdown`, both kinds of check, and `history` (every version)."""
    try:
        return _design_json(DESIGNS.latest(project_id))
    except DesignNotFoundError as exc:
        raise HTTPException(404, f"No design for project {project_id!r} yet. POST /projects/{project_id}/design first.") from exc


@app.get("/projects/{project_id}/decisions")
def list_project_decisions(project_id: str) -> list[Decision]:
    """The project's decisions log, oldest first: every feature rejection with its reason, every hand edit, every accepted PRD.

    `in_force` is false for a rejection that was undone or replaced. Define and the PRD writer are shown the ones in force.
    """
    return DECISIONS.events(project_id)


class AcceptPrdRequest(BaseModel):
    # There are no logins yet, so this is whatever the caller says, like `changed_by` on a feature edit.
    accepted_by: str = Field(default="api", min_length=1, max_length=80)


@app.post("/projects/{project_id}/prd/{version}/accept")
def accept_project_prd(project_id: str, version: int, body: AcceptPrdRequest | None = None) -> dict:
    """Accept one saved PRD version, as the PM's sign-off. It goes in the project's decisions log.

    Refuses with 409, and says which, if the version has a failed code check or a sentence the citation
    checker flagged and the fix loop didn't resolve. Write the PRD again for a new version in that case.
    Accepting an already accepted version changes nothing.
    """
    try:
        record = PRDS.accept(project_id, version, (body or AcceptPrdRequest()).accepted_by)
    except PrdNotFoundError as exc:
        raise HTTPException(404, f"No PRD version {version} for project {project_id!r}. GET /projects/{project_id}/prd lists them.") from exc
    except PrdNotAcceptableError as exc:
        raise HTTPException(409, str(exc)) from exc
    return _prd_json(record)


@app.post("/projects/{project_id}/critique")
async def critique_project(project_id: str, problem_list: ProblemList) -> list[Critique]:
    """Run the critic agent on every problem in `problem_list` (what /synthesize returned).

    Each Critique has the verdict and `steps`: the full trajectory of tool calls the
    critic made, so a human can see why it decided what it decided. This calls the
    deep model several times per problem, so it takes a minute or two and costs
    cents to dollars. The run stops spending at SPECWRIGHT_CRITIC_MAX_COST (ADR 0023).
    """
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")

    def search(query: str, k: int):
        return SEARCH.search(project_id, query, k)  # the same index GET /search uses

    # The loop makes blocking API calls, so it runs in a worker thread (see the module docstring).
    return await asyncio.to_thread(critique_problems, problem_list.problems, evidence, search)


@app.get("/projects/{project_id}/search")
def search_project(
    project_id: str,
    q: str = Query(min_length=1, description="A question or keywords"),
    k: int = Query(default=10, ge=1, le=50, description="How many results"),
) -> SearchResponse:
    """The evidence items that best answer a question, best first, with scores.

    Uses the mode Session 15 chose: hybrid search (keywords plus embeddings)
    reranked by Voyage. The score is the reranker's relevance, 0 to 1. Compare
    scores within one response, not as absolute truth.
    """
    try:
        hits = SEARCH.search(project_id, q, k)
    except UnknownProjectError as exc:
        raise HTTPException(404, "No evidence for this project. Upload a file first.") from exc
    except SearchUnavailableError as exc:
        # 503: a service we depend on (Voyage, the model) isn't available right now.
        raise HTTPException(503, str(exc)) from exc
    return SearchResponse(
        query=q, mode=SEARCH.mode.value, chunking=SEARCH.chunking.value,
        file_chunking=SEARCH.file_chunking(project_id),
        results=[SearchResult(rank=i, score=h.score, evidence=h.evidence)
                 for i, h in enumerate(hits, start=1)],
    )
