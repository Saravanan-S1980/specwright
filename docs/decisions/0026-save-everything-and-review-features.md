# 0026: Save everything in a database, and make features records a PM reviews

Date: 2026-12-02

## Context
Session 20. Evidence, problem lists and features lived in Python dicts and were lost on restart. The brief asks for three things: save it all through SQLAlchemy so Postgres later is a config change, make features editable records with a review status and a change history, and add an approval gate so the PRD only reads accepted features.

Three things in the brief needed a reading. "Files (with hash, type, status)": the only status a file had was the search index's live `indexing`, `ready` or `failed`. "Mark as stale rather than leaving broken citations": it doesn't say whether stale is a status. And `FT-n` was built from the problem number, which restarts at PR-1 on every synthesize run, so two runs could produce the same feature ID once features are saved.

## Decision
**SQLAlchemy 2, SQLite by default.** The tables are in `app/db.py`. A Pydantic model (a Problem, a Feature, a Critique) is stored as a JSON column. Real columns exist only for what we filter on: IDs, file number, status, stale flag. That keeps the schema small and portable. The URL comes from `SPECWRIGHT_DATABASE_URL`, and the default is a file inside `backend/.data/`, not relative to the working directory, because Claude Desktop starts the MCP server from a folder we don't control. Each store call opens its own short transaction, so request threads, the background indexer and the critic's worker threads never share a connection.

**The stores keep their old methods.** `EvidenceStore` and `ProblemStore` have the same interface as before, plus `store[pid]`, `store.get(pid)` and `pid in store` still read like the old dict. The 427 existing tests ran against the new version after five small edits (listed in the PR) and one new database fixture. The tests get a fresh temporary database each, from an autouse fixture in `conftest.py`.

**File status means `active` or `deleted`.** Deleting a file keeps its row and clears its bytes. The file number stays used, and the repeat-upload check ignores deleted files. The search index state stays live and is not saved, because the index is a copy rebuilt from the evidence.

**Stale is a flag, not a fourth status.** A feature can be `accepted` and `stale` at once. The evidence store sets the flag inside the same transaction that deletes or re-types the file, so one can't happen without the other. It finds the citations by reading the stored JSON: a feature cites through its stories, a problem through `evidence_ids` and its variants. Marking a feature is written to its history as changed by `system`. Fixing the stories (the PATCH checks every cited ID exists) clears the flag, otherwise a stale feature would stay stale forever.

**Problem lists are versioned.** Each synthesize run is list 1, 2, 3 and so on, numbered PR-1 again. Old lists stay. A feature saved from list 1 keeps its `FT-3`. One from list 2 is `FT-3-r2`. Without this, a new run would either overwrite a feature a PM accepted or point `problem_ids` at a different problem than the one it was written for.

**Define never overwrites a person's work.** A feature is replaceable only if it is still a draft and has no history rows except `system` ones. Anything else is skipped before the critics run, so a refused rewrite costs nothing, and the reason comes back in `skipped`.

**History is one row per field that changed.** Each row has who, when, the old value and the new one, as JSON. A PATCH that asks for what is already true writes nothing. "Who" is the `changed_by` the caller sends (default `api`, `mcp` from the MCP tools). There are no logins, so it is a label, not proof.

**The gate is a function, ready for Session 21.** `FeatureStore.require_accepted(project_id)` returns accepted features or raises `NoAcceptedFeaturesError`, whose message counts the drafts and rejections and says how to accept one. The PRD route doesn't exist yet, so nothing returns the 409 today. I left stale features in `accepted()` with their flag visible: Session 21's checks refuse a PRD with a stale citation.

## Alternatives considered
- **Hand-written SQL with `sqlite3`.** Fewer concepts, no dependency. It would tie us to SQLite, and the brief wants Postgres to be a config change.
- **A column for every field of a Feature.** Easy to query in SQL. It means a migration whenever the Feature model changes, and we have no migration tool yet. JSON documents change without one.
- **`stale` as a status.** One field, simpler to read. It loses the PM's decision: an accepted feature that went stale would show as "stale" and nobody could tell it had been accepted.
- **Hard-delete files.** Simpler. The saved counter alone would keep numbers unique, but a row for each deleted file is useful for the history and costs almost nothing.
- **Overwrite old features when synthesize runs again.** Keeps `FT-n` short. It destroys reviewed work on a re-run.
- **Alembic migrations now.** Needed once a table changes. Nothing has changed yet, so tables are created if missing and that is all.

## Consequences
- **The search index is rebuilt at startup, not saved.** Evidence survives a restart, the index doesn't. Without a fix, `GET /files` said `indexing` and search used the `qa` chunks (about 8 points lower precision, ADR 0019) until an upload triggered the contextual upgrade. So the app now starts a background thread that runs both indexing passes for every saved project (`ProjectSearch.sync_all_quietly`, started from the FastAPI lifespan and from the MCP server's `__main__`). The embedding and context caches are on disk, so with nothing changed it makes no Voyage or Haiku calls and needs no key. A test counts the calls: zero. Projects are indexed one after another, because Voyage's free tier allows 3 requests a minute. A project that fails is recorded in its files' status and the next one still runs. If the caches were deleted, the first start after that pays to rebuild them, once. Until the thread finishes, files read `indexing` and a search waits only for the fast pass, as it does after an upload.
- **No migrations.** The first change to an existing table needs Alembic, or a drop and recreate in development.
- **Postgres is untested.** A test confirms every table compiles to Postgres DDL. Nobody has run the stores against a Postgres server.
- **Lost updates.** Two PATCHes to one feature at the same moment: the last one wins and the other's change is gone from the feature (its history row stays). Fine for one PM, not for a team.
- **Accepting a stale feature is allowed.** The flag is visible in every response. Session 21 should refuse stale citations in code.
- **MCP evidence persists.** Loading the same text twice is now refused as a repeat even after restarting Claude Desktop, because the project `claude` is saved.
- **Eval runs use a temporary database** (`run_critic_evals.py`), so they never write into the product's.
