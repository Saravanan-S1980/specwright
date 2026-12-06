# 0028: A fix loop for flagged PRD sentences, accepting a PRD, and Choices to confirm

Date: 2026-12-05

## Context
Session 22, Part A. The Session 21 citation checker found 79 of 89 cited sentences supported. Each of the 10 it flagged added a clause the cited item doesn't say. The owner set the standard (ADR 0027): every clause of a `fact` sentence must be in its cited evidence. Until now a flagged sentence stayed in the PRD, flagged, for the PM to deal with.

The brief asks for a loop: send each flagged sentence back to the PRD writer with the checker's reason and the cited evidence, ask for a corrected sentence (drop the clause, cite an item that supports it, or turn it into an open question), re-check only the rewritten sentences, stop after two rounds or when nothing is flagged, and record every round in the PRD's version history. It also asks for a code check that every uncited `choice` sentence appears in open questions. The owner added two decisions: a PRD can be accepted (`POST /projects/{id}/prd/{version}/accept` and an `accept_prd` tool), and acceptance is refused while a code check fails or a checker flag is open, with the reasons named. And code, not the model, copies each uncited choice into the open questions, in a group called "Choices to confirm", apart from the evidence gaps.

## Decision
**The writer fixes, code decides what a fix may be.** `stages/prd_fix.py` sends all flagged sentences of a round in one call to Sonnet (`prd_fix_v1`): the flagged sentences with the checker's reasons, and the evidence the writer was allowed to cite. It answers with one correction per sentence: `corrected` (new text and IDs) or `open_question` (a question). Code applies a correction only if it is allowed:
- the ref must be a sentence that was flagged this round, so the writer can't edit anything else,
- every ID it cites must be one the writer was shown and that exists,
- a fact must keep at least one citation, and a corrected sentence **keeps its kind**: there is no `kind` in a correction. A choice with no citation is never read by the checker, so letting a fact turn into one would make a flag disappear without a fix,
- an open question must end with a question mark, and it can only leave a section that keeps another sentence (a metric's baseline can always go: the Markdown prints "No baseline in the evidence."),
- a correction that changes nothing is refused.
A refused correction leaves its sentence flagged, with the reason recorded.

**Only the rewritten sentences are read again.** `check_prd` became a thin wrapper over `check_refs`, which reads any list of sentences. The loop reads the new ones, under the same cost budget as the first read. The checker is not asked about sentences it already passed.

**Findings follow their sentence, not its position.** A sentence that leaves a section moves every later ref in it (`problem_statement.3` becomes `.2`). Before a round the loop remembers which sentence object each ref points at, and after it looks each object up again. A finding for an object that was rewritten or removed is dropped, and the re-check supplies the new one. So `citations.findings` always describes the PRD as it was saved, and the old numbering never leaks into it.

**Every round is saved with the version.** `FixRound` (flagged refs, each correction with before and after, how many were read again, supported counts before and after, the re-check's cost, whether the writer failed) is a list on `CitationReport`, which is already a JSON column. No new column: the project has no migrations (ADR 0026), and a PRD saved before this change loads with an empty list. `GET /prd` history shows `supported_by_round` and `fix_rounds` for each version.

**Accepting.** `PrdStore.accept` refuses a version if any saved code check failed (naming the check and its first five problems) or any sentence the checker flagged is still flagged after the loop (naming the ref, the text and the checker's reason). The route answers 409 with those lines, 404 for an unknown version. It does not run anything again: it reads what the version was saved with, which is what the PM saw. Accepting twice changes nothing. Acceptance is a row in its own table (`prd_acceptances`) so an existing database gets it from `create_all` without a migration. A fact sentence the checker never read (`unchecked`, the checker ran out of steps) also blocks, with the line "Unread fact on summary.1: ... The checker never read it. Write the PRD again." The owner decided this after the first version: a fact nobody read is a claim nobody checked. A choice the checker never read doesn't block, because a choice makes no claim about the evidence.

**Choices to confirm, copied by code.** After the writer's draft, code copies every `choice` sentence that cites nothing, outside the open questions, into `open_questions` with `origin: "choice"` and `source_ref` saying where it came from. The Markdown shows two groups under Open questions, "Evidence gaps" and "Choices to confirm" (with a line saying nothing in the evidence backs them). The new seventh code check, `choices_listed`, confirms every uncited choice has its copy with the same text, so it catches a PRD edited after the copy. The loop rebuilds the copies after every round, because a rewrite or a removal changes what is uncited.

## Alternatives considered
- **Let the writer add the choices to its own open questions.** The brief's check would then fail whenever the model forgot, and the only fix would be to write the PRD again. Copying costs nothing and can't be forgotten, the same reasoning as for scope and assumptions (ADR 0027).
- **A fix call for each flagged sentence.** Simpler to apply. It costs more calls and loses the writer's view of the other flagged sentences in the same section, which it needs to avoid fixing two sentences the same way.
- **Re-read the whole PRD after each round.** The simplest loop and the fairest check. It costs the whole first read again every round, where re-reading two or three rewritten sentences costs a small fraction of that (the loop's six calls cost $0.0975 in the eval).
- **Let the writer relabel a flagged fact as a choice.** It would "fix" a flag in one step. It would also move an unsupported claim to where nothing reads it. Refused in code.
- **Block acceptance on stale features.** Arguably "not ready", and not in the owner's rule, so it doesn't block. The code checks already include `nothing_stale` at write time.
- **Re-run the code checks when accepting.** It would catch a feature that went stale or was edited after the PRD was written. It would also accept or refuse a version on checks the PM never saw. Ask first.

## Result
`prd_v1` on `clinic_mixed_v1.1`, five fixed accepted features, 2 runs (`evals/results/2026-12-05T17-09-34Z_prd_v1_prd_v1_claude-sonnet-5-5.md`, restored from the console log: the JSON and the rendered PRDs for this run were deleted by mistake):

| | Supported of read | Code checks |
| --- | --- | --- |
| Round 0, as written | 84 of 90 (93%) | not run before the loop |
| After round 1 | 89 of 89 (100%) | 14 of 14 |

Six sentences were flagged and one round fixed all of them: five corrected, one turned into an open question. Round 2 never ran in the live eval. The loop cost $0.0975 for both runs (6 calls), about a tenth of the $0.93 total. 0 numbers without a source.

The judge was lower than in Session 21: 11 of 18 sections rated 2, mean 1.61 (Session 21: 16 of 18, mean 1.89). The judge's reasons are mostly about what the writer chose to cover (a problem statement that leaves out the problem behind FT-13, goals with no matching problem) and not about the fixed sentences. One, "Q6 is an uncited scope decision, not a gap in the evidence", is about the sentence the loop moved into the open questions. The eval judges only the final PRD, so it can't separate the loop's effect from the writer's variance between runs. Round 0 here is 93% where Session 21 had 89% with the same prompt, so the writer's output varies from run to run and the two sessions' PRDs aren't a before and after of the loop. Compare round 0 with the last round inside one run, as the table does.

**Re-runs with before and after judging** (`evals/results/2026-12-06T13-27-59Z_*` and `2026-12-06T13-32-10Z_*`, fixer `prd_fix_v2`, judge `prd_judge_v2`, two runs each):

| | Supported, round 0 | After round 1 | Judge, rated 2 of 18, before | after |
| --- | --- | --- | --- | --- |
| Re-run A | 75 of 81 | 81 of 81 | 13 | 13 |
| Re-run B | 76 of 84 | 84 of 84 | 11 | 9 |

14 corrections, all in round 1, round 2 never ran. The loop cost $0.0927 and $0.1214. Six section labels moved between before and after. Four of them were on sections whose text didn't change (risks twice, non_goals once, success_metrics once), so the judge gives different labels to the same words. The two sections the loop edited both went up. The judge is too noisy at 18 sections to say the loop helped or hurt. The before scores (13 and 11) are as low as the after scores, so the loop doesn't explain why the judge rated fewer sections 2 than in Session 21. The rubric also changed to v2 in these re-runs, so it isn't the same scale as Session 21's 16 of 18.

**The section judge is too noisy to decide anything at this sample size.** Across the three re-runs (54 sections rated twice), 9 labels moved between before and after, and 6 of the 9 were on sections the loop never edited: the same words got a different label. Rate a section twice and it can move a full point by itself, which is as large as any effect the loop could have. With 18 sections per eval, a difference of two or three sections is noise. The report still prints the judge's numbers, with a note saying not to use them. What decides whether a change helps is the corrections themselves, read by a person, and the supported counts per round. The judge needs many more PRDs per eval, or a repeat-and-vote design, before it can rank two versions.

## Consequences
- **100% is the checker agreeing with the writer's rewrite of the checker's own flag.** The writer sees the reason, and the checker is the same Opus that raised it. A rewrite can satisfy the checker and still read badly: the eval has "Support had about 35 chats this month, in answer to the count of people asking to join a list." The six rewrites are the rows to read by hand, not the 89.
- **A sentence the loop weakened is still a fact the PM approved by accepting.** The loop drops clauses, so the PRD says less. That is the point, and it can also cost sections the judge rated 2 before.
- **The loop doesn't use the choices_listed check, it maintains it.** If a later change adds a sentence kind, `uncited_choices` is the one place to teach.
- **"Choices to confirm" can be long.** Every uncited goal, non-goal, target, measurement, risk and dependency is copied. In the eval PRDs that is most of the choice sentences. The group is a list to read, not a gate: nothing blocks on it.
- **Accepting reads saved checks.** A feature edited after the PRD was written doesn't stop that PRD from being accepted. Write the PRD again, as the saved-version rule always said.
- **The cost of the writer's two calls per round isn't in `cost_usd`**, like the write itself. The eval measures it from the trace.
- **Two follow-ups the owner asked for.** (1) The fixer got one more rule, in `prd_fix_v2` (v1 is untouched): a rewrite must read as naturally as the sentence it replaces, in plain PM wording, with no clause bolted on, and a clumsy sentence goes to the open questions instead. `prd_judge_v2` marks awkward sentences down in the section they sit in, even when every clause is supported, and applies the rule to every sentence, so a PRD judged before the loop and after it is judged by the same rule. (2) The eval now keeps a copy of each PRD after the first check and before any fix, and the judge rates both, so the loop's effect on the judge's labels is measured inside one run instead of across two sessions. That costs one more judge call per PRD.
- **The judge is a model reading the same writer's output.** A before and after on one PRD removes the writer's variance. It doesn't remove the judge's: it can rate the same text differently twice. The two eval re-runs below give a rough feel for that.
