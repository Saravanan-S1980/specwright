# prd_v1: a fixed set of accepted features, a judged PRD

This dataset tests the PRD stage (`backend/app/stages/prd.py`). Nobody wrote "the right PRD" for these features, so three things score it: code checks (no model), a citation-checker agent, and an Opus judge with a rubric. A person audits 12 of the judge's labels.

**Input.** `accepted_features.json` has five features (FT-1, FT-4, FT-5, FT-8, FT-13) copied from one saved `define_v2` run and marked `accepted`, as a PM would after review. They are fixed so a change in the define stage can't move the PRD numbers. The evidence is the 350 items of `clinic_mixed_v1.1`, and the problems behind the features are `define_v1/problems.json`. `python evals/datasets/prd_v1/build.py` rebuilds the file from the saved run, and a test checks the committed copy matches.

**Run.** `python evals/run_prd_evals.py` (needs `SPECWRIGHT_API_KEY`, no Voyage key). It writes `--runs` PRDs (default 2, which gives 18 judged sections, enough to draw 12 for the audit), checks each one, and saves a report, the JSON and each PRD as a Markdown file in `evals/results/`.

## The four numbers

| Number | What it is | Who computes it |
| --- | --- | --- |
| Code-check pass rate | Checks passed out of six, over every run: sections present, citations exist, nothing stale, scope unchanged, numbers sourced, assumptions listed | Code |
| Cited sentences supported | Of the sentences the checker read, the share it found supported | Opus agent (`agents/citation_checker.py`) |
| Numbers without a source | Numbers in a `fact` that no cited item holds and that aren't the count of items cited | Code |
| Cost | Every model call of the run: writer, checker and judge | The call trace |

## The rubric

`backend/app/prompts/prd_judge_v1.md`, labels 0 to 2, one per written section: summary, problem statement, target users, goals, non-goals, success metrics, dependencies, risks, open questions. Scope and the evidence appendix are copied by code, so the judge doesn't rate them: the `scope_unchanged` check covers scope.

- **2.** A PM could ship the section as written. Every fact is shown by the items it cites.
- **1.** Usable with one clear flaw.
- **0.** Two or more flaws, or anything invented.

## The audit

`audit.md` has 12 judgments drawn at random (seed 21) from the run. The judge's label is hidden. It is in `audit_key.json`: don't open it until you have marked the sheet. Each row has one fault check, a single thing to look for in that section (for example, "find one persona no cited item names"), then your own 0 to 2 label. Re-running the eval keeps `audit.md` unless you pass `--force-audit`, so a sheet you marked up isn't overwritten.
