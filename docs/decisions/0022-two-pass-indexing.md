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
- Right after an upload, searches are about 8 points of capped precision@5 worse until the swap (ADR 0019). `file_chunking` says which files that applies to.

## Measured live (2026-12-01)
Real server (`uvicorn`), real Voyage and Anthropic keys, one file from clinic_mixed_v1.1 per fresh project, caches cleared before each run so nothing was served from disk. The search fired the moment the upload response came back, which is the worst case: pass 1 had only just started, so the search waited for it.

| File | Items | First search | Second search | Contextual upgrade done (from upload start) |
| --- | --- | --- | --- | --- |
| `11_tickets.csv` (run 1) | 60 | 2.03s | 0.22s | 69.7s |
| `11_tickets.csv` (run 2) | 60 | 0.85s | 0.38s | 65.3s |
| `01_interview_ananya.txt` | 45 | 0.49s | 0.22s | 24.3s |

Every first search ran on `qa` chunks (`file_chunking` said so), and every file reached `ready` with `contextual` chunks and no error. So the first search takes about 0.5 to 2 seconds, down from waiting for the whole contextual build (about 4 minutes for all 350 items, so roughly 25 to 70 seconds per file here). The upload call itself took 1.5 to 3.3s, mostly the Haiku classify call.

Caveats: three runs, one machine, one network path through a proxy. The 2.03s run was the first request after server start and probably paid for opening connections, so treat 0.5 to 2s as the range and not a promise. These are single-file numbers. The whole 11-file dataset uploaded at once would wait for pass 1 on every file. I didn't time that.
- The store keeps up to 5 MB of raw bytes per file in memory. Fine for a demo, a reason to move bytes to disk or object storage with Postgres.
- A PATCH changes evidence IDs. A saved problem list that cited the old IDs now points at nothing. Nothing is saved yet, so this costs nothing today. It will once projects persist results.
- Word table rows lose merged-cell structure and nested tables are read as flat text. A transcript kept as a two-column table (speaker, text) reads as `Speaker: Maria; Said: ...`, which the transcript parser may not split into turns.
- Thread safety rests on three locks and a store that is only appended to. A real database replaces that reasoning.
