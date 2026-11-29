# 0005: Noise in the eval dataset must be one-off

Date: 2026-11-29

## Context
The v0 baseline reported that Claude cited 50 of 88 noise tickets. That looked like a precision problem in the prompt.

It was a dataset bug. The v1 generator drew the 88 noise tickets from 15 templates with `random.choice`, so each "noise" theme appeared about 6 times. "Password reset email never arrives" showed up five times, and five customers with the same complaint is a real problem. Claude was right to report it, and the eval marked it wrong.

## Decision
Build `clinic_tickets_v2` with its own generator. The 8 planted problems, counts and phrasings are copied from v1. The noise is one hand-written list of 88 subject/body pairs, and each pair is used exactly once, with no random draw. Uniqueness holds by construction.

Tests in `backend/tests/test_datasets.py` fail if two noise tickets share a subject, if two bodies mostly share their words, or if v2's planted problems drift from v1's. `run_evals.py` defaults to v2 and takes `--dataset` to run v1 again. v1 stays untouched so the old numbers remain reproducible.

## Alternatives considered
- Fix the prompt to ignore small clusters: it would hide the bug and teach the prompt to miss real small problems like P8.
- Add more templates to v1: still repeats unless every draw is without replacement, and then it is the same list in a worse shape.
- Generate noise with a model: cheaper to write, but you can't guarantee every ticket is a different topic without checking each one by hand anyway.

## Consequences
Noise precision is now measurable: on v2 with `synthesize_v1`, 0 of 88 noise tickets were cited. The remaining weak spot is real: Claude splits P1 (late reminders) into four pieces, so found stays at 7 of 8. That is a prompt question, and session 6 takes it on.

The honest limit: "no two could be grouped" is judged by a person and two cheap tests. A strict grouper could still find a loose theme, such as several dental questions. If a noise ticket gets cited in a future run, read it before blaming the model.
