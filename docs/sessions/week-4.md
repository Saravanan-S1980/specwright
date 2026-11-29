# Week 4 sessions

Start each in a **new** session on the `specwright` environment. End every session with: "Open a pull request and explain each file in plain words." Use the next free ADR number.

Baseline from week 3 (`synthesize_v3`, Sonnet 5.5, clinic_mixed_v1): found 9 of 10, 0 of 2 red herrings raised. The miss was P7, a problem that lives only in the SOP: the front desk re-types intake and insurance details by hand. Nobody complains about it, so the model never saw it.

## Session 14: find the problems nobody complains about

SOPs and requirements docs don't complain. Their problems hide in the process: steps done by hand, the same data typed twice, workarounds for systems that don't talk to each other, checks that exist only because something upstream fails. A good PM reads those as problems. Teach the model to do the same.

> Write `prompts/synthesize_v4.md`, starting from v3. Add a section on latent process problems: in SOPs, requirements docs and meeting notes, treat these as problems even when nobody complains: manual re-entry of data that already exists elsewhere, copy-paste between systems, workarounds, rework loops, manual checks that compensate for an upstream failure, and steps that depend on one person's memory. For these, the persona is the person doing the work (for example front-desk staff), and the description must name the step and what it costs (time, errors, delay). Keep the rule that one item alone is not a problem unless it describes a step done on every occurrence; a step in an SOP runs every time, so a single SOP step can be enough. Don't weaken the red-herring rule: a loud complaint in one meeting still needs support elsewhere.
>
> Add an optional `kind` field to `Problem` with values `voiced` (users or staff complain about it) and `latent` (found in the process). Run v3 and v4 on clinic_mixed_v1 with `--runs 3`, and v4 on clinic_tickets_v2 with `--runs 3` to check nothing regressed. Report found, red herrings, and any new problems v4 raises that aren't in the answer key. Read each of those before calling it noise: some may be real latent problems the answer key missed. Add README rows and an ADR.

## Session 15: embeddings and hybrid search, measured

Goal: given a question, return the most relevant evidence items. Voyage turns text into vectors (embeddings); keyword search catches exact terms like `T-0042` or "WELCOME10"; a reranker re-scores the shortlist. Build it as a standalone module with its own eval before wiring it into the product.

> Check first that `VOYAGE_API_KEY` is visible in this session (without printing it) and that one tiny embedding call works. Then add `backend/app/retrieval/`:
> - `embed.py`: the only module that calls Voyage. Use the official `voyageai` Python package with `api_key` passed explicitly from config. Put the embedding model and reranker names in `config.py`; pick Voyage's current lite embedding model and current reranker from their docs and say which in the ADR. Batch requests, and cache embeddings on disk keyed by a hash of (model, text) under a gitignored folder, so evals don't re-embed the same text.
> - `keyword.py`: BM25 keyword search (use `rank-bm25`).
> - `index.py`: an in-memory index over a project's evidence holding vectors and the BM25 index. Vector search is cosine similarity with numpy. Hybrid search merges the two ranked lists with reciprocal rank fusion. An optional rerank step sends the top 30 to the Voyage reranker.
>
> Build `evals/datasets/retrieval_v1/` on top of `clinic_mixed_v1.1`: for each of the 11 planted problems write 3 natural questions a PM might ask (for example "why do patients miss appointments?", "what do receptionists complain about?"), each with the relevant evidence IDs taken from the answer key. Add 5 questions with no answer in the data, where the right result is low scores. Write the questions without reading the retrieval code.
>
> Add `evals/run_retrieval_evals.py` comparing four modes: keyword only, vector only, hybrid, hybrid + rerank. Metrics per mode: hit@5 (any relevant item in the top 5), precision@5, recall@20, MRR, latency and cost. For the no-answer questions, report the top score so we can pick a cut-off. Retrieval is deterministic, so one run is enough. Gate: hybrid + rerank reaches precision@5 of 0.85 or better. Add README rows and an ADR with the results and the mode we keep. Tests must mock Voyage.

## Session 16: put retrieval in the product

> Wire retrieval into the app. When files are uploaded, embed their evidence (using the cache) and keep the project's index up to date, including on delete. Add `GET /projects/{id}/search?q=...&k=10` returning ranked evidence with scores, using the mode Session 15 chose. Add an MCP tool `search_evidence(query, k)` that searches the evidence loaded through the server, so in Claude Desktop you can ask "what did the receptionist say about insurance?" and get cited items back. Add near-duplicate detection at upload: flag (don't reject) items whose embedding is above a similarity threshold to an existing item, and report them in the upload response; pick the threshold from the clinic datasets and record it in an ADR. Tests mock Voyage.

Next after this, in week 5: synthesis at scale. When a project's evidence is too big for one prompt, cluster it with the embeddings, synthesise per cluster, then merge. Then the first agent loop: a critic that checks each problem by searching the evidence.

## Backlog (small fixes to slot in)

- **Read tables in Word files.** Meeting minutes often keep decisions and action items in a table, and `extract_text` skips Word tables today. Read each table row as a line of text (cells joined with " | "), in document order, for meetings, SOPs and requirements docs. Add a fixture with an action-item table.
- **Let the user correct a detected type.** The classifier misses ambiguous files (an idea backlog that looks like a helpdesk log). The upload response should show the detected type and reason, and a `PATCH /projects/{id}/files/{n}` should let the user re-type a file and re-parse it. This is the first human-in-the-loop gate.
