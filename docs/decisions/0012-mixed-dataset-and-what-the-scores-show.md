# 0012: A mixed, messy dataset, exact-repeat uploads, and what the first scores show

Date: 2026-11-29

## Context
ADR 0001 promised a messier dataset to check that template phrasing wasn't making synthesis too easy. Since then Specwright learned to read interviews, meetings, SOPs, requirements and ideas, so the check has to cover every source type. Separately, uploading the same file twice double-counted its evidence.

## Decision
- **`clinic_mixed_v1`**: 350 evidence items from 11 files, with 10 planted problems and 2 red herrings. Content is hand-written in `content_*.py` with hidden `{P1}` tags. `generate.py` strips the tags, writes the files, then parses them with the real router to build the answer key. The key therefore can't disagree with the IDs the pipeline produces.
- A `manifest.json` lists each file and its type in ingest order, so the eval ingests the folder through the router with no AI classification.
- **Design of the key**: 3 problems live in one source type (interviews, the SOP, tickets), 7 span three or more, and 2 red herrings are loud in a single meeting with no other support. The eval adds a cross-source column (source types cited by the matching problem, out of types planted) and counts red herrings raised as problems.
- **Exact repeats**: the store keeps a SHA-256 per file. A repeat is a 409 that names the file number it duplicates, checked before the classifier runs so a repeat costs no model call. Deleting a file frees its hash. Edited files hash differently and still go through.
- **`doc_types_hard_v1`**: 12 ambiguous files, each labelled with the type it could be mistaken for. Written without reading `classify_v1.md`.

## What the scores show
- `synthesize_v3` finds **9 of 10** in all three runs, covers 9 of 10, raises **0 of 2** red herrings, and every found problem cites every source type the key lists. Cross-source evidence is working: a problem in four source types is found and cited in all four.
- The one miss, **P7**, is the same every run: the front desk re-types intake and insurance details by hand. It lives in 3 steps of one SOP, and none of the three runs cites those steps for any problem. A problem with one document and three lines gets ignored. That is a prompt question, not a dataset flaw, and it is the next thing to test (for example: "a workflow that depends on a manual workaround is a problem even with a single source").
- I wrote the first answer key before seeing any result. The first scoring showed two flaws in **my key**, not the model: a meeting line mentioning chargebacks leaked a payment problem into a ticket-only problem (the cross-source column showed "2 of 1"), and about a dozen lines that plainly support a problem were untagged ("Reschedule button. Easy."). I fixed both and re-ran. Found and covered didn't change, untagged citations fell from 16.3 to 6.3. Both rows are in the README. The first row is the one that shows what the dataset looked like before I corrected it.
- Classifier: 100% on `doc_types_v1` and 100% on `doc_types_hard_v1` across 3 runs each. The hard set did not break Haiku, so I can't claim the boundary cases are solved, only that mine weren't hard enough. Real files from clinics are the next test.

## Alternatives considered
- Build the key by hand from IDs: simplest, but one parser change would silently break it.
- Let the model write the dataset: faster, but it would write in its own voice, which is what ADR 0001 warned about.
- Skip the manifest and classify with Haiku in the eval: mixes two stages in one score.
- Hash only the content text: a re-export with different whitespace would slip through, but byte-exact hashing is predictable and explainable.

## Consequences
- One run costs about $0.09 and 26 seconds, because the whole project goes to the model in one call. That will matter at 10x the data.
- Scores reflect the key I wrote. A model "miss" can be my mistake, so each surprising result needs a look at what it cited before it is trusted.
- SHA-256 catches byte-identical files only. The same CSV re-saved from Excel is a different file and still double-counts. Fuzzy dedupe by content is not solved.
