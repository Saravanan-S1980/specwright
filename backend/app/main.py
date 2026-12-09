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
import re
import threading
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response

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
from app.ingest.transcript import question_before
from app.ingest.router import SUPPORTED_EXTENSIONS, _ext
from app.ingest.spreadsheet import OLD_XLS_MESSAGE
from app.llm import StructuredOutputError
from app.decisions import Decision, DecisionLog
from app.designs import (
    DesignNotAcceptableError, DesignNotFoundError, DesignRecord, DesignStore, NoAcceptedPrdError, write_and_save as design_and_save,
)
from app.projects import ProjectInfo, ProjectNameError, ProjectStore
from app.prds import PrdNotAcceptableError, PrdNotFoundError, PrdRecord, PrdStore, write_and_save
from app.specs import (
    FeatureNotAcceptedError, SpecNotAcceptableError, SpecNotFoundError, SpecRecord, SpecReviewError, SpecsNotReadyError, SpecStore,
    SpecSummary, specify_and_save,
)
from app.prototypes import (
    BuildRunningError, NoAcceptedDesignError, PrototypeNotFoundError, PrototypeRecord, PrototypeStore, UnsafeProjectIdError, prototype_dir,
    read_vision, run_build, start_build,
)
from app.retrieval.projects import ProjectSearch, SearchUnavailableError, UnknownProjectError
from app.traceability import TRACER_JS, TRACER_NAME, Trace, build_trace, with_tracer
from pydantic import BaseModel, Field

from app.schemas import Evidence, ProblemList, SearchResponse, SearchResult, SourceType
from app.stages.classify import classify
from app.stages.define import Feature, FeatureResult, NoProblemsError, UnknownProblemError
from app.stages.synthesize import synthesize
from app.store import EvidenceStore, ProblemStore, Selection, StoredProblem, UnknownSelectionError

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
# Written specs, one row per version of each accepted feature's spec, and a PM's review of every line (Session 33).
SPECS = SpecStore()
# Written designs, one row per version (Session 23).
DESIGNS = DesignStore()
PROTOTYPES = PrototypeStore()  # the prototype builds, one per design version
# Project names and last-changed times (Session 24).
PROJECTS = ProjectStore()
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


class CreateProject(BaseModel):
    name: str = Field(description="What people call the project, up to 80 characters. The ID is made from it.")


@app.get("/projects")
def list_projects() -> list[ProjectInfo]:
    """Every project with its name, file count and last-changed time, the most recently changed first."""
    return PROJECTS.list()


@app.post("/projects", status_code=201)
def create_project(body: CreateProject) -> ProjectInfo:
    """Make an empty project. Its `id` (made from the name) is what every other route takes in the URL."""
    try:
        return PROJECTS.create(body.name)
    except ProjectNameError as exc:
        raise HTTPException(422, str(exc)) from exc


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
    # Keep the pairs, so the Inputs screen can show them on every visit and not only in this response.
    EVIDENCE.save_duplicates(project_id, file_index, [(d.id, d.duplicate_of, d.similarity) for d in duplicates])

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


def _file_entry(project_id: str, entry: dict, statuses: dict[int, dict], duplicates: dict[int, list[dict]]) -> dict:
    """One file as listed: the store's facts, how far its search index has got, and its near-duplicate pairs."""
    pairs = duplicates.get(entry["file_index"], [])
    return {**entry, **statuses.get(entry["file_index"], {"status": "indexing", "chunking": None, "error": None}),
            "duplicate_count": len(pairs), "duplicates": pairs}


