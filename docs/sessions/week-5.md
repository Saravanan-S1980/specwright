# Week 5 sessions: the first agent

Start each in a **new** session on the `specwright` environment, Sonnet 5.5 on High unless noted. End every session with: "Open a pull request and explain each file in plain words." Use the next free ADR number.

Where we are: Specwright ingests every input type, finds voiced and latent problems (v4: 11 of 11 on clinic_mixed_v1.1, 0 red herrings), and searches evidence with contextual hybrid + rerank (capped precision@5 0.850). This week it gets its first agent loop and its first step past problems: features.

## Session 17: make search feel instant (Medium)

Contextual indexing takes about 4 minutes for 350 items because each chunk needs a Haiku call, and the first search waits for it.

> Index in two passes. On upload, build the `qa` index immediately so search works within seconds. Then upgrade each file to `contextual` chunks in the background, swapping it in when ready. Search responses report which chunking each file is using. Make a failed background build visible in `GET /projects/{id}/files` (status: indexing, ready, failed, with the error), and move the Voyage duplicate check and the Haiku classify call off the event loop. Then clear the week 4 backlog: always pool answer-key items when judging (judge only new pairs, with rubric v2), read Word tables as rows, and add `PATCH /projects/{id}/files/{n}` so a user can correct a detected type and re-parse. Tests stay offline.

## Session 18: the critic agent, a real agent loop

Up to now every AI step is one call. The critic is the first agent: it plans, calls tools, reads what comes back, and decides when to stop.

> Add `backend/app/agents/critic.py`. For each problem from synthesis, the critic runs a tool-use loop with these tools: `search_evidence(query, k)`, `get_evidence(ids)`, and `verdict(decision, reason, evidence_ids)` where decision is keep, merge_with, split, downgrade_severity or drop. The loop: Claude chooses a tool, the code runs it and returns the result, repeat until it calls `verdict` or hits a step limit (default 6). The critic must check that every cited item supports the problem, search for counter-evidence and for evidence the synthesis missed, and flag problems resting on one loud source. Use the deep model (Opus) for the critic, per the routing ADR, with a cost cap per run. Write the prompt as `prompts/critic_v1.md`. Log every step (tool, input, output size, tokens) to the trace, and make the full trajectory viewable per problem.
>
> Eval: build `evals/datasets/critic_v1/` from clinic_mixed_v1.1 by taking v4's real output and injecting known faults: 3 problems with a fabricated citation, 2 red herrings promoted to problems, 2 duplicates of real problems under different titles, and 1 problem with the wrong severity. Score how many faults the critic catches, how many good problems it wrongly drops (must be 0), average steps and cost. Run with `--runs 3`. Add README rows and an ADR. Tests mock the model with scripted tool-call sequences.

## Session 19: define features from problems

> Add `backend/app/stages/define.py` and `prompts/define_v1.md`. For each problem the user selects, generate a `Feature` with: title, the problem IDs it addresses, user stories ("As a ..., I want ..., so that ..."), acceptance criteria in Given/When/Then, edge cases, out-of-scope items, and a RICE score where Reach comes from the evidence count, Impact from severity, Confidence from the critic's verdict and source spread, and Effort left for the user to fill in. Every story cites evidence IDs. Run the critic on features too, checking each acceptance criterion is testable and each story is backed by cited evidence. Add `POST /projects/{id}/features` and an MCP tool `define_features(problem_ids)`. Eval: an LLM judge with a rubric scores stories and criteria for testability and evidence support on clinic_mixed_v1.1; I'll audit 15 judgments in chat, like the retrieval audit. Add README rows and an ADR.
