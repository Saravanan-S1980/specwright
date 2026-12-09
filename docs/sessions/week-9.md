# Week 9 sessions: ship it

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number. For human review, show me only flagged items with the reason.

Where we are: the full pipeline runs. Raw inputs become problems (critic-checked), features (accepted by me), a cited PRD (checked clause by clause, fix loop, accepted), a design (screens, messages, flows, critic, accepted) and a clickable prototype (agent in the Claude Agent SDK harness, repair loop, click-through gate, advisory vision check), with every element traceable back to its evidence.

## Session 29: state-conditional components, then the last open item

The last vision flags were an error banner the design lists on a screen, drawn in states where no error exists. The design spec doesn't say which components appear in which states.

> Add an optional `shown_in` list of states to each component in the design schema (empty means all states). Write `design_v4` so the writer sets it for state-specific components (error and success banners, spinners, empty messages). The prototype builder (v3) renders a component only in its listed states, the code checks verify that, and the vision check expects a component only in its listed states. Re-run design once, build twice with the loop on, re-run vision, and show me only the remaining flags. Then look into the define backlog item: testable criteria fell from 92% (v2) to 83% (v4); find which v3 or v4 change caused it and propose a fix, without changing the default until I agree.

## Session 30: deploy a public demo

A public demo must never run a model, an agent or a shell on someone else's behalf, and must never cost me money per visitor.

> Deploy two things:
> - **Public demo (read-only):** the web app plus the API in replay mode (the scripted server's replay of the CareSlot and Ledgerly eval runs), so visitors can click through every tab, open citations and the prototype trace panel, with no API keys on the server and no live model, Voyage or agent calls possible. Uploads, generate and build buttons show "Run Specwright locally to try this with your own inputs" with a link to the README. Host the frontend on Vercel and the API on Render (free tiers); store no secrets. Add a test that fails if the demo build can reach any live model or builder code path.
> - **Run it yourself:** a `docker compose up` that starts the API, the web app and the MCP server with keys from a local `.env`, plus a short guide in the README. The prototype builder runs inside its own container with no network except the npm registry, which closes the "no OS sandbox" gap from ADR 0038 for anyone self-hosting.
>
> Record the hosting choices, what the demo can and can't do, and why, in an ADR.

## Session 31: the README a hiring manager reads

> Rewrite the top of the README for a reader who has 90 seconds: one sentence on what Specwright does; a 6-step pipeline diagram (Mermaid); the live demo link; 4 screenshots (inputs, PRD citation panel, design flows, prototype trace panel); a table of the headline eval results with links to the ADRs behind each; and a "How it was built" section: a PM directing Claude Code through 30 sessions, with the evals, human audits and decisions as the evidence. Move the detailed history below. Keep every number traceable to a results file. Then draft five LinkedIn posts in docs/posts/, one per lesson: the eval that was wrong (v1 noise), the problem nobody planted (P11), the citation that needed its question (T033 and T034), the harness setting that didn't hold (cwd vs hook), and the two checks that failed in opposite ways. Write them in my voice: short paragraphs, specific numbers, no hype.
