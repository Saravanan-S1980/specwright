"""Two processes write to one SQLite file at the same moment (Session 37, ADR 0051).

The extension (chat) and the API (web app) now share one data folder, and both can be running. SQLite allows one writer at a
time. A second writer must wait its turn, not fail with "database is locked", and two processes must never both believe a
project ID is free. This test starts two real Python processes, lines them up on a start time, and has each hammer the same file.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from app.config import BACKEND_DIR

# What each process runs. It uses the real stores, the same code the API and the MCP server use. No model is called.
WORKER = """
import sys, time
from app.projects import ProjectStore
from app.schemas import SourceType
from app.ingest.intake import commit_upload, parse_upload
from app.store import EvidenceStore

me, start_at, rounds = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
projects, evidence = ProjectStore(), EvidenceStore()
while time.time() < start_at:  # both processes wait here, then start together
    time.sleep(0.001)

for n in range(rounds):
    # Both processes ask for the SAME name each round, so they race for the same project ID.
    projects.create(f"Round {n}")
    # Each process also writes its own evidence, so the writes overlap with the other process's.
    text = f"Interviewer: Round {n}?\\n{me}: Answer {n} from {me}.\\n"
    raw = text.encode()
    digest, index, items = parse_upload(evidence, f"own-{me}", f"notes_{n}.txt", raw, SourceType.interview)
    commit_upload(evidence, f"own-{me}", f"notes_{n}.txt", SourceType.interview, digest, index, items, raw)
print("done")
"""

ROUNDS = 15


def run_two_workers(database: Path) -> list[subprocess.CompletedProcess]:
    env = {**os.environ, "SPECWRIGHT_DATABASE_URL": f"sqlite:///{database}", "PYTHONPATH": str(BACKEND_DIR)}
    start_at = time.time() + 3  # a few seconds for both interpreters to start and import
    workers = [subprocess.Popen([sys.executable, "-c", WORKER, name, str(start_at), str(ROUNDS)], env=env, cwd=BACKEND_DIR,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for name in ("chat", "web")]
    for worker in workers:
        worker.wait(timeout=120)
    return workers


def test_two_processes_can_write_at_the_same_time(tmp_path):
    database = tmp_path / "shared.db"
    workers = run_two_workers(database)
    for worker in workers:
        assert worker.returncode == 0, worker.stderr.read()

    # Read it back the way the app does.
    from app.db import Database
    from app.projects import ProjectStore
    from app.store import EvidenceStore

    db = Database(f"sqlite:///{database}")
    projects = ProjectStore(db).list()
    # 15 rounds x 2 processes, all named "Round n": thirty projects, every ID different (round-0, round-0-2, ...).
    shared = [p for p in projects if p.name.startswith("Round ")]
    assert len(shared) == 2 * ROUNDS and len({p.id for p in shared}) == 2 * ROUNDS
    # Each process's own evidence is all there: 15 files, and two items in each (the question and the answer).
    store = EvidenceStore(db)
    for name in ("chat", "web"):
        assert len(store.files(f"own-{name}")) == ROUNDS and len(store.get(f"own-{name}")) == 2 * ROUNDS
    db.dispose()


def test_the_database_is_in_wal_mode_with_a_busy_timeout(tmp_path):
    from app.db import Database

    db = Database(f"sqlite:///{tmp_path / 'wal.db'}")
    with db.engine.connect() as connection:
        raw = connection.connection.dbapi_connection
        assert raw.execute("PRAGMA journal_mode").fetchone()[0] == "wal"  # a reader doesn't block the writer
        assert raw.execute("PRAGMA busy_timeout").fetchone()[0] >= 30_000  # a second writer waits up to 30 s
    db.dispose()
