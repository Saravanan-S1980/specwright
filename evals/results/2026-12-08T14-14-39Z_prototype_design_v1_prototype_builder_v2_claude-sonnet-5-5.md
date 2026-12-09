# Prototype eval: design_v1, prototype_builder_v2, claude-sonnet-5-5

2 runs on the accepted design (11 screens, 95 flow steps). Limits: 40 turns, $3.00 per build.

| Run | Outcome | Build | Checks | Turns | Tool calls | Cost | Wall time | Refused calls | Source lines |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | finished | pass | 5/5 | 20 | 18 | $0.78 | 4.8 min | 0 | 1164 |
| 2 | finished | pass | 5/5 | 18 | 16 | $0.78 | 4.8 min | 0 | 1147 |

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
| 1 | 0 | 1 | 5/5 | 1 | 19/20 | 17 | $0.75 | first build |
| 1 | 1 | 1 to 0 | 5/5 | 0 | 20/20 | 3 | $0.03 | kept |
| 2 | 0 | 3 | 5/5 | 3 | 18/20 | 15 | $0.74 | first build |
| 2 | 1 | 3 to 0 | 5/5 | 0 | 20/20 | 3 | $0.03 | kept |

| Run | Status | Dead links | Flows completed | Failures left | Total turns | Total cost | Cap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ready | 0 | 20/20 | 0 | 20 | $0.78 | inside $3.00 and 40 turns |
| 2 | ready | 0 | 20/20 | 0 | 18 | $0.78 | inside $3.00 and 40 turns |

**2 of 2 builds reached `ready`.**


Mean over 2 runs: build passes 2 of 2, check pass rate 100%, 19 turns, $0.78, 4.8 minutes. Total $1.56.
