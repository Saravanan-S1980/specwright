# 0006: Model routing, measured

Date: 2026-11-29

## Context
`config.py` names three models: fast (Haiku 5.5), main (Sonnet 5.5) and deep (Opus 5.5). Until now every stage used main. Before we route stages to cheaper models, we need numbers.

## Decision
We ran `synthesize_v2` on clinic_tickets_v2, three runs per model (`--runs 3`):

| | Sonnet 5.5 | Haiku 5.5 |
| --- | --- | --- |
| Found (of 8) | 8.0 (8 to 8) | 7.7 (7 to 8) |
| Covered (of 8) | 8.0 (8 to 8) | 8.0 (8 to 8) |
| Noise cited (of 88) | 0.0 (0 to 0) | 0.7 (0 to 2) |
| Cost per run | $0.0695 | $0.0043 |
| Latency | 24.3s | 21.7s |

Haiku costs about 16 times less and is a little faster. It loses a bit of quality: it sometimes misses one problem as a single group and cites an odd noise ticket. Three runs is a small sample, so treat the gap as a signal and not a proof.

Routing:
- **Synthesize stays on Sonnet.** This stage decides what the product team sees. A missed problem costs more than a few cents.
- **Ingest, tagging and other mechanical stages use Haiku** when they arrive. They have clear right answers, and we can measure them the same way.
- **Define, Specify and Design start on Sonnet.** Revisit with their own evals.
- **Opus is reserved for critique** (a second model checking another's output), once that stage exists.

The rule: a stage moves to a cheaper model only after an eval on that stage shows no meaningful drop.

## Alternatives considered
- Haiku everywhere: cheapest, but synthesis quality dropped in the one place quality matters most.
- Sonnet everywhere: simple, and at $0.07 per run affordable today. It gets expensive once stages multiply and users upload more data.
- Route by input size at run time: more moving parts than we need yet.

## Consequences
Prices live in `config.py` and every trace line now has `cost_usd`, so cost per stage is visible. `--model` and `--runs` make the next comparison one command. The price table is hand-maintained, so a stale price silently skews cost numbers. An unknown model costs 0.0, which is easy to spot.
