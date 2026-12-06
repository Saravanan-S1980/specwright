# 0033: Critic flags feed the fix loop, and a surface ruling is saved on the feature

Date: 2026-12-06

## Context
The owner ruled on the uncertain surfaces from the last eval and on the one critic flag that was right (FT-13.AC4: no flow edits and saves a policy number). Two things followed. A ruling that lives only in a report is lost the next time design runs and the classifier guesses again. And a flag the owner agrees with is a fault in the design, so it should go back to the writer the way a failed check does (ADR 0032), not wait for a person to rewrite a flow.

## Decision
**A ruling is saved on the feature.** `FeatureStore.set_surfaces(project, {"FT-4.AC6": "system", ...}, changed_by)` changes only the surface of the criteria named. It goes through `FeatureStore.edit`, so each feature gets a history row with who, when, the old criteria and the new ones, and an accepted feature stays accepted. It checks every ID before it saves any, so a typo can't leave half the rulings saved. The design stage already treats a surface set on a feature as certain and never asks the classifier about it, so a saved ruling stops the guessing. `PATCH` on `acceptance_criteria` does the same thing for one feature, and no new route was added.

**The eval dataset takes the rulings the same way.** `evals/datasets/design_v1/build.py` loads the five accepted features into a throwaway database, applies `surface_rulings.json` as "owner" through `set_surfaces`, and builds the PRD scope from the edited features. That models a PRD written after the edit. The compact log is `surface_edits.json`.

**Critic flags join failed checks in the fix loop.** A round sends the writer both lists, `<failed_checks>` and `<critic_flags>`. The count the loop compares is check problems plus critic flags plus criteria the critic couldn't review. After the writer answers, code applies the items to a copy, re-runs the checks, and asks the critic again, but only if something changed and the checks didn't get worse. A round is kept only if the total drops and the check problems don't rise. The loop returns the critic's report for the design it kept, and the saved cost includes every review it paid for, kept or not (`other_reviews_cost_usd`). Reviews share one cost cap.

**A flag is fixed by adding steps, not a second flow.** The check "exactly one flow per story" stands. For FT-13.AC4 the writer added a branch to the story's flow that edits the saved number, saves it and opens billing. `design_fix_v2.md` says so, and v1 stays frozen.

## Alternatives considered
- **Re-review only the features a round touched.** It would cut critic cost by about half. It needs the loop to know which feature a fix belongs to, and a flow fix can affect another feature through a shared screen. We re-review everything and revisit if cost matters.
- **Count flags only, and let a round raise check problems.** It would keep a round that fixes one flag and breaks a screen. A structural fault is a fact and a flag is a claim, so the facts can't get worse.
- **Let the loop edit criteria that look unsatisfiable.** A flag can be right about a criterion that no design could satisfy. That is the owner's call, so the loop can't change a criterion or its surface.
- **A new `PATCH` route for surfaces.** One more route for a thing `PATCH` already does. The helper is for scripts, tests and the MCP tools.

## Consequences
The first real run of the loop is one run on one PRD, so it shows the loop can work and nothing more. The critic that flagged the gap also judged the fix. It is the same model with the same prompt, so a kept round is the critic's opinion and a PM still reads the result. A critic that answers differently each time can also make a round look better or worse for no reason, and the "checks never get worse" rule is the guard against that.

Each kept round costs two more Opus reviews. A design that needs two rounds costs about three times the review cost of one that needs none.
