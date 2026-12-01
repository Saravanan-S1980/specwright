# define_v1: real problems, judged features

This dataset tests the define stage (`backend/app/stages/define.py`). It has no answer key. Nobody wrote "the right user stories" for a problem, so a model judge scores the output against a rubric, and a person audits 15 of the judge's labels.

**Input.** `problems.json` is the 13 real problems from the `synthesize_v4` run on `clinic_mixed_v1.1` (the same base as `critic_v1`, without the injected faults). The evidence is the 350 items of `clinic_mixed_v1.1`. `python evals/datasets/define_v1/build.py` rebuilds the file, and a test checks the committed copy matches.

**Run.** `python evals/run_define_evals.py` (needs `SPECWRIGHT_API_KEY` and `VOYAGE_API_KEY`, about $2.30 a run). It defines all 13 problems, then the judge labels every story and every criterion.

## The rubric
`backend/app/prompts/define_judge_v1.md`, labels 0 to 2.

- **Story, evidence support.** 2: the cited items show the persona, the goal and roughly the benefit. 1: on topic but part of it is a guess. 0: not supported.
- **Criterion, testability.** 2: a tester could pass or fail it without asking. 1: one thing is vague. 0: can't be checked, or holds several behaviours.

## The audit
`audit.md` has 15 judgments drawn at random (8 stories, 7 criteria, seed 19). The judge's label is hidden. It is in `audit_key.json`, so don't open that file until you have labelled the sheet. The sample was drawn from the run saved as `evals/results/2026-12-01T16-13-56Z_define_v1_define_v1_claude-sonnet-5-5.json`. Re-running the eval keeps `audit.md` unless you pass `--force-audit`, so a sheet you have marked up isn't overwritten.

## What this can't tell us
- The judge is a model, and it is the same model as the feature critic. Until the audit, nobody has checked it against a person.
- One run, 13 problems.
- Evidence support is judged from the cited items only. It can't say whether better evidence exists that the writer didn't cite.
- Testability says a tester could check a criterion. It doesn't say the criterion is the right one.
