# Week 7 sessions: from PRD to screens, and a real app to use it in

Start each in a **new** session on the `specwright` cloud environment (check the bottom bar says specwright, not Local), Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number. For human review, show me only the items a checker or judge flagged, with the reason, and I decide whether each flag is right.

Where we are: raw inputs become an accepted PRD. Every fact sentence is checked clause by clause against its evidence, with the question turn shown beside each answer. A fix loop corrects flagged sentences without dropping claims (82 of 95 supported as written, 94 of 94 after two rounds). Rejected features stay rejected through project memory.

## Session 23: the design stage

> Add `backend/app/stages/design.py` and `prompts/design_v1.md`. From an accepted PRD, produce a design spec as structured JSON:
> - **Screen inventory:** each screen with a name, purpose, the persona who uses it, the story IDs it serves, and its states (empty, loading, error, success, plus any the stories need).
> - **Components per screen:** from a small fixed design system defined in `backend/app/design_system.py` (for example page header, list, card, form, field, button, banner, modal, tabs, empty state), each with the data it shows and the actions it offers.
> - **Flows:** one flow per story, as an ordered list of steps (screen, action, next screen), with branches for the error and edge cases in the story's acceptance criteria.
>
> Code checks, no model: every accepted story is served by at least one screen and has a flow; every acceptance criterion maps to a screen state or flow step; every flow step points at a screen that exists; every component comes from the design system; no screen is unreachable. Then a design critic (reusing the critic loop) reads each story's criteria against its flow and flags criteria the flow doesn't actually let a user satisfy.
>
> Render the flows as Mermaid diagrams in a Markdown export. Add `POST /projects/{id}/design`, `GET /projects/{id}/design` (versioned, like the PRD) and an MCP tool `design_screens()`. Eval on the accepted features from the PRD eval: code-check pass rate, criteria covered, design critic flags, cost. Show me only the flagged items.

## Session 24: the Specwright web app

> Build the frontend in `frontend/` with Next.js, TypeScript, Tailwind and shadcn/ui, calling the existing API. Screens:
> 1. **Projects:** list and create.
> 2. **Inputs:** upload files, see each file's detected type, status (indexing, ready, failed) and duplicate flags; correct a type.
> 3. **Problems:** run synthesis and the critic; show each problem with kind, severity, variants and the critic's verdict; select problems.
> 4. **Features:** define features for the selection; edit stories, criteria and Effort; accept or reject with a reason; see RICE and edit history.
> 5. **PRD:** generate, read the rendered PRD, click any citation to open the evidence item in a side panel (with the question turn when it's an answer), see code checks and checker flags, accept a version.
> 6. **Design:** view screens and the Mermaid flows.
>
> Every number and status on screen comes from the API; no logic is duplicated in the frontend. Add Playwright tests that click through the whole path against the API with scripted models, and save screenshots of each screen to `docs/screenshots/` for the README. Keep it plain and readable; no custom design work yet.

After week 7, week 8 builds the prototype generator: an agent running in the Claude Agent SDK harness that turns the design spec into a clickable React prototype, with a click-through eval and a vision check on screenshots.

## Backlog

- `source_ref` on a moved claim can point one line off when an earlier sentence in the same section is removed in a later round. Record refs by stable sentence ID instead of position.
- Round 2 of the fix loop softened "patients check the app daily" to "some patients check back every day" without moving anything to Choices to confirm. Add a check that a rewrite doesn't narrow a claim's scope (all to some, daily to sometimes) without moving the original wording to Choices to confirm.
