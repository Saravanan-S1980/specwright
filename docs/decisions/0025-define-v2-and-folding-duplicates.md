# 0025: define_v2 fixes the audit's faults in the writing prompt, and duplicates fold into one feature

Date: 2026-12-02

## Context
The audit of ADR 0024 gave the judge's stricter standard the last word. Its six disagreements with the owner were two faults: a Then that holds more than one outcome, and a story whose "so that" or persona isn't in the cited items. The owner asked for the writing stage to fix both, instead of loosening the judge.

The owner also asked for the other open item from ADR 0024: a problem the critic calls a duplicate (`merge_with`) should be folded into the feature of the problem it duplicates.

## Decision
**`define_v2.md` replaces `define_v1.md` as the default.** `define_v1.md` stays on disk so its numbers can be reproduced. Three rules, each aimed at a fault the judge found:

1. **One behaviour per Then.** The prompt says what breaks the rule, with the audit's own cases: two outcomes joined by "and", a second action, a second state checked at once, and "hidden or masked". It tells the writer to ask whether the criterion could fail for two reasons, and to split it if so.
2. **The "so that" comes from the cited items or is labelled.** `UserStory` has a new optional field, `assumption`. If no cited item says why the benefit matters, the writer must say what it assumed in one line. Code reports labelled stories in the feature's `warnings`, so the PM sees every guess. I chose a label over a ban because a story the evidence supports in its want but not its reason is still useful, and a labelled guess is easier to fix than a hidden one.
3. **The persona is named in the evidence.** The prompt tells the writer to use the persona's words from the cited items and never to give a story to a persona no cited item involves. The writer now sees each item's `speaker` (the brief used to leave it out), because a name in an interview is who is talking.

The judge sees the `assumption` line in the story it grades, because the PM sees it. The rubric didn't change.

**Folding duplicates, in three phases.** `define_features` now runs the problem critic on every selected problem first, then groups, then writes. A problem folds into another when the critic's verdict is `merge_with` pointing at a problem that is also selected and not dropped.
- The feature has `problem_ids` with the target first, and `folded` lists each merged problem with the critic's reason. Its ID is the target's (FT-n).
- The writer gets every problem, every critic note and the evidence the critic vouched for in all of them, the target's first.
- RICE: Reach counts the distinct items, Impact is the highest severity among the problems, and Confidence uses the target's verdict, because the others are copies of it. Spread is counted over all the evidence, so folding can raise confidence by adding source files.
- A chain (A into B, B into C) ends at C. A cycle (A into B, B into A) folds nothing: the critic's rule is to merge the smaller problem into the bigger, so a cycle means it contradicted itself.
- If the target wasn't selected, the duplicate gets its own feature and a warning naming the target. I didn't pull the target in: the user chose what to define. If the target was dropped, the duplicate stands on its own.

## Measured
The same 13 real problems, one run each, same judge and rubric.

| | `define_v1` | `define_v2` |
| --- | --- | --- |
| Criteria judged testable (2) | 74 of 100 (74%) | 90 of 98 (92%) |
| Criteria needing a question (1) / not testable (0) | 16 / 10 | 7 / 1 |
| Mean criterion label | 1.64 | 1.91 |
| Stories judged supported (2) | 38 of 45 (84%) | 37 of 44 (84%) |
| Stories below 2 | 7, none labelled | 7, 6 of them labelled as assumptions |
| Stories labelled as assumptions | not possible | 9 of 44, 3 of them still judged 2 |
| Mean story label | 1.844 | 1.841 |
| Feature critic flags the judge's sub-2 stories | 3 of 7 | 5 of 7 |
| Feature critic's story flags on items the judge rated 2 | 2 of 5 | 0 of 5 |
| Feature critic flags the judge's sub-2 criteria | 21 of 26 | 7 of 8 |
| Feature critic's criterion flags on items the judge rated 2 | 7 of 28 | 9 of 16 |
| Problem critic decisions | 12 keep, 1 downgrade | 13 keep |
| Cost of the run | $2.34 | $2.29 |

Folding didn't occur in this run: the critic kept all 13 problems. It is tested with scripted verdicts only.

What it shows:
- **Criteria improved a lot.** Untestable criteria fell from 10 to 1. Of the 8 criteria still below 2, one is a bundled Then (FT-4, criterion 8). The judge's reasons for the rest name an undefined detail: a later event the criterion needs but doesn't state, an amount the Given never gives, or a term like "full schedule" with no definition.
- **Story support didn't move: 84% both times.** What changed is that the guesses are visible. In `define_v1` all 7 stories below 2 hid their guess. In `define_v2` 6 of the 7 carry an assumption label, and 1 doesn't. By my reading of the judge's reasons, 3 of the 7 `define_v1` stories were about a persona's own wish or role, and 1 of 7 in `define_v2` was.
- **The rubric still gives a labelled assumption less than a 2** in 6 of 9 cases, as it should: a benefit not in the evidence isn't evidence support. It rated the other 3 as 2 despite the label. I haven't read those 3 closely, so I can't say whether the judge or the label is right.
- **The feature critic is now stricter than the judge on criteria.** More than half of its 16 criterion flags (9) were on criteria the judge rated 2. A PM will see some warnings that the judge wouldn't back.

## Alternatives considered
- **A `define_judge_v2` that accepts the owner's view.** The owner chose the other way: the judge's standard is right.
- **Ban stories whose "so that" isn't in the evidence.** Cleaner scores. It would delete useful stories (a front-desk want shown in the SOP, with a benefit only the writer can guess) and push the writer to invent evidence-shaped benefits. A label keeps the story and the guess apart.
- **Check the persona in code.** A match on the speaker's name finds nothing, because a role like "front desk" rarely appears in the item's own words. The check needs judgment, so it is a prompt rule for the writer and a judge criterion.
- **Always pull the target in when a duplicate is selected alone.** One feature for both, always. It defines a problem the user didn't pick, and costs more. A warning gives the user the choice.
- **Re-run `define_v1` to measure noise.** About $2.30. Not done.

## Consequences
- **One run per prompt.** The criteria gain (74% to 92%, 10 untestable to 1) is large enough that I don't think noise explains it. The story numbers are the same to within a story, which is the most a single run can say. I haven't measured run-to-run variation of either prompt.
- **Not audited.** The `define_v2` judgments were not checked by a person. The owner's audit was of `define_v1` output.
- **Criteria are capped at eight** in the prompt. Splitting bundled Thens uses that room. Mean criteria per feature went from 7.7 to 7.5, so the cap didn't visibly squeeze coverage, but a feature that needs more than 8 criteria would be cut short.
- **Folding is only tested with scripted verdicts.** No real run produced a `merge_with`. The first real use is where I'd look for surprises, such as a critic that merges the bigger problem into the smaller one against its own rule.
- **A folded problem's own critique is stored too**, so asking for it alone later reuses the `merge_with` verdict and the warning about the unselected target.
- **The `assumption` label is the writer's own word.** Nothing checks that a story with an empty label really has its benefit in the items. The judge is the check, and the 1 hidden guess in this run shows it can still slip through.
