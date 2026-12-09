"""Saved prototype builds and the job that makes one. Session 26, ADR 0038.

    accepted design ──► start (a row says "running", the caller gets the job back at once)
                              │
                 background thread: agents/prototype_builder.py (minutes, a few dollars)
                              │
                       row says "ready", "needs_review" or "failed", with the check report and every repair round

A build takes minutes, so the API route starts it and returns. A client asks again (GET) until the status
isn't "running". Why a row in the database and not a variable in memory: the answer must survive a restart, and
a restart must not leave a build "running" for ever. A row that says "running" with no live job behind it
is reported as failed ("interrupted").

The status is the gate (ADR 0041): "ready" only if the build passes, every code check passes and the click-through has 0 dead
links. Any other finished build is "needs_review", with what is still wrong listed in the report. "failed" is for a job that
crashed before it had a report. An old row that says "built" (Sessions 26 and 27, never click-tested) reads as "needs_review".

The prototype needs an ACCEPTED design (`NoAcceptedDesignError`): a PM's sign-off moves each stage on, as before.
"""

import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal

from pydantic import BaseModel
from sqlalchemy import select

from app.agents.prototype_builder import BuildReport, build_prototype
from app.agents.remote_builder import remote_build_prototype
from app.config import settings
from app.db import Database, PrototypeBuildRow, as_utc, database as default_database, touch_project, utcnow
from app.designs import DesignStore
from app.prds import PrdStore

Status = Literal["running", "ready", "needs_review", "failed"]
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")


class NoAcceptedDesignError(ValueError):
    """The project has no accepted design to build from (the API answers 409)."""


class BuildRunningError(ValueError):
    """A build for this design is already running (the API answers 409)."""


class PrototypeNotFoundError(KeyError):
    """The project has no prototype build yet."""


class UnsafeProjectIdError(ValueError):
    """The project ID can't be a folder name (the API answers 400). It could climb out of `prototypes/`."""


def prototype_dir(project_id: str, design_version: int) -> Path:
    """`prototypes/{project_id}/design-v{n}/`. The ID comes from a URL, so it is checked before it becomes a path."""
    if not SAFE_ID.match(project_id) or ".." in project_id:
        raise UnsafeProjectIdError(f"{project_id!r} can't be used as a folder name. Use letters, digits, '-', '_' and '.', starting with a letter or digit.")
    return Path(settings.prototypes_dir) / project_id / f"design-v{design_version}"


class VisionFlag(BaseModel):
    screen: str
    screen_name: str = ""
    state: str
    kind: str  # component, state, or call (the model gave no valid answer for the picture)
    name: str
    reason: str
    explained_by_state: bool = False


class VisionReport(BaseModel):
    """What the vision check (evals/run_vision_evals.py, ADR 0040 and 0042) saved for a build: flags only, unexplained first.

    It is ADVICE. The gate (`BuildReport.status`) never reads it: a model looking at a picture can be wrong in either direction,
    and the PM rules on each flag. It is saved as `vision.json` in the build's folder, so a rebuild (which replaces the folder) drops it.
    """

    prompt: str = ""
    model: str = ""
    timestamp: str = ""
    summary: dict = {}
    flags: list[VisionFlag] = []


def read_vision(project_id: str, design_version: int) -> VisionReport | None:
    """The saved vision check of a build, or None if there isn't one (or the file isn't a vision report)."""
    try:
        path = prototype_dir(project_id, design_version) / "vision.json"
        return VisionReport.model_validate_json(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError, UnsafeProjectIdError):
        return None


class PrototypeRecord(BaseModel):
    project_id: str
    design_version: int
    status: Status
    started_at: datetime
    finished_at: datetime | None = None
    error: str | None = None
    report: BuildReport | None = None


