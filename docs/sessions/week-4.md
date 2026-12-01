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

## Session 15b: fair labels and better chunks

Session 15 failed its gate (hybrid + rerank, precision@5 0.564 against 0.85), and the session found why: the answer key lists items that *prove* a problem, not every item *about* it, so correct results were marked wrong. Interviewer questions and one-word answers ("No.", "It's her.") also took top-5 slots. Fix the measurement first, then the chunks, and re-measure. Keep the 0.85 gate.

> **1. Pooled relevance labels.** For each question in `retrieval_v1`, pool the top 10 results from all four modes (keyword, vector, hybrid, hybrid + rerank), remove duplicates, and have a judge model label each (question, item) pair 0 = not relevant, 1 = partly relevant, 2 = clearly relevant, with a one-line reason. Use the main model with a rubric prompt in `prompts/relevance_judge_v1.md`. The judge must not see which mode returned an item or its rank. Batch one question per call. Save the labels as `evals/datasets/retrieval_v1/qrels.json` and treat 2 as relevant for precision@5.
>
> **2. Human audit.** Write `evals/datasets/retrieval_v1/audit.md` with 30 randomly chosen judgments (fixed seed), each showing the question, the item text and the judge's label, with an empty column for my verdict. I'll fill it in. Add a script that reads my verdicts and reports agreement. Don't treat the labels as final until I've done the audit.
>
> **3. Better chunks for transcripts.** In the index only (stored Evidence and IDs stay the same), embed each answer together with the question before it, as "Q: ... A: ...". Keep interviewer-only turns and turns under 4 words out of the index; they stay citable but aren't search results. Mark the interviewer from the speaker label, and record the rule in an ADR.
>
> **4. Re-measure.** Re-run the four modes plus hybrid + `rerank-3` on the new labels, before and after the chunking change. Add README rows marked "pooled labels" so they're never compared with the Session 15 rows directly. Report capped precision@5 too.

## Session 15c: contextual retrieval

After 15b: hybrid + rerank on Q+A chunks scores precision@5 0.685 (capped 0.779) against a 0.85 gate. The human audit of the judge gave kappa 0.706 on "is it a 2?", so the pooled labels stand. The main remaining failure is chunks that lose their context: "Where does the front desk enter the same data twice?" returns double bookings and double charges, because an SOP step like "Type the insurance number into the billing tool" doesn't say it repeats work done earlier.

> **1. Contextual chunks.** Add `backend/app/retrieval/contextualize.py`. For each chunk, ask the fast model (Haiku) for one or two sentences that place the chunk in its document: which document and section, who is speaking or acting, and what the chunk is about, using the document's own words. Send the whole source document as a cached prompt block (Anthropic prompt caching), with only the chunk changing between calls, and record cache-read vs cache-write tokens and cost. Keep the prompt in `prompts/contextualize_v1.md`, treat document text as untrusted data, and cache the results on disk keyed by (model, prompt version, document hash, chunk ID). Prepend the context to the chunk text for both the embeddings and the BM25 index. Stored Evidence and IDs don't change. Add a `contextual` chunking mode alongside `plain` and `qa`.
>
> **2. Re-label with rubric v2.** Re-pool the top 10 from every configuration, including the new contextual ones, and re-judge all pairs with `relevance_judge_v2.md` into `qrels_v2.json`. Keep `qrels.json` (v1) unchanged. Draw a fresh 20-row audit sample from v2 labels with a new seed, weighted so at least 8 rows are labels that changed from v1 or are new, and walk me through it in chat 10 rows at a time, showing the question and item but not the judge's label.
>
> **3. Re-measure** plain, qa and contextual with hybrid + `rerank-2.5`, on v2 labels, and report precision@5, capped precision@5, hit@5 and MRR, plus the one-off contextualizing cost and the cache savings. Report P7-Q2 ("same data twice") separately. Add README rows marked "pooled labels v2" and an ADR. Keep the 0.85 gate.

## Session 16: put retrieval in the product

> Wire retrieval into the app. When files are uploaded, embed their evidence (using the cache) and keep the project's index up to date, including on delete. Add `GET /projects/{id}/search?q=...&k=10` returning ranked evidence with scores, using the mode Session 15 chose. Add an MCP tool `search_evidence(query, k)` that searches the evidence loaded through the server, so in Claude Desktop you can ask "what did the receptionist say about insurance?" and get cited items back. Add near-duplicate detection at upload: flag (don't reject) items whose embedding is above a similarity threshold to an existing item, and report them in the upload response; pick the threshold from the clinic datasets and record it in an ADR. Tests mock Voyage.

Next after this, in week 5: synthesis at scale. When a project's evidence is too big for one prompt, cluster it with the embeddings, synthesise per cluster, then merge. Then the first agent loop: a critic that checks each problem by searching the evidence.

## Backlog (small fixes to slot in)

- **Close the pooling hole.** Always add each question's answer-key items to the judging pool, even when no search returns them (D10-P008 for P7-Q2 was never judged). Judge only the new pairs with rubric v2 and note it in ADR 0019.
- **Read tables in Word files.** Meeting minutes often keep decisions and action items in a table, and `extract_text` skips Word tables today. Read each table row as a line of text (cells joined with " | "), in document order, for meetings, SOPs and requirements docs. Add a fixture with an action-item table.
- **Let the user correct a detected type.** The classifier misses ambiguous files (an idea backlog that looks like a helpdesk log). The upload response should show the detected type and reason, and a `PATCH /projects/{id}/files/{n}` should let the user re-type a file and re-parse it. This is the first human-in-the-loop gate.
