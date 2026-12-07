# 0040: Click through the built prototype, look at it with a model, and trace a button back to its evidence

Date: 2026-12-07

## Context
Session 26's five code checks read the prototype's source. They can see that a `data-step` tag exists. They can't see that a person can click it. ADR 0038 said so, and predicted that a click-through would find dead links in the first build.

Session 27 adds three things: a click-through that does what a person does, a vision check that asks a model whether the screens look like the design, and a Prototype tab in the web app where a click on a tagged element opens the story, the criterion and the evidence behind it.

I asked before adding anything beyond the brief. The owner said yes to a Build button on the tab (disabled, with the reason, until a design version is accepted; the build report sits above the iframe), and said to report dead links and leave the repair loop to the next session.

## Decision

### The click-through (`evals/run_clickthrough_evals.py`, no model)
Playwright serves the built `dist/` from a local server and walks every flow in `design.json`: the normal path, then each branch as a walk of its own (a branch starts on the screen of the step it leaves, so it can't continue where the normal path stopped). For each step it finds the element tagged with the step's `data-step`, clicks it with a mouse-like click, and compares the screen it lands on with `next_screen`.

A step ends in one of three ways:

| Result | Meaning |
| --- | --- |
| ok | clicked, landed on `next_screen` |
| dead | the element exists but the click can't happen (hidden, covered by something, or only present in another state of the screen), or it lands on the wrong screen. **The gate is 0.** |
| missing | no element carries the tag anywhere on the screen, in any state |

- **The walk carries state.** After a step lands, the next step is tried on the page as it is. A person following the flow would be there. It reloads the screen only when the next step is on a different screen.
- **A covered button is dead.** Playwright refuses to click an element another element sits on. That is the check, and the reason names the element that covers it.
- **A wrong state is not a failure.** The brief's gate is the screen. A click that lands on the right screen in a state other than `next_state` is counted as a state mismatch and reported.
- **The first version was wrong, and I caught it from the numbers.** It reported 11 dead links on a build, 8 of them "only in state empty". The cause was the eval: the address changes before React has drawn the new screen, so it looked for the element too early. The eval now waits a second for the element to appear before it decides anything. A test with a tiny page (one planted problem of each kind) covers every outcome.

### The vision check (`evals/run_vision_evals.py`, the main model)
Playwright takes one screenshot of every screen in every state (opened by `#/SC-3?state=error`, the address style the builder prompt asks for). Each goes to the main model with the screen's spec and the state's description. The model answers one item per listed component and one for the state: visible or not, with a one-line reason. The prompt is `prototype_vision_v1.md`, and it says the spec is data.

- **Flags only.** The report lists what the model could not see, with its reason and the picture. Passing items are counted, not listed.
- **`explained_by_state`.** A list has no rows in the empty state, and loading replaces data with placeholders. The model says when the state's description explains an absence. Those flags are sorted last and are never dropped, so the owner rules on all of them.
- **No answer is not a pass.** An item the model never answered is a flag. A call that returns no valid answer is a flag for the whole picture.
- **Pictures of flagged items are kept** next to the report. The rest are deleted.
- **`call_structured` takes content blocks** as well as text, so a screenshot can go in. `llm.py` stays the only place that calls the API.
- **The check is untested against a live model.** The API key's credit ran out at the first call (HTTP 400, "credit balance is too low"). Everything up to the call ran: the pictures were taken. The unit tests cover the question, the flags and the report with a scripted model. The first live numbers are the next thing to run.

### The Prototype tab and the trace
The tab builds (button), shows the report (turns, cost, time and the five checks above the iframe), and shows the prototype in `<iframe sandbox="allow-scripts">`.

- **Why only `allow-scripts`.** The prototype is code a model wrote. Adding `allow-same-origin` to a page served from the app's own address would let that code read the app's storage and call its API as the user, which makes the sandbox decoration. Without it the browser treats the page as a stranger with no origin, so it can run and draw and can't reach the app.
- **How a click gets out.** A stranger can still send a message to the page around it. The API adds one small script (`traceability.py`, `TRACER_JS`) to `index.html` when it serves it. On a click it reads the nearest element's `data-screen`, `data-step`, `data-story` and `data-ac` and posts them. The agent never writes it and a rebuild never loses it. The script reads attributes and posts text.
- **The page checks the sender.** The web app accepts a message only if `event.source` is the iframe's own window and the payload has exactly the expected shape. Another window can post the same words.
- **`Access-Control-Allow-Origin: *` on the prototype's files.** A page with no origin can load a module script (Vite's output) only if the file's answer allows it. The files hold nothing private. The existing policy still forbids connections (`connect-src 'none'`).
- **`GET /projects/{id}/prototype/trace?story=..&ac=..`** answers from the design version the prototype was built from: the story's text, the criterion's Given/When/Then, and the evidence IDs the PRD saved on the story. No model, no guessing. An ID the design doesn't have is listed under `unknown`.
- **A criterion has no evidence of its own.** In Specwright a criterion belongs to a feature and only stories carry `evidence_ids`. An element tagged with a criterion and no story shows the evidence of the feature's stories, and the answer says so (`evidence_note`). It does not present that evidence as the criterion's own citation.
- **The evidence panel is reused.** The evidence card was pulled out of the side panel (`EvidenceCard`) and shown under the story, so the trace panel and a PRD citation show an item the same way, with the question asked before an answer.

