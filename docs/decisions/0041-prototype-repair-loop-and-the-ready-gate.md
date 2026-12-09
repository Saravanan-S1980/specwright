# 0041: Repair the prototype with the same agent, keep a round only if it helped, and gate on `ready`

Date: 2026-12-08

## Context
Session 27 built the same accepted design twice and the two builds failed in opposite ways. Run 1 passed all five code checks and had 3 dead links (buttons under a modal that is open on load). Run 2 completed 20 of 20 flows and left 7 of 29 criteria untagged. Each check caught what the other missed.

So the loop runs both checks, and sends what failed back to the agent.

I asked before adding anything beyond the brief. The owner said to skip the vision run on the Session 27 builds (they were gone, because `prototypes/` is gitignored and the container was new) and run it on the loop-on builds from the eval instead. The owner also asked for each eval build's `dist/` to be saved, compressed, under `evals/results/`.

## Decision

### The loop (`prototype_builder.py`, `prototype_repair.py`)
1. The agent stops. Our code runs the five code checks and, if the build passed, the click-through (it reads `dist/`, so a failed build has nothing to click).
2. If anything the agent can fix failed, the **same agent** is resumed (`resume=<session id>`) with a message that lists every failure: each dead step with the step's action, its target screen and the browser's reason (which names the element covering it), each untagged story and criterion, each missing step and route, each network call, and the build error if the build failed.
3. The agent fixes `src/` and rebuilds. The checks and the click-through run again.
4. Up to 2 repair rounds (`SPECWRIGHT_PROTOTYPE_REPAIR_ROUNDS`, 0 turns the loop off).

### Keep or restore
Before a round, `src/` and `dist/` are copied beside the project folder. After it, `judge_round` compares the failures **by key**: `step:FT-1.S1:3`, `criterion:FT-1.AC4`, `route:SC-7`, `build`.

- Keep the round only if the total dropped **and** no key is failing that was not failing before.
- Otherwise copy the snapshot back, `dist/` included, so the files on disk are the build that was judged.
- A step is one key whether it is untagged, missing, covered or sends the click to the wrong screen. A step that goes from untagged to covered is still one failing step.
- One exception. If the build did not pass before the round, the click-through could not run, so its failures were never counted. A build that passes now is kept, even though the click-through then finds failures it had no chance to find before.
- If a round was undone, the next message says so and tells the agent to re-read its files. Its memory of that round's edits no longer matches the disk.

Every round is saved on the report: failures before and after, code checks, dead links, flows completed, turns, cost, kept or undone, and why. The Prototype tab shows them.

### The gate
`BuildReport.status` is `ready` only when the build passes, all five code checks pass, and the click-through ran with 0 dead links. Everything else is `needs_review`, with the remaining failures listed (`report.failures`). `failed` stays for a job that crashed before it had a report.

- A click-through that could not run (no browser) is never `ready`, and the agent is not told about it, because it cannot fix it.
- A `needs_review` build whose build passed is still served in the Prototype tab, with its failures beside it.
- Rows saved as `built` before the gate existed read as `needs_review` unless their report passes the gate. They were never clicked.

### One set of limits for the whole build
I measured the harness on 2026-12-08 with two cheap probes, because the brief says the loop must stay inside the cost cap:

| Setting | Behaviour on a resumed session |
| --- | --- |
| `ResultMessage.total_cost_usd` | **Cumulative** for the session. A round's cost is the difference. |
| `max_budget_usd` | Compared with that running total. A resumed call with a cap below the total ran one turn and stopped with `error_max_budget_usd`. So the same $3.00 covers the first build and every repair. |
| `max_turns` and `num_turns` | **Per call.** A repair gets `max_turns - turns used`. |
| `session_id` | The same on resume. |

The harness checks the cap after a turn, so a round can overshoot by one turn. A round starts only if at least $0.50 and 4 turns are left (`SPECWRIGHT_PROTOTYPE_REPAIR_MIN_BUDGET`, `..._MIN_TURNS`). The scripted harness in the tests behaves the same way, and one test runs a round into the cap.

### The click-through moved into the app
The loop needs it, and `backend/` can't import from `evals/`. `prototype_browser.py` and the click-through logic now live in `backend/app/` (`clickthrough.py`). The eval scripts import them from there and keep their reports. Playwright is a core dependency now. With no browser a build is `needs_review`, never `ready`.

### Saved eval builds
After each scored build the eval packs `dist/` and `design.json` into `evals/results/<name>_runN_build.tar.gz` (about 110 KB each; `evals/build_archive.py unpack` restores one). A later check then runs on the exact build that was scored. `design.json` is in the archive because the click-through and vision checks read it. `src/` was not in it at first, because the owner had asked for `dist/`. ADR 0042 adds it.

## Alternatives considered
- **Start a fresh agent for each repair.** It would have to re-read `design.json` and its own code. Resuming keeps what it knows.
- **Keep every round.** An agent that fixes three tags and breaks two routes would pass as progress. The two-part rule stops that.
- **Judge a round by checks passed (5 of 5) or by dead links alone.** Both are too coarse. 7 untagged criteria and 1 untagged criterion are both "traceability fails".
- **Let a model decide whether a round helped.** The checks already say it, in code, with no cost and no disagreement.
- **A repair-specific prompt version.** The brief did not ask for one. The repair message carries the new information, and prompt v1 is unchanged.

## Consequences
- **The loop has not met a real failure yet.** The eval built the same design twice with the loop on. Both builds passed all five checks, had 0 dead links and completed 20 of 20 flows at round 0, so no repair round ran. The Session 27 failures (3 dead links, 7 untagged criteria) did not reproduce in these two builds. The resume mechanics and the cost semantics were measured live with a toy session. The repair path, the restore and the message are tested with the scripted harness and, for dead links, a real browser on a page with a covered button planted in it. A live repair of a deliberately broken real build ran in the follow-up (ADR 0042).
- **Two builds are not a rate.** 2 of 2 ready at round 0 says the loop costs nothing when nothing is wrong ($0.69 and $0.58, 17 and 14 turns, inside the cap). It does not say how often the first build fails.
- The vision check now runs on whatever build is on disk or restored from an archive.
