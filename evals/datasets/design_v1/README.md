# design_v1: a fixed accepted PRD, a design checked in code and read by an agent

This dataset tests the design stage (`backend/app/stages/design.py`). Nobody wrote "the right design" for these features, so two things score it: eight code checks (no model), a fix loop and a design critic agent (Opus) that reads each feature's acceptance criteria against its flows. There is no judge rubric and no random audit. The thing to review is the flag.

**Input.** `prd.json` is the PRD that run 1 of the 2026-12-06 PRD eval wrote and fixed (94 of 94 sentences supported after two rounds) for the five features in `prd_v1/accepted_features.json`: FT-1, FT-4, FT-5, FT-8 and FT-13. That is 20 stories and 39 acceptance criteria on the synthetic clinic data. It is copied from the saved run, so a change in the PRD stage can't move the design numbers. `python evals/datasets/design_v1/build.py` rebuilds the file, and a test checks the committed copy matches. The design stage reads the PRD's scope, target users and non-goals, not its evidence.

**Surfaces.** Eight criteria carry a surface the owner ruled on (`surface_rulings.json`): FT-4.AC6 system, FT-4.AC7 screen, FT-4.AC8 message, FT-5.AC4 system, FT-5.AC5 message, FT-5.AC6 screen, FT-5.AC7 system, FT-8.AC8 system. `build.py` saves them on the features with `FeatureStore.set_surfaces` as "owner", and `surface_edits.json` is the edit log. The other 31 criteria have none, so the design stage classifies them and marks the uncertain ones.

**Run.** `python evals/run_design_evals.py` (needs `SPECWRIGHT_API_KEY`, no Voyage key). It writes `--runs` designs (default 2), classifies each criterion's surface (the PRD predates surfaces), runs the code checks and the critic, then the fix loop (failed checks and critic flags go back to the writer, up to two rounds) on each, and saves a report, the JSON, each design as Markdown with its Mermaid flows, and `*_flagged.md` in `evals/results/`.

## The numbers

| Number | What it is | Who computes it |
| --- | --- | --- |
| Code-check pass rate | Checks passed out of eight, before the fix loop and after it | Code |
| Screen and message criteria covered | Screen criteria named by a state or step, message criteria named by a template, of all of those | Code |
| System criteria | Counted apart, each with a test note. Not counted as uncovered | Code |
| Design critic flags | Screen and message criteria the critic says the design doesn't let a user satisfy, each with its reason | Opus agent (`agents/design_critic.py`) |
| Uncertain surfaces | Criteria the classifier wasn't sure of | Sonnet classifier |
| Cost | Every model call of the run, and the critic's share | The call trace |

## Reviewing the flags

`*_flagged.md` lists only what is still flagged after the fix loop: each remaining check problem, each criterion the critic flagged, each review that didn't finish and each uncertain surface. A criterion that both the code check and the critic flagged is one item with both reasons. Each item has a line for your ruling:

- **right**: the design really falls short.
- **critic wrong**: the design does let a user do it.
- **criterion wrong**: no design could satisfy it.
- For a surface: which of screen, message or system it is.

Unflagged criteria aren't listed. Covered-by-tag isn't proof: a tag on a step is the writer's claim, and the critic is the check on it.
