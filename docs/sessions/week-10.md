# Week 10 sessions: from stories to a spec

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number. For human review, show me only flagged items with the reason.

Where we are: the pipeline runs end to end, and the public demo is live. I ran it on a private dataset from a domain I know well. Problems and features were good. The PRD wasn't: it gives each feature's stories and acceptance criteria but never says how the feature behaves. It has no rules, data, states, configuration, edge cases or integrations. A team couldn't build from it.

The cause is our own rule: every PRD sentence must cite evidence, and a spec is mostly decisions that no interview states. The fix keeps the rule and adds a second kind of line: a **proposal**, clearly labelled, that I confirm or change.

## Session 32: a Specify stage

> Add a Specify stage between Features and PRD: `backend/app/stages/specify.py`, prompt `specify_v1.md`, Pydantic schema `FeatureSpec`. For each accepted feature it writes one spec with these sections, in this order:
>
> 1. **Problem statement:** as-is state, challenges, opportunity.
> 2. **Scope boundary:** in scope and out of scope for this feature.
> 3. **Solution overview:** a short description plus a process or logic flow as a Mermaid flowchart.
> 4. **Solution details:** business rules and logic; data (fields read and written, and their source); states and transitions; configuration (what an admin can change); exceptions and edge cases; integrations; permissions and audit; reporting; non-functional needs (volume, speed, availability); acceptance criteria.
> 5. **Evals:** how we'll know the feature works. Metrics with a baseline where the evidence has one, a proposed target, and for any model-driven behaviour, the test cases an eval set needs.
> 6. **Open items and dependencies.**
>
> Every line in sections 1 to 6 has `basis`: `evidence` (it must cite evidence IDs, and the existing citation checker verifies them) or `proposed` (no citations, a one-line rationale, and it appears as a choice to confirm). Code copies the acceptance criteria from the accepted feature, word for word; the model doesn't write them. Code checks: every section present, every `evidence` line cites real IDs the checker supports, every `proposed` line has a rationale, the flowchart parses, acceptance criteria match the feature exactly. The prompt stays domain-neutral (the guard test must pass); put any worked example in a domain we don't use.
>
> Eval on the saved CareSlot accepted features (`evals/datasets/define_v1` or the newest accepted set): 2 runs. Report sections complete, `evidence` lines supported (judge), **unlabelled proposals** (an `evidence` line whose citations don't support it: this is the failure that matters), proposals per feature, and cost. Show me only flagged lines. Record the design in an ADR, including why proposals are allowed here and nowhere else.

## Session 33: put the spec in front of me, then in the PRD

> Add a **Spec** tab between Features and PRD in the web app. It shows each feature's spec with `evidence` lines carrying citation chips and `proposed` lines visibly marked, each with Confirm, Edit and Reject. Accepting a spec needs every proposal confirmed, edited or rejected; the decision log records each one, and project memory carries them into later runs. Add an MCP tool `specify_feature`. The PRD then gains a **Functional specification** section that code builds from accepted specs (confirmed proposals become plain statements attributed to the PM's decision, rejected ones are dropped), and the PRD can't be generated until every accepted feature has an accepted spec. Update the replay so the public demo shows one spec. One live end-to-end run on CareSlot to prove it.
