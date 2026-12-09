# 0042: Builder prompt v2, a vision check that opens tabs and dialogs, and vision as advice

Date: 2026-12-08

## Context
The first vision run on the loop-on builds (ADR 0041) flagged 151 items across the two builds, 57 of them not explained by the state. I sorted them into five groups. The owner ruled that groups 1, 4 and 5 are real builder defects and groups 2 and 3 are the check being too strict.

| Group | What the model saw | Ruling |
| --- | --- | --- |
| 1 | Error, success and extra states drew a banner plus a "Flows" panel and dropped the screen's components | Builder defect |
| 2 | Modals never visible, because they open on a click | Check too strict |
| 3 | A tab's content not visible, because it is not the default tab | Check too strict |
| 4 | Loading state with no visible indicator | Builder defect |
| 5 | Error copy says the details are kept, and the form is blank | Builder defect |

## Decision

### Builder prompt v2 (`prompts/prototype_builder_v2.md`)
v1 stays frozen. v2 is v1 with two changes, and it is the default (`SPECWRIGHT_PROTOTYPE_PROMPT`):
- Every state keeps the screen's components and adds the state on top: a banner, a spinner, an empty message. The Flows panel is an extra and never replaces a component.
- A loading state shows a visible indicator. An error state keeps the user's input when the copy says it is kept.

### Vision check v2 (`prompts/prototype_vision_v2.md`, `evals/run_vision_evals.py`)
- Besides the picture a screen opens with, the check takes one picture after visiting each tab, and one per dialog. It finds a dialog by clicking each button on a screen whose spec lists a modal (resetting the page after every click) and keeping a picture when the address did not change and new text is on screen.
- The model is told it may count an item as visible if it is in any of the pictures, and to name the picture.
- Up to 4 extra pictures per screen and state, 40 clicks tried, and the app's own Messages drawer is skipped.
- My first detector looked for a dialog role or a large fixed box. One build drew its "Leave waitlist" dialog as a plain box in the page, so it missed it and flagged the modal four times. "New text after a click" covers both ways of drawing a dialog, and the cost is an occasional extra picture (a button that reveals a line of text), which does no harm.

### Vision stays advice
The owner chose this. A model's reading of a screenshot is not a rule I can state in code. The flags are saved as `vision.json` in the build folder, returned by the API as `vision`, and shown on the Prototype tab (unexplained first, with the reason and an "Advice only" note). They never change `status`.

### `src/` in the build archive
`evals/build_archive.py` now packs `dist/`, `design.json` and `src/`. A later session can rebuild from the exact source that was scored. Extraction uses `filter="data"` so an archive cannot write outside the target folder.

### A live repair test (`evals/run_repair_probe.py`)
The loop had only been tested with scripted agents and a planted page. The probe builds a real prototype, then breaks it: a modal open on load on the screen whose step count is closest to 6, and two criteria removed from their tags. Then the loop runs as in the product.

## Alternatives considered
- **Put the vision flags in the gate.** A false flag would hold back a good build, and a model reading a picture varies between calls. Rejected by the owner.
- **Tell the vision check "ignore modals and tabs".** It would stop flagging the real defects of the same kind. Opening them is the check a person would do.
- **Detect dialogs by role or position only.** Missed an inline dialog. See above.
- **Patch v1 in place.** It would make the two eval results incomparable.

## Consequences
- **The live repair worked.** Planted failures were 4 (2 dead links, 2 untagged criteria). One round fixed all 4 in 4 turns and $0.04, and the round was kept. One test on one kind of damage is not a rate.
- **v2 builds both needed one repair round.** First builds had 1 and 3 dead links, one cheap round brought each to 0 ($0.03). Both reached `ready`: 20 of 20 flows, 5 of 5 code checks, $0.78 and $0.78 in total. So the repair loop is now doing real work, and the builder still ships dead links that the first pass does not catch.
- **Vision flags: 151 with v1 prompt and check, 29 now** (18 and 11, with 2 and 1 unexplained). The three left are the same item, the SC-3 "Selection error" banner in the empty and loading states, where the build shows a neutral "No selection problems." strip. That is a question about the design (should an error banner be on screen when there is no error?), not about the check or the builder, and I left it for the owner.
- The checks that remain are model judgments on pictures. A count of flags is a trend, not a score.