@app.get("/projects/{project_id}/files")
def list_files(project_id: str) -> list[dict]:
    """Every file with its indexing state.

    status: "indexing" (building, or searchable and still being upgraded),
    "ready" (built with the configured chunking) or "failed" (see error; a file
    that failed its upgrade is still searchable with qa chunks, see chunking).

    `duplicates` lists the items of this file that matched an item already stored when it was uploaded
    (`id`, `duplicate_of`, `similarity`), most similar first, and `duplicate_count` is its length.
    A pair drops out if either item is later deleted.
    """
    statuses, duplicates = SEARCH.file_status(project_id), EVIDENCE.duplicates(project_id)
    return [_file_entry(project_id, f, statuses, duplicates) for f in EVIDENCE.files(project_id)]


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
    return {**_file_entry(project_id, entry, SEARCH.file_status(project_id), EVIDENCE.duplicates(project_id)),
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


class EvidenceDetail(BaseModel):
    """One evidence item as the side panel shows it: the item, where it came from, and its question if it is an answer."""

    evidence: Evidence
    where: str  # a plain-words place, e.g. "Ananya, 01_interview_ananya.txt, turn 14"
    file_index: int | None
    filename: str | None
    question: Evidence | None  # the turn before an answer, when someone else asked it (ADR 0030)


def _where(item: Evidence, filename: str | None) -> str:
    """Say where an item sits, from what the parser kept: speaker, file, sheet, heading, turn or row."""
    meta, parts = item.metadata, []
    if meta.get("speaker"):
        parts.append(meta["speaker"])
    parts.append(filename or meta.get("source") or item.source_type.value)
    if meta.get("sheet"):
        parts.append(f"sheet {meta['sheet']}")
    if meta.get("heading"):
        parts.append(f"under {meta['heading']!r}")
    for key in ("row", "line"):
        if meta.get(key):
            parts.append(f"{key} {meta[key]}")
    turn = re.match(r"^M\d+-T(\d+)$", item.id)
    if turn and item.source_type in (SourceType.transcript, SourceType.interview):
        parts.append(f"turn {int(turn.group(1))}")
    return ", ".join(parts)


@app.get("/projects/{project_id}/evidence/{evidence_id}")
def get_evidence_item(project_id: str, evidence_id: str) -> EvidenceDetail:
    """One evidence item, where it came from, and the question before it when it is an answer.

    The side panel behind every citation calls this. The question rule is `question_before`, the one the
    citation checker uses, so the panel shows what the checker saw.
    """
    by_id = {e.id: e for e in EVIDENCE.get(project_id, [])}
    item = by_id.get(evidence_id)
    if item is None:
        raise HTTPException(404, f"No evidence item {evidence_id!r} in project {project_id!r}")
    file_index = int(item.metadata["file_index"]) if str(item.metadata.get("file_index", "")).isdigit() else None
    names = {f["file_index"]: f["filename"] for f in EVIDENCE.files(project_id)}
    filename = names.get(file_index)
    return EvidenceDetail(evidence=item, where=_where(item, filename), file_index=file_index, filename=filename,
                          question=question_before(item, by_id))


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


class CritiqueView(BaseModel):
    """The critic's verdict on one problem, without the step-by-step trajectory (that stays in the database)."""

    outcome: str  # "verdict", or why there isn't one: "step_limit", "cost_cap", "error"
    decision: str | None  # keep, merge_with, split, downgrade_severity or drop
    reason: str | None
    evidence_removed: list[str]  # cited items the critic did not vouch for
    evidence_added: list[str]  # supporting items it found that the problem hadn't cited
    merge_target: int | None
    new_severity: str | None
    steps_used: int
    cost_usd: float
    error: str | None


class ProblemView(StoredProblem):
    """A stored problem and, once the critic has run, its verdict."""

    critique: CritiqueView | None = None


def _critique_view(c: Critique) -> CritiqueView:
    v = c.verdict
    return CritiqueView(
        outcome=c.outcome, decision=v.decision.value if v else None, reason=v.reason if v else None,
        evidence_removed=c.evidence_removed, evidence_added=c.evidence_added,
        merge_target=v.merge_target if v else None, new_severity=v.new_severity.value if v and v.new_severity else None,
        steps_used=c.steps_used, cost_usd=c.cost_usd, error=c.error)


def _problem_views(project_id: str) -> list[ProblemView]:
    verdicts = PROBLEMS.critiques(project_id)
    return [ProblemView(**p.model_dump(), critique=_critique_view(verdicts[p.id]) if p.id in verdicts else None)
            for p in PROBLEMS.get(project_id)]


@app.get("/projects/{project_id}/problems")
def list_problems(project_id: str) -> list[ProblemView]:
    """The problems from the last synthesize, each with the ID that POST /features takes.

    `critique` is the critic's saved verdict, or null if the critic hasn't reviewed that problem yet
    (run POST .../problems/critique, or define the problem: define reviews it first).
    """
    return _problem_views(project_id)


@app.post("/projects/{project_id}/problems/critique")
async def critique_stored_problems(project_id: str) -> list[ProblemView]:
    """Run the critic on every problem in the current list and save its verdicts.

    Unlike POST /critique, this needs no body: it reads the stored list, so a verdict belongs to a problem
    ID (PR-3) and is still there after a restart. Define reuses a saved verdict instead of paying for it again.
    It calls the deep model several times per problem, so it takes a minute or two and costs cents to dollars.
    """
    stored = PROBLEMS.get(project_id)
    if not stored:
        raise HTTPException(409, "No problems yet for this project. POST /projects/{id}/synthesize first.")
    evidence = EVIDENCE.get(project_id) or []

    def search(query: str, k: int):
        return SEARCH.search(project_id, query, k)

    critiques = await asyncio.to_thread(critique_problems, [p.problem for p in stored], evidence, search)
    # critique_problems numbers problems 1..n in list order, and PR-n is the same order.
    PROBLEMS.save_critiques(project_id, {f"PR-{c.problem_number}": c for c in critiques})
    return _problem_views(project_id)


class SelectionRequest(BaseModel):
    problem_ids: list[str] = Field(description="IDs from GET /problems, e.g. ['PR-1', 'PR-4']. An empty list clears the selection.")
    # There are no logins yet, so this is whatever the caller says, like `changed_by` on a feature edit.
    changed_by: str = Field(default="api", min_length=1, max_length=80)


@app.get("/projects/{project_id}/selection")
def get_selection(project_id: str) -> Selection:
    """The problems ticked for features, in list order. Empty after a new synthesize run (PR-1 means a different problem then)."""
    return PROBLEMS.selection(project_id)


@app.put("/projects/{project_id}/selection")
def put_selection(project_id: str, body: SelectionRequest) -> Selection:
    """Save which problems are ticked. Refuses with 422 an ID the current list doesn't have.

    Each real change is a row in the selection history, and the decisions log shows the latest run of changes as one
    `problems_selected` event (GET .../decisions). A model is never shown it: a selection isn't a rule to keep to.
    """
    try:
        return PROBLEMS.set_selection(project_id, body.problem_ids, body.changed_by)
    except UnknownSelectionError as exc:
        raise HTTPException(422, str(exc)) from exc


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

    Refuses with 409 if no feature is accepted: accept at least one first (PATCH .../features/{id}). Also refuses with 409,
    naming each feature, until every accepted feature has an accepted spec (POST .../features/{id}/spec, then review and accept it).
    The PRD's Functional specification is copied from those specs by code. The model writes the sections around the features, code copies the features into scope unchanged,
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
        record = await asyncio.to_thread(write_and_save, PROBLEMS, FEATURES, PRDS, project_id, evidence, SPECS)
    except (NoAcceptedFeaturesError, SpecsNotReadyError) as exc:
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


# The checker's step-by-step trajectories are long and a reader doesn't need them.
_NO_SPEC_TRAJECTORY = {"citations": {"batches": {"__all__": {"steps"}}}}


def _spec_json(record: SpecRecord) -> dict:
    return {**record.model_dump(mode="json", exclude=_NO_SPEC_TRAJECTORY), "versions": [
        {**v, "created_at": v["created_at"].isoformat()} for v in SPECS.versions(record.project_id, record.feature_id)]}


@app.post("/projects/{project_id}/features/{feature_id}/spec")
async def write_feature_spec(project_id: str, feature_id: str) -> dict:
    """Write the spec of one ACCEPTED feature: how it behaves, in six sections, as a team could build from it.

    Every line says what it rests on: `evidence` (it cites items, and the citation checker read it), `feature` (it restates
    the accepted feature) or `proposed` (the writer's own design choice, which a person must confirm, edit or reject).
    A proposal's `weight` says how it is reviewed: a `decision`, a `question` or a `check` one by one, a `default` a section at a time.
    Refuses with 409 if the feature isn't accepted. It takes a minute or two. Every run is saved as a new version of this feature's
    spec. What you decided about earlier versions is shown to the writer. Review it with POST .../spec/{version}/review.
    """
    evidence = EVIDENCE.get(project_id)
    if not evidence:
        raise HTTPException(404, "No evidence for this project. Upload a file first.")
    try:
        record = await asyncio.to_thread(specify_and_save, PROBLEMS, FEATURES, SPECS, project_id, feature_id, evidence)
    except FeatureNotFoundError as exc:
        raise HTTPException(404, f"No feature {feature_id!r} in project {project_id!r}") from exc
    except FeatureNotAcceptedError as exc:
        raise HTTPException(409, str(exc)) from exc
    except StructuredOutputError as exc:
        raise HTTPException(502, f"The model didn't return a valid spec: {exc}") from exc
    return _spec_json(record)


@app.get("/projects/{project_id}/specs")
def list_project_specs(project_id: str) -> list[SpecSummary]:
    """The newest spec of every feature that has one: its version, how many proposals are reviewed and how many still wait, by weight."""
    return SPECS.summaries(project_id)


@app.get("/projects/{project_id}/features/{feature_id}/spec")
def get_feature_spec(project_id: str, feature_id: str, version: int | None = Query(default=None)) -> dict:
    """One feature's spec, the newest version unless `version` is given: every line with its basis, weight and review, the
    checks, the rendered `markdown` and `versions` (every version of this feature's spec)."""
    try:
        record = SPECS.get(project_id, feature_id, version) if version is not None else SPECS.latest(project_id, feature_id)
    except SpecNotFoundError as exc:
        raise HTTPException(404, f"No spec for feature {feature_id!r} yet. POST /projects/{project_id}/features/{feature_id}/spec first.") from exc
    return _spec_json(record)


class ReviewLineRequest(BaseModel):
    ref: str = Field(description="The line, as `lines[].ref` gives it, e.g. 'solution_details.business_rules.2'")
    action: str = Field(description="confirm, edit or reject")
    text: str | None = Field(default=None, description="The PM's own words. Required with edit, refused otherwise")
    reason: str | None = Field(default=None, description="One line. Optional with reject, refused otherwise")
    # There are no logins yet, so this is whatever the caller says, like `changed_by` on a feature edit.
    reviewed_by: str = Field(default="api", min_length=1, max_length=80)


@app.post("/projects/{project_id}/features/{feature_id}/spec/{version}/review")
def review_spec_line(project_id: str, feature_id: str, version: int, body: ReviewLineRequest) -> dict:
    """Confirm, edit or reject ONE proposed line. Evidence and feature lines need no review and are refused.

    Each review is saved with who and when, and goes in the decisions log. A line can be reviewed again until the version is accepted.
    """
    try:
        record = SPECS.review(project_id, feature_id, version, body.ref, body.action, text=body.text, reason=body.reason, by=body.reviewed_by)
    except SpecNotFoundError as exc:
        raise HTTPException(404, f"No spec version {version} for feature {feature_id!r} in project {project_id!r}.") from exc
    except SpecReviewError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _spec_json(record)


class AcceptDefaultsRequest(BaseModel):
    section: str = Field(description="One of problem_statement, scope, solution_overview, solution_details, evals, open_items")
    reviewed_by: str = Field(default="api", min_length=1, max_length=80)


@app.post("/projects/{project_id}/features/{feature_id}/spec/{version}/accept-defaults")
def accept_spec_defaults(project_id: str, feature_id: str, version: int, body: AcceptDefaultsRequest) -> dict:
    """Confirm every unreviewed DEFAULT in one section. Decisions, questions and checks are never touched, and there is no
    call for every section at once: a section is the unit."""
    try:
        record = SPECS.accept_defaults(project_id, feature_id, version, body.section, body.reviewed_by)
    except SpecNotFoundError as exc:
        raise HTTPException(404, f"No spec version {version} for feature {feature_id!r} in project {project_id!r}.") from exc
    except SpecReviewError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _spec_json(record)


class AcceptSpecRequest(BaseModel):
    accepted_by: str = Field(default="api", min_length=1, max_length=80)


@app.post("/projects/{project_id}/features/{feature_id}/spec/{version}/accept")
def accept_feature_spec(project_id: str, feature_id: str, version: int, body: AcceptSpecRequest | None = None) -> dict:
    """Accept one saved spec version, as the PM's sign-off. It goes in the decisions log, and the PRD is built from it.

    Refuses with 409, and says which, if a proposal is still unreviewed, a code check failed or an evidence line was never read.
    Accepting an already accepted version changes nothing.
    """
    try:
        record = SPECS.accept(project_id, feature_id, version, (body or AcceptSpecRequest()).accepted_by)
    except SpecNotFoundError as exc:
        raise HTTPException(404, f"No spec version {version} for feature {feature_id!r} in project {project_id!r}.") from exc
    except SpecNotAcceptableError as exc:
        raise HTTPException(409, str(exc)) from exc
    return _spec_json(record)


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


def _prototype_json(record: PrototypeRecord) -> dict:
    """The job and, once it has stopped, its report. `url` serves the built files, and only exists if the build check passed (also for needs_review). `vision` is the vision check's flags if it was run on this build (advice, never part of `status`)."""
    url = f"/projects/{record.project_id}/prototype/files/" if record.report and record.report.build_passed and record.status in ("ready", "needs_review") else None
    vision = read_vision(record.project_id, record.design_version) if record.report else None  # advice only: it is not part of `status`
    return {**record.model_dump(mode="json"), "url": url, "vision": vision.model_dump(mode="json") if vision else None}


@app.post("/projects/{project_id}/prototype", status_code=202)
def start_project_prototype(project_id: str, background: BackgroundTasks) -> dict:
    """Start building the clickable prototype from the latest ACCEPTED design, and return the job at once.

    The build runs in the background and takes several minutes: an agent in the Claude Agent SDK harness writes a
    Vite + React + Tailwind app, runs the build, reads the errors and fixes them (ADR 0038). Poll
    GET /projects/{id}/prototype until `status` is not running. It ends `ready` (the build passes, every code check passes and
    the click-through has 0 dead links), `needs_review` (the report lists what is still wrong) or `failed` (the job crashed). After
    the agent stops, the checks and a click-through run, and the same agent is resumed with each failure, up to two repair rounds
    (ADR 0041). Building again replaces the earlier build of the same design version. Refuses with 409 if no design is accepted (POST .../design/{version}/accept first) or a build is
    already running.
    """
    try:
        job = start_build(DESIGNS, PROTOTYPES, project_id)
    except UnsafeProjectIdError as exc:
        raise HTTPException(400, str(exc)) from exc
    except (NoAcceptedDesignError, BuildRunningError) as exc:
        raise HTTPException(409, str(exc)) from exc
    background.add_task(run_build, DESIGNS, PRDS, PROTOTYPES, project_id, job.design_version)
    return _prototype_json(job)


@app.get("/projects/{project_id}/prototype")
def get_project_prototype(project_id: str) -> dict:
    """The newest prototype build: `status` (running, ready, needs_review or failed), the report (code checks, the click-through,
    every repair round with its failures before and after, cost, turns, the tool calls the guard refused, and what is still
    wrong), and `url`, which serves the built files once the build check passed."""
    try:
        return _prototype_json(PROTOTYPES.latest(project_id))
    except PrototypeNotFoundError as exc:
        raise HTTPException(404, f"No prototype for project {project_id!r} yet. POST /projects/{project_id}/prototype first.") from exc


# What the browser may do with a prototype's files. A prototype never calls out, so the page may not either, even if a build slipped a call in.
# `Access-Control-Allow-Origin: *` is for the Prototype tab's sandboxed iframe: its page has no origin, and a browser only runs
# a module script (Vite's output) for such a page if the file's answer allows it. The files hold nothing private.
_PROTOTYPE_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; form-action 'none'",
    "X-Content-Type-Options": "nosniff",
    "Access-Control-Allow-Origin": "*",
}


