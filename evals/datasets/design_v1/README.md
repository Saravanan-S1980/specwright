# design_v1: a fixed accepted PRD, a design checked in code and read by an agent

This dataset tests the design stage (`backend/app/stages/design.py`). Nobody wrote "the right design" for these features, so two things score it: seven code checks (no model) and a design critic agent (Opus) that reads each feature's acceptance criteria against its flows. There is no judge rubric and no random audit. The thing to review is the flag.

**Input.** `prd.json` is the PRD that run 1 of the 2026-12-06 PRD eval wrote and fixed (94 of 94 sentences supported after two rounds) for the five features in `prd_v1/accepted_features.json`: FT-1, FT-4, FT-5, FT-8 and FT-13. That is 20 stories and 39 acceptance criteria on the synthetic clinic data. It is copied from the saved run, so a change in the PRD stage can't move the design numbers. `python evals/datasets/design_v1/build.py` rebuilds the file, and a test checks the committed copy matches. The design stage reads the PRD's scope, target users and non-goals, not its evidence.

**Run.** `python evals/run_design_evals.py` (needs `SPECWRIGHT_API_KEY`, no Voyage key). It writes `--runs` designs (default 2), runs the code checks and the critic on each, and saves a report, the JSON, each design as Markdown with its Mermaid flows, and `*_flagged.md` in `evals/results/`.

## The four numbers

| Number | What it is | Who computes it |
| --- | --- | --- |
| Code-check pass rate | Checks passed out of seven, over every run | Code |
| Criteria covered | Acceptance criteria that a screen state or a flow step names, of all of them | Code |
| Design critic flags | Criteria the critic says no flow lets a user satisfy, each with its reason | Opus agent (`agents/design_critic.py`) |
| Cost | Every model call of the run: screens, flows and critic, and the critic's share | The call trace |

## Reviewing the flags

`*_flagged.md` lists only flagged items: every code-check problem, every criterion the critic flagged and every review that didn't finish. A criterion that both the code check and the critic flagged is one item with both reasons. Each item has a line for your ruling:

- **right**: the design really falls short.
- **critic wrong**: the design does let a user do it.
- **criterion wrong**: no design could satisfy it (a system behaviour no screen shows, say).

Unflagged criteria aren't listed. Covered-by-tag isn't proof: a tag on a step is the writer's claim, and the critic is the check on it.
