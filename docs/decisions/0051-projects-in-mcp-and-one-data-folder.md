# 0051: Projects in MCP, and one data folder for chat and the web app

Date: 2026-12-10

## Context
The extension (v0.2.0) worked, and two gaps showed up on its first day:

1. **One project per data folder.** The MCP server wrote everything into a single project with the ID `claude`. Loading a second set of inputs mixed it with the first.
2. **Chat and the web app saw different data.** Specs can only be accepted in the web app, which read `backend/.data`. The extension wrote to its own folder, so a project started in chat never reached the review screen.

## Decision
**Projects in MCP.** Three new tools: `list_projects`, `create_project(name)` and `use_project(name)`. Every other tool that works on a project runs on the active one, and its result carries `"project": {"id", "name"}`.

- **The active project is a row in the database** (`app_state`, key `mcp_active_project`), not a file. It sits in the data folder with everything else, works with any `SPECWRIGHT_DATABASE_URL`, and a new database gets the table from `create_all` with no migration (ADR 0026).
- **No active project is an error, never a default.** The message says to call `create_project` or `use_project`, and nothing is loaded. The failure this prevents is two sets of inputs mixed in one project without anyone noticing.
- **`create_project` makes the new project active.** Asking for a new project and then loading into it is the natural order, and the result says `"active": true`. `use_project` is the only other way to change it.
- **Names are unique and `use_project` matches a name without regard to case.** The web app allows two projects with one name, so `use_project` refuses an ambiguous name and lists the IDs. `create_project` refuses a name that is taken, so the tools never create that situation.
- **Existing data becomes a project named `default`.** The old server used the ID `claude`. The ID is written into every table, so it stays; only the display name changes, the first time the tools look at the list. Nothing is selected for the person: after the upgrade they call `use_project("default")` once. If a project called "default" already exists, the old one keeps its ID as its name rather than make two of the same name.
- **The choice is shared by every program on the folder.** Claude Desktop starts one server for all chats, and a second MCP client on the same folder would share the choice. That is why every result names the project.

**One data folder.** `SPECWRIGHT_DATA_DIR` (already set by the extension for its own use) now also sets, in `config.py`, the database (`<folder>/specwright.db`) and both caches (`<folder>/cache/embeddings`, `<folder>/cache/contexts`). The three specific variables still win if set, so older setups keep working. The extension's manifest still spells out all three paths, and a test checks they match what the one setting gives. Prototype builds stay in the repo's `prototypes/` folder: the extension has no builder.

**SQLite safe for two processes.** The database was already in WAL mode with a 30-second wait. The new two-process test found three real failures, each fixed:

| Failure | Cause | Fix |
| --- | --- | --- |
| `table problems already exists` | Both programs started on an empty folder; `create_all` checks, then creates | Try again: the second attempt finds nothing missing |
| `UNIQUE constraint failed: project_info.project_id` | Both read "round-0 is free", then both wrote it. A normal SQLite transaction starts as a reader, so the read isn't protected | `BEGIN IMMEDIATE`: every transaction takes the write lock when it starts, so the second program waits and then reads what the first wrote |
| `database is locked` on `PRAGMA journal_mode=WAL` | Switching the journal mode is refused at once, without waiting, if the other program is mid-write | Try that one statement again for up to 10 seconds. The mode is saved in the file, so it only matters the first time |

## Alternatives considered
- **A file for the active project (`active_project.json` in the data folder).** Simple to read by hand, but it needs a path rule for databases that aren't in the data folder, and a second place for state to drift from.
- **Select the old data automatically.** It would keep a half-finished workflow going after the upgrade. But it is a default chosen without being asked, which is what the brief rules out. One `use_project("default")` is a small cost.
- **Rename the old project's ID from `claude` to `default`.** Cleaner, but it means rewriting a project ID across about fifteen tables in a database that has no migrations.
- **`BEGIN IMMEDIATE` only for writes.** The code doesn't know in advance whether a transaction will write, and the stores read first and write second.
- **Move everything to Postgres for concurrent access.** Right if this ever has more than one user. It's far more than one person with two programs needs.

## Consequences
- Every read now takes SQLite's write lock too, so transactions in one program line up one after another. They last milliseconds, and the full test suite shows no change in behaviour, but a slow query would now hold everyone up. Revisit with Postgres if that happens.
- The active project is global to a data folder, not to a chat. Switching in one chat changes it for the next tool call in another.
- The search index is in memory per program. `search_evidence` re-syncs from the database on every call, so evidence added by the other program is found without a restart.
- Prototype folders (`prototypes/<project id>/`) are not shared through the data folder. A person using the full install gets the builder; the extension doesn't have one.
