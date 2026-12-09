# 0045: A Specify stage, with evidence lines and proposed lines

Date: 2026-12-09

## Context
Session 32. The pipeline ran end to end on a private dataset and the PRD was the weak part. It gives each feature's stories and criteria but never says how the feature behaves: no rules, data, states, settings, edge cases or integrations. A team couldn't build from it.

The cause is our own rule. Every PRD sentence must cite evidence (ADR 0027), and a spec is mostly decisions that no interview states: a 3-day hold, a retry limit, who may see a report. A writer held to "cite or don't write" either leaves them out or cites a nearby item and dresses the decision up as a finding. The second is worse.

## Decision
**A Specify stage between Features and the PRD.** `stages/specify.py`, prompt `specify_v1.md`. For each accepted feature, one Sonnet call writes a `FeatureSpec` with six sections in order: problem statement, scope boundary, solution overview (a description and a flowchart), solution details (rules, data, states and transitions, configuration, exceptions, integrations, permissions and audit, reporting, non-functional needs, acceptance criteria), evals, and open items and dependencies.

**Every line has a `basis`.** `evidence`: the cited items show it, so it must cite real IDs and the existing citation checker reads it against them, clause by clause (ADR 0027). `proposed`: the model's own design decision. It cites nothing, gives a one-line rationale, and appears as a choice for the PM to confirm. A metric's baseline must be `evidence` (or null when no item has a number) and its target must be `proposed`.

**Why proposals are allowed here and nowhere else.** The problem list, the stories and the PRD's facts are claims about the world: who has the problem, how often, what they said. A claim nobody made is an invention, so those stages stay evidence-only. A spec is different. It says what the product will do, which is a decision, and a decision has no evidence to cite, only a reason. Forcing a citation onto it is the failure we want to avoid. So a proposal is allowed where the content is a design choice, it is labelled, and it can't be mistaken for a finding: code checks that it cites nothing and that it has a rationale, and Session 33 puts a Confirm, Edit or Reject on each one. The PRD's `choice` sentences (goals, targets, risks) are the same idea in a small way. The spec makes it the main shape of the document, so the label has to be strict.

**Code does what has one right answer** (ADR 0004 again):
- The acceptance criteria are copied from the accepted feature, deep copies, word for word. The model's schema has no field for them.
- Five code checks, none calls a model: `sections_present` (every part of every section has a line; `test_cases` may be empty), `basis_labelled` (evidence cites, proposed explains and cites nothing, baselines are evidence, targets are proposed), `citations_exist` (the ID exists and the writer was shown it), `flowchart_parses`, `criteria_unchanged`.
- The citation checker is reused unchanged. Each `evidence` line goes to it as a PRD `Ref` of kind `fact`, so the batching, the budget and the clause-level standard are the PRD's.

**The flowchart is nodes and edges, drawn by code.** The brief asks for a Mermaid flowchart that parses. A model that writes Mermaid text can break it with a quote, a bracket or a node called `end`, and nothing in the test suite could tell. So the model returns nodes (start, step, decision, end) and edges, and code renders the text, the way the design stage does. `flowchart_parses` checks the graph (one start, an end, no dead ends, everything reachable, every decision has two or more labelled exits, no node called `end`), renders it, and reads the text back to see that it holds the same nodes and edges. All 10 flowcharts of the eval also parsed with Mermaid 12 in a browser. That check is not in the test suite.

**The model gets one flat list of tagged lines.** The first version had the six sections as nested objects. The API refused it: "the compiled grammar is too large" (strict mode, ADR 0003). One list of lines with a `part` tag, plus `flow`, `data`, `metrics` and `test_cases`, was accepted. Code sorts the lines back into the nested `FeatureSpec`, so everything after the model call works on the readable shape.

**No defaults on the basis fields.** In strict mode a field with a default is optional, and the model leaves it out. The first live run came back with every `evidence_ids` and `rationale` empty, and one baseline had the field names written inside its text. Making them required fixed it. A test would not have found it: it was a property of the live model.

## Alternatives considered
- **Let the model write raw Mermaid and parse it.** Closer to the words of the brief. It needs a real Mermaid parser (a browser, or Node with a DOM), which the test suite doesn't have, or a hand-written one that would be wrong. Drawing it in code needs neither.
- **Allow proposals in the PRD's facts too.** One mechanism everywhere. It would let a model-invented number into a sentence that reads as a finding. The PRD keeps `fact` and `choice` as they are.
- **A proposal may cite the items it rests on.** More context for the PM. The brief says no citations, and a cited proposal is the thing the checker can't tell from an unsupported evidence line. A line that rests on evidence and adds a decision is split in two (the prompt says so).
- **One model call per section.** Fits the grammar limit with the nested shape. Six calls per feature, each without the others' rules, and a spec whose parts disagree.
- **A fix loop, like the PRD's.** The numbers below show it would have work to do. It is a second piece of work, so it wasn't added (see Consequences).

## Consequences
**Result.** `specify_v1`, two runs on the five accepted CareSlot features (`prd_v1`), 10 specs, $1.77 in all (about $0.18 a spec):

| Number | Result |
| --- | --- |
| Sections complete | 60 of 60 |
| Code checks passed | 50 of 50 |
| `evidence` lines supported (checker) | 78 of 114 (68%), none unread |
| **Unlabelled proposals** | **36** (22 in run 1, 14 in run 2) |
| Proposals per feature | 62.6 |

The spec is complete and well formed every time. The weak number is the one that matters: a third of the `evidence` lines hold a clause that the cited items don't say. They fall into four kinds:
- **10: an answer cited without its question.** "About 35 chats this month" is about joining a waitlist only next to the question before it. The writer sees the link (`answers=` in the brief) but the prompt doesn't tell it to cite the question. The PRD prompt has the same gap: the PRD eval's checker flagged the 35-chat baseline for the same reason (ADR 0027).
- **11: a data field or screen the evidence doesn't name.** `profile.date_of_birth` or an "Add family member" screen, labelled `evidence` because the cited item mentions the date of birth or the notes box. The field name and the screen are the writer's design.
- **8: a role or a generalisation.** "Front-desk staff" for a speaker the item never names as staff, or "patients" for one patient.
- **7: other.** One cites an item that says the opposite (the server's time zone), and a few turn "this happened" into "this must exist".

The review rule applies (show only flagged lines). The flagged lines are in `evals/results/2026-12-09T10-51-04Z_prd_v1_specify_v1_claude-sonnet-5-5_specify.md`, each with the checker's reason. Whether each flag is right is the owner's call, as in ADR 0027. Nothing here was audited by a person.

**What each fix would be, if the owner wants one.** Tell the writer to cite the question with its answer, and that a data field's name and screen are always `proposed` (with the evidence line saying only what the item shows). Both are prompt changes (`specify_v2`) and a new eval run. A fix loop like the PRD's would also work. Neither is in this session.

**Proposals are most of the document**: 62.6 a feature, against 11.4 `evidence` lines. That is what a spec is, and it is a lot for a PM to confirm. Session 33's Spec tab has to make that review quick (group them, confirm a part at once), or the Confirm step will be skipped.

**Not checked.** Whether a proposal is a good one. Whether a spec that passes every check is one a team could build from: no engineer has read one. Whether the `proposed` label is ever wrong the other way (a line that rests on evidence but is labelled a proposal): the checker only reads `evidence` lines. Numbers in `evidence` lines are checked by the citation checker only, not by the PRD's code check for numbers.

**Nothing is stored yet.** The spec isn't saved, there is no route, no MCP tool and no screen, and the PRD doesn't read it. That is Session 33.
