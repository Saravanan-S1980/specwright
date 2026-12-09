# 0045: A Specify stage, with evidence, feature and proposed lines

Date: 2026-12-09

## Context
Session 32. The pipeline ran end to end on a private dataset and the PRD was the weak part. It gives each feature's stories and criteria but never says how the feature behaves: no rules, data, states, settings, edge cases or integrations. A team couldn't build from it.

The cause is our own rule. Every PRD sentence must cite evidence (ADR 0027), and a spec is mostly decisions that no interview states: a 3-day hold, a retry limit, who may see a report. A writer held to "cite or don't write" either leaves them out or cites a nearby item and dresses the decision up as a finding. The second is worse.

## Decision
**A Specify stage between Features and the PRD.** `stages/specify.py`, prompt `specify_v2.md` (`specify_v1.md` is the first version, kept frozen). For each accepted feature, one Sonnet call writes a `FeatureSpec` with six sections in order: problem statement, scope boundary, solution overview (a description and a flowchart), solution details (rules, data, states and transitions, configuration, exceptions, integrations, permissions and audit, reporting, non-functional needs, acceptance criteria), evals, and open items and dependencies.

**Every line has a `basis`, one of three.**
- `evidence`: the cited items show it, so it must cite real IDs and the existing citation checker reads it against them, clause by clause (ADR 0027).
- `feature` (added in the review of this session): the line restates the accepted feature's own stories, criteria or out-of-scope items, and cites them by number (`story 2`, `criterion 5`, `out-of-scope 3`). Code checks the number exists. The PM already approved these, so they are not proposals and need no confirmation. Code checks that the reference exists. It does not check that the line says what the story says.
- `proposed`: the model's own design decision. It cites nothing, gives a one-line rationale, and appears as a choice for the PM to confirm. A metric's baseline must be `evidence` (or null when no item has a number) and its target must be `proposed`.

**Every proposal has a weight** (review change 5): `decision` (the PM must choose, because a reasonable PM could pick differently) or `default` (a sensible standard to accept in bulk). The eval reports decisions per feature, with an aim of 15 or fewer. The writer assigns the weight itself.

**Why proposals are allowed here and nowhere else.** The problem list, the stories and the PRD's facts are claims about the world: who has the problem, how often, what they said. A claim nobody made is an invention, so those stages stay evidence-only. A spec is different. It says what the product will do, which is a decision, and a decision has no evidence to cite, only a reason. Forcing a citation onto it is the failure we want to avoid. So a proposal is allowed where the content is a design choice, it is labelled, and it can't be mistaken for a finding: code checks that it cites nothing and that it has a rationale, and Session 33 puts a Confirm, Edit or Reject on each one. The PRD's `choice` sentences (goals, targets, risks) are the same idea in a small way. The spec makes it the main shape of the document, so the label has to be strict.

**Code does what has one right answer** (ADR 0004 again):
- The acceptance criteria are copied from the accepted feature, deep copies, word for word. The model's schema has no field for them.
- Five code checks, none calls a model: `sections_present` (every part of every section has a line; `test_cases` may be empty), `basis_labelled` (evidence cites, a feature line cites a reference that exists, proposed explains itself and cites nothing, only proposals have a weight, baselines are evidence, targets are proposed), `citations_exist` (the ID exists and the writer was shown it), `flowchart_parses`, `criteria_unchanged`.
- The citation checker is reused unchanged. Each `evidence` line goes to it as a PRD `Ref` of kind `fact`, so the batching, the budget and the clause-level standard are the PRD's.
- **The question travels with its answer** (review change 2). `add_questions` uses the PRD's `question_before` (ADR 0030): where an `evidence` line cites an interview answer, code puts the question before it in the citations. The writer isn't asked to remember.
- **An unsupported line becomes a proposal** (review change 4). After the checker runs, `verify_specs` turns each `evidence` line the checker didn't support into a `proposed` line weighted `decision`, with the checker's reason as its rationale. Nothing is dropped (ADR 0030): the text stays, and `spec.demoted` keeps the citations it had and the reason. The eval's supported rate and unlabelled count are taken before this step, so they measure the writer. A line the checker never read (its batch failed) stays `evidence` and is listed as unread.

**The flowchart is nodes and edges, drawn by code.** The brief asks for a Mermaid flowchart that parses. A model that writes Mermaid text can break it with a quote, a bracket or a node called `end`, and nothing in the test suite could tell. So the model returns nodes (start, step, decision, end) and edges, and code renders the text, the way the design stage does. `flowchart_parses` checks the graph (one start, an end, no dead ends, everything reachable, every decision has two or more labelled exits, no node called `end`), renders it, and reads the text back to see that it holds the same nodes and edges. All 10 flowcharts of the eval also parsed with Mermaid 12 in a browser. That check is not in the test suite.

**The model gets one flat list of tagged lines.** The first version had the six sections as nested objects. The API refused it: "the compiled grammar is too large" (strict mode, ADR 0003). One list of lines with a `part` tag, plus `flow`, `data`, `metrics` and `test_cases`, was accepted. Code sorts the lines back into the nested `FeatureSpec`, so everything after the model call works on the readable shape. The review's two new fields (`feature_refs` and `weight` on every line) pushed it over the limit again. So the data fields, test cases, flow and metrics, which are always proposals, now have their own slim shapes with no basis to choose, and only the plain lines carry all five basis fields. A flow can no longer be `evidence`: no item draws a process, and one that did could be written as lines.

