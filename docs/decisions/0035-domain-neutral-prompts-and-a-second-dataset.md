# 0035: Domain-neutral prompts, judges that take the domain as input, and a second dataset

Date: 2026-12-06

## Context
Specwright is a general tool. CareSlot, the clinic-booking app, is only the demo project in tests, evals and screenshots. But every eval used clinic data, and several product prompts held clinic examples ("patient", "appointment", "doctor's name"). Examples in a prompt pull the model toward that domain. They also leave a reader of the repo unable to tell the product from the demo.

## Decision
**1. Neutral product prompts, as new versions.** Every prompt the product runs by default now has a new version with its single-domain examples replaced. Old versions stay frozen, so old eval numbers stay reproducible. Short examples were swapped for neutral ones. Where a prompt needs a few, they rotate across a clinic, an expense-approval tool and an online store.

| Stage | Was | Now |
| --- | --- | --- |
| Classify | `classify_v1` | `classify_v2` |
| Contextualize | `contextualize_v1` | `contextualize_v2` |
| Synthesize | `synthesize_v4` | `synthesize_v5` |
| Define | `define_v4` | `define_v5` |
| PRD | `prd_v2` | `prd_v3` |
| PRD fixer | `prd_fix_v3` | `prd_fix_v4` |
| Citation checker | `citation_checker_v2` | `citation_checker_v3` |
| Design | `design_v2` | `design_v3` |
| Design surface | `design_surface_v1` | `design_surface_v2` |
| Design critic | `design_critic_v2` | `design_critic_v3` |

`critic_v1`, `feature_critic_v1`, `design_flows_v2` and `design_fix_v2` had no domain examples, so they stay. Field descriptions in `schemas.py`, `stages/design.py` and `stages/prd.py`, the tool field description in `agents/critic.py`, and docstrings in `app/` got the same treatment. They are model-facing too, because Pydantic turns them into the tool schema. The comments that cite where the 0.93 threshold was calibrated still name the clinic datasets, on purpose.

**2. Judges take the domain as input.** `define_judge_v2`, `prd_judge_v3` and `relevance_judge_v3` say "the product described in the `<dataset>` line" instead of "a health clinic's booking app". The line comes from a `description` field in the dataset's `manifest.json`, read by `dataset_description()` in `run_evals.py`. It is escaped like any other input, so it can't close its own tag. The older judge prompts stay frozen. `label_relevance.py` keeps each existing label set on the rubric that made it and takes `--judge-prompt relevance_judge_v3` for a new dataset.

**3. A guard test.** `backend/tests/test_prompts_are_domain_neutral.py` reads the default prompt of every stage from `config.settings` and fails if any contains `careslot`, `clinic`, `patient`, `appointment` or `doctor` (plurals included). It does not check old versions, eval judges, tests or datasets. A second test checks that the three current judges name no product.

**4. A second domain.** `evals/datasets/expense_mixed_v1/` is **Ledgerly**, a fictional B2B expense-approval app, with the same shape as `clinic_mixed_v1.1`: 10 planted problems (two latent) and 2 red herrings, in 298 items from 11 files. It is a little smaller than the clinic set (350) because the interviews and the SOP are shorter. I wrote it before I wrote or read any new prompt, and I built the key the way ADR 0012 did, from the real parsers.

**5. README wording** says Specwright is domain-neutral and that CareSlot and Ledgerly are fictional demo datasets.

## What the scores show
Same eval, 3 runs each, Sonnet 5.5 (README has the full rows):

| Prompt | Dataset | Found | Covered | Red herrings raised | Untagged items cited | Cost per run |
| --- | --- | --- | --- | --- | --- | --- |
| `synthesize_v4` | `clinic_mixed_v1.1` (earlier row) | 11.0 of 11 | 11.0 of 11 | 0 of 2 | 9.3 of 208 | $0.0984 |
| `synthesize_v5` | `clinic_mixed_v1.1` | 11.0 of 11 | 11.0 of 11 | 0 of 2 | 9.7 of 208 | $0.0983 |
| `synthesize_v4` | `expense_mixed_v1` | 10.0 of 10 | 10.0 of 10 | 0 of 2 | 10.3 of 177 | $0.0853 |
| `synthesize_v5` | `expense_mixed_v1` | 10.0 of 10 | 10.0 of 10 | 0 of 2 | 10.7 of 177 | $0.0830 |

No drop on the new domain, and no drop from neutral examples on the old one. The latent SOP-only problem (P7, the Friday re-keying) is found in every run, as the clinic equivalent is.

Two things this does not show. First, I wrote Ledgerly to be findable by a prompt like v4, so a perfect score is partly the answer key matching what I think a problem looks like. Second, 10 of 10 is a ceiling: a harder second domain would tell us more. I'd make the next one noisier, not bigger.

**The classifier did not move either.** `classify_v1` and `classify_v2` both score 33 of 33 on `doc_types_v1` and 14 of 15 on `doc_types_hard_v1`, with the same miss in all six runs (`request_tracker.xlsx`, an idea read as a ticket). That miss is not new, and `classify_v1` makes it too. The hard set now has 15 files where ADR 0012 described 12, which is why it no longer reads 100%. The classifier eval also named every result file `classify_v1`. It now names the prompt it ran (`--prompt` picks one).

## Flagged items, for your call

_Ruled on 2026-12-07: 11 of the 13 were added to the key as `expense_mixed_v1.1`, 2 were not. See ADR 0036. The table below is the list as it stood when I asked._
The scorer flagged nothing as a missing answer: no returned problem failed to match the key. It did flag **untagged items that the model cited** (10 or 11 per run, about 5% of the dataset). ADR 0012 found that the first key had such lines. I have not added any of them to the key. You decide whether each flag is right.

