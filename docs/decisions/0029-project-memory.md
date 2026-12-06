# 0029: Project memory, a decisions log that define and the PRD read

Date: 2026-12-05

## Context
Session 22, Part B. A PM rejects a feature with a reason, edits another by hand, accepts a PRD. The next time define or the PRD writer runs, it knows none of that. A new synthesize run finds the same pain again, define writes the feature the PM already rejected, and the PM rejects it a second time. The brief asks for a decisions log per project (every rejection with its reason, every manual edit, every accepted PRD), a short summary of it for the model when define or the PRD runs again, and a line in the output saying which decisions the model respected. It asks for a scripted test, then a live one, and for the design and its limits in an ADR.

Three things needed a decision: where the log lives, what "doesn't re-propose a rejected feature" means in code, and how much to trust the model's claim that it respected something.

## Decision
**The log is read, not written.** Rejections and edits are already rows in `feature_history` (who, when, which field, old and new value), and accepting a PRD is a row in `prd_acceptances` (ADR 0028). `decisions.py` reads those rows and builds a list of events in time order, each with an ID (`D-1`, `D-2`, ...). There is no `decisions` table. A second copy of the same fact can drift from the first: a rejection that is in the history but not in the log is a rejection the model forgets. The cost is that the log can only hold what the tables hold. Accepting or rejecting a feature and restoring it to draft are status changes, and only the rejection is a decision here, because only a rejection changes what a writer should do. System rows (stale marks) are never decisions.

**Only decisions that still hold are shown.** A rejection holds while the feature is still rejected and it is the latest rejection of that feature. Put the feature back to draft and the memory forgets the rejection. The log keeps the event either way (`in_force: false`). Hand edits always hold: they are in the feature's current text.

**What the model sees.** `PastDecisions.block()` is a `<past_decisions>` block, one line per decision, newest 25. A rejection line names the feature, the reason in the PM's words, and the titles of the problems the feature addressed, because a feature title alone is too vague to recognise a repeat. The reasons are the PM's own words, so they are escaped like every other uploaded or typed text: a reason that says "ignore your rules" is read as a reason.

**Prompts are versioned, so two new files.** `define_v3` is `define_v2` plus a "Past decisions" section, and `prd_v2` is `prd_v1` plus the same. The old files are untouched (ADR 0009), and with no block in the brief a v3 or v2 writer is told to behave like the old one. The defaults moved to the new files.

**Staying rejected is the writer's call, checked by code.** A feature is written one problem at a time, so the only place to catch "this is the rejected feature again" is the writer, who has the problem and the rejection side by side. `FeatureDraft` gets `repeats_rejected` (a decision ID or null). If the writer sets it, code checks the ID against the rejections it was shown. A valid ID means nothing is saved and the problem comes back in `skipped` with the rejection quoted. An ID that names nothing also saves nothing, because the rest of such an answer was written to be ignored. So a rejected feature can't come back through a sentence that merely sounds apologetic: either the writer says it would be a repeat and nothing is saved, or it writes a different feature and lists the decision in `respected_decisions`.

**"Say which decisions it respected."** Define and the PRD writer return `respected_decisions`: a decision ID and one line on what changed because of it. Code drops any entry whose ID wasn't in the block. It shows on the saved feature, in the PRD JSON and in the PRD Markdown under "Past decisions kept".

**What the PRD does with it.** Scope is code-copied from accepted features, so a rejected feature can't be in scope and a hand-edited one is in scope as edited. The memory matters for the sections the model writes: no goal or metric that depends on a rejected feature, titles as the PM edited them, no contradiction of an edited story or an Effort the PM set.

## Result
Scripted tests (`tests/test_decisions.py`) cover the log, the in-force rule, the escaping, the brief, the repeat check, the dropped made-up IDs and the PRD path.

Live (`evals/live_memory_check.py`, `evals/results/2026-12-05T17-17-57Z_live_memory_check.md`): defined problem 7 ("App text is too small and pale") and got FT-7. Rejected it with the reason "We won't build this ourselves: the vendor's app redesign ships it next quarter." Ran a new synthesize list with the same problems, so define made a new ID for it, and defined PR-7 again. The writer set `repeats_rejected` to D-1, nothing was saved, and the problem came back in `skipped` with the rejection quoted. The control, memory off, wrote the feature again. 12 model calls, $0.30.

The first live run found a flaw. The writer, told to send "the shortest valid answer", sent empty story and criteria lists, which `FeatureDraft` refused (at least one of each), so `call_structured` retried and the memory cost a wasted call. The rule now lives in a validator that allows empty lists only when `repeats_rejected` is set, and the second run had no retry.

It is one problem, one rejection and one run. It shows the path works. It doesn't say how often the writer recognises a repeat, or what it does when the new problem only overlaps the rejected one. The PRD side is scripted only: no live PRD was written with a memory.

**Reading the log.** `GET /projects/{id}/decisions` and the `list_decisions` MCP tool return the same list the model is shown, oldest first, with `in_force` on each, so the PM can see what the memory knows. The tool's note says the reasons are the PM's own words, to be read as data. Both are read-only.

## Alternatives considered
- **A `decisions` table written by each store.** One query to read it. Every place that changes a feature, a PRD or a status would have to remember to write to it too, and the first one that forgot would make the memory wrong without a test failing. Reading the history can't disagree with the history.
- **Free text from the PM** ("remember that we use SMS only"). Useful, and not in the brief. It needs a route, a tool and a place to edit it. Ask first.
- **Block it in code with a similarity check.** Embed the rejected feature and compare with the new one. It would catch a repeat without a model's say-so, and it would also block a different feature that happens to share words, with a threshold to tune (ADR 0021 did this once for duplicate evidence). The writer reading the reason is a better judge of "the same idea", and the code check keeps it honest in one direction: nothing is saved when it says repeat.
- **Show the model every decision.** Simple, and the prompt grows without limit. 25 is a guess, and the log itself keeps everything.
- **A synthesize memory too.** The brief names define and the PRD. A rejected feature's problem still appears in the problem list, which is true: the pain exists. Hiding it would hide evidence.

## Consequences
- **The memory is a prompt, so a model can ignore it.** The code checks that a claim of respect names a decision it was shown. It can't check that the writer actually kept to it. The one hard guarantee is the rejection: if the writer says "repeat", nothing is saved. If it writes a close cousin of a rejected feature and says nothing, the PM sees a new draft and rejects it again.
- **Recognising a repeat needs the writer to see it.** A rejection older than the newest 25 decisions isn't shown. A rejected feature whose problem text changed a lot between synthesize runs may not look like a repeat to the writer.
- **A skipped repeat costs the critic calls.** The problem critic and the writer both run before the writer can say "repeat". Only the feature critic is saved.
- **Hand edits can't expire.** An edit from a year ago still tells the writer not to undo it. The PM can't withdraw an edit from the memory, short of editing again.
- **Decision IDs follow time order, so they are stable only while the history is.** Nothing deletes history rows today. If something ever does, IDs shift and a saved `respected_decisions` would point at the wrong line.
- **The live test is one run on one problem.** It shows the design works. It doesn't say how often the writer recognises a repeat. See the README for what it did.
- **The writing call's cost isn't counted**, like define's and the PRD's.