**No defaults on the basis fields.** In strict mode a field with a default is optional, and the model leaves it out. The first live run came back with every `evidence_ids` and `rationale` empty, and one baseline had the field names written inside its text. Making them required fixed it. A test would not have found it: it was a property of the live model. A test now checks that every basis field is required in the schema the model gets.

**Prompt versions.** `specify_v1` is frozen, as the first run's numbers came from it, but it can't be re-run as it was: the schema it writes into changed. `specify_v2` is the default. It tells the writer that field names, screen names and any new behaviour are always proposed, that one person's experience stays one person ("one member says"), what a `feature` line is, and what `decision` and `default` mean. It doesn't state the aim of 15, so the writer isn't tuned to a number.

## Alternatives considered
- **Let the model write raw Mermaid and parse it.** Closer to the words of the brief. It needs a real Mermaid parser (a browser, or Node with a DOM), which the test suite doesn't have, or a hand-written one that would be wrong. Drawing it in code needs neither.
- **Allow proposals in the PRD's facts too.** One mechanism everywhere. It would let a model-invented number into a sentence that reads as a finding. The PRD keeps `fact` and `choice` as they are.
- **A proposal may cite the items it rests on.** More context for the PM. The brief says no citations, and a cited proposal is the thing the checker can't tell from an unsupported evidence line. A line that rests on evidence and adds a decision is split in two (the prompt says so).
- **One model call per section.** Fits the grammar limit with the nested shape. Six calls per feature, each without the others' rules, and a spec whose parts disagree.
- **A fix loop, like the PRD's.** Not added. The demotion does the job a fix loop does for a PM (a line the checker won't vouch for is shown as a choice), at no extra model cost.
- **Drop an unsupported line.** Cleaner spec, and it loses a claim the PM may know to be true. ADR 0030 decided against it.
- **Let a proposal keep its citations.** The brief says none, and a demoted line's old citations are in `spec.demoted` for anyone who wants them.
- **Count demoted lines as defaults.** It would lower the decision count. Nobody has confirmed them and the checker found a clause the evidence doesn't say, so they are decisions.

## Consequences
**Result: before and after.** Two runs each on the five accepted CareSlot features (`prd_v1`), the same checker. Before is `specify_v1` (the first version of this stage, with only evidence and proposed lines). After is `specify_v2` with the five review changes. The flagged lines of both runs are in `evals/results/` (`..10-51-04Z_..._specify_v1_...` and `..11-35-48Z_..._specify_v2_...`).

| | Before (v1) | After (v2) |
| --- | --- | --- |
| Sections complete | 60 of 60 | 60 of 60 |
| Code checks passed | 50 of 50 | 50 of 50, and 50 of 50 again after the demotion |
| `evidence` lines written | 114 | 120 |
| `evidence` lines supported (checker, before the demotion) | 78 of 114 (68%) | 111 of 120 (92%) |
| **Unlabelled proposals** (before the demotion) | **36** | **9** |
| Lines that restate the feature (`feature`, need no confirmation) | n/a | 136 (13.6 a spec) |
| Proposals per feature (after the demotion) | 62.6 | 51.7 |
| **Decisions per feature** | not measured | **14.3** (run 1 13.8, run 2 14.8) |
| Cost, two runs | $1.77 | $2.09 |

The unlabelled count fell from 36 to 9. I can't say how much each change did: they went in together. By my reading of the flags, the data-field kind (11 before) is gone and the role-or-generalisation kind (8) is down to one. Of the 9 that remain, 6 need a turn more than one back (the question before an answer is added, but "that" in "how often does that happen?" can point two turns up, and `question_before` only looks at one), 1 infers that a named person is the interviewee's child, and 2 are the same line in both runs ("the feature builds on UTC storage"), a new behaviour written as a dependency. Each flagged line, with the checker's reason, is in the report. Whether each flag is right is the owner's call, as in ADR 0027. Nothing here was audited by a person.

**The aim of 15 decisions is met on average (14.3) and missed by feature.** Four of the 10 specs are over it: FT-4 with 18 and 20, FT-1 with 17, FT-5 with 16. FT-8 and FT-13 are at 10 and 11. The 20 decisions of FT-4 in run 2, read one by one, are 12 design choices (scope, rules, data fields, configuration, exceptions, non-functional needs, metric targets), 5 open questions and 3 demoted lines. So two things push the count without being decisions the PM would weigh: open items (a question is a decision to make, by this definition, but it is also one line to answer) and demoted lines (a finding the checker couldn't support, not a design choice the writer put forward). One of FT-4's three metric-target decisions is a placeholder ("To be set once a baseline is measured"), which is a gap, not a target. I read these 20 myself and haven't audited the weights.

**Proposals are still most of the document**: 51.7 a feature, of which 14.3 are decisions and 37.4 are defaults. The Session 33 Spec tab should show decisions first and let a PM accept defaults a part at a time.

**Not checked.** Whether a proposal is a good one, or the weights right: the writer assigns them, and no person has compared them with their own. Whether a spec that passes every check is one a team could build from: no engineer has read one. Whether a `feature` line says what the story says: code checks only that `story 2` exists. Whether the `proposed` label is ever wrong the other way (a line that rests on evidence but is labelled a proposal): the checker only reads `evidence` lines. Numbers in `evidence` lines are checked by the citation checker only, not by the PRD's code check for numbers. Whether the 9 remaining flags are right.

**Possible next steps, not done.** Let `question_before` reach more than one turn, or have the writer cite the turn that defines "that". Weigh open items on their own scale. Count demoted lines separately in the decision number. None is in this session.

**Nothing is stored yet.** The spec isn't saved, there is no route, no MCP tool and no screen, and the PRD doesn't read it. That is Session 33.
