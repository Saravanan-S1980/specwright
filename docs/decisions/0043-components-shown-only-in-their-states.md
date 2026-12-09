# 0043: Components shown only in their states, and what the define drop came from

Date: 2026-12-09

## Context
The last vision flags (ADR 0042) were an error banner the design lists on a screen, drawn in states where no error exists. The builder was right to be confused: the design never said which components belong to which states.

The brief also left one backlog item: criteria judged testable fell from 92% (`define_v2`) to 83% (`define_v4`). Part 2 below is about that.

## Decision

### Part 1: `shown_in`
- **Schema.** Each component has `shown_in`, a list of state names. Empty means every state, which is what every older design meant, so saved designs load unchanged (a `before` validator fills in `[]`).
- **`design_v4`** tells the writer to set it for error and success banners, loading spinners and empty messages, and to leave it empty for lists, forms, headers and tabs. v3 stays frozen. The design code check `components_in_design_system` now also fails on a `shown_in` name that is not a state of the screen, and on a state where every component is left out (a blank page). The design critic and the flows writer see `shown_in` too.
- **Builder `prototype_builder_v3`** draws a component with `shown_in` only in those states, leaves it out of the page in the others (not hidden), draws the state's banner once, and tags it `data-component="<name>"`. v1 and v2 stay frozen.
- **A new code check, `component_states`** (`app/state_check.py`). It opens every screen that has such a component in every state in a real browser and checks that the component is visible in its states and not in the page in any other. A modal only has to be in the page in its states, because it opens on a click. It joins the other code checks, so the `ready` gate covers it, and a failure goes to the repair loop as a `component_state` failure. A design with no `shown_in` has no sixth check and never starts a browser. No model, no key.
- **The vision check** asks about a component only in the states the design lists it for, and says in the question that more components exist for other states. The prompt file is unchanged. That a component is absent elsewhere is the state check's job, because code can answer it for sure and a model reading a picture cannot.
- **The three defaults moved** (`design_v4`, `prototype_builder_v3`; the vision prompt did not change), because without `shown_in` set by the writer the rest does nothing.

### The fix loop does not write `shown_in`
My first live run failed. The first design write worked, then the fix loop's call was refused by the API with "the compiled grammar is too large". `DesignFixes` holds screens, flows, messages and notes in one strict tool schema, and it was already at the limit: I tried `shown_in` as an optional list, a required list and a required string, and each one was refused. Making three other optional fields required did not make room either.

So the fix writer's screens use `FixScreen` and `FixComponent`, which have no `shown_in`. When a fix replaces a screen, `apply_fixes` copies each component's `shown_in` from the screen it replaces, by name, and a component the fix adds is in every state. The cost: the fix loop cannot repair a wrong `shown_in` (a typo in a state name). The check still fails and the PM sees it.

### Part 2: the define drop (no default changed)
One run each, same 13 problems, same Opus judge:

| Prompt | Criteria judged testable | With a question | Not testable |
| --- | --- | --- | --- |
| `define_v2` | 90 of 98 (92%) | 7 | 1 |
| `define_v3` (run today) | 89 of 100 (89%) | 10 | 1 |
| `define_v4` | 81 of 98 (83%) | 17 | 0 |
| `define_v5` | 85 of 98 (87%) | 13 | 0 |

- **v3 is not the cause.** Its only change is the past-decisions section, which does nothing without a `<past_decisions>` block, and the eval sends none. The 3-point gap to v2 is the noise of one run, and it is the best estimate of that noise I have.
- **v4 is where the drop starts.** Its only change is the `surface` rule on every criterion. v2 to v4 is 9 points, three times the noise I just measured, but v5 recovered 4 points with example swaps that change no rule, so the noise may be larger than 3.
- **What moved.** In v4, 7 of 24 `system` criteria were below 2 (29%), against 8 of 65 `screen` criteria (12%) and 2 of 9 `message` criteria. v2 has no surface field, so I cannot split it the same way. The reasons for the v4 system and message misses name the same two faults: the Then needs a signal nobody defined ("hold ends has no observable signal", "offers the slot names no result", "what the cause must contain is unspecified"), and the Given does not set up a value the Then relies on.
- **My reading.** The surface rule asks the writer to say where each Then happens, and one of the answers is "inside the product, where no user sees it". That invites Thens like "the hold ends" with nothing for a tester to read. I can't prove it from one run.

**Proposed fix, not applied.** A `define_v6` that is v5 plus one rule under the `system` bullet: the Then names what a tester reads (a log line, a stored field, a timestamp) with its number, and the Given sets up every value the Then compares. To test it I would run `define_v6` and `define_v5` twice each, about $2.40 a run, so the answer is a difference between means and not between single runs. The default stays `define_v5` until you agree.

## Alternatives considered
- **Make `shown_in` optional in the schema.** Refused by the API in the fix loop (above).
- **Trim `DesignFixes` instead** (drop messages or notes from what a fix can change). That removes a real ability to make room for a small one.
- **Check the state in the vision check only.** A model reading a picture varies between calls. A DOM query does not.
- **Check the state in source only** (the tag exists). That cannot see which state draws what.
- **A new vision prompt version.** Filtering the components in code does the job, and the Session 28 prompt stays comparable.

## Consequences
- **The design writer set it on 36 of 86 components** in one run: the loading spinner and the error banner on 11 of 12 screens, plus success banners and empty messages where a screen has them. On SC-12 (Staff area) it left the spinner and the error banner empty, which is a writer miss that the vision check then flagged 5 times. The writer also gave two components a `shown_in` I would not have: the join form on SC-4 (empty only) and the Pay button on SC-6 (four states). I did not change them.
- **Design run:** 12 screens, 4 messages, 20 flows; code checks 7 of 8 before the fix loop and 8 of 8 after (the round was kept, 6 problems to 0); 29 of 29 screen and message criteria covered; critic flagged 3 before and 0 after; $1.42.
- **Builds (loop on): 2 of 2 `ready`**, 6 of 6 code checks each, 20 of 20 flows, no repair round needed, 15 and 16 turns, $0.77 and $0.72. The new state check passed on both first builds. One run per builder prompt, so this says the builder obeys `shown_in`, not how often.
- **Vision flags: 19 (5 unexplained) and 56 (52 unexplained)**, against 29 (3 unexplained) on the two Session 28 builds of the old design. The error banner in states with no error is gone. The 52 are not about `shown_in`: about 40 are one build drawing buttons with no visible label (four empty outlined boxes on a screen, repeated across states), 5 are the SC-12 writer miss above, and the rest are sample data (an empty list where the design says it has rows) and a modal drawn as a card. The click-through gate and the code checks both passed on that build, so a label nobody can read is something only the vision check saw. It is advice, as ADR 0042 decided.
- **The prototype eval report** now lists `component_states` as a check when a build has it.
