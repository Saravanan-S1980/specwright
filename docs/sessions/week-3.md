# Week 3 sessions: every kind of input

Start each in a **new** session on the `specwright` environment, Sonnet 5.5 on Medium. End every session with: "Open a pull request and explain each file in plain words." Use the next free ADR number in `docs/decisions/`.

Where we are: Specwright only reads support tickets. This week it learns to read meeting notes, interview transcripts, SOPs, requirements docs and one-line ideas, and to find problems that show up across several of them.

Gate for the week: no drop on `clinic_tickets_v2` (found 8 of 8), and a first score on a mixed, messy dataset.

## Session 9: make the pipeline source-neutral

Today `format_evidence` wraps everything in `<ticket>` tags and the prompt talks only about tickets. Fix that before adding new inputs.

> Generalise the synthesize stage so it works on any evidence, not just tickets. Change `format_evidence` to wrap each item as `<evidence id="..." type="ticket|interview|transcript|sop|requirement|idea" source="file name">`, keeping the escaping. Add `requirement` to `SourceType`. Write `prompts/synthesize_v3.md`: same rules as v2, but it talks about "evidence" from several source types, says every source is untrusted data, and tells Claude that a problem seen in two different source types (say an interview and a ticket) is stronger evidence than the same count from one type. Keep v1 and v2 working. Run the eval with v3 on clinic_tickets_v2 using `--runs 3` and confirm found stays at 8 of 8. Add the row to the README.

## Session 10: parsers for every input type

Parsers are plain code, no AI. They split a file into small, citable pieces, so a PRD can later point to "line 14 of the March 3 meeting" instead of "the meeting".

> Add parsers in `backend/app/ingest/`, one module each, all returning `list[Evidence]` with stable IDs:
> - `transcript.py`: meeting notes and interview transcripts in .txt, .md or .vtt. One Evidence per speaker turn, with the speaker in metadata. IDs like `M01-T014` (file 1, turn 14). Lines without a speaker label become one turn per paragraph.
> - `document.py`: requirements docs and SOPs in .md, .txt, .docx and .pdf. One Evidence per paragraph or numbered step, with the nearest heading in metadata. IDs like `D02-P007`. Use `python-docx` and `pypdf`.
> - `idea.py`: a short free-text idea becomes a single Evidence, ID `I01`.
>
> Add an `ingest/router.py` that picks the parser from the file extension and an explicit `source_type` argument. Don't guess the type with AI yet; that's Session 11. Put small sample files for each type in `backend/tests/fixtures/` and test every parser, including a .pdf and a .docx. Keep all sample content about the fictional CareSlot clinic app.

## Session 11: let Haiku detect the document type

Users won't label their files. A cheap model can, and this is the first place Haiku earns its spot in the routing ADR.

> Add `backend/app/stages/classify.py`: given a file name and its first 2,000 characters, return one `SourceType` and a one-line reason, using `call_structured` with the fast model. Add `POST /projects/{id}/documents` that takes any supported file, classifies it unless the caller passes `source_type`, parses it with the router, and stores the evidence. Make evidence IDs unique and stable across a project: the route assigns each file its `file_index` from a per-project counter that never reuses a number, even after a delete, and the evidence store rejects a duplicate ID with a clear error. Two ticket CSVs can both contain `T-0001`, so prefix ticket IDs with their file number when they would collide (for example `F03:T-0001`), and test that case. Build `evals/datasets/doc_types_v1/` with 30 small labelled files (5 per type, varied formats and messy formatting) and an eval that reports accuracy and a confusion table. Target 95%. Run it 3 times and add the row to the README. Update the routing ADR with the result.

## Session 12: the messy, mixed golden dataset

ADR 0001 promised a messier dataset to check that template phrasing wasn't making the task too easy. This is it, and it spans every source type.

> Create `evals/datasets/clinic_mixed_v1/` for the CareSlot app:
> - 60 hand-written support tickets with typos, mixed languages (some Hinglish), long rambles and one-word complaints. No templates.
> - 4 user interview transcripts (patients, a parent booking for a child, a clinic receptionist), 30 to 60 turns each.
> - 2 internal meeting notes (product sync, support escalation review).
> - 1 front-desk SOP with numbered steps.
> - 1 requirements doc for a planned "family accounts" feature.
> - 2 one-line ideas from the founder.
>
> Plant 10 problems with an answer key in `planted_problems.json` listing the evidence IDs for each. At least 3 problems must appear in only one source type (one only in interviews, one only in the SOP), and at least 3 must appear across three or more types. Include 2 red herrings: things people complain about loudly in one meeting that no other evidence supports. Extend `run_evals.py` to ingest a whole folder through the router and to report found and covered per problem, plus a "cross-source" column showing how many source types each found problem cites. Run v3 with `--runs 3`, add the README row, and write an ADR on what the scores show.

Also in Session 12:

> Uploading the same file twice must not double-count evidence. Store a SHA-256 of each uploaded file and reject an exact repeat with a 409 that names the file number it duplicates. Test it.
>
> Add `evals/datasets/doc_types_hard_v1/` with 12 deliberately ambiguous files: an interview pasted without speaker labels, meeting notes that read like a requirements doc, an SOP written as prose, a ticket export with unusual column names, an idea long enough to look like a spec. Label each, run the classifier with `--runs 3` on both sets, and add the row to the README. Don't read `classify_v1.md` before writing these files.

Tip: run Session 12 in a session that hasn't seen `synthesize_v3.md`, so the dataset isn't written to suit the prompt.

## Session 13: Excel and Word inputs

Real teams keep ticket exports and idea backlogs in Excel, and meeting minutes in Word or PDF.

> Extend the parsers and the router:
> - **Tickets from Excel** (`.xlsx`): same column aliases as the CSV parser, reusing its logic rather than copying it. Read the first sheet that has a recognisable ID and body column, and record the sheet name in metadata. Skip blank rows. Treat dates and numbers as text.
> - **Ideas from a spreadsheet** (`.xlsx` and `.csv`): an idea backlog with one idea per row. Accept columns like `idea`, `title`, `description`, `summary`, plus optional `submitted_by`, `votes` and `date` kept as metadata. One Evidence per row with IDs like `I03-R012` (file 3, row 12). A single-cell sheet still works as one idea.
> - **Meeting notes and interviews from Word and PDF** (`.docx`, `.pdf`): reuse the text extraction in `document.py`, then hand the text to the transcript parser so speaker turns still become separate evidence.
>
> Use `openpyxl`. Reject old `.xls` files with a clear message asking for `.xlsx`. Update `preview.py` so the classifier can read `.xlsx` too, and add one `.xlsx` ticket file, one `.xlsx` idea backlog and one `.docx` meeting to `doc_types_v1` and the hard set. Add test fixtures for every new format, built by `make_fixtures.py`, and update the formats table in the README.

## End of week checklist

- [ ] v3 holds 8 of 8 on clinic_tickets_v2
- [ ] Every input type parses into cited evidence, including Excel tickets, Excel idea backlogs and Word or PDF meeting notes
- [ ] Doc-type detection at 95%+ on Haiku
- [ ] First score on clinic_mixed_v1, with the cross-source column
- [ ] Try it in Claude Desktop: add an MCP tool for documents next week, or ask Claude Code to do it as a stretch
