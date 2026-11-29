# Week 4 sessions

Start each in a **new** session on the `specwright` environment. End every session with: "Open a pull request and explain each file in plain words." Use the next free ADR number.

Baseline from week 3 (`synthesize_v3`, Sonnet 5.5, clinic_mixed_v1): found 9 of 10, 0 of 2 red herrings raised. The miss was P7, a problem that lives only in the SOP: the front desk re-types intake and insurance details by hand. Nobody complains about it, so the model never saw it.

## Session 14: find the problems nobody complains about

SOPs and requirements docs don't complain. Their problems hide in the process: steps done by hand, the same data typed twice, workarounds for systems that don't talk to each other, checks that exist only because something upstream fails. A good PM reads those as problems. Teach the model to do the same.

> Write `prompts/synthesize_v4.md`, starting from v3. Add a section on latent process problems: in SOPs, requirements docs and meeting notes, treat these as problems even when nobody complains: manual re-entry of data that already exists elsewhere, copy-paste between systems, workarounds, rework loops, manual checks that compensate for an upstream failure, and steps that depend on one person's memory. For these, the persona is the person doing the work (for example front-desk staff), and the description must name the step and what it costs (time, errors, delay). Keep the rule that one item alone is not a problem unless it describes a step done on every occurrence; a step in an SOP runs every time, so a single SOP step can be enough. Don't weaken the red-herring rule: a loud complaint in one meeting still needs support elsewhere.
>
> Add an optional `kind` field to `Problem` with values `voiced` (users or staff complain about it) and `latent` (found in the process). Run v3 and v4 on clinic_mixed_v1 with `--runs 3`, and v4 on clinic_tickets_v2 with `--runs 3` to check nothing regressed. Report found, red herrings, and any new problems v4 raises that aren't in the answer key. Read each of those before calling it noise: some may be real latent problems the answer key missed. Add README rows and an ADR.

## Sessions 15 onwards: retrieval

Next comes embeddings and hybrid search, so Specwright can handle more evidence than fits in one prompt. That needs one decision first: which embeddings model to use. Plan it after Session 14 lands.

## Backlog (small fixes to slot in)

- **Read tables in Word files.** Meeting minutes often keep decisions and action items in a table, and `extract_text` skips Word tables today. Read each table row as a line of text (cells joined with " | "), in document order, for meetings, SOPs and requirements docs. Add a fixture with an action-item table.
- **Let the user correct a detected type.** The classifier misses ambiguous files (an idea backlog that looks like a helpdesk log). The upload response should show the detected type and reason, and a `PATCH /projects/{id}/files/{n}` should let the user re-type a file and re-parse it. This is the first human-in-the-loop gate.
