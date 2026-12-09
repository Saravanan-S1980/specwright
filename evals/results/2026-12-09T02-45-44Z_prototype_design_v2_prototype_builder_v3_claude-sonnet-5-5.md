# Prototype eval: design_v2, prototype_builder_v3, claude-sonnet-5-5

2 runs on the accepted design (12 screens, 99 flow steps). Limits: 40 turns, $3.00 per build.

| Run | Outcome | Build | Checks | Turns | Tool calls | Cost | Wall time | Refused calls | Source lines |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | finished | pass | 6/6 | 15 | 14 | $0.77 | 4.5 min | 0 | 1091 |
| 2 | finished | pass | 6/6 | 16 | 15 | $0.72 | 4.0 min | 0 | 1008 |

| Check | Run 1 | Run 2 |
| --- | --- | --- |
| build | pass | pass |
| routes | pass | pass |
| flow_steps | pass | pass |
| traceability | pass | pass |
| no_external_calls | pass | pass |

## Per round

Round 0 is the first build. A repair round is kept only if failures dropped and nothing that passed now fails; otherwise the build from before it is put back. The numbers on a repair row are what the checks said right after that round, even if it was undone.

| Run | Round | Failures | Code checks | Dead links | Flows completed | Turns | Cost | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 0 | 6/6 | 0 | 20/20 | 15 | $0.77 | first build |
| 2 | 0 | 0 | 6/6 | 0 | 20/20 | 16 | $0.72 | first build |

| Run | Status | Dead links | Flows completed | Failures left | Total turns | Total cost | Cap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ready | 0 | 20/20 | 0 | 15 | $0.77 | inside $3.00 and 40 turns |
| 2 | ready | 0 | 20/20 | 0 | 16 | $0.72 | inside $3.00 and 40 turns |

**2 of 2 builds reached `ready`.**


Mean over 2 runs: build passes 2 of 2, check pass rate 100%, 16 turns, $0.74, 4.2 minutes. Total $1.49.