### Test infrastructure
The scripted server's builder copies a saved real build (`backend/tests/fixtures/prototype_build/`, run 2 of the prototype eval, 372 KB) and returns that build's report. The browser test therefore shows a real prototype, and its report says 4 of 5 checks passed because that run's traceability check really failed.

## Results
Both builds are from `design_v1/accepted_design.json` (11 screens, 95 flow steps), prompt v1, run on 2026-12-07.

| Build | Code checks | Flows completed | Steps ok | Dead links | Missing | Gate |
| --- | --- | --- | --- | --- | --- | --- |
| Run 1 | 5 of 5 | 18 of 20 | 92 of 95 | 3 | 0 | **fail** |
| Run 2 | 4 of 5 (traceability) | 20 of 20 | 95 of 95 | 0 | 0 | pass |

- **Run 1's 3 dead links** (`FT-5.S1:4`, `FT-5.S2:b1.2`, `FT-5.S2:b2.2`) are all covered by a full-screen overlay (`fixed inset-0 bg-black/40`) that is open when the screen loads. ADR 0038's spot-check found 6 on the other build of the same design and prompt, three of them these same steps. A modal that opens on load is a habit of the prompt, not a one-off.
- **The two builds fail in opposite places.** Run 1 passes all five code checks and fails the click-through. Run 2 passes the click-through and fails a code check (7 of 29 criteria in no `data-ac`). Neither check substitutes for the other.
- Check pass rate and cost per build are in `evals/results/`: $0.70 and $0.66, 19 and 17 turns, 3.4 and 3.0 minutes.

## Alternatives considered
- **Each step from a fresh load of its screen.** Simpler and would hide the state carried from the step before. It would also not be a walk. Reloading only when the screen changes matches "walks every flow step by step".
- **Try other states until the click works.** It would pass a step a person following the flow never sees. It turns the gate into a guess. The other state is named in the reason instead.
- **`allow-same-origin` and reading the iframe's DOM from the web app.** No script in the prototype, and we could read the tags directly. It also gives the model-written page the app's origin. See above.
- **Ask the builder agent to write the tracer.** One more thing a model must get right every build. Serving it is five lines of code.
- **Show the trace in a modal the prototype draws.** It would change what is being reviewed. The side panel stays outside the prototype.
- **A separate eval database of vision labels.** The brief says flags only, for the owner. Labels for a model-judged check would be a later step, once the owner has ruled on real flags.

## Consequences
- The gate fails on run 1's build. This session reports it and doesn't fix it. The next session feeds failing steps back to the builder as a repair loop (the owner's plan), and the click-through is the check that loop runs against.
- The prototype files are served with `Access-Control-Allow-Origin: *`. Anything on the same server that is private must not move under `/prototype/files/`.
- Browser tests in the backend suite skip themselves where Playwright's Chromium isn't installed (`pip install -e ".[evals]"`). Set `SPECWRIGHT_CHROMIUM` to use another Chromium.
- A prototype built before the tracer existed still gets it, because it is added when the files are served.
- The vision check needs a funded key and, per prototype, about 50 model calls with an image each.
