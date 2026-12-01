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

## Update: classify runs on Haiku (Session 11)
The first mechanical stage arrived: `stages/classify.py` labels an uploaded file as one of six source types from its name and first 2,000 characters. We ran it on `doc_types_v1` (30 labelled files, 5 per type), three runs:

| | Haiku 5.5 |
| --- | --- |
| Accuracy | 100.0% (30 of 30, every run) |
| Cost per run (30 files) | $0.0053, about $0.00018 per file |
| Latency | 43.7s per 30 files (40.8s to 46.5s) |

That clears the 95% target, so by the rule above classify stays on Haiku. We didn't run it on Sonnet: there is nothing to gain from a model that costs about 20 times more when the cheap one makes no mistakes.

Caveat: 30 files is a small sample, and I wrote the prompt and the files in the same session, so the files may be easier than real uploads. The `interview` vs `transcript` pair is the one to watch, because a real interview-style team call sits close to the line. Grow the dataset with real misses before trusting 100%. A wrong label is also cheap to fix, because the caller can pass `source_type` to override it.

## Update: the synthesize prompt is routed from config too (Session 15)
The API route and the MCP server still called `synthesize()` with its built-in default, `synthesize_v1`, long after v4 won the evals. A default buried in `stages/synthesize.py` is easy to forget, so prompt choice now follows the same rule as model choice: it lives only in `config.py`.

- `settings.synthesize_prompt` defaults to `synthesize_v4`. Set `SPECWRIGHT_SYNTHESIZE_PROMPT` to override it without touching code.
- `synthesize()` and `load_prompt()` take `None` by default and read the setting at call time. The API route and MCP server pass nothing. `run_evals.py` uses the setting as its `--prompt` default.
- `backend/tests/test_prompt_config.py` points the config at a non-default prompt and checks that the API route, the MCP server and the eval runner all send that prompt to the model. A hard-coded prompt name in any entry point fails it.

Trade-off: changing the default changes what every caller gets, so old eval numbers stay reproducible only because the prompt files are frozen and `--prompt` still picks any of them.

## Update: the critic runs on Opus (Session 18)
Opus was reserved for critique, and the critic exists now (ADR 0023). We ran the same eval on both models, three runs each, on 17 problems with 8 injected faults:

| | Opus 5.5 | Sonnet 5.5 |
| --- | --- | --- |
| Faults caught (of 8) | 8.0 (8 to 8) | 8.0 (8 to 8) |
| Good problems wrongly dropped | 0 | 0 |
| Real citations removed from untouched problems | 3.7 (2 to 7) | 27.3 (23 to 31) |
| Cost per run | $0.945 | $0.411 |

The rule says to move a stage to a cheaper model only when an eval shows no meaningful drop. Both models catch every planted fault, but Sonnet takes about 7 times as many real citations off problems nobody tampered with. That is a drop, so the critic stays on Opus. The caveat is in ADR 0023: I read a sample of the removed items and have no labels for the rest.
