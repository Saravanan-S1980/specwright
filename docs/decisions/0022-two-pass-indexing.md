# 0022: Index in two passes, and clear the week 4 backlog

Date: 2026-12-01

## Context
Contextual chunks need one Haiku call per chunk, about 4 minutes for 350 items (ADR 0020). The first search waited for all of it. A failed background build was invisible until a search failed. Three jobs were also open from week 4: the judge re-judged whole pools, Word tables were ignored, and a wrong detected file type could only be fixed by deleting and re-uploading.

## Decision
**Two passes.** Pass 1 (`sync_fast`) builds each new file as `qa` chunks and is the only thing a search waits for. Pass 2 (`upgrade`) rebuilds each file as `contextual` and swaps it in under the index lock, so a search sees the old chunks or the new ones and never neither. Both run in the upload's background task.

**Status per file, no new endpoint.** `GET /projects/{id}/files` gains `status` (`indexing`, `ready`, `failed`), `chunking` and `error`. Search responses gain `file_chunking`. "Ready" means built with the configured chunking, so a project set to `qa` is ready after pass 1.

**Failures keep search alive.** A failed upgrade is recorded and the file stays searchable as `qa`. A failed pass 1 leaves the file unsearchable, shown as `failed`, and the next search retries it. The next upload's background run retries failed upgrades. Haiku answers are cached on disk, so a retry only pays for chunks that never succeeded.

**Three locks.** `build_lock` (pass 1, short), `upgrade_lock` (pass 2, minutes) and `lock` (quick index changes and searches). Search takes the first and last, never the second.

**Blocking calls leave the event loop.** The classify call and the whole ingest step (which includes the Voyage duplicate check) run in `asyncio.to_thread`. The routes stay `async` to read the upload.

**Backlog.**
- The judge pool always includes every question's answer-key items, and only pairs with no label yet are judged (rubric v2). Old labels are kept as they are, so audited labels can't drift. New pairs make the file `pending_human_audit` again until someone audits them.
- Word tables become one item per row, `Header: value; Header: value`, in page order. Meeting notes in Word get the same rows added as paragraphs.
- `PATCH /projects/{id}/files/{n}` re-parses the stored bytes as a new type. The store now keeps each upload's bytes.

## Alternatives considered
- **Two indexes per project, swapped whole.** Simpler to reason about, but one big file would hold back every other file's upgrade.
- **A job queue (Celery, RQ).** The right tool once indexing must survive restarts. The store is in memory, so a restart loses both anyway.
- **A separate `/index-status` route.** One more thing to call. The files list already has one row per file.
- **Re-judge whole pools when they grow.** Costs more and could flip labels a human already checked.

## Consequences
- Right after an upload, searches are about 8 points of capped precision@5 worse until the swap (ADR 0019). `file_chunking` says which files that applies to. I haven't measured the new time to first search live (no API keys in this session). The fast pass is one Voyage embedding call, so I expect seconds, not minutes.
- The store keeps up to 5 MB of raw bytes per file in memory. Fine for a demo, a reason to move bytes to disk or object storage with Postgres.
- A PATCH changes evidence IDs. A saved problem list that cited the old IDs now points at nothing. Nothing is saved yet, so this costs nothing today. It will once projects persist results.
- Word table rows lose merged-cell structure and nested tables are read as flat text. A transcript kept as a two-column table (speaker, text) reads as `Speaker: Maria; Said: ...`, which the transcript parser may not split into turns.
- Thread safety rests on three locks and a store that is only appended to. A real database replaces that reasoning.
