# Flagged items: click-through eval design_v1

Only dead links (the gate) and missing steps are listed. Write your ruling after each: **right** (a real problem in the prototype) or **wrong** (the eval is too strict, for example it clicked in a state a person would not be in).

## prototypes/eval-design_v1-run1/design-v1: dead link `FT-5.S1:4`

- Flow FT-5.S1 (main): on SC-4, "Picks 'next 14 days' and confirms", should go to SC-5 (success)
- Reason: The element can't be clicked: something covers it: <div data-screen="SC-4" data-ac="FT-5.AC1" data-story="FT-5.S1" class="fixed inset-0 z-40 flex items-center justify-center bg-black/40">…</div> intercepts pointer events

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: dead link `FT-5.S2:b1.2`

- Flow FT-5.S2 (branch 1): on SC-5, "Confirms leaving", should go to SC-5 (empty)
- Reason: The element can't be clicked: something covers it: <div data-screen="SC-5" class="fixed inset-0 z-40 flex items-center justify-center bg-black/40">…</div> intercepts pointer events

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: dead link `FT-5.S2:b2.2`

- Flow FT-5.S2 (branch 2): on SC-5, "Confirms leaving", should go to SC-5 (error)
- Reason: The element can't be clicked: something covers it: <div data-screen="SC-5" class="fixed inset-0 z-40 flex items-center justify-center bg-black/40">…</div> intercepts pointer events

Ruling: 

