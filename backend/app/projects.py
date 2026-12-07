"""Projects as a person sees them: a display name, a file count, when it last changed. Session 24.

Until now a project was only an ID in a URL. It came into being when its first file was uploaded.
The web app needs to list projects and make an empty one, so this module adds both. Nothing else
about projects changed: an upload to an ID nobody created still works, and that project is listed
under its ID.
"""

import re
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy import func, select

from app.db import Database, FileRow, ProjectInfoRow, as_utc, database as default_database, utcnow

MAX_NAME_CHARS = 80


class ProjectInfo(BaseModel):
    id: str
    name: str
    files: int  # files still stored (a deleted file doesn't count)
    created_at: datetime
    updated_at: datetime  # the last upload, edit, run or acceptance


class ProjectNameError(ValueError):
    """The name is empty or too long."""


def slugify(name: str) -> str:
    """'Expense app, Q1!' -> 'expense-app-q1'. The ID goes in URLs, so it keeps to letters, digits and hyphens."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
    return slug or "project"


class ProjectStore:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    def create(self, name: str) -> ProjectInfo:
        """Make an empty project named `name`. Its ID comes from the name, with -2, -3 ... if that ID is taken."""
        name = " ".join(name.split())  # one line, single spaces
        if not name:
            raise ProjectNameError("A project needs a name.")
        if len(name) > MAX_NAME_CHARS:
            raise ProjectNameError(f"Keep the name to {MAX_NAME_CHARS} characters or fewer.")
        with self.db.begin() as s:
            taken = set(s.scalars(select(ProjectInfoRow.project_id))) | set(s.scalars(select(FileRow.project_id)))
            base = slugify(name)
            project_id, n = base, 1
            while project_id in taken:
                n += 1
                project_id = f"{base}-{n}"
            now = utcnow()
            s.add(ProjectInfoRow(project_id=project_id, name=name, created_at=now, updated_at=now))
        return self.get(project_id)

    def get(self, project_id: str) -> ProjectInfo | None:
        return next((p for p in self.list() if p.id == project_id), None)

    def list(self) -> list[ProjectInfo]:
        """Every project, the most recently changed first."""
        with self.db.begin() as s:
            counts = dict(s.execute(select(FileRow.project_id, func.count()).where(FileRow.status == "active")
                                    .group_by(FileRow.project_id)).all())
            infos = {i.project_id: i for i in s.scalars(select(ProjectInfoRow))}
            out = [ProjectInfo(id=pid, name=infos[pid].name if pid in infos else pid, files=counts.get(pid, 0),
                               created_at=as_utc(infos[pid].created_at) if pid in infos else _EPOCH,
                               updated_at=as_utc(infos[pid].updated_at) if pid in infos else _EPOCH)
                   for pid in sorted(set(infos) | set(counts))]
        return sorted(out, key=lambda p: p.updated_at, reverse=True)


# A project from before this session, with files but no info row, until something changes it.
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