| ID | Item | Cited by | Runs | Why flagged |
| --- | --- | --- | --- | --- |
| M07-T002 | "An approver gets exactly one email when a claim is submitted. After that, nothing." | P1 | 3 of 3 | Plainly shows P1. I left it untagged. |
| M07-T003 | "No reminder, no escalation." | P1 | 3 of 3 | Same. |
| M08-T006 | "Second, approvals taking forever. Eleven tickets." | P1 | 3 of 3 | Counts P1 tickets. Supports it, adds no new fact. |
| M07-T013 | "And people share logins as a workaround." | P3 | 3 of 3 | Shows P3's workaround. I left it untagged. |
| D09-P005 | "Let an approver name a stand-in for a period of time..." | P3 | 1 of 3 | The goal line of the delegation doc. |
| M08-T002 | "Biggest bucket is receipts that won't upload. Fourteen tickets, six repeat contacts." | P2 | 3 of 3 | Counts P2 tickets. |
| D10-P005 | "4. Open the receipt image. Reject the claim if the image is missing or cannot be read." | P2 | 2 of 3 | A normal review step. It does not say upload fails. Probably a false flag. |
| M07-T025, M07-T026, M07-T027 | The product sync discussing the split-receipt work | P10 | 3, 3, 1 of 3 | Discusses P10, so it supports it. I left them untagged. |
| M04-T016 | "...I check the receipt is legible, the category is right, and I tidy the cost center." | P5 | 3 of 3 | Shows the cost-center recoding. A second P5 item in the finance interview. |
| D10-P008 | "7. Check the category and policy limit. Send back anything above the limit." | P9 | 3 of 3 | Shows the limit is checked after submission, which is P9's pain. Arguable. |
| M02-T004 | "Weekly, on Friday night. I batch everything because I don't trust the app on the road." | P6 | 1 of 3 | Hints at P6 but names no problem. Probably a false flag. |

These show the same pattern as ADR 0012: lines that support a problem and that I left untagged. If you agree with a flag, I add it to the key and re-score. Keeping the first key unchanged is the point of this table, because a key edited after the model answered is partly circular (ADR 0015). The cross-source column shows the same flags from the other side: P2 "cites 4 of 3 types" because of D10-P005, and P9 "3 of 2" because of D10-P008.

## The near-duplicate threshold, re-checked
`evals/calibrate_duplicates.py` now measures the second domain after the clinic numbers, with its own seed, so the clinic figures cannot change. Result: `evals/results/2026-12-06T17-49-31Z_duplicate_threshold.md`. The clinic figures reproduce within 0.001 of ADR 0021.

| On Ledgerly (217 items, compared with items in other files) | Result |
| --- | --- |
| Closest different-text neighbours | median 0.737, p90 0.851, p99 0.927 |
| Five highest | 0.990, 0.990, 0.927, 0.927, 0.912 |
| Flagged at 0.93 | 2 items: one pair, "Is it in the contract?" and "Is that in the contract?" |
| Copies caught at 0.93 | re-export 100%, lowercase 92%, reworded 100%, forwarded 70%, trimmed 60% |

The threshold **holds, with a thinner margin**. The pair at 0.990 is the same remark in two meetings, like the closing remarks that clinic data flags. The next pair is 0.927: a finance admin's interview answer ("I can't approve in their place, I email their manager") and SOP step 3 (the same fact in the process doc). That is two source types agreeing, which is evidence and should not be flagged, and it sits 0.003 under the line. On clinic data the gap was 0.02. Forwarded copies drop from 88% to 70%. I expect that is because the Ledgerly items are shorter, so the added "FWD:" text weighs more, but I did not test it.

I am not moving 0.93. One pair 0.003 away is a reason to watch the number, not to change it. Re-run the script when a third domain lands. If a corroborating pair crosses 0.93 there, that is the time to look at a per-source-type threshold (ADR 0021 already lists it).

## What I did not score
Only `synthesize_v5` and `classify_v2` were run against a model in this session, because the brief asked for those. `contextualize_v2`, `define_v5`, `prd_v3`, `prd_fix_v4`, `citation_checker_v3`, `design_v3`, `design_surface_v2`, `design_critic_v3` and the three new judges differ from their predecessors only in examples and the `<dataset>` line, and the test suite passes. But a changed example can still change model behaviour. Re-running the define, PRD and design evals (a few dollars each) is the check, and it is not done.

## Alternatives considered
- **Edit the old prompts in place.** Simpler, but every saved eval row would silently mean something else. ADR 0009 froze prompts for this reason.
- **Put the domain in the judge prompts by string substitution (`{domain}`).** It hides the product inside a template. A tag in the input shows up in the judge's trace, like every other input.
- **A denylist test over every prompt file.** Old versions would fail it by design. Checking the defaults is the real rule: what the product runs.
- **Have the model write Ledgerly.** Faster, but it would write in its own voice and with the new prompts' habits, which is what ADR 0001 warned about. A fresh answer key and the real parsers keep it honest.
- **A larger Ledgerly set.** It would match 350 items, but the extra bulk would be padding. The shape is what has to match.

## Consequences
- Every default prompt that named a domain changed, so every saved model run from before today used older versions. Their rows stay valid and say which version made them.
- `tests` that pinned default prompt names now pin the new ones, and a few check that the old version still loads.
- The classifier eval's filenames now carry the real prompt name. Earlier `classify_v1` result files stay as they were.
- The first answer key for Ledgerly is unaudited by a person. The flagged table above is the audit. Until you rule on it, "10 of 10" is a score against my key, not a verdict.
