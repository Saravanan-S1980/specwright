# define_v1: real problems, judged features

This dataset tests the define stage (`backend/app/stages/define.py`). It has no answer key. Nobody wrote "the right user stories" for a problem, so a model judge scores the output against a rubric, and a person audits 15 of the judge's labels.

**Input.** `problems.json` is the 13 real problems from the `synthesize_v4` run on `clinic_mixed_v1.1` (the same base as `critic_v1`, without the injected faults). The evidence is the 350 items of `clinic_mixed_v1.1`. `python evals/datasets/define_v1/build.py` rebuilds the file, and a test checks the committed copy matches.

**Run.** `python evals/run_define_evals.py` (needs `SPECWRIGHT_API_KEY` and `VOYAGE_API_KEY`, about $2.30 a run). It defines all 13 problems, then the judge labels every story and every criterion. `--prompt define_v1` runs the older writing prompt. The folder name is the dataset, not the prompt: both prompts run on these same 13 problems.

## The rubric
`backend/app/prompts/define_judge_v1.md`, labels 0 to 2.

- **Story, evidence support.** 2: the cited items show the persona, the goal and roughly the benefit. 1: on topic but part of it is a guess. 0: not supported.
- **Criterion, testability.** 2: a tester could pass or fail it without asking. 1: one thing is vague. 0: can't be checked, or holds several behaviours.

## The audit
`audit.md` has 15 judgments drawn at random (8 stories, 7 criteria, seed 19) from the first run (`define_v1` prompt). The judge's label was hidden while the owner filled in the sheet, in chat on 2026-12-02. It is in `audit_key.json`. Re-running the eval keeps `audit.md` unless you pass `--force-audit`, so a sheet that was marked up isn't overwritten.

**Result.** The owner gave all 15 a 2. The judge agreed on 9 and gave a 1 on the other 6. It never rated an item higher than the owner did. The owner decided the judge's stricter standard is the right one, so the rubric stays `define_judge_v1`, and the way to raise the scores is to change the writing prompt, not the judge.

| # | Item | Judge's reason for a 1 |
| --- | --- | --- |
| 1 | Criterion, FT-13 | "Hidden or masked" allows two outcomes, so the expected display is ambiguous. |
| 2 | Story, FT-6 | No support member states their own wish, and the benefit restates the goal. |
| 5 | Criterion, FT-6 | It also checks the button is disabled before 60 seconds, which is a different state from the Given. |
| 10 | Criterion, FT-6 | Then adds a second action (tapping resend), so two steps sit in one criterion. |
| 13 | Story, FT-13 | The evidence shows retyping into billing but never mentions typing errors, so the benefit is inferred. |
| 14 | Story, FT-4 | The front-desk role isn't stated and "correct details" isn't in the cited items. |

What this does and doesn't show:
- All 15 verdicts are the same label, so there is no spread to compute a kappa from. Exact agreement is 9 of 15 (60%).
- It shows the judge is stricter than this reader, in one direction only. It doesn't show the judge is right: that is the owner's decision, not a measurement.
- The 6 disagreements fall into two kinds: a Then that holds more than one outcome (rows 1, 5, 10), and a story whose benefit or persona isn't in its cited items (rows 2, 13, 14). `define_v2` targets both (ADR 0025).
- The feature critic flagged 5 of the 6 items the judge rated 1, and none of the 9 items both rated 2.
- 15 items is a small sample.

## What this can't tell us
- The judge is a model, and it is the same model as the feature critic. It was checked against a person on 15 items, and the person accepted its stricter standard (see above).
- A judge that sees the writer's "assumption" label (`define_v2`) is a slightly different input from the one that graded `define_v1`, where no such label existed. The rubric is the same.
- One run per prompt, 13 problems.
- Evidence support is judged from the cited items only. It can't say whether better evidence exists that the writer didn't cite.
- Testability says a tester could check a criterion. It doesn't say the criterion is the right one.
