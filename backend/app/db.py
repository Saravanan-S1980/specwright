"""The database: how we connect, and the tables. Session 20, ADR 0026.

SQLAlchemy sits between our code and the database. We describe tables as Python classes and
SQLAlchemy writes the SQL for whichever database the URL names. SQLite today (one file, no
server). Postgres later is a different URL in `SPECWRIGHT_DATABASE_URL`, nothing else.

To stay portable the tables use only plain types: strings, integers, booleans, text, bytes and
JSON. Pydantic models (a Problem, a Feature) are stored as JSON documents. Columns exist only for
what we filter or join on (IDs, status, stale flag, file number).

Each store call opens its own short transaction (`database.begin()`) and closes it. Nothing holds
a connection between calls, so the API's worker threads and the background indexer don't fight over one.
"""

import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from sqlalchemy import (
    JSON, Boolean, DateTime, Float, ForeignKeyConstraint, Integer, LargeBinary, String, Text, create_engine, event,
)
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(moment: datetime) -> datetime:
    """SQLite drops the time zone when it stores a datetime. Everything we store is UTC, so put it back."""
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    pass


class ProjectRow(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    # Highest file number ever handed out. It only goes up, so a number is never reused,
    # even after the file that had it is deleted.
    last_file_index: Mapped[int] = mapped_column(Integer, default=0)


class ProjectInfoRow(Base):
    """A project's display name and when it last changed. A separate table, not new columns on `projects`,
    so an existing database gets it from create_all without a migration (ADR 0026 has none), like
    `prd_acceptances`. A project with no row here is shown under its ID."""

    __tablename__ = "project_info"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AppStateRow(Base):
    """Small facts the app remembers between runs, as key and value. Today: which project the MCP server is working on
    (Session 37, ADR 0051). It lives in the database, so it sits in the data folder with everything else, and a new
    database file gets the table from create_all without a migration."""

    __tablename__ = "app_state"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[str] = mapped_column(String)


def touch_project(session: Session, project_id: str) -> None:
    """Say "this project just changed". Stores call it inside the transaction that made the change.

    It makes the row if the project has none (a project made by uploading, not by POST /projects),
    named after its ID.
    """
    info = session.get(ProjectInfoRow, project_id)
    if info is None:
        session.add(ProjectInfoRow(project_id=project_id, name=project_id, created_at=utcnow(), updated_at=utcnow()))
    else:
        info.updated_at = utcnow()


class FileRow(Base):
    __tablename__ = "files"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    file_index: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String)
    source_type: Mapped[str] = mapped_column(String)
    sha256: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # The uploaded bytes, so a wrong detected type can be fixed and the file parsed again.
    # Cleared when the file is deleted.
    raw: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    # "active", or "deleted". A deleted file keeps its row, so its number stays used.
    # (The search index's own "indexing / ready / failed" state is live, not saved: ADR 0026.)
    status: Mapped[str] = mapped_column(String, default="active")


class DuplicatePairRow(Base):
    """One near-duplicate found at upload: a new item and the existing item it matches best.

    No foreign key to `files`: re-typing a file changes its evidence IDs, so its pairs are deleted
    with the old IDs and aren't recomputed (the check needs the search index, which runs at upload).
    """

    __tablename__ = "duplicate_pairs"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(String, index=True)
    file_index: Mapped[int] = mapped_column(Integer)
    new_id: Mapped[str] = mapped_column(String)  # the item in the uploaded file
    existing_id: Mapped[str] = mapped_column(String)  # the item already stored that it matches
    similarity: Mapped[float] = mapped_column(Float)


class EvidenceRow(Base):
    __tablename__ = "evidence"
    __table_args__ = (
        ForeignKeyConstraint(["project_id", "file_index"], ["files.project_id", "files.file_index"]),
    )

    # The ID is the one the parser made ("T-0042", "M01-T014"). It is stored, never regenerated,
    # so a citation written today still points at the same item after a restart.
    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    file_index: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)  # order inside the file
    source_type: Mapped[str] = mapped_column(String)
    text: Mapped[str] = mapped_column(Text)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)


class ProblemListRow(Base):
    """One row per synthesize run, even one that found nothing. Without it an empty run would leave no trace."""

    __tablename__ = "problem_lists"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    list_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ProblemRow(Base):
    __tablename__ = "problems"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    # Each synthesize run is a new list (1, 2, 3, ...), and its problems are numbered PR-1... again.
    # Old lists stay, so a saved feature can still say which list its PR-n came from.
    list_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    id: Mapped[str] = mapped_column(String, primary_key=True)  # "PR-3"
    position: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSON)  # a Problem
    stale: Mapped[bool] = mapped_column(Boolean, default=False)
    stale_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class CritiqueRow(Base):
    __tablename__ = "critiques"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    list_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    problem_id: Mapped[str] = mapped_column(String, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)  # a Critique: the verdict and the whole trajectory


