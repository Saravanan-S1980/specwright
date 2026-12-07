# 0036: Add the reviewed items to Ledgerly's answer key

Date: 2026-12-07

## Context
ADR 0035 listed 13 untagged items that `synthesize_v5` cited on `expense_mixed_v1`, each with a reason it was flagged. I did not edit the key, because a key changed after the model answers is partly circular (ADR 0015). The owner reviewed each flag and ruled on it.

## Decision
The owner ruled on 2026-12-07. I made the changes and did not judge any item myself.

**Added to the key** (11 items, six problems):

| Problem | Items added |
| --- | --- |
| P1 approvals stall | M07-T002, M07-T003, M08-T006 |
| P2 receipt upload | M08-T002 |
| P3 no delegate | M07-T013, D09-P005 |
| P5 cost center | M04-T016 |
| P9 policy limit | D10-P008 |
| P10 split receipts | M07-T025, M07-T026, M07-T027 |

**Reviewed and not added** (the owner's call, recorded in the key as `reviewed_not_added`): D10-P005 (an SOP review step that doesn't say uploads fail) and M02-T004 (a hint of distrust that names no problem).

The new key lives in **`expense_mixed_v1.1`**. Files and manifest are copies of v1, and v1 is unchanged, so every v1 row keeps its meaning. Same pattern as `clinic_mixed_v1.1`: no generator, because running the v1 generator would rebuild the v1 key.

P9 now has an SOP step, so its source types are idea, SOP and ticket, not idea and ticket. That changes what "cross-source" asks of the model for P9.

## What the scores show
Sonnet 5.5, 3 runs each, `expense_mixed_v1.1`:

| Prompt | Found | Covered | Red herrings raised | Untagged items cited | Cost per run |
| --- | --- | --- | --- | --- | --- |
| `synthesize_v5` | 10.0 of 10 | 10.0 of 10 | 0 of 2 | 1.3 of 166 (1 to 2) | $0.0802 |
| `synthesize_v4` | 10.0 of 10 | 10.0 of 10 | 0 of 2 | 1.0 of 166 (1 to 1) | $0.0795 |

The only untagged items still cited are the two the owner ruled out: D10-P005 in all three v5 runs and M02-T004 in one.

## Alternatives considered
- **Edit v1 in place.** Old Ledgerly rows would silently mean something else.
- **Add every flag.** The owner judged two of them as not showing the problem. A key that follows whatever the model cites stops being a check.

## Consequences
- **The drop in untagged citations (10.7 to 1.3) is by construction.** I changed the key to match what the model cited, so that number says nothing about the prompt. Found and covered did not change (10 of 10 before and after). Compare prompts on v1.1 with each other, and don't compare v1 and v1.1 scores directly.
- This is the bias ADR 0015 named: the key now agrees with the model on the reviewed items because a person agreed with the model, not because the key was written first. The 2 rejected items show the review did say no.
- The cross-source column for P2 still reads "4 of 3", because D10-P005 stays cited and stays untagged by the owner's ruling.
