# 0046: Spec weights, set by code where code can

Date: 2026-12-09

## Context
Session 33. The owner reviewed the first specs and found the weights inconsistent. The same kind of line was a `decision` in one feature and a `default` in the next. Worse, the "decisions per feature" count mixed three different things: real trade-offs, open questions, and evidence lines the citation checker had demoted. A PM looking at "14 decisions" could not tell how many were choices to make.

Two causes. The prompt never said where the line between a default and a decision sits. And the model was asked to weigh lines that code can already classify.

## Decision
**Code sets the kind where it can.** The model writes only `decision`, `default` or `none`. Code adds two more:
- `question`: every proposed open item. An open question isn't a choice, it is a thing nobody knows yet.
- `check`: every evidence line the citation checker demoted. It is a fact to verify, not a choice. Before this, a demotion became a `decision`.

A metric with no target moves to open items: the model sends `target: null` and code adds a `question` line, "Set a target for the metric ...". It used to invent a target and call it a decision. `check_basis` enforces it: a `question` can only be an open item, a `check` can only be a demoted line.

Decisions, questions and checks are reviewed one by one. Defaults are accepted a section at a time (ADR 0047).

**A tighter prompt, `specify_v3`.** `specify_v2` stays frozen. v3 changes one section, "The weight of a proposal". A `default` is what nearly any team would choose. Anything with a business trade-off is a `decision`: what happens on cancel or change, a fallback, a retry, a limit or cap, who may see, edit, approve or delete, how long data is kept, who is told what, and anything that costs money per use. It ends with "the same content always gets the same weight", and a worked example from an unrelated domain (a library desk), because a prompt written for one domain would fail the neutrality test.

**The eval reports weight flags.** Code can't judge a weight, but it can find the two signs of inconsistency. A `default` whose words name a trade-off (a regex over cancel, reschedule, fall back, retry, limit, cap, at most, permission, who can or may, can or may or only edit, approve or delete). And one line that two runs of the same feature weighted differently (matched by text similarity of 0.8 or more within a section). The report lists only flagged lines, each with the reason, per the owner's rule.

## Results
Two runs of five features, saved at `evals/results/2026-12-09T12-14-56Z_prd_v1_specify_v3_claude-sonnet-5-5_specify.md`.

| | v2 | v3 |
|---|---|---|
| Decisions per feature | 14.3 | 10.3 |
| Specs over the aim of 15 | 4 of 10 | 0 of 10 |
| Most in one feature | 20 | 13 |
| Evidence lines supported | 92% (111 of 120) | 92% (97 of 106) |
| Sections complete | 60 of 60 | 60 of 60 |
| Cost | $2.09 | $2.02 |

Weight flags in v3: 14 defaults that name a trade-off, and 2 lines weighted differently between the two runs.

**Read the first row with care.** The two numbers don't measure the same thing. v2 counted open items and demoted lines as decisions, v3 doesn't. Part of the drop is the new definition, not the prompt. I did not run v3's prompt under v2's counting, so I can't say how much of the drop is which.

**I changed the flag regex after seeing its first result.** The first version also matched "see" and "view", and flagged 21 defaults, many of them "who can see" read-only lines that nearly any team would default. I removed those two words and re-scored the saved JSON (no new model calls), which gave 14 plus 2. That is tuning to the data I was judging, so treat 14 as an upper bound on a looser net, and read the list yourself.

The 14 flags are in the report. Several are fair (a cap on active entries per patient, "at most one non-failed charge per key") and several aren't (a cancelled slot named in a data field's source). Whether a cap belongs under `configuration` as a default is the owner's call. I left all of them alone.

## Alternatives considered
**Ask the model to pick from five weights.** Simpler to write. It leaves the model deciding what code already knows, and it is how a demoted line got labelled a decision.

**Have code reweigh defaults that match the trade-off regex.** It would make the count look better. It also lets a regex overrule the writer on a judgment call it can't make, and the matches include false positives. The regex flags. It never changes a weight.

**Drop the defaults and review everything.** 49 proposals per feature, 30 of them defaults, is already a lot to read. A default accepted a section at a time still gets read, because the button names how many it takes and never covers more than one section.

## Consequences
The decision count now means one thing, and the aim of 15 is met in all ten specs. The weight flags are a net, not a verdict, and I only checked them on one dataset.

One thing to revisit: the weight is still the writer's word. Two runs agreed on all but two lines out of about 490, which is good, but it was 10 specs on one domain.
