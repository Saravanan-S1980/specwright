# Prototype eval: design_v1, prototype_builder_v1, claude-sonnet-5-5

2 runs on the accepted design (11 screens, 95 flow steps). Limits: 60 turns, $6.00 per build.

| Run | Outcome | Build | Checks | Turns | Tool calls | Cost | Wall time | Refused calls | Source lines |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | finished | pass | 5/5 | 15 | 14 | $0.65 | 2.9 min | 0 | 1210 |
| 2 | finished | pass | 5/5 | 16 | 15 | $0.65 | 3.2 min | 0 | 1079 |

| Check | Run 1 | Run 2 |
| --- | --- | --- |
| build | pass | pass |
| routes | pass | pass |
| flow_steps | pass | pass |
| traceability | pass | pass |
| no_external_calls | pass | pass |

Mean over 2 runs: build passes 2 of 2, check pass rate 100%, 16 turns, $0.65, 3.0 minutes. Total $1.30.
