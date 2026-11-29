# Specwright

Specwright turns messy product inputs into a spec you can build from, and then into a prototype you can click.

Feed it support tickets, interview notes, SOPs or a one-line idea. It finds the real problems, defines features with testable acceptance criteria, writes the PRD, maps the UX flows and generates a clickable prototype. Every screen traces back to the ticket or interview line that justified it.

> Status: week 1 of a 12-week public build. Follow along in the commit history.

## Pipeline

| Stage | Input | Output |
| --- | --- | --- |
| 1. Ingest | Files of any supported type | Evidence store with source tags |
| 2. Synthesize | Evidence | Ranked problem list with cited evidence |
| 3. Define | Chosen problems | Features, user stories, acceptance criteria, RICE |
| 4. Specify | Features | PRD with citations |
| 5. Design | Stories | Screen inventory and user flows |
| 6. Prototype | Screen specs | Clickable React prototype |

A human approves the output of every stage before the next one runs.

## AI concepts in this repo

Structured output, embeddings, hybrid RAG, tool use, agent loops, multi-agent orchestration, the Claude Agent SDK harness, MCP server and client, skills, memory, human-in-the-loop gates, guardrails against prompt injection, model routing, vision, tracing and evals. Each one is tied to a real job in the pipeline. See `docs/decisions/` for why each choice was made.

## Evals

Quality is measured, not assumed. The first golden dataset is 200 synthetic support tickets for a fictional clinic-booking app, with 8 problems planted at known frequencies. The synthesis stage is scored on how many it finds.

| Version | Found (one problem matches 50%+) | Covered (all problems together cite 50%+) | Noise tickets cited | Cost | Date |
| --- | --- | --- | --- | --- | --- |
| v0 baseline (`synthesize_v1`, Sonnet 5.5, dataset v1) | 7 of 8 | 8 of 8 | 50 of 88 (dataset bug, see ADR 0005) | $0.07 | 2026-11-22 |
| `synthesize_v1`, Sonnet 5.5, dataset v2 (one-off noise) | 7 of 8 | 8 of 8 | 0 of 88 | $0.06 | 2026-11-29 |
| `synthesize_v1`, Sonnet 5.5, dataset v2, with the `variants` field in the schema (2 runs) | 8 of 8, then 7 of 8 | 8 of 8 both | 0 of 88 both | $0.07 | 2026-11-29 |
| `synthesize_v2` (groups by user problem, lists variants), Sonnet 5.5, dataset v2 (2 runs) | 8 of 8 both | 8 of 8 both | 0 of 88 both | $0.07 | 2026-11-29 |
| `synthesize_v2`, **Sonnet 5.5**, dataset v2 (3 runs, mean, range) | 8.0 of 8 (8 to 8) | 8.0 of 8 (8 to 8) | 0.0 of 88 (0 to 0) | $0.0695 ($0.0687 to $0.0703), 24.3s | 2026-11-29 |
| `synthesize_v2`, **Haiku 5.5**, dataset v2 (3 runs, mean, range) | 7.7 of 8 (7 to 8) | 8.0 of 8 (8 to 8) | 0.7 of 88 (0 to 2) | $0.0043 ($0.0040 to $0.0045), 21.7s | 2026-11-29 |

Run it with `python evals/run_evals.py` (add `--dataset clinic_tickets_v1` for the old data, `--prompt synthesize_v1` to pick a prompt, `--model claude-haiku-5-5` to pick a model, `--runs 3` to repeat and get mean and range). Run one eval at a time. Reports land in `evals/results/`.

## Run it

```bash
cd backend
pip install -e ".[dev]"
export SPECWRIGHT_API_KEY=sk-ant-...
pytest
uvicorn app.main:app --reload
```

## License

MIT
