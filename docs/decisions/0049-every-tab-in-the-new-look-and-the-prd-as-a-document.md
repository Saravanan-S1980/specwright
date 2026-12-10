# 0049: Every tab in the new look, and the PRD as a document

Date: 2026-12-10

## Context
Session 35. Session 34 built the tokens, the stage rail, the evidence panel and the Spec screen (ADR 0048). Five tabs still looked like shadcn's default, and the PRD was a long block of markdown with citation chips in the text. This session moves the other tabs onto the tokens, gives Problems and Features lines the evidence panel can show, and builds the PRD as a reading document. It also adds one toggle to the Spec screen, "Show only items for me", at the owner's request.

## Decision
**The tabs keep their features. Only the look changes.** Every colour already came from the tokens through shadcn's variables, so the work is markup. Three shared pieces carry it:
- `Pill` no longer wraps shadcn's `Badge`. It picks one of the design's token colours by tone (evidence for accepted and ready, decision for medium and waiting, check for failed and critical, question for in progress, dashed for anything neutral). One place decides what a word looks like on every tab.
- `PageTitle` takes a `lead`, one line saying what the page is for, so every tab opens the same way.
- `Panel` is the surface card with a 17px title that the checks and reports now use.

**Problems and Features get lines for the panel.** A problem is a line (basis: evidence, cites its items). A user story is a line. A story with no evidence is shown as "proposed", with the writer's assumption as its reason, which is what the panel already does for the Spec. The panel's basis sentence for the Spec ("the citation checker read it clause by clause") would be untrue on Problems, so a line can carry its own `note`. Acceptance criteria and edge cases are not lines: they cite nothing, so the panel would have nothing to show.

**Design and Prototype keep the drawer.** The brief puts the docked panel on Problems, Features, Spec and PRD. On Design and Prototype it opens as a drawer, as the trace panel already did. They use the same tokens, cards and pills.

**The PRD is a document.** One reading column, 720px at most, 17px with a 1.7 line height. Citations are small raised numbers, numbered by the order the document first cites each item. Each button keeps the item's ID as its accessible name, so a screen reader and the tests still hear "M08-T034" and a person sees "12".
- **The right margin is the evidence panel.** At 1280px the rail (248) and the column (720) leave room for one 360px panel, not two. So the panel does both jobs: with nothing picked it lists every cited item in reading order, with its number, ID and the first lines of its text. Picking a number in the text, or an item in the list, shows the item in full (the question above its answer), with a link back to the list. The list is handed to the panel by the page (`setIndex`), so the panel stays one component.
- **Marks.** A line the PM confirmed carries the writer's note "(PM decision.)". The reader now sees it as a small chip in the decision colour. A question the PM kept open is a chip in the question colour. The other notes ("Accepted feature: story 1") stay as small quiet text. These are display only: the marks come from the markdown the API sent, and nothing here decides what is a PM decision.
- **The checks sit in one row.** Closed when every check passed, with the result in a line ("8 of 8 code checks passed, 50 of 50 sentences supported"). Open on its own when a check failed or the citation checker flagged a sentence, so a problem is never hidden behind a click.

**"Show only items for me" on the Spec screen.** The owner asked for a toggle that hides evidence and feature lines. I read "items for me" as the lines a person acts on: decisions, questions, checks and defaults (the proposed lines). Evidence lines and lines that restate the accepted feature are hidden, and a section left with no lines disappears. The counters, the Accept button and the keyboard walk do not change, since they already ignore those lines. The toggle says how many lines it hides. It lives in the page, so it stays on while you move between features, and it is not saved between visits.

**The public demo's replay needed no change.** The look is all in the web app, and the demo's API already returns what the new screens read (accepted specs with proposed lines, a PRD with a functional specification, a design, a ready prototype). The deployed demo shows the new look when the web app is deployed.

**A stage never shows a tick on top of a closed stage, or on an input that changed.** `computeStages` has two rules. First, a stage made from a version that is no longer the current one is "needs review" with a count of 1: a PRD copied from an older spec version or a different set of features ("Written from older specs"), a design made from an older PRD, a prototype made from an older design. Second, after the stages are worked out, any stage that comes after a locked stage and would show a tick shows "needs review" instead, with the same kind of line ("Built from an older design"). The case that found it: the PRD is rewritten and not accepted, so Design is locked, but the old design is still accepted, so Prototype showed a tick. The rail only reads what the API sends (`design.prd_version`, `prototype.design_version`, and the spec versions the PRD copied, which the PRD record already carries). A PRD saved before Session 33 has no spec versions, so only its feature list is compared. The stale stage's own page is not changed in this PR.

**Update, 2026-12-10 (Session 36).** The second rule no longer says "older". A stage after a locked stage may be made from the current version, so it now reads "Waiting on the PRD": it names the stage just before the first locked one, which is what the locked stage waits for. "Built from an older design" and the other "older" lines stay for the first rule only, a real version mismatch, and only those stages mark their page (a note at the top, and the Prototype status instead of "ready").

## Alternatives considered
- **A second, separate margin column on the PRD.** It fits only above about 1500px. Below that the document or the margin has to give way, and the page would need its own narrow-screen rules on top of the panel's. Using the panel gave one set of rules.
- **Numbering citations on the server.** The order a document first cites an item is the order of its text. The web app reads the markdown it already has, so there is no new field and no way for the number and the text to disagree.
- **Showing every PRD check card open, as before.** Two tall cards sat above the document and pushed the first sentence off the screen.
- **Keeping shadcn's `Badge` for pills.** Its variants (default, secondary, destructive) are button colours. They cannot say "decision" or "question".
- **Hiding the toggle's lines with CSS only.** A hidden section would still be in the page for a screen reader. Filtering the lines removes them.

## Consequences
Every tab now looks like the Spec screen. The PRD reads like a document, and a person can follow a claim to its evidence without leaving the page.

On a screen narrower than 1100px the margin list is not shown, since the panel is a drawer there. A number in the text still opens the item. A narrow reader who wants the whole list in order has the evidence appendix at the end of the document, which is in the order the writer chose, not reading order. Worth revisiting if the PRD is read on phones.

The list has one button per cited item (75 for the CareSlot PRD). It is fine at this size and would want a window if a PRD cited thousands.