class ProblemSelectionRow(Base):
    """Each time a person changed which problems are ticked for features. The newest row (for the newest problem
    list) is the current selection. Older rows are the history, and the decisions log reads them (decisions.py)."""

    __tablename__ = "problem_selections"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(String, index=True)
    # The problem list the IDs belong to. A new synthesize run starts PR-1 again, so an old selection means nothing there.
    list_version: Mapped[int] = mapped_column(Integer)
    problem_ids: Mapped[list] = mapped_column(JSON)
    changed_by: Mapped[str] = mapped_column(String)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FeatureRow(Base):
    __tablename__ = "features"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    id: Mapped[str] = mapped_column(String, primary_key=True)  # "FT-3", or "FT-3-r2" from the second synthesize run
    list_version: Mapped[int] = mapped_column(Integer)
    # These four columns are the truth for review state. `data` holds the rest of the Feature.
    status: Mapped[str] = mapped_column(String, default="draft")
    reject_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    stale: Mapped[bool] = mapped_column(Boolean, default=False)
    stale_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict] = mapped_column(JSON)  # a Feature
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FeatureHistoryRow(Base):
    """One row per field that changed: who changed it, when, and the value before and after."""

    __tablename__ = "feature_history"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(String, index=True)
    feature_id: Mapped[str] = mapped_column(String, index=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    changed_by: Mapped[str] = mapped_column(String)
    field: Mapped[str] = mapped_column(String)
    old_value: Mapped[object] = mapped_column(JSON(none_as_null=True), nullable=True)
    new_value: Mapped[object] = mapped_column(JSON(none_as_null=True), nullable=True)


class PrdRow(Base):
    """One row per PRD written. Writing again makes version 2, 3, ...: old ones stay, so a PM can compare."""

    __tablename__ = "prds"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    data: Mapped[dict] = mapped_column(JSON)  # a Prd
    markdown: Mapped[str] = mapped_column(Text)  # the rendered file, saved so it is exactly what was shown then
    code_checks: Mapped[list] = mapped_column(JSON)  # list of CheckResult
    citations: Mapped[dict] = mapped_column(JSON)  # a CitationReport, trajectories included
    # The accepted feature IDs it was written from. A column, so "which PRDs used FT-3?" needs no JSON parsing.
    feature_ids: Mapped[list] = mapped_column(JSON)


class PrdAcceptanceRow(Base):
    """A PM accepted this PRD version. A separate table, not a column on `prds`, so an existing
    database gets it from create_all without a migration (ADR 0026 has none). No row means not accepted."""

    __tablename__ = "prd_acceptances"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    accepted_by: Mapped[str] = mapped_column(String)


class SpecRow(Base):
    """One row per spec written for a feature. Writing again makes version 2, 3, ...: old ones stay, like PRD versions (Session 33, ADR 0047)."""

    __tablename__ = "specs"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    feature_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    data: Mapped[dict] = mapped_column(JSON)  # a FeatureSpec, as the citation checker left it (unsupported lines already demoted)
    code_checks: Mapped[list] = mapped_column(JSON)  # list of CheckResult
    citations: Mapped[dict] = mapped_column(JSON)  # a CitationReport, trajectories included


class SpecReviewRow(Base):
    """One review of one line of a saved spec. Append only: the newest row for a line is its state, older rows are the history.

    A separate table, so the spec itself is never edited: what the writer wrote and what the PM decided stay apart.
    """

    __tablename__ = "spec_reviews"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(String, index=True)
    feature_id: Mapped[str] = mapped_column(String, index=True)
    version: Mapped[int] = mapped_column(Integer)
    ref: Mapped[str] = mapped_column(String)  # where the line sits in the spec: "solution_details.business_rules.2"
    action: Mapped[str] = mapped_column(String)  # confirmed, edited or rejected
    text: Mapped[str | None] = mapped_column(Text, nullable=True)  # the PM's words, for an edit
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)  # one line, for a rejection (optional)
    # What the PM was looking at, copied here so the decisions log can say it without reading the spec (decisions.py
    # reads only the database, and the spec classes import it): the line's section, its weight and its words as written.
    section: Mapped[str] = mapped_column(String)
    weight: Mapped[str] = mapped_column(String)  # decision, default, question or check
    line_text: Mapped[str] = mapped_column(Text)
    bulk: Mapped[bool] = mapped_column(Boolean, default=False)  # True when a section's defaults were accepted together
    reviewed_by: Mapped[str] = mapped_column(String)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SpecAcceptanceRow(Base):
    """A PM accepted this spec version. Like `prd_acceptances`: a separate table, so an existing database gets it
    from create_all without a migration. No row means not accepted."""

    __tablename__ = "spec_acceptances"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    feature_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    accepted_by: Mapped[str] = mapped_column(String)


class DesignRow(Base):
    """One row per design written. Writing again makes version 2, 3, ...: old ones stay, like PRD versions."""

    __tablename__ = "designs"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # The accepted PRD version it was designed from. A column, so "which designs came from PRD 2?" needs no JSON parsing.
    prd_version: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSON)  # a DesignSpec
    markdown: Mapped[str] = mapped_column(Text)  # the rendered file with the Mermaid flows, saved as it was shown then
    code_checks: Mapped[list] = mapped_column(JSON)  # list of CheckResult
    review: Mapped[dict] = mapped_column(JSON)  # a DesignReport, trajectories included


