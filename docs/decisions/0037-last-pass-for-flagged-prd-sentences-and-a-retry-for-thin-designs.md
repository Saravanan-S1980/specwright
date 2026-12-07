# 0037: A last pass for flagged PRD sentences, a retry for thin designs, and no define_v6

Date: 2026-12-07

## Context
Session 25's re-runs found three loose ends.

1. **PRD.** After two fix rounds, one sentence was still flagged ("...when the front desk only sees the empty chair and has no idea why"). The writer returned the same text, the checker rejected it again, and the PM got a PRD with a sentence nobody can accept.
2. **Design.** One run of `design_v3` came back with 1 screen, no components and no messages (3 of 29 criteria covered). The fix loop reverted both rounds because it can't fix a design that thin. A repeat gave 11 screens and 29 of 29.
3. **Define.** I reported `define_v5` below `define_v2` and said I could not tell which change caused it, because v5 also carries the v3 and v4 changes. The owner asked for a `define_v4` baseline, and for a `define_v6` if v5 was clearly below v4.

## Decision
**1. A last pass in the PRD fix loop** (`stages/prd_fix.py`, prompt `prd_fix_final_v1`, setting `prd_fix_final_prompt`). It runs once, after the last round, only if a sentence is still flagged and the loop is on.
- The writer gets a stricter job: take the clause the checker names out, send it in `moved_to_confirm`, and don't re-cite. Code refuses an answer that moves nothing and cites nothing new, because that is what rounds 1 and 2 already tried.
- The checker reads whatever was rewritten.
- If a sentence still fails, code moves the **whole sentence** to Choices to confirm (`OpenQuestion`, origin `removed`, `source_ref` set), in the words it had. Code can't tell which clause failed, so the whole sentence is the clause. It is only done where the section keeps another sentence, or for a metric's optional baseline (the `removable` rule that already existed).
- A sentence that has to stay (a section's only sentence, a persona, a metric's name or target, or a flagged question) stays flagged, and an unresolved flag still blocks accepting. A visible flag beats a missing section.
- If the writer failed in an earlier round, the last pass skips the model and only the code fallback runs. Otherwise a model outage would hand back the same text, which is what this change is meant to stop.
- The pass is a `FixRound` with `final=True`. A correction made by code has `action="moved_to_confirm"`, with the checker's reason kept. Nothing is deleted: the text is in the PRD, under the heading where the PM decides.

**2. A retry for a thin first design write** (`stages/design.py`, `write_design`). If the first write covers under half of the screen and message criteria, or has fewer screens than accepted features, the first write is discarded and the writer runs again, at most once. System criteria don't count toward the half, because a behind-the-scenes note is not something a screen shows. The second write is kept whatever it covers, because a third try is a cost the fix loop and the checks should take instead. If the second write raises, the first stands. The retry is saved on the spec (`write_retry`: reason, first counts, outcome) and printed in the Markdown. Designs saved before this field load as before.

**3. No `define_v6`.** The baseline run (`define_v4`, 2026-12-07, same dataset and judge):

| | Stories supported | Criteria testable | "With a question" | Cost |
| --- | --- | --- | --- | --- |
| `define_v2` | 37 of 44 (84%) | 90 of 98 (92%) | 7 | $2.29 |
| `define_v4` | 38 of 45 (84%) | 81 of 98 (83%) | 17 | $2.43 |
| `define_v5` | 38 of 47 (81%) | 85 of 98 (87%) | 13 | $2.33 |

v5 isn't clearly below v4: 38 supported stories each (the share is lower only because the writer wrote two more), and 4 more testable criteria. With one run each, 98 criteria and an Opus judge, I treat a gap of a few items as noise. The gap that looks real is v2 to v4 on criteria (92% to 83%, "with a question" 7 to 17), and it was there before Session 25 swapped any example. My earlier note that the v5 drop might come from the new examples was wrong in pointing at them. I have not looked into what changed between v2 and v4.

## Consequences
- Four existing tests changed because they recorded the old behaviour: "the flag stays". They now say where the sentence went. The gate on a flag that can't move is still tested, with a lone sentence.
- `fix_rounds` in a PRD's history now counts the last pass as a round.
- The scripted server's "flagged mode" (which gives the browser tests a PRD that can't be accepted) now switches the fix loop off while it is on, as `SPECWRIGHT_PRD_FIX_ROUNDS=0` does. With the loop on, the last pass would move that sentence and there would be nothing left to block on. I did not run the Playwright suite or regenerate screenshots here (no `node_modules` in this session), so run it before relying on `07b-prd-flagged`.
- The real PRD and design evals were not re-run after this change. The unit tests script the writer, so they show the code does what it says, not that a real writer follows `prd_fix_final_v1`. Whether the real last pass often fixes a sentence or often falls back to the whole-sentence move is unmeasured.
- A whole-sentence move can send a sentence to Choices that was mostly right. The checker's reason is saved in the round, so the PM can see why.

## Alternatives considered
- **Drop the flagged sentence.** Loses a claim. ADR 0030's rule is that no claim is deleted.
- **Ask the writer again with the same prompt.** Rounds 1 and 2 are that, and they failed.
- **Retry a thin design more than once.** Each retry is another full screens call plus a flows call per feature, and a design still thin after two writes needs a person, not a third guess.
- **Fail the design when both writes are thin.** The fix loop and code checks already report it, and a saved report is more useful than an error.
- **Write `define_v6` anyway.** It would change a prompt on evidence that is inside the noise.
