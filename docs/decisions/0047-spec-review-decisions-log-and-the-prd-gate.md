# 0047: Reviewing a spec, remembering it, and building the PRD's functional section from it

Date: 2026-12-09

## Context
Session 33, part B. A spec is mostly proposals (ADR 0045), and until now nothing let a person act on them. The PRD still had no rules, data or states. Three questions: how a person reviews 50 proposals without rubber-stamping, where the review is stored, and how the accepted result reaches the PRD without a model rewriting it.

## Decision
**Saved specs with append-only reviews.** `specs.py`, three tables: `specs` (one row per version, with its code checks and citation report), `spec_reviews` (one row per action: confirm, edit or reject, with who, when and a reason), and `spec_acceptances`. A review is never updated. The newest row for a line wins, so a person can change their mind until the version is accepted, and the history stays. An accepted version is frozen: later reviews are refused.

**Review rules, enforced by the API and shown by the page.**
- `evidence` and `feature` lines need no review, and a review of one is refused.
- Decisions, questions and checks are reviewed one at a time. There is no call that takes several.
- Defaults are accepted by `accept-defaults`, which takes one section and touches only unreviewed defaults. There is no call for all sections. A bulk acceptance is saved with `bulk: true`, so the log can tell it from a deliberate click.
- A spec is accepted only when every proposal has a review, all code checks pass, and no evidence line went unread by the checker. `blockers` says which. The Accept button on the page is off while anything waits.
- An edit changes the text only. Structured lines (a data field, a metric, a flow) keep their other fields, so an edit can't silently change what a metric measures.
- A confirmed question stays an open item. Confirming says "yes, this is a real open question", not "answered".

**The decisions log reads the rows, with no second copy.** `decisions.py` gets four new kinds, one for each review action and one for an accepted spec. They are built from the review tables when asked, the way rejections and hand edits already are (ADR 0029). A second table would drift from the first.

**Project memory for the spec writer.** `past_for_spec` gives the writer the PM's confirmations, edits and rejections for that feature, newest 40, inside `<past_decisions>` in the brief. Bulk-accepted defaults are left out: they say nothing a writer needs to keep to. Spec lines are excluded from `past()`, which feeds the feature and PRD writers, so a rejected spec line can't leak into a stage that doesn't know what a spec line is.

**The PRD's Functional specification is built by code.** `functional_spec_for` copies the accepted specs into the PRD: evidence and feature lines as they are, a confirmed proposal as a plain statement attributed to the PM's decision, an edited one in the PM's words, a rejected one dropped. No model touches it. The model's schema has no field for it, as with acceptance criteria in ADR 0045. An eighth code check, `functional_spec_unchanged`, compares the section to what the accepted specs say. It sits after Scope in the document. Evidence IDs cited in it join the PRD's appendix.

**The gate.** `SpecStore.require_accepted` runs before the PRD writer is called, so a refusal costs nothing. Every accepted feature needs an accepted spec, and the PRD route answers 409 naming each feature that doesn't have one. It also refuses when a feature's acceptance criteria changed after its spec was accepted, because the spec copied the old criteria.

**The Spec tab** sits between Features and PRD. It only reads the API: the weights, statuses, blockers and counts all come from it. The tab holds names for sections and nothing else about the rules.

**The MCP tool `specify_feature`** writes a spec. I did not add tools to review or accept one. That would let an agent sign off on a spec without a person reading it, which is the thing the review is for. The consequence: through MCP alone the PRD stays blocked until someone accepts specs in the web app or the API. Say if you want review tools, and I'd add them with a warning in the description.

**The replay and the public demo.** The replay answers the spec writer from run 1 of the saved v3 eval, and the checker from that run's saved findings, so the three lines the real checker rejected arrive as checks with its reasons. The demo seeds through the real routes and shows all five accepted specs, because the gate requires them. The demo's review is all "confirm", done as `demo`. It shows a reviewed spec, not a judgment.

## Alternatives considered
**One "accept all defaults" button.** Quicker. It is how a spec gets 30 lines nobody read. A section is a unit a person can read in a minute.

**Let the model write the PRD's functional section from the specs.** It would read better. It would also paraphrase decisions, and a PM's "no" would no longer be provably gone. Copying keeps the decision log and the document in step.

**A second log table for spec decisions.** Simpler to query. It becomes a second source of truth.

**Review tools on MCP.** See above.

## Consequences
Reviewing is slower than before, on purpose. At about 10 decisions, 7 questions and 30 defaults to read per feature, five features is a long afternoon. The weights in ADR 0046 decide how long that is.

The PRD is now blocked until every accepted feature is specced. That is the point, and it is a new way for a run to stop. The error says which feature and what to do.

Not measured: whether the review actually changes what a PM decides, whether project memory stops a rejected line returning across many runs (the live run showed it once, ADR 0046's caveat applies), and how the tab reads to someone who wasn't there for the design.