@app.get("/projects/{project_id}/prototype/trace")
def get_project_prototype_trace(project_id: str, story: list[str] = Query(default=[]), ac: list[str] = Query(default=[])) -> Trace:
    """What stands behind a tagged element of the built prototype: the story, the acceptance criterion and the evidence.

    Pass the element's `data-story` and `data-ac` values as `story=FT-1.S1&ac=FT-1.AC2` (repeat a parameter for more than one).
    It answers from the design version the prototype was built from. An ID that design doesn't have is listed in `unknown`.
    The evidence is what the PRD saved on each story (a criterion has none of its own, and `evidence_note` says so).
    """
    built = PROTOTYPES.latest_built(project_id)
    if built is None:
        raise HTTPException(404, f"No built prototype for project {project_id!r}. POST /projects/{project_id}/prototype first.")
    if len(story) + len(ac) > 50:
        raise HTTPException(400, "At most 50 IDs in one request.")
    design = DESIGNS.get(project_id, built.design_version)
    return build_trace(design, PRDS.get(project_id, design.prd_version).prd.scope, story, ac)


@app.get("/projects/{project_id}/prototype/files/{file_path:path}")
def get_project_prototype_file(project_id: str, file_path: str = "") -> Response:
    """A file of the built prototype (index.html by default). Only files inside the build's dist/ folder are served.

    index.html gets one extra script (traceability.py) that reports clicks on tagged elements to the page around the iframe.
    """
    built = PROTOTYPES.latest_built(project_id)
    if built is None:
        raise HTTPException(404, f"No built prototype for project {project_id!r}. POST /projects/{project_id}/prototype first.")
    if file_path == TRACER_NAME:
        return Response(TRACER_JS, media_type="text/javascript", headers=_PROTOTYPE_HEADERS)
    dist = (prototype_dir(project_id, built.design_version) / "dist").resolve()
    target = (dist / (file_path or "index.html")).resolve()
    if not target.is_relative_to(dist) or not target.is_file():
        raise HTTPException(404, "No such file in the prototype.")
    if target == dist / "index.html":
        return Response(with_tracer(target.read_text(encoding="utf-8")), media_type="text/html", headers=_PROTOTYPE_HEADERS)
    return FileResponse(target, headers=_PROTOTYPE_HEADERS)


class AcceptDesignRequest(BaseModel):
    accepted_by: str = Field(default="api", min_length=1, max_length=80)


@app.post("/projects/{project_id}/design/{version}/accept")
def accept_project_design(project_id: str, version: int, body: AcceptDesignRequest | None = None) -> dict:
    """Accept one saved design version, as the PM's sign-off. It goes in the project's decisions log (ADR 0039).

    Refuses with 409, and says which, if the version has a failed code check or a criterion the design critic flagged
    (or never read). Write the design again for a new version in that case. Accepting an already accepted version
    changes nothing. The prototype builder starts only from an accepted design.
    """
    try:
        record = DESIGNS.accept(project_id, version, (body or AcceptDesignRequest()).accepted_by)
    except DesignNotFoundError as exc:
        raise HTTPException(404, f"No design version {version} for project {project_id!r}. GET /projects/{project_id}/design lists them.") from exc
    except DesignNotAcceptableError as exc:
        raise HTTPException(409, str(exc)) from exc
    return _design_json(record)


@app.get("/projects/{project_id}/decisions")
def list_project_decisions(project_id: str) -> list[Decision]:
    """The project's decisions log, oldest first: every feature rejection with its reason, every hand edit, every accepted PRD, and which problems were selected.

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
