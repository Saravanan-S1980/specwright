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

**Result (2026-12-05).** The owner marked all 12 in chat and gave every one a 2. The judge agreed on 11 and gave a 1 on row 1 (`success_metrics`), for the 35-chat baseline that says the chats asked for a list when M08-T034 doesn't say what they were about. The judge never rated higher than the owner. Rows 3 and 4 had a label but no named fault, and are recorded as "none".

What this does and doesn't show:
- Exact agreement is 11 of 12 (92%). All 12 owner labels are the same, so there is no spread to compute a kappa from.
- The fault checks found less than the checker did. Rows 1, 9, 10, 11 and 12 each hold a sentence the citation checker flagged in the eval (the 35-chat baseline, the waitlist-chat question, the "depend on reminders" persona, the copay persona, "sending must change"), and the owner named no fault in any of them. The owner reads a sentence as grounded when its gist is in the item. The checker and judge read each clause. The owner then chose the clause-level standard (every clause of a fact sentence must be in its cited evidence, ADR 0027), so `prd_judge_v1` stays as it is.
- Row 12's `dependencies.4` (payment provider refunds) cites nothing. It is a choice, so code allows it, and the fault check was meant to catch exactly that kind of dependency. The owner didn't flag it.
- The judge and the checker are both Opus. This audit is the only check against a person, and it covers 12 of 18 judged sections.
