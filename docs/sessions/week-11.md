# Week 11 sessions: a real look

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number.

Where we are: the pipeline works, but every tab is shadcn's unstyled default, a plain white page. I picked a direction from three mockups: a light workbench with a stage rail and review counters, an evidence panel beside the line you're reviewing, keyboard review, and a document view for the PRD. Light is the default; dark is optional.

## The design (both sessions build to this)

**Type.** Inter for everything (400, 500, 600, 700). JetBrains Mono 500 for evidence IDs and small labels such as `FT-4 · v2`. Page title 28px/700, section title 17px/700, body 15px/1.55, small 13px.

**Colour tokens** (CSS variables, used through Tailwind; no hex values in components):

| Token | Light | Dark |
| --- | --- | --- |
| `--bg` | #F6F6F3 | #0E1116 |
| `--surface` | #FFFFFF | #161A22 |
| `--border` | #E4E4E0 | #1F2430 |
| `--text` | #18181B | #E6E8EB |
| `--muted` | #6B6B66 | #9BA3B4 |
| `--evidence` (citation chips, links, primary button) | #0F766E on #E6F2F0 | #5EEAD4 on #12302D |
| `--decision` | #92400E on #FDE9C8, card #FFFBF3, border #F3D9B1 | #F5B451 on #2A2113 |
| `--question` | #1D4ED8 on #DBEAFE | #A5B4FF on #151C36 |
| `--check` | #9F1239 on #FCE1E8, card #FFF6F8 | #F49AB6 on #2A1520 |
| `--default` | #3F3F3B, dashed border | #C9CED8, dashed border |

Every text and background pair must reach 4.5:1 contrast. Radius 12px on cards, 8px on buttons and chips. Touch targets at least 44px tall for primary buttons, 36px for row buttons.

**App shell.** A left rail (248px) on every project page: the Specwright mark, the project name and evidence count, then the seven stages in order (Inputs, Problems, Features, Spec, PRD, Design, Prototype). Each stage shows a status (done with a tick, current, needs review with a count, or locked with the reason) and a short meta line ("11 files", "2 of 5"). At the bottom, one line on what unlocks the next stage ("PRD unlocks when all 5 specs are accepted. 3 to go."). Below 900px wide the rail becomes a top bar. A light/dark toggle sits in the rail; the choice is kept per browser, default light.

**Evidence panel.** A right panel (360px) on Problems, Features, Spec and PRD. Selecting a line or a citation chip shows that line, its basis (evidence, proposed with its reason, or demoted by the checker with the checker's reason) and the cited items in full, with an interview question shown above its answer. On narrow screens it opens as a drawer.

**Spec review.** Four counters at the top: decisions done of total, questions answered, checks verified, defaults accepted. Lines are tagged by kind with the colour tokens. Decisions, questions and checks get Confirm, Edit and Reject on the line; defaults are grouped per section behind "Read all" and "Accept section defaults". The Accept button stays disabled and says how many items are open. Keyboard: J and K move between lines, C confirms, E edits, R rejects; shortcuts are listed in the panel and never fire while typing in a field.

**PRD tab.** A document view: a reading column (max 720px, body 17px/1.7) with citations as numbered superscripts and the cited items listed in the right margin, in order. The Functional specification section marks lines confirmed by the PM's decision.

## Session 34: tokens, shell and the Spec screen

> Build the design above into the frontend: the tokens as CSS variables for light and dark, Tailwind and the shadcn components wired to them, the app shell with the stage rail and the theme toggle, the evidence panel, and the Spec review screen in full (counters, line kinds, per-line actions, section defaults, disabled Accept with the open count, keyboard review). The stage statuses come from data the API already returns; add a small endpoint only if a status can't be computed from what exists, and say so. Keep every existing e2e test passing (update selectors, not behaviour) and add tests for the keyboard flow and the theme toggle. Add a contrast test that checks each token pair at 4.5:1 or better. Take screenshots of the Spec screen in both themes for the PR. Record the design decisions in an ADR.

## Session 35: every other tab, the PRD document view, and the demo

> Apply the shell, tokens and evidence panel to Inputs, Problems, Features, Design and Prototype, and build the PRD document view. Each tab keeps its current features; only the look and the evidence panel change. Update the public demo's replay so the deployed demo shows the new look, retake the four README screenshots from the demo, and check that every page works at 390px wide. Screenshots of every tab in both themes in the PR.
