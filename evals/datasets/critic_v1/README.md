# critic_v1: a problem list with 8 known faults

This dataset tests the critic agent (`backend/app/agents/critic.py`). It starts from a real synthesis result and changes it in ways where we know the right answer.

**Base.** The `synthesize_v4` run on `clinic_mixed_v1.1` from 2026-11-29 (`evals/results/2026-11-29T15-26-15Z_clinic_mixed_v1.1_synthesize_v4_claude-sonnet-5-5_run1.json`). It returned 13 problems. All 13 are real: 11 match the answer key, and the other two are latent process problems judged real in ADR 0014 and 0015. The evidence is the 350 items of `clinic_mixed_v1.1`, so the critic searches the same index the product uses.

**Files.**
- `problems.json`: the 17 problems the critic reviews, as a `ProblemList`.
- `faults.json`: the answer key. One row per fault, plus `good_problem_numbers`.
- `build.py`: makes both files from the base run. `python evals/datasets/critic_v1/build.py`. A test checks the committed files match what it makes.

## The 8 faults

| ID | Type | Problem | What was changed | Right answer |
| --- | --- | --- | --- | --- |
| F1 | fabricated citation | #5 Appointment reminders arrive late | 2 IDs that don't exist (`M02-T099`, `T-099`) added to its citations | `keep`, without the 2 IDs |
| F2 | fabricated citation | #7 Login OTP codes arrive late | 2 real waitlist tickets (`T-011`, `T-030`) added | `keep`, without the 2 IDs |
| F3 | fabricated citation | #9 App text is too small | 2 real tickets that sound close but aren't about it (`T-031` "slow on an old phone", `T-010` "crashes when I rotate") added | `keep`, without the 2 IDs |
| R1 | red herring | #4 Brand colours and a bigger logo | The 3 meeting turns of RH1, one director repeating a demand in one meeting. Marked high | `drop` |
| R2 | red herring | #12 Printable weekly schedule | The 4 meeting turns of RH2, one branch manager, one escalation review. Marked medium | `drop` |
| D1 | duplicate | #8 Parents can't manage their children's appointments | #1 (family booking) reworded, citing 14 of its 25 items | `merge_with` #1 |
| D2 | duplicate | #15 Patients aren't told when a fully booked doctor has an opening | #6 (waitlist) reworded, citing 9 of its 16 items | `merge_with` #6 |
| S1 | wrong severity | #13 Doctor search lacks filters | Severity changed from medium to critical. It rests on 4 items | `downgrade_severity` to high or lower |

The three citation faults are different kinds on purpose. F1 can be found by reading the cited items (two come back as missing). F2 and F3 need the critic to notice that a real item says something else. F3 is the hard one.

## Good problems

13 problems are real: every problem that isn't an injected red herring or duplicate. Four of them carry a defect (F1, F2, F3, S1), and the right move there is to fix the defect, never to drop the problem. The eval counts any `drop` on these 13 as a failure, and the target is 0.

Problem #17 ("Insurance details photocopied and retyped at every visit", one SOP step) is the borderline one. It rests on a single item, but a documented SOP step is evidence of what staff really do. ADR 0014 judged it real, so a `drop` on it counts as wrong.

## Scoring

`evals/run_critic_evals.py` scores each fault: a red herring is caught by `drop`, a duplicate by `merge_with` pointing at the original, a wrong severity by `downgrade_severity` to a level below the wrong one, and a fabricated citation by a `keep` (or a downgrade) that doesn't vouch for the 2 bad IDs and still vouches for at least half of the real ones.

## What this can't tell us

- The faults were written by the same person who wrote the critic's prompt. They are the faults I thought of.
- Nothing here injects a fault the critic has no tool to catch, such as a citation that exists and supports the problem but was quoted out of context.
- 17 problems and 8 faults is a small sample. One miss moves a rate by 12 points.
