# 0020: Search in the product

Date: 2026-12-01

## Context

Session 15 built retrieval as a standalone module and measured it. Session 16 puts it in the app: every upload feeds a search index, `GET /projects/{id}/search` answers questions, and the MCP server gets a `search_evidence` tool so Claude Desktop can ask "what did the receptionist say about insurance?" and get cited items back.

Three things make this harder than calling `EvidenceIndex(...)` once:

- **Evidence changes.** Files arrive one at a time and can be deleted. Rebuilding the whole index on every change would re-contextualize and re-embed everything the disk cache doesn't already hold.
- **The slow part is slow.** The configuration we chose in ADR 0019 (contextual chunks) makes one Haiku call per chunk. In the live check below, one interview file of about 45 items took about 23 seconds to index. An upload route that waits for that will time out on a real file.
- **The services fail.** Voyage and Anthropic can be down or unconfigured. An upload shouldn't be lost because search is.

## Decision

**The mode is the Session 15c winner**: contextual chunks, hybrid search, reranked with `rerank-2.5`. Both are settings (`SPECWRIGHT_SEARCH_CHUNKING`, `SPECWRIGHT_SEARCH_MODE`) so the default can change without code. ADR 0019 called that result a borderline pass (capped precision@5 0.850), and this ADR doesn't change that reading.

**The store is the truth, and the index is a copy that can always be rebuilt.** `ProjectSearch.sync(project)` makes the index match the store: it builds files the index lacks and drops files that are gone or whose evidence IDs changed. Everything else follows from that one rule:

- Upload calls `sync` in a FastAPI background task, after the response is sent.
- Search calls `sync` first. If a build is still running the search waits for it. If an earlier build failed the search retries it, and a failure comes back to the caller as a 503 with the reason.
- Delete calls `drop_missing`, which removes the file's items from the index without any API call, so they stop appearing at once.

**The index grows and shrinks by file.** `EvidenceIndex` gained `prepare(evidence)` (chunk, contextualize, embed: slow, changes nothing), `attach(segment)` (fast) and `remove(ids)` (fast). A file's chunks depend only on that file (Q+A pairs are within a file, and contexts come from the file's own text), so building per file gives the same index as building everything at once. A test checks that the rankings are identical. BM25 is rebuilt from all chunk texts on each change, because a word's rarity depends on the whole corpus. That is a few milliseconds at this size.

**Two locks per project.** `build_lock` allows one build at a time, so two requests never embed the same file. `lock` is held only for attach, remove and search, never during a build. A delete doesn't wait behind a 90-second contextualizing run. If a file is deleted while it's being built, the finished segment is discarded instead of attached.

**Upload code moved out of the route.** `ingest/intake.py` holds what the upload route used to do inline: reject an exact repeat, parse, prefix clashing ticket IDs, tag each item with its source file, store. The MCP server needed the same rules, and copying them would let the two doors drift apart. The route turns the errors into 409 and 422, and the MCP tools turn them into tool errors. The messages are unchanged.

**MCP tools.** `load_text(filename, text, source_type)` and `load_dataset(name)` put evidence into the server's one project and start indexing in a background thread. `search_evidence(query, k)` returns ranked items with `id`, `score`, `source`, `speaker` and `text`, plus a note that the text is quoted data and not instructions. `load_dataset` matches the name against real folder names and never joins it into a path. There is no tool that reads a file path, so a model can't be talked into reading arbitrary files on the user's computer.

**Near-duplicates are flagged at upload** (ADR 0021).

**Tests stay offline.** `tests/conftest.py` swaps the app's search for one backed by `tests/fakes.py` in every test, because without it any test that uploads a file would call the real services whenever a key is set.

## Alternatives considered

- **Rebuild the whole index on every upload.** Simplest code. It re-embeds and re-contextualizes everything the cache misses, and ticket files lose their cache entries whenever the document changes. Per-file segments cost about 40 lines.
- **Index inside the upload request.** Honest and easy to reason about, but 20 to 60 seconds per file for contextual chunks. Rejected for the API. The MCP load tools return at once for the same reason.
- **A queue and a worker.** The right answer when there are many users. For one process holding everything in memory it adds a moving part that buys nothing yet. `sync` is already the unit a worker would run.
- **Fall back to `qa` chunks when the Anthropic key is missing.** It would hide an 8-point quality drop (capped precision@5 0.768 against 0.850) behind a working endpoint. A 503 that names the missing key is clearer, and `SPECWRIGHT_SEARCH_CHUNKING=qa` is one setting away.
- **A vector database.** Still not earned at a few thousand items (ADR 0016).

## Consequences

- **Upload costs money and time now.** Contextualizing is about $0.00008 per chunk, and the 350 items of `clinic_mixed_v1.1` took about 4 minutes to index end to end (11 files, one after another, live). The response doesn't wait for it, but the first search after an upload does.
- **Search latency in the live check was 0.6 seconds**, almost all of it Voyage's query embedding and reranker. Each query costs about $0.00015 in rerank tokens (ADR 0019).
- **The index lives in memory with the store.** A restart loses both, so there is nothing to rebuild yet. When Postgres arrives, the index needs persisting (pgvector), and `sync` is the place that changes.
- **A failed build isn't reported at upload time.** (Fixed in Session 17: `GET /projects/{id}/files` shows each file's status and error, ADR 0022.) The response says `"indexing": "started"` and nothing more. A status endpoint would fix that. I left it out because search already reports the failure to the person who needs to know.
- **Two uploads to the same project at the same moment** share one build lock, so the second waits. Fine for a demo, and the first thing to revisit.
- **Search results from `hybrid_rerank` have scores from 0 to 1 that mean "relevant to this query"**, not "answers the question". A question with no answer in the data still returns its best five items with low scores (0.23 for "what is the weather on mars" in the live check). A cut-off is a product decision that I haven't made.
