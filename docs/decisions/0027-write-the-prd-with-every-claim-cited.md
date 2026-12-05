# 0027: Write the PRD with every claim cited

Date: 2026-12-02

## Context
Session 21. The brief asks for a PRD written from the accepted features, their problems and the evidence, with every factual sentence carrying evidence IDs. It asks for code checks with no model (IDs exist and aren't stale, every section is present, every accepted feature is in scope unchanged, every number is in the cited evidence or marked as a target), then a citation-checker agent that reuses the critic's loop, tools and budget. It also asks for two routes, an MCP tool, an eval and an Opus judge.

Four things in the brief needed a reading. "Every number appears in the cited evidence or is marked as a target": a PRD is prose, so "marked" has to be a field code can read. "The accepted features with stories and criteria, as approved, not rewritten": a model asked to copy text will sometimes paraphrase it. "Every labelled assumption from the stories lands in open questions": the same risk. And "reusing the critic's loop": there are already two loops (`critic.py`, `feature_critic.py`), and they are near copies.

## Decision
**A sentence is a `fact` or a `choice`.** Every sentence the model writes is an object with `text`, `kind` and `evidence_ids`. A fact says what the evidence shows: it must cite at least one item, and every number in it must be in a cited item. A choice is something the team decides or proposes (a goal, a target, a risk, a question), so it may hold any number. That one field is the "marked as a target" of the brief, and it lets code check numbers without reading the sentence. The prompt (`prd_v1`) tells the writer what each kind means and that a present-tense claim inside a choice must be split out as a fact.

**Code writes scope, the assumptions and the appendix.** The model returns a `PrdDraft` with the seven sections that need judgment. Code then copies the accepted features into scope as deep copies, adds one open question per labelled story assumption, and builds the evidence appendix from the store. So "unchanged" and "every assumption listed" are true by construction. The `scope_unchanged` and `assumptions_listed` checks still run, because they catch a PRD that was edited later and the day someone moves scope into the model's hands. A test caught a real bug here while I wrote this: the first scope copy shared objects with the feature, so editing the PRD edited the approved feature.

**Six code checks, none calls a model.** `sections_present`, `citations_exist` (the ID exists, the writer was shown it, and a fact cites something), `nothing_stale` (no accepted feature and no problem behind one is stale), `scope_unchanged`, `numbers_sourced` and `assumptions_listed`. "Not stale" for an evidence ID can't be read off the ID itself: evidence has no stale flag, because a deleted or re-typed file removes its IDs. So a cited ID that is gone fails `citations_exist`, and a feature or problem that cited it fails `nothing_stale`.

**What counts as a sourced number.** Digits only, in one spelling ("1,200" and "1200.0" match), with evidence IDs and FT or PR names cut out first. A number is sourced if a cited item's text or title holds it, or if it equals the number of items the sentence itself cites ("12 tickets" with 12 IDs). Numbers in choices, in the approved scope and in code-added assumptions aren't the model's claims, so they aren't checked.

**The citation checker is a third agent that shares the loop's pieces.** `agents/citation_checker.py` imports `get_evidence`, `CostBudget`, `Step`, `ToolCall` and the step and effort settings from the critics. It has two tools, `get_evidence` and `submit_check`. Code checks the answer: every sentence is covered exactly once, and a sentence can only be called supported if every ID it cites was read. It reads the model's sentences that cite evidence, in batches of up to eight neighbours (so they tend to cite the same items), and the batches run in parallel under one budget with the critics' cap. It reports and never edits (ADR 0024). A sentence in a batch that didn't finish is listed as `unchecked`, not counted as supported.

**Every run is saved, with its checks, as the next version.** A failed check doesn't stop the save, and nothing refuses a PRD because the checker flagged sentences. The PM reads `code_checks` and `citations` and decides. The one refusal is the gate from Session 20: no accepted feature, a 409 with the counts, before any model call. `GET` returns the latest version and a one-line history of every version. The Markdown is saved with the version in its title, so it is exactly what was shown then.

**Evals use a fixed set of accepted features.** Five features from one saved define run, frozen in `evals/datasets/prd_v1`. A change in the define stage can't move the PRD numbers. The judge (Opus, `prd_judge_v1`) rates the nine written sections 0 to 2 and doesn't rate scope or the appendix, which code copies.

## Standard for a supported fact (owner's decision, 2026-12-05)
After auditing 12 judgments, the owner decided that **every clause of a fact sentence must be in its cited evidence**. A sentence whose gist is in the items but that adds a clause they don't say (a cause, a reason, a qualifier, a category such as "copay" or "asking for a list") is unsupported. This is the standard the citation checker prompt and `prd_judge_v1` already apply, and the owner chose it over the looser "gist" reading they had used while marking the audit. The prompts and rubric stay as they are.

For future audits, the owner reviews only the rows the checker or the judge flagged, with the flag's reason, and decides whether each flag is right. Rows nobody flagged aren't shown.

## Alternatives considered
- **Let the model write scope.** One schema, fewer parts. It would need a check that the model didn't paraphrase, and the only fix when it did would be to throw the PRD away. Copying in code costs nothing.
- **A fourth status for "target".** A `target` list next to the facts. Harder for the model to follow than one `kind` on each sentence.
- **Check numbers with the checker agent only.** No regex, no false positives. It is a model reading numbers, slow and sometimes wrong, for a job with one right answer. The agent stays as the net for what code can't see.
- **One checker run for the whole PRD.** Simplest. A PRD has 20 to 40 cited sentences and the loop's evidence reads would grow until one run ran out of steps, and one failure would lose every finding. Batches fail one at a time.
- **Refactor the three loops into one.** It would remove about 80 duplicated lines. It would also touch two tested agents in a session about something else, so I shared the pieces that were already shared (tools, budget, steps) and left the loops alone. It is the next cleanup if a fourth agent arrives.
- **Refuse to save a PRD whose checks fail.** Safer on paper. The PM would never see what failed and why. A saved, flagged version is more useful, and the checks are in the response.

## Result
`prd_v1`, two PRDs on `clinic_mixed_v1.1` with five fixed accepted features: 12 of 12 code checks passed, the checker found 79 of 89 cited sentences supported (none unread), 0 numbers without a source, and the judge rated 16 of 18 sections 2 (both `success_metrics` sections got a 1). It cost $0.83 for both runs. The ten flagged sentences each hold a clause the cited item doesn't say. The owner audited 12 judgments: all rated 2, the judge agreed on 11 and gave a 1 on one `success_metrics` row. The owner's fault checks missed clause-level over-reaches the citation checker flagged in 5 of the 12 rows, so the checker is stricter than a person reading for the gist.

## Consequences
- **The number check sees digits only.** A spelled-out number ("two hours") in a fact isn't caught by code. The checker agent is asked to check every number in a fact, and the eval counts what code finds, so the count of "numbers without a source" is a floor.
- **The count-of-IDs exemption can pass a wrong count.** "Five tickets" with five IDs cited passes even if the real number of tickets is higher. It is true of the items cited.
- **The checker doesn't read the scope.** The stories were already reviewed by the feature critic and approved by the PM, and code copies them.
- **Persona names aren't checked by code.** "Only personas named in the evidence" rests on the prompt, the checker (it reads each persona's description against its cited items) and the judge's rubric. A code check would have to match "front desk" to "receptionist".
- **The checker and the judge are the same model.** Both are Opus. Each is a different prompt, but agreement between them is weaker evidence than agreement with a person. The audit exists for that reason.
- **A PRD goes out of date.** It holds a snapshot of the accepted features. Edit a feature afterwards and the saved PRD still says what was approved then. Write again for a new version. Nothing marks an old version stale yet.
- **The writing call's cost isn't in the record.** `cost_usd` on a saved PRD is the checker's Opus calls, like define's `cost_usd`. The eval reads the full cost from the call trace.
