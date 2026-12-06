# 0034: The web app only reads the API, and its browser tests replay saved runs

Date: 2026-12-06

## Context
Session 24 builds the web app (`frontend/`). Two things forced a choice.

1. **The API couldn't feed some screens.** There was no way to list or create projects, the critic's verdicts were thrown away after `POST /critique`, duplicate flags existed only in the upload response, and an answer's question turn was a rule inside the citation checker. The brief says every number and status on screen comes from the API and no logic is copied into the frontend.
2. **A click-through test needs models.** Without a key it has to script them, and a hand-written script would show placeholder text in the README screenshots.

## Decision
**Fix the API, not the frontend.** Six additions, each asked for and approved before it was built:
- `GET /projects` and `POST /projects`. A name, file count and last-changed time. The ID is made from the name. Two new tables (`project_info`, `duplicate_pairs`) so an existing database needs no migration, the same way `prd_acceptances` was added (ADR 0026). Stores call `touch_project` inside the transaction that changes something, so "last updated" can't drift from the data.
- `POST /projects/{id}/problems/critique` saves the critic's verdicts by problem ID (the table already existed for define). `GET /problems` returns each problem with its verdict, minus the step-by-step trajectory.
- `GET /files` returns each file's near-duplicate pairs (new item, matching item, similarity) and a count. A pair drops out when either item is deleted, and a re-typed file forgets its pairs because its IDs changed.
- `GET /projects/{id}/evidence/{evidence_id}` returns the item, a plain-words place ("Karthik, 08_meeting_support_escalation.md, turn 34") and the question before an answer, using the same `question_before` the checker uses. The panel shows what the checker saw.

**The browser only talks to the web app.** `next.config.ts` rewrites `/api/*` to the API, so there is no CORS setting and no host in the page code.

**Browser tests replay saved eval runs.** `backend/tests/replay.py` replaces every model call. It does not invent answers: the problems, features, PRD sentences, screens and flows are read from `evals/datasets/define_v1/problems.json` and the saved define, PRD and design runs. The four agents still run their real loops (the replay only answers each turn with a tool call, then a submit), so the code that checks an answer still runs. `tests/test_replay_pipeline.py` drives the whole path through the API in under two seconds, so a break in the replay shows up there before it shows up in a browser.

**The scripted server is fenced.** `backend/tests/scripted_server.py` refuses to start unless `SPECWRIGHT_TEST_ONLY_SCRIPTED_MODELS=1`, listens on 127.0.0.1 with no option to change that, and uses a fresh temporary database.

**shadcn/ui through its CLI.** Its registry host was added to the environment's allowlist for this. The components in `frontend/src/components/ui/` are the CLI's output.

## Alternatives considered
- **Copy the rules into the frontend** (question detection, duplicate lookup). Fewer routes, two copies of a rule that drift apart.
- **Mock the API in the browser** (Playwright intercepts and returns canned JSON). Simpler, but the test would pass against an API that no longer matches.
- **Hand-written fake model answers.** The screenshots would show filler. Replaying saved runs shows real output.

## Consequences
- The replay serves the PRD *after* its fix loop and a checker that supports every sentence, so the PRD screen's "flagged sentences" panel is empty in the screenshots. The panel is built and shows flags, but no browser test drives a flagged PRD yet.
- The saved runs are now load-bearing: moving or deleting one breaks the replay. `tests/test_replay_pipeline.py` fails first and names the file.
- The selected problems are kept in the browser (local storage), not the API. It is a choice, not a fact. Two browsers on one project won't share a selection.
- Revisit when logins exist: the web app sends `changed_by: "web"` for every edit.
