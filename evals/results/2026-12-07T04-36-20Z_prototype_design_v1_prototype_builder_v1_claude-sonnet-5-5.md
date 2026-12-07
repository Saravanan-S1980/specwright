# Prototype eval: design_v1, prototype_builder_v1, claude-sonnet-5-5

2 runs on the accepted design (11 screens, 95 flow steps). Limits: 40 turns, $3.00 per build.

| Run | Outcome | Build | Checks | Turns | Tool calls | Cost | Wall time | Refused calls | Source lines |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | finished | pass | 5/5 | 19 | 18 | $0.70 | 3.4 min | 0 | 979 |
| 2 | finished | pass | 4/5 | 17 | 16 | $0.66 | 3.0 min | 0 | 1280 |

| Check | Run 1 | Run 2 |
| --- | --- | --- |
| build | pass | pass |
| routes | pass | pass |
| flow_steps | pass | pass |
| traceability | pass | FAIL |
| no_external_calls | pass | pass |

Mean over 2 runs: build passes 2 of 2, check pass rate 90%, 18 turns, $0.68, 3.2 minutes. Total $1.36.