class PrototypeStore:
    # Builds that are running in THIS process. A "running" row that isn't in here was cut off by a restart.
    _active: set[tuple[str, str, int]] = set()
    _lock = threading.Lock()

    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    def _key(self, project_id: str, version: int) -> tuple[str, str, int]:
        return (self.db.url, project_id, version)

    def _record(self, row: PrototypeBuildRow) -> PrototypeRecord:
        status, error = row.status, row.error
        report = BuildReport.model_validate(row.report) if row.report else None
        if status == "built":  # saved before the gate existed: it was never click-tested, so it is not "ready"
            status = report.status if report else "needs_review"
        if status == "running" and self._key(row.project_id, row.design_version) not in self._active:
            status, error = "failed", "The build was interrupted (the server restarted while it was running). Start it again."
        return PrototypeRecord(
            project_id=row.project_id, design_version=row.design_version, status=status, started_at=as_utc(row.started_at),
            finished_at=as_utc(row.finished_at) if row.finished_at else None, error=error,
            report=report)

    def start(self, project_id: str, design_version: int) -> PrototypeRecord:
        """Say "running". Replaces any earlier build of this design version. Raises BuildRunningError if one is running."""
        key = self._key(project_id, design_version)
        with self._lock:
            if key in self._active:
                raise BuildRunningError(f"A prototype build for design version {design_version} is already running.")
            self._active.add(key)
        try:
            with self.db.begin() as s:
                row = s.get(PrototypeBuildRow, (project_id, design_version))
                if row is None:
                    row = PrototypeBuildRow(project_id=project_id, design_version=design_version, status="running")
                    s.add(row)
                row.status, row.started_at, row.finished_at, row.report, row.error = "running", utcnow(), None, None, None
                touch_project(s, project_id)
                s.flush()
                return self._record(row)
        except Exception:
            with self._lock:
                self._active.discard(key)
            raise

    def finish(self, project_id: str, design_version: int, report: BuildReport) -> PrototypeRecord:
        with self.db.begin() as s:
            row = s.get(PrototypeBuildRow, (project_id, design_version))
            row.status = report.status  # the gate: ready or needs_review
            row.finished_at, row.report = utcnow(), report.model_dump(mode="json")
            row.error = report.error if not report.build_passed else None
            touch_project(s, project_id)
        with self._lock:
            self._active.discard(self._key(project_id, design_version))
        return self.get(project_id, design_version)

    def fail(self, project_id: str, design_version: int, error: str) -> PrototypeRecord:
        with self.db.begin() as s:
            row = s.get(PrototypeBuildRow, (project_id, design_version))
            row.status, row.finished_at, row.error = "failed", utcnow(), error[:2000]
        with self._lock:
            self._active.discard(self._key(project_id, design_version))
        return self.get(project_id, design_version)

    def get(self, project_id: str, design_version: int) -> PrototypeRecord:
        with self.db.begin() as s:
            row = s.get(PrototypeBuildRow, (project_id, design_version))
            if row is None:
                raise PrototypeNotFoundError(f"{project_id} design version {design_version}")
            return self._record(row)

    def latest(self, project_id: str) -> PrototypeRecord:
        """The build of the newest design version that has one."""
        with self.db.begin() as s:
            row = s.scalar(select(PrototypeBuildRow).where(PrototypeBuildRow.project_id == project_id)
                           .order_by(PrototypeBuildRow.design_version.desc()).limit(1))
            if row is None:
                raise PrototypeNotFoundError(project_id)
            return self._record(row)

    def latest_built(self, project_id: str) -> PrototypeRecord | None:
        """The newest build whose build check passed, ready or needs_review: what the file route serves. A prototype that needs review
        is still shown, with its failures listed beside it."""
        with self.db.begin() as s:
            rows = s.scalars(select(PrototypeBuildRow).where(PrototypeBuildRow.project_id == project_id, PrototypeBuildRow.status.in_(["ready", "needs_review", "built"]))
                             .order_by(PrototypeBuildRow.design_version.desc())).all()
            for row in rows:
                record = self._record(row)
                if record.report and record.report.build_passed:
                    return record
            return None


Builder = Callable[..., BuildReport]


def start_build(designs: DesignStore, prototypes: PrototypeStore, project_id: str) -> PrototypeRecord:
    """Check the gate and say "running". The route calls `run_build` next, in the background.

    Raises UnsafeProjectIdError, NoAcceptedDesignError, BuildRunningError.
    """
    prototype_dir(project_id, 0)  # checks the ID before anything is saved
    accepted = designs.latest_accepted(project_id)
    if accepted is None:
        raise NoAcceptedDesignError(
            f"Project {project_id!r} has no accepted design. Write one (POST /projects/{project_id}/design), "
            f"then accept a version (POST /projects/{project_id}/design/{{version}}/accept).")
    return prototypes.start(project_id, accepted.version)


def run_build(designs: DesignStore, prds: PrdStore, prototypes: PrototypeStore, project_id: str, design_version: int,
              build: Builder | None = None) -> None:
    """The job itself: blocking, minutes long. Never raises: whatever goes wrong is saved on the row."""
    # With SPECWRIGHT_BUILDER_URL set, the build runs in the builder container, not here (ADR 0044).
    build = build or (remote_build_prototype if settings.builder_url else build_prototype)
    try:
        design = designs.get(project_id, design_version)
        scope = prds.get(project_id, design.prd_version).prd.scope
        report = build(design.spec, scope, prototype_dir(project_id, design_version), project_id=project_id, design_version=design_version)
        prototypes.finish(project_id, design_version, report)
    except Exception as exc:  # no API key, the folder, a crash: the row says so instead of staying "running"
        prototypes.fail(project_id, design_version, f"{type(exc).__name__}: {exc}")


def run_in_thread(designs: DesignStore, prds: PrdStore, prototypes: PrototypeStore, project_id: str, design_version: int) -> threading.Thread:
    """For callers with no request to hang the job on (the MCP server)."""
    thread = threading.Thread(target=run_build, args=(designs, prds, prototypes, project_id, design_version), daemon=True)
    thread.start()
    return thread
