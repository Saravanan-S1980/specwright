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

### The main fix call does not write `shown_in`; a small call of its own does
My first live run failed. The first design write worked, then the fix loop's call was refused by the API with "the compiled grammar is too large". `DesignFixes` holds screens, flows, messages and notes in one strict tool schema, and it was already at the limit: I tried `shown_in` as an optional list, a required list and a required string, and each one was refused. Making three other optional fields required did not make room either.

So the fix writer's screens use `FixScreen` and `FixComponent`, which have no `shown_in`. When a fix replaces a screen, `apply_fixes` copies each component's `shown_in` from the screen it replaces, by name, and a component the fix adds is in every state. The cost, in the first version: the fix loop could not repair a wrong `shown_in` (a typo in a state name). The owner asked for that gap to be closed, so a `shown_in` fault now goes to a call of its own, with a schema that holds one list: `changes`, each `{screen, component, shown_in}` (`ShownInFixes`, prompt `design_fix_shown_in_v1.md`). In a round, the `shown_in` lines of the component check are taken out of what the main writer is sent, and sent to the small call with only the screens they name. A round with only `shown_in` faults makes only the small call. `apply_fixes` applies the changes after any replaced screens, so a correction wins over a value carried across. The same rules apply as for every fix: the round is kept only if the problem count drops and no check gets worse. **Not verified against the API:** the small schema has one object with three fields, far under the size that was refused, but I could not send it (see "Blocked" below). The tests script the model.

### The label check, a seventh code check
The vision check flagged about 40 items on one build that every code check had passed. I looked at the saved run-2 build: the four main buttons on the home screen are in the page with their words, and a screen reader reads them, but they are white text on a white background. Two Tailwind classes (`bg-white` and `bg-indigo-600`) set the same property, and the one defined later in the CSS wins, not the one written later in `className`. `innerText` has the words, so a check for "has text" passes. The check has to look at colour.

`app/label_check.py` opens every screen in every state and, for each visible button, link, `role=button` and `role=tab`: passes it if it has an `aria-label`; else fails it if it has no text; else fails it if the text colour against the first ancestor with a solid background has a contrast ratio under 1.5. The threshold is far looser than the accessibility guideline (4.5), on purpose, because this gates on "nobody can read it", and a pale grey must not fail a build. White on white is 1. A colour can be written in any CSS form (Tailwind 4 uses oklch), so a 1x1 canvas converts it to red, green, blue. One control unreadable in four states is one problem. It applies to every design, joins the gate (a failure goes to the repair loop as `unlabeled_control`, with the Tailwind precedence hint), and a check that cannot run is a failed check. A build now has six checks, or seven when the design has a `shown_in`.

**Proof on the saved builds, no new build.** I unpacked both archives from the Session 29 eval and ran the check:

| Build | Screens | Problems |
| --- | --- | --- |
| run 1 | 12 | 0 |
| run 2 | 12 | 11 unreadable buttons on 6 screens (SC-1, SC-2, SC-3, SC-6, SC-8, SC-12), contrast 1:1 in every state |

Those are the same six screens the vision check flagged. A test pins this (`test_label_check.py`) and skips if the archives or Chromium are missing. So the "2 of 2 `ready`" below was true of the checks that existed then. With the label check in the gate, run 2 would be `needs_review`. I did not rebuild it, as asked.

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

**Proposed fix.** `define_v6` is v5 plus one rule under the `system` bullet: the Then names what a tester reads (a log line, a stored field, a timestamp) with its number, and the Given sets up every value the Then compares. The file is written and the default is still `define_v5`. The owner's rule for switching: run `define_v5` and `define_v6` twice each, and switch only if v6's mean testable rate is higher and no other define metric drops, after asking.

**Blocked.** I started the four runs (v5 twice, v6 twice). All four failed on their first model call: the API returned "You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC." No result was saved. So there is no v5 or v6 number here, and nothing to decide yet. The same limit stops the live check of the small `shown_in` schema.

## Alternatives considered
- **Make `shown_in` optional in the schema.** Refused by the API in the fix loop (above).
- **Trim `DesignFixes` instead** (drop messages or notes from what a fix can change). That removes a real ability to make room for a small one.
- **Check the state in the vision check only.** A model reading a picture varies between calls. A DOM query does not.
- **Check the state in source only** (the tag exists). That cannot see which state draws what.
- **A new vision prompt version.** Filtering the components in code does the job, and the Session 28 prompt stays comparable.

## Consequences
- **The design writer set it on 36 of 86 components** in one run: the loading spinner and the error banner on 11 of 12 screens, plus success banners and empty messages where a screen has them. On SC-12 (Staff area) it left the spinner and the error banner empty, which is a writer miss that the vision check then flagged 5 times. The writer also gave two components a `shown_in` I would not have: the join form on SC-4 (empty only) and the Pay button on SC-6 (four states). I did not change them.
- **Design run:** 12 screens, 4 messages, 20 flows; code checks 7 of 8 before the fix loop and 8 of 8 after (the round was kept, 6 problems to 0); 29 of 29 screen and message criteria covered; critic flagged 3 before and 0 after; $1.42.
- **Builds (loop on): 2 of 2 `ready`** by the six checks that existed then (the five old ones and `component_states`), 20 of 20 flows, no repair round needed, 15 and 16 turns, $0.77 and $0.72. The new state check passed on both first builds. One run per builder prompt, so this says the builder obeys `shown_in`, not how often.
- **Vision flags: 19 (5 unexplained) and 56 (52 unexplained)**, against 29 (3 unexplained) on the two Session 28 builds of the old design. The error banner in states with no error is gone. The 52 are not about `shown_in`: about 40 are one build drawing buttons with no visible label (four empty outlined boxes on a screen, repeated across states), 5 are the SC-12 writer miss above, and the rest are sample data (an empty list where the design says it has rows) and a modal drawn as a card. The click-through gate and the code checks both passed on that build, so a label nobody can read is something only the vision check saw. It is advice, as ADR 0042 decided.
- **The prototype eval report** now lists `component_states` and `labels` as checks when a build has them.
