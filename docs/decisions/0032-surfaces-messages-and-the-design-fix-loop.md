# 0032: Criteria say where they happen, the design adds messages, and failed checks go back to the writer

Date: 2026-12-06

## Context
The first design eval (ADR 0031) flagged 11 acceptance criteria in both runs that no screen could show: reminder send times, delivery rates, who is notified first. The critic also flagged FT-8.AC6, where the patient must get a message within 15 minutes and the flow only showed a banner. The owner ruled that the flags were right and the stage was wrong. A design stage shouldn't be asked to put a delivery rate on a screen, and a message the product sends isn't a banner.

Two more things came with the ruling. Structural check failures differed from run to run (a branch on the wrong screen in one, unreachable screens in the other), and a writer can repair those if it is told what failed.

## Decision
**Every acceptance criterion has a surface: `screen`, `message` or `system`.**
- `screen`: a user sees or does it on a screen. A state or a flow step shows it.
- `message`: the product sends the user an SMS, push or email. A message template shows it.
- `system`: it happens inside the product and no user sees it. A "Behind the scenes" entry says how it would be tested.

The field is optional (`surface: Surface | None`) so features saved before this session stay valid. `define_v4` sets it on new features. The PM can edit it with `PATCH`, like any other field.

**Design classifies the rest.** A criterion with no surface goes to one cheap Sonnet call (`design_surface_v1`) that returns a surface, a `certain` flag and a one-line reason for each. A criterion the model skips stays `screen` and uncertain. The design records where each surface came from (`feature`, `design` or `assumed`), and `uncertain_surfaces` is the list the PM reads. A surface the feature set itself is never reclassified.

**Message templates are designed items.** `MSG-n` has a channel (`sms`, `push` or `email`, from `design_system.CHANNELS`), a recipient, a trigger, timing and text with `{placeholders}`. A banner is a screen component and doesn't satisfy a `message` criterion. Code makes the IDs, as for screens.

**System criteria don't count as uncovered.** They go in a "Behind the scenes" section with a `how_tested` line. The check `criteria_mapped` only asks that each one has a note. The critic never sees them: there is no screen or message to read.

**Eight checks, not seven.** `criteria_mapped` now means "each criterion is where its surface says". A new check, `messages_valid`, requires a real channel, a trigger, a timing, a text and at least one real criterion on every template.

**A fix loop for structural failures** (`stages/design_fix.py`). Failed checks and the whole design go to the writer. It answers with only the items it changed, in full. Code applies them to a copy and runs all eight checks again. A round is kept only if the number of problems drops, and at most two rounds run. The loop can't change a story, a criterion or a surface, and it is told not to tag a criterion where it doesn't belong. A criterion no screen can show stays uncovered, so the gap stays visible. Rounds are recorded inside the saved design, so no database change was needed.

## Alternatives considered
- **Flag system criteria and let the PM move them.** That was the v1 behavior, and it buried real findings under 11 expected ones.
- **Classify only in design.** It's cheaper, but every new feature would depend on a second guess. Define wrote the criterion and knows what it meant, so it classifies new ones.
- **Make `surface` required.** It would break every saved feature.
- **Judge the fix with a model.** The failed checks are the judge, and "fewer problems" is a number. No second model call.
- **Keep a round that moves problems around.** A round that adds as many as it removes teaches the loop nothing. Strictly fewer is the bar.
- **Add channels beyond three.** Three cover the criteria in the eval. A fourth is one line in `CHANNELS`.

## Consequences
The design is smaller to argue with: what is flagged is a real gap, not a criterion with no home. The cost is a classifier that can be wrong, and the PM now reads the uncertain ones. Surface classification isn't stable across runs: in the eval the same criteria came back as `message` in one run and `system` in another. Setting the surface in define, where the criterion is written, is the fix, and the reason the classifier is a stopgap for old features.

The fix loop isn't proven on real data yet. Both eval runs passed all eight checks on the first write, so it never ran outside the tests. We'd revisit it once a run fails a check.

ADR 0033 extends the loop to the critic's flags and saves surface rulings on the features.

This supersedes ADR 0031 on three points: seven checks, "there is no fix loop", and the 11 unmappable criteria.
