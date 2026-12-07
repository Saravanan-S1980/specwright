# 0039: A PM accepts a design before a prototype is built

Date: 2026-12-07

## Context
Session 26 says the prototype builder needs "an accepted design". Specwright had no such thing. A PRD version can be accepted (ADR 0028) and the design stage refuses to start without one, but a saved design was only ever "the latest". Without a sign-off, the most expensive stage so far (an agent that runs for minutes and spends dollars) would start from whatever design was written last, flagged or not.

I asked before adding it, because it is more than the brief lists. The owner said yes, with two extra points: refuse a design that still has unresolved design-critic flags, "the same rule as PRD acceptance", and show an Accept button on the Design tab.

## Decision
Design acceptance copies PRD acceptance, piece for piece.

- **A separate table, `design_acceptances`** (project, version, who, when). A column on `designs` would need a migration, and ADR 0026 has none. No row means not accepted. `prd_acceptances` was made the same way.
- **`POST /projects/{id}/design/{version}/accept`** and the **`accept_design`** MCP tool (the latest version if none is given). Accepting an accepted version changes nothing: the first who and when stay.
- **What blocks it** (`DesignRecord.blockers`, every blocker is listed in the 409):
  1. a failed code check, with its problems;
  2. a criterion the design critic flagged (`review.flagged`), with its text and the critic's reason;
  3. a criterion nobody judged (`review.unreviewed`: the review ran out of steps or money, or the feature has no flows). A criterion nobody read is one nobody checked, which is the PRD's rule for an unread fact.

  There is no way to override a flag. A flag is cleared by writing the design again (a new version), as a PRD's is. The fix loop already sends flags back to the writer twice before a version is saved, so a flag that reaches acceptance is one the loop could not fix.
- **`DesignStore.latest_accepted`** is what the prototype builder reads. It is the newest accepted version, not the newest version, the same way the design stage reads `PrdStore.latest_accepted`.
- **The decisions log gets a `design_accepted` entry** ("Design version 1 was accepted."), and it is in `LOG_ONLY`: the log shows it, but define and the PRD writer never read it. A sign-off tells a writer nothing it can act on, and showing it would change their prompts for no reason.
- **The Design tab** has an "Accept version N" button next to "Write a new version", and a pill that says "accepted by web, <time>" or "not accepted". The server's refusal is shown as it is, like the PRD tab.

## Alternatives considered
- **"Accepted" means "saved, and the eight checks pass."** No new table, route or tool. I passed on it because a PM's sign-off would then gate the PRD and the design but not the prototype, and a design with critic flags could be built without anyone choosing to.
- **Build from the latest design with no gate** and add acceptance later. Cheapest now, and it spends real money on designs nobody has read.
- **Let the PM accept a flagged design with a reason.** It is a real need (a critic can be wrong, and the owner has ruled "critic wrong" before). But it is a bigger feature: where the ruling is saved, who sees it, how it shows in the log. I left it out. The `*_flagged.md` review and the "write again" path cover it until it is wanted.

## Consequences
- A design written before this change has no acceptance row, so it is "not accepted" until someone accepts it. Nothing is lost.
- The browser test (`frontend/e2e/path.spec.ts`, step 6) now accepts the replayed design. That design has no flag, so the test covers the allowed path. The refusal is covered by unit tests (`tests/test_design_accept.py`); there is no scripted "flagged design" for the browser.
- The prototype is built from the accepted version, which can be older than the latest design. The API says which design version a build used (`design_version`).
