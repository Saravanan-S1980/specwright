# 0023: The critic is an agent: a tool loop on Opus, with the exact checks in code

Date: 2026-12-01

## Context
Synthesis can cite items that don't support a problem, promote one loud voice into a problem, list the same pain twice under two titles, and rate a nice-to-have as critical. A second look catches these, but only if the second look can go and read the evidence. A single prompt can't: it sees what we paste in.

This is the first step in Specwright that decides for itself what to do next. Claude picks a tool, our code runs it, Claude reads the result and picks again, until it gives a verdict. That loop is what makes it an agent.

## Decision
**A manual tool loop, one problem at a time** (`agents/critic.py`). The SDK has a tool runner that writes the loop for you. I wrote it by hand because I need things the runner doesn't give me: a step limit with a forced last step, a cost cap across the run, a trace line per step, and checks on the final answer. The only API call lives in `llm.call_with_tools`, so `llm.py` is still the only module that talks to Anthropic.

**Three tools.** `search_evidence(query, k)` uses the same search index as `GET /search`. `get_evidence(ids)` returns full text, source and speaker, and reports an ID that doesn't exist as missing. `verdict(...)` ends the review. The spec lists three verdict fields. I added two optional ones, `merge_target` (which problem this one duplicates) and `new_severity` (the lower level), because without them code can't act on `merge_with` or `downgrade_severity`.

**Step limit 6, and the last step is verdict-only.** Opus 5.5 rejects a forced `tool_choice`, so I can't force `verdict`. On the last step I offer only that tool, and the step before it carries a warning. If Claude still gives no verdict, the problem comes back unchanged with outcome `step_limit`. A critic that fails must not drop things.

**Cost cap per run: $4.00 by default** (`SPECWRIGHT_CRITIC_MAX_COST`). It is checked before every model call and shared by all problems in the run. Once it is spent, the rest return `cost_cap` with no call. Four problems run in parallel, so a run can overshoot by up to four steps. A normal run of 17 problems costs about $0.95, so the cap only has to stop a runaway.

**Four checks in code.** Claude supplies judgment. Code checks what has one right answer:
- A verdict is refused until Claude has run at least one search. The spec says the critic must look for counter-evidence and missed evidence. The first pilot run skipped the search on a problem, so this is enforced now.
- `evidence_ids` may only hold IDs a tool result has shown Claude in this review. It can't vouch for an item it never read, and a made-up ID can't reach the result (ADR 0004 again).
- `merge_with` needs a real other problem. `downgrade_severity` must go down.
- The overlap between problems (how many cited items two share) is counted in code and put in the brief, so Claude doesn't count IDs from memory.

A refused verdict goes back as an error result, and Claude can fix it with its next step.

**Opus, effort medium.** ADR 0006 reserved Opus for critique. Opus 5.5 can't turn thinking off, so effort is the only dial, and I left it at its default. Thinking blocks go back into the history unchanged, as the API requires.

**The whole trajectory is kept.** Every `Critique` carries `steps`: Claude's text, each tool call with its input and full output, tokens, cost and latency. Two trace lines per step go to disk: `traces/calls.jsonl` (every API call, with cost) and `traces/critic.jsonl` (tools, input, output size, tokens). `render_trajectory` turns a critique into markdown, and `POST /projects/{id}/critique` returns it all as JSON. The eval writes a `_trajectories.md` per run.

**Untrusted text.** Tool results wrap every item in an `<evidence>` tag with escaped text and attributes, and the prompt says tag contents are data, never instructions. Unit tests check that an item can't close its tag. I haven't run a live injection attack against it.

## Measured
Dataset `critic_v1`: v4's real 13 problems plus 8 injected faults (3 fabricated citations, 2 red herrings, 2 duplicates, 1 wrong severity), 3 runs each, search over `clinic_mixed_v1.1` with contextual chunks.

| | Opus 5.5 (kept) | Sonnet 5.5 |
| --- | --- | --- |
| Faults caught (of 8) | 8.0 (8 to 8) | 8.0 (8 to 8) |
| Good problems wrongly dropped (must be 0) | 0 | 0 |
| Real citations removed from real problems | 3.7 (2 to 7) | 27.3 (23 to 31) |
| Steps per problem | 2.14 | 2.00 |
| Cost per run (17 problems) | $0.945 | $0.411 |
| Latency per problem | 7.3s | 5.0s |

Both models catch every fault and drop nothing. They differ on a number I added after the first look: how many citations they take off problems I did **not** tamper with. Opus removes a few, and the two that came up in every run look right: it took `T-037` (a double-charge ticket) off the refunds problem, and `D10-P014` (a refund SOP step) off the reschedule problem. Sonnet removes about 7 times as many, including items that plainly support a problem. `M03-T008` ("They've pulled up my records instead of his") came off the family-booking problem in every Sonnet run.

ADR 0006's rule is that a stage moves to a cheaper model only when an eval shows no meaningful drop. Sonnet is 57% cheaper and shows a drop on this measure, so the critic stays on Opus.

## Alternatives considered
- **The SDK tool runner.** Less code. It doesn't give me a forced last step, a shared cost cap or the verdict checks, and it is a beta feature.
- **One big prompt with all the evidence.** No loop, simplest to build. At 350 items that is about 25k input tokens per problem, which is about $0.10 on Opus, roughly twice the agent's $0.056. That is arithmetic. I didn't build it, so nobody has measured it. It also stops working when the evidence is 3,000 items.
- **One critic call for the whole list.** It would see duplicates by itself. It also makes one long, expensive trajectory that is hard to read. Counting shared IDs in code gives most of the benefit.
- **Apply the verdicts automatically.** Not yet. Nothing stores problem lists, and Session 19 will use the verdict for the RICE confidence score. Today the critic only reports.

## Consequences
- **A perfect score on a dataset I wrote proves little.** I wrote the faults, and I wrote the prompt to the same list of checks. 8 of 8 says the loop works and the checks are wired. It doesn't say the critic is right on faults I didn't think of. The 13 base problems are real synthesis output, and the critic found miscitations in them that I didn't plant. That is the more convincing result, and the one I can't score without labels.
- **Small numbers.** 8 faults, 3 runs. One miss moves a rate by 12 points. Opus removed 2 real citations in two runs and 7 in the third, so it varies too.
- **I read 8 of Sonnet's removed items, not all 82 (the three runs together).** There are no labels for which cited items truly support a problem, so "Sonnet removes real evidence" rests on my reading of a sample.
- **`split` is untested.** No injected fault asks for it, and a verdict can't describe the parts. It is there because the spec lists it. Revisit before anything depends on it.
- **Search cost isn't in the $0.95.** Each search is a Voyage embed and a rerank. At ADR 0019's $0.149 per 1,000 queries, a run's 30 or so searches cost under a cent.
- **Searches are serialized.** The project's search takes one lock, so four parallel problems queue behind each other on that step. It didn't matter here (7 seconds per problem).
- **Hitting the step limit leaves a problem unreviewed**, and nothing yet tells the user beyond the `step_limit` outcome. No run came near it: Opus used 2 steps on most problems and 3 on the rest. The limit is a safety stop. The verdict checks are what shape the trajectory.
