# Week 8 sessions

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number. For human review, show me only flagged items with the reason.

## Session 25: prove Specwright is domain-neutral

Specwright is a general tool. CareSlot is only the fictional demo project used in tests, evals and screenshots. But every eval so far uses clinic data, and several product prompts use clinic examples ("patient", "appointment", "doctor's name"). Examples in a prompt pull the model toward that domain, and a reader of the repo can't tell the product from the demo.

> **1. Neutral product prompts.** In every prompt under `backend/app/prompts/` that the product uses (writers, critics, classifier, contextualizer, fixers), replace single-domain examples with neutral ones, or rotate examples across at least three unrelated domains (for example a clinic, a B2B expense-approval tool and an online store). Make new prompt versions; keep old ones frozen. Do the same for field descriptions in `schemas.py` and `stages/design.py` and docstrings in `app/`.
>
> **2. Judges take the domain as input.** Eval judge prompts that say "a health clinic's booking app" should instead receive a one-line dataset description from the dataset's README or manifest.
>
> **3. A guard test.** Add a test that fails if any product prompt (not eval judges, not tests, not datasets) contains words from a small denylist: careslot, clinic, patient, appointment, doctor. Comments that cite where a threshold was calibrated may name the dataset.
>
> **4. A second domain.** Build `evals/datasets/expense_mixed_v1/`: a fictional B2B expense-approval app ("Ledgerly"), synthetic only, with the same shape as clinic_mixed_v1.1: tickets, interviews (employees, approvers, a finance admin), meeting notes, an SOP, a requirements doc and ideas, with 10 planted problems (voiced and latent, single-source and cross-source) and 2 red herrings. Write it in a part of the session that hasn't read the new prompts. Run synthesize v4 (or the new version) with `--runs 3` on both datasets and report found, red herrings and cost per dataset. The goal is no meaningful drop on the new domain. Add README rows and an ADR. Thresholds calibrated on clinic data (near-duplicate 0.93) get re-checked on the new data and the result recorded.
>
> **5. README wording.** Make the README say clearly that Specwright is domain-neutral and that CareSlot and Ledgerly are fictional demo datasets.

## Session 26: the prototype builder, an agent in the Claude Agent SDK harness

Every agent so far runs in a loop we wrote (critic, citation checker, design critic). This one runs inside the Claude Agent SDK harness: Claude gets real file and shell tools, writes code, runs the build, reads the errors and fixes them, until the build passes or it runs out of turns or budget.

> Add `backend/app/agents/prototype_builder.py` using the official Python `claude-agent-sdk`. Input: an accepted design version (screens, components, states, flows, messages) plus the PRD scope. Output: a static clickable prototype in `prototypes/{project_id}/design-v{n}/` built with Vite, React, TypeScript and Tailwind.
>
> - **Harness settings:** the agent may only read and write inside its output folder; allowed tools are file read/write/edit and a shell limited to `npm install`, `npm run build` and `npm run lint`; network limited to the npm registry; a max turn count and a cost cap in `config.py`. Pass the API key to the SDK explicitly from `settings.api_key` (cloud sessions hide `ANTHROPIC_API_KEY`). Log every turn, tool call and cost to the trace.
> - **What the prototype must contain:** one route per screen; every component from the design system rendered with sample data that fits the design (no real evidence text); a state switcher on each screen for its states (empty, loading, error, success and any extra); every flow step as a clickable element that navigates to the step's next screen; message templates shown in a "Messages" drawer with channel, trigger and timing; every interactive element tagged with `data-screen`, `data-step`, `data-story` and `data-ac` attributes for traceability. No calls to any external URL.
> - **Code checks after the agent finishes (no model):** the build passes; every design screen has a route; every flow step has an element with its `data-step`; every story and screen/message criterion appears in some `data-story` / `data-ac`; no `fetch` or external URL in the source.
> - **API and MCP:** `POST /projects/{id}/prototype` starts a background build and returns a job; `GET /projects/{id}/prototype` returns status, the check report and a URL that serves the built files. MCP tool `build_prototype()`. A prototype needs an accepted design.
> - **Eval:** build the prototype for the design eval's accepted design: build passes, check pass rate, turns, cost and wall time. Run it twice. ADR on the harness settings and why each limit exists. Tests run the builder against a scripted SDK client; one test proves the agent can't write outside its folder.

## Session 27: click-through, vision check and the traceability panel

> **Click-through eval:** Playwright opens the built prototype and walks every flow from the design JSON step by step, clicking the element tagged with each `data-step` and checking it lands on the expected screen. Report flows completed, dead links (gate: 0) and missing steps.
>
> **Vision check:** screenshot every screen in every state, send each with its screen spec to the main model, and ask whether each listed component and state is visibly present. Report flags only; I'll review them.
>
> **Prototype tab in the web app:** show the prototype in a sandboxed iframe. Clicking any tagged element opens the side panel with its story, acceptance criterion and the evidence behind it (reuse the evidence panel). This is the traceability chain from the original plan: a button in the prototype leads back to the interview line that justified it.
>
> Add the prototype tab to the Playwright path test and screenshots, and README rows for the click-through and vision results.

## Session 28: the prototype repair loop, and the vision results

Session 27 baseline: two builds from the same accepted design failed in opposite ways. Run 1 passed all 5 code checks but had 3 dead links (buttons under a modal open on load). Run 2 completed 20 of 20 flows but left 7 of 29 criteria untagged. Each check caught what the other missed.

> **0. Vision results first.** Confirm the API key works with one tiny call, then run `python evals/run_vision_evals.py` on both Session 27 builds and show me only the flags, worst first.
>
> **1. Repair loop.** After the builder agent stops, run the code checks and the click-through. If either fails, resume the same agent in the harness with the exact failures: each dead step with its covering element, each untagged story or criterion, each failed code check. The agent fixes the code and rebuilds; then the checks and click-through run again. Up to 2 repair rounds. Keep a round only if total failures drop and nothing that passed now fails; otherwise restore the previous build. Record every round (failures before and after, turns, cost) on the build and show it on the Prototype tab.
>
> **2. The gate.** A build is `ready` only when the build passes, all code checks pass and the click-through has 0 dead links. Otherwise it is `needs_review` with the remaining failures listed.
>
> **3. Eval.** Build twice from the same accepted design with the loop on. Report per round: code checks, dead links, flows completed, turns and cost, and how many builds reach `ready`. Same harness limits as Session 26; the loop must stay inside the cost cap. ADR and README rows. Tests use the scripted harness and the planted-problem page from Session 27.

## Backlog

- Define criteria testable dropped from 92% (v2) to 83% (v4) and 87% (v5), with "testable with a question" up from 7 to 17. The drop came in with v3 or v4, before the neutral examples. Find which change caused it.
- The duplicate threshold 0.93 has only a 0.003 margin on Ledgerly. Re-check on every new dataset.
- A truly held-out domain: written by a session that never opens `backend/app/prompts/`, or partly by me.
