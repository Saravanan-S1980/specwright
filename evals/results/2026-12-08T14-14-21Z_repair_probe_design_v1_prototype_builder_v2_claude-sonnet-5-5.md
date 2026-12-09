# Live repair test: design_v1, prototype_builder_v2, claude-sonnet-5-5

A real agent built the prototype. Then the script broke it: a modal open on load on SC-4 (7 flow steps on that screen) and the criteria FT-4.AC3, FT-4.AC4 removed from their `data-ac` tags. The loop then ran as in the product.

| Round | Failures | Code checks | Dead links | Flows completed | Turns | Cost | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 4 | 4/5 | 2 | 19/20 | 21 | $0.72 | first build (after the planting) |
| 1 | 4 to 0 | 5/5 | 0 | 20/20 | 4 | $0.04 | kept |

Final status: **ready**, 0 failures left, 25 turns, $0.76 (cap $3.00, 40 turns).

- Round 1: Failures dropped from 4 to 0 and nothing new broke.