class DesignAcceptanceRow(Base):
    """A PM accepted this design version (Session 26, ADR 0039). Like `prd_acceptances`: a separate table, so an
    existing database gets it from create_all without a migration. No row means not accepted."""

    __tablename__ = "design_acceptances"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    accepted_by: Mapped[str] = mapped_column(String)


class PrototypeBuildRow(Base):
    """One prototype build per design version (Session 26). Building again replaces the row, like its folder."""

    __tablename__ = "prototype_builds"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    design_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String)  # running, ready, needs_review (the gate, ADR 0041) or failed. Old rows say built.
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    report: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # a BuildReport, once the agent stopped
    error: Mapped[str | None] = mapped_column(Text, nullable=True)  # why the job itself failed (no key, a crash)


# ---- connecting ----------------------------------------------------------------------

def make_engine(url: str) -> Engine:
    """Connect, and create any table that doesn't exist yet. (No migrations: ADR 0026 says when that changes.)"""
    kwargs: dict = {}
    sqlite = url.startswith("sqlite")
    if sqlite:
        path = make_url(url).database
        if path and path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        # Our API runs requests on worker threads, and SQLite refuses a connection used from a
        # thread other than the one that made it unless told it's fine. "timeout" makes a writer
        # wait (up to 30 s) for another writer instead of failing at once.
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    engine = create_engine(url, **kwargs)
    if sqlite:
        @event.listens_for(engine, "connect")
        def _pragmas(dbapi_connection, _record):
            # None means "don't start transactions for me": the "begin" listener below does it, with a stronger lock.
            dbapi_connection.isolation_level = None
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")  # SQLite ignores foreign keys unless asked
            _switch_to_wal(cursor)  # readers don't block the writer, and the reverse
            cursor.execute("PRAGMA busy_timeout=30000")  # a second writer waits up to 30 s for its turn (same as "timeout" above)
            cursor.close()

        @event.listens_for(engine, "begin")
        def _take_the_write_lock_first(connection):
            # Why IMMEDIATE? A normal SQLite transaction starts as a reader and asks for the write lock at its first write.
            # Our stores read first ("is this project ID free?") and write second. If another process wrote in between,
            # SQLite refuses the upgrade at once ("database is locked"), and the busy timeout doesn't apply. BEGIN IMMEDIATE
            # asks for the write lock up front, so a second process waits its turn and then reads what the first one wrote.
            # Transactions here last milliseconds, so waiting costs little. Two processes share one data folder (ADR 0051).
            connection.exec_driver_sql("BEGIN IMMEDIATE")
    _create_tables(engine)
    return engine


def _switch_to_wal(cursor) -> None:
    """Turn on WAL mode, trying again for a few seconds if another process has the file busy.

    Switching the journal mode needs the file to itself for a moment, and SQLite refuses at once, without using the busy
    timeout, if another process is in the middle of a write. The mode is saved in the file, so this only happens for the
    first connection ever, or when two processes first meet an old file together.
    """
    deadline = time.monotonic() + 10
    while True:
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.05)


def _create_tables(engine: Engine) -> None:
    """Make the tables that are missing. Safe when two processes start on a new file at the same moment.

    create_all looks for each table and then creates it, as two steps. If the API and the extension both start on an empty
    data folder, each can look, see nothing, and then one of them hits "table already exists". The tables are there by then,
    so asking again finds nothing left to make.
    """
    for attempt in range(5):
        try:
            Base.metadata.create_all(engine)
            return
        except OperationalError as exc:
            if "already exists" not in str(exc) or attempt == 4:
                raise


class Database:
    """A connection that is made on first use, so importing the app never touches the disk.

    The app has one of these (`database`, below). Tests point it at a temporary file, and an
    eval makes its own, so neither writes into the real database.
    """

    def __init__(self, url: str | None = None):
        self._url = url
        self._engine: Engine | None = None
        self._lock = threading.Lock()

    @property
    def url(self) -> str:
        return self._url or settings.database_url

    @property
    def engine(self) -> Engine:
        with self._lock:
            if self._engine is None:
                self._engine = make_engine(self.url)
            return self._engine

    @contextmanager
    def begin(self) -> Iterator[Session]:
        """A session that commits when the block ends cleanly and rolls back if it raises."""
        # expire_on_commit=False: rows stay readable after the commit, which our stores rely on.
        with Session(self.engine, expire_on_commit=False) as session, session.begin():
            yield session

    def configure(self, url: str | None) -> None:
        """Point at another database (None means the one in settings). Drops the open connection."""
        self.dispose()
        self._url = url

    def dispose(self) -> None:
        with self._lock:
            if self._engine is not None:
                self._engine.dispose()
                self._engine = None


# The app-wide database. Stores use it unless handed another one.
database = Database()
