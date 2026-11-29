# 0014: Teach the prompt to find problems nobody complains about

Date: 2026-11-29

## Context
`synthesize_v3` missed P7 in `clinic_mixed_v1`: the front desk re-types intake and insurance details by hand. It lives only in the SOP, three steps, and no ticket or interview mentions it. v3 also told the model to report a problem only when two items show it, so a single SOP step could never qualify.

## Decision
- **`synthesize_v4.md`** is v3 plus a section on latent process problems: manual re-entry, copy-paste between systems, workarounds, rework loops, manual checks that compensate for an upstream failure, and steps that depend on one person's memory.
- **One narrow exception to "two items".** A step in an SOP runs on every occurrence, so one SOP step can be enough. A single item that isn't a recurring step (one remark in a meeting, one person's wish) still needs support. The red-herring rule is unchanged and restated.
- **The persona is the person doing the work**, and the description must name the step and its cost. The prompt says to use only costs the evidence states, so the model doesn't invent minutes.
- **`Problem.kind`** is optional: `voiced` (people complain) or `latent` (found in the process). Optional so old output stays valid. The prompt asks for it; the schema allows it for every prompt, so v3 can fill it in too (it did once).
- v3 stays frozen. v4 uses the `<evidence>` tags, so no change to `format_evidence`.
- The eval report gets a section, "Returned problems that match nothing in the answer key", so extras get read by a person, not counted as noise by default.

## Results (Sonnet 5.5, 3 runs each)
- `clinic_mixed_v1`: v3 found 9.3 of 10 (P7 in 1 of 3 runs, so last week's "always missed" was a bit unlucky). v4 found **10 of 10 every run**. Red herrings raised: 0 of 2 for both.
- `clinic_tickets_v2`: v4 found 8 of 8, 0 noise. No regression.
- v4 cites more untagged evidence on the mixed set (12.3 vs 7.7 of 210). I read every extra problem:
  - **Day sheet printed because the tool has no live view** (D10-P003, P015, sometimes P002), raised in all 3 runs. This is a real latent problem the answer key missed: staff print paper and reconcile it by hand. Candidate P11.
  - **Insurance details photocopied and retyped every visit** (D10-P009), raised in 2 runs. This is half of P7, split off as its own problem. Real, but not new.
- So the rise in "noise" is the key being incomplete, not the model being wrong.

## Alternatives considered
- Drop the two-item rule for SOPs entirely: would let one-line SOP remarks in as problems. The "step done on every occurrence" test is tighter.
- Add P11 to the answer key now: I'm leaving the key alone. Editing it right after seeing what v4 says would be tuning the test to the answer. Revise it deliberately in a later session, with v3 and v4 both rescored.

## Consequences
v4 costs about 2% more per run than v3. Latent problems can be raised with thin evidence (one SOP step), so a human should still read them. The `kind` field lets the UI show them apart. Only one dataset has a latent problem, so 10 of 10 is a small sample.
