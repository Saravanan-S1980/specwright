# Week 6 sessions: the PRD

Start each in a **new** session on the `specwright` environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number.

Where we are: Specwright finds problems (v4), checks them with the critic agent (Opus, 8 of 8 injected faults, 0 good problems dropped), and writes features with stories, Given/When/Then criteria and RICE (define_v2: 92% of criteria testable, 84% of stories supported, assumptions labelled). Everything lives in memory and is lost on restart. This week: save the work, let a PM edit and approve it, then write the PRD.

## Session 20: save everything, and let the PM edit and approve

> Replace the in-memory stores with SQLite through SQLAlchemy, so switching to Postgres later is a config change. Persist projects, files (with hash, type, status), evidence, problem lists, critic verdicts and features. Keep evidence IDs stable across restarts. The embedding cache stays on disk as it is.
>
> Features become editable records with a status: `draft`, `accepted` or `rejected`. Add `PATCH /projects/{id}/features/{fid}` to edit title, stories, criteria, Effort and status, and keep every change in a history table (who, when, old value, new value). RICE recomputes when Effort is set. A rejected feature needs a one-line reason. When a file is re-typed or deleted, mark any feature or problem citing its evidence as `stale` rather than leaving broken citations.
>
> Approval gate: the PRD stage (next session) only takes `accepted` features, and the API refuses with a clear message if none are accepted. Add MCP tools `list_features` and `review_feature(fid, status, reason, effort)` so the review can happen in Claude Desktop. Tests use a temporary database.

## Session 21: write the PRD, with every claim cited

> Add `backend/app/stages/prd.py` and `prompts/prd_v1.md`. From the accepted features, their problems and the evidence, write a PRD with these sections: summary, problem statement, target users (only personas named in the evidence), goals, non-goals, success metrics (each with a baseline from the evidence where one exists, a target, and how it's measured), scope (the accepted features with stories and criteria, as approved, not rewritten), dependencies, risks, open questions (every labelled assumption from the stories lands here), and an evidence appendix. Every factual sentence carries evidence IDs. Return structured JSON and a rendered Markdown file.
>
> Code checks, no model: every cited ID exists and isn't stale, every section is present, every accepted feature appears in scope unchanged, and every number in the PRD either appears in the cited evidence or is marked as a target. Then a citation-checker agent (reusing the critic's loop, tools and budget) reads each cited sentence against its evidence and flags sentences the evidence doesn't support.
>
> Add `POST /projects/{id}/prd`, `GET /projects/{id}/prd` (latest version, with history), and MCP tool `write_prd()`. Eval on clinic_mixed_v1.1 with a fixed set of accepted features: code-check pass rate, share of cited sentences the checker finds supported, numbers without a source, and cost. An Opus judge rates each section 0 to 2 against a rubric (`prd_judge_v1.md`); I'll audit 12 judgments in chat, one fault check per row. Add README rows and an ADR.

## Session 22: project memory, and a fix loop for the PRD

Session 21 baseline: the citation checker found 79 of 89 cited sentences supported. The 10 it flagged each add a clause the cited item doesn't say ("a copay", "35 chats asking for a list"). The standard is clause-level: every clause of a `fact` sentence must be in its cited evidence. A `choice` sentence with no citation (for example a dependency the writer chose) must also appear in open questions.

> **Part A, the fix loop.** After the citation checker runs, send each flagged sentence back to the PRD writer with the checker's reason and the cited evidence, and ask for a corrected sentence: drop the unsupported clause, cite an item that does support it, or turn it into an open question. Re-check only the rewritten sentences. Stop after two rounds or when nothing is flagged, and record every round in the PRD's version history. Add a code check that every uncited `choice` sentence also appears in open questions. Re-run the PRD eval and report supported sentences per round and the cost of the loop.


> **Part B, project memory.** Add a decisions log per project: every feature rejection with its reason, every manual edit, every accepted PRD. When define or prd runs again, give the model a short summary of past decisions so it doesn't re-propose a rejected feature or undo a manual edit, and say in the output which decisions it respected. Test it with a scripted model, then live: reject one feature with a reason, regenerate, and confirm it doesn't come back. Record the design and its limits in an ADR.

After week 6, Specwright goes from raw inputs to an approved, cited PRD. Weeks 8 to 10 turn the PRD into UX flows and a clickable prototype.
