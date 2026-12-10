"""Which project the MCP tools work on. Session 37, ADR 0051.

The MCP server used to keep everything in one project called "claude". Now a person makes a project per feature or
initiative (create_project), switches between them (use_project), and every tool works on the active one. The choice is saved
in the database, so it survives a restart, and the same data folder can be opened by the web app, which lists the same projects.

Two rules matter more than the rest:
- No active project means an error that says what to do. It never quietly uses some default, because that is how two sets of
  inputs end up mixed in one project without anybody noticing.
- What was stored before this session (project ID "claude") is now a project named "default". Its ID stays "claude", because
  the ID is written into every table. Only its display name changes.
"""

from sqlalchemy import select

from app.db import AppStateRow, Database, FileRow, ProjectInfoRow, database as default_database, utcnow
from app.projects import ProjectInfo, ProjectNameError, ProjectStore

# The one project the MCP server used before projects existed there.
LEGACY_PROJECT_ID = "claude"
LEGACY_PROJECT_NAME = "default"

_KEY = "mcp_active_project"


class NoActiveProjectError(ValueError):
    """Nothing is selected yet, or the selected project is gone."""


class UnknownProjectNameError(ValueError):
    """use_project was given a name that no project has (or that two projects share)."""


class ProjectNameTakenError(ValueError):
    """create_project was given a name that another project already has."""


def _same(a: str, b: str) -> bool:
    """Names match when they are the same words, ignoring case and extra spaces."""
    return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()


class ActiveProject:
    def __init__(self, projects: ProjectStore | None = None, database: Database | None = None) -> None:
        self._database = database
        self.projects = projects or ProjectStore(database)

    @property
    def db(self) -> Database:
        return self._database or default_database

    # ---- the old project ----

    def _adopt_legacy_project(self) -> None:
        """Name the pre-projects data "default". Safe to run every time: it does nothing once the name is set."""
        with self.db.begin() as s:
            has_files = s.scalar(select(FileRow.file_index).where(FileRow.project_id == LEGACY_PROJECT_ID).limit(1)) is not None
            if not has_files:
                return
            info = s.get(ProjectInfoRow, LEGACY_PROJECT_ID)
            if info is None:
                now = utcnow()
                info = ProjectInfoRow(project_id=LEGACY_PROJECT_ID, name=LEGACY_PROJECT_ID, created_at=now, updated_at=now)
                s.add(info)
            if info.name != LEGACY_PROJECT_ID:
                return  # a person already renamed it
            # If another project is already called "default", leave this one under its ID rather than make two of the same name.
            taken = any(_same(n, LEGACY_PROJECT_NAME) for n in s.scalars(select(ProjectInfoRow.name)))
            if not taken:
                info.name = LEGACY_PROJECT_NAME

    # ---- the list ----

    def list(self) -> list[ProjectInfo]:
        self._adopt_legacy_project()
        return self.projects.list()

    def _find(self, name_or_id: str) -> ProjectInfo:
        everything = self.list()
        wanted = " ".join(name_or_id.split())
        by_id = [p for p in everything if p.id == wanted]
        if by_id:
            return by_id[0]
        by_name = [p for p in everything if _same(p.name, wanted)]
        if len(by_name) > 1:
            ids = ", ".join(sorted(p.id for p in by_name))
            raise UnknownProjectNameError(f"More than one project is called {name_or_id!r}. Use its ID instead: {ids}.")
        if not by_name:
            known = ", ".join(repr(p.name) for p in everything) or "none yet"
            raise UnknownProjectNameError(f"No project called {name_or_id!r}. Projects: {known}. Call create_project to make one.")
        return by_name[0]

    # ---- the active one ----

    def current(self) -> ProjectInfo:
        """The active project, or NoActiveProjectError saying how to get one."""
        self._adopt_legacy_project()
        with self.db.begin() as s:
            row = s.get(AppStateRow, _KEY)
            project_id = row.value if row else None
        if project_id is None:
            raise NoActiveProjectError(
                "No project is active. Call create_project(name) to start one, or use_project(name) to pick one "
                "(list_projects shows them). Nothing was loaded or changed."
            )
        info = self.projects.get(project_id)
        if info is None:
            raise NoActiveProjectError(
                f"The active project {project_id!r} no longer exists. Call list_projects, then use_project(name) or create_project(name)."
            )
        return info

    def _set(self, project_id: str) -> None:
        with self.db.begin() as s:
            row = s.get(AppStateRow, _KEY)
            if row is None:
                s.add(AppStateRow(key=_KEY, value=project_id))
            else:
                row.value = project_id

    def active_id(self) -> str | None:
        """The saved choice, without checking that the project still exists. For list_projects to mark it."""
        with self.db.begin() as s:
            row = s.get(AppStateRow, _KEY)
            return row.value if row else None

    def use(self, name_or_id: str) -> ProjectInfo:
        info = self._find(name_or_id)
        self._set(info.id)
        return info

    def create(self, name: str) -> ProjectInfo:
        """Make a project and make it the active one. A name another project has is refused, so use_project(name) is never ambiguous."""
        self._adopt_legacy_project()
        clean = " ".join(name.split())
        taken = next((p for p in self.projects.list() if _same(p.name, clean)), None)
        if taken is not None:
            raise ProjectNameTakenError(f"A project called {taken.name!r} already exists. Call use_project({taken.name!r}) to work in it, or pick another name.")
        info = self.projects.create(clean)  # raises ProjectNameError for an empty or long name
        self._set(info.id)
        return info
