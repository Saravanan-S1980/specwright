# Specwright

Specwright turns messy product inputs (interview notes, SOPs, support tickets, ideas) into a ranked problem list, features, a cited PRD, UX flows and a clickable prototype, and every screen traces back to the evidence that justified it.

**[Try the live demo](https://specwright-saravanan.vercel.app).** It replays saved runs of a fictional clinic-booking app (CareSlot), read only, with no model behind it. Click a citation in the PRD, or a button in the prototype, and see the interview line it came from. The API sleeps when idle, so the first load can take about a minute.

## The pipeline

A human approves the output of every stage before the next one runs.

```mermaid
flowchart LR
  A["1. Ingest<br/>files become citable evidence"] -->|approve| B["2. Synthesize<br/>ranked problems"]
  B -->|approve| C["3. Define<br/>features, stories, criteria"]
  C -->|approve| D["4. Specify<br/>PRD, every sentence cited"]
  D -->|approve| E["5. Design<br/>screens, states, flows"]
  E -->|approve| F["6. Prototype<br/>clickable, traceable"]
```

## What it looks like

These are screenshots of the live demo, taken 2026-12-10.

| | |
| --- | --- |
| ![Inputs: 11 files, each with its detected type, item count and index status](docs/screenshots/demo-1-inputs.jpg) | ![PRD citation panel: a cited interview answer shown with the question asked before it](docs/screenshots/demo-2-prd-citation.jpg) |
| **Inputs.** 11 files become 350 citable items, each with a detected type you can correct. | **PRD citation panel.** Click any citation to read the evidence. An answer comes with the question before it. |
| ![Design flows: one flow diagram per user story with the criteria it covers](docs/screenshots/demo-3-design-flows.jpg) | ![Prototype trace panel: a clicked button shows its story, acceptance criterion and evidence IDs](docs/screenshots/demo-4-prototype-trace.jpg) |
| **Design flows.** One diagram per story (20 in this design), with each acceptance criterion mapped to a step. | **Prototype trace panel.** Click a button in the prototype and see its story, its criterion and the evidence behind it. |

## Headline results

Every number comes from a saved file in [`evals/results/`](evals/results). The last column says what the number does not show. The datasets are synthetic and mine, and most samples are small.

| Stage | Result | Source | Why, and what it doesn't show |
| --- | --- | --- | --- |
| Problems (CareSlot, 350 items) | 11 of 11 planted problems found in all 3 runs, 0 of 2 red herrings raised, $0.098 a run | [summary](evals/results/2026-12-06T17-49-10Z_clinic_mixed_v1.1_synthesize_v5_claude-sonnet-5-5_summary.json) | ADRs [0012](docs/decisions/0012-mixed-dataset-and-what-the-scores-show.md), [0014](docs/decisions/0014-latent-process-problems.md), [0015](docs/decisions/0015-add-p11-to-the-mixed-answer-key.md). I added one answer (P11) to the key after the model raised it, so that one is partly circular. |
| Problems (Ledgerly, a second domain) | 10 of 10 found in all 3 runs, 0 of 2 red herrings raised, $0.083 a run | [summary](evals/results/2026-12-06T17-50-43Z_expense_mixed_v1_synthesize_v5_claude-sonnet-5-5_summary.json) | ADR [0035](docs/decisions/0035-domain-neutral-prompts-and-a-second-dataset.md). Same shape as the first dataset, and I wrote it, so it shows no drop on a new domain, not general quality. |
| Search | Capped precision@5 0.850 against a gate of 0.85, hit@5 1.000. Keyword search alone: 0.463 and 0.788 | [run](evals/results/2026-12-01T10-35-58Z_retrieval_v1_voyage-4-lite_contextual_pooled_v2.json) | ADRs [0016](docs/decisions/0016-hybrid-retrieval.md), [0019](docs/decisions/0019-contextual-chunks.md). A borderline pass: one question flips it. The labels have kappa 0.512 against my own audit. |
| Critic agent | 8 of 8 injected faults caught, 0 of 13 real problems dropped. Sonnet also caught 8 of 8 but removed 27.3 real citations a run, Opus 3.7 | [Opus](evals/results/2026-12-01T12-07-39Z_critic_v1_critic_v1_claude-opus-5-5_summary.json), [Sonnet](evals/results/2026-12-01T12-09-18Z_critic_v1_critic_v1_claude-sonnet-5-5_summary.json) | ADR [0023](docs/decisions/0023-critic-agent.md). The citation count picked Opus, because the fault count tied. I wrote the 8 faults, so this doesn't show the critic is right on faults I didn't think of. |
| Features | Testable criteria went from 74% (`define_v1`) to 92% (`define_v2`). The default, `define_v5`, scores 87% | [v1](evals/results/2026-12-01T16-13-56Z_define_v1_define_v1_claude-sonnet-5-5.json), [v2](evals/results/2026-12-02T02-13-28Z_define_v1_define_v2_claude-sonnet-5-5.json), [v5](evals/results/2026-12-07T01-47-34Z_define_v1_define_v5_claude-sonnet-5-5.json) | ADRs [0024](docs/decisions/0024-define-features.md), [0025](docs/decisions/0025-define-v2-and-folding-duplicates.md). One run each, labelled by an Opus judge. In my 15-label audit the judge was stricter than I was on 6. |
| PRD | Cited sentences supported: 82 of 95 as written, 94 of 94 after the fix loop. 0 numbers without a source | [run](evals/results/2026-12-06T14-29-56Z_prd_v1_prd_v1_claude-sonnet-5-5.json) | ADRs [0027](docs/decisions/0027-write-the-prd-with-every-claim-cited.md), [0028](docs/decisions/0028-fix-loop-accept-prd-and-choices-to-confirm.md), [0030](docs/decisions/0030-never-drop-a-claim-and-answers-with-their-questions.md). 94 of 94 is the checker passing rewrites of its own flags. It isn't a person's judgment. |
| Design | Code checks 7 of 8 before the fix loop, 8 of 8 after. 29 of 29 screen and message criteria covered. Critic flags 3 before, 0 after. $1.42 | [run](evals/results/2026-12-09T02-45-21Z_design_v1_design_v4_claude-sonnet-5-5.json) | ADRs [0031](docs/decisions/0031-design-stage-screens-then-flows.md), [0032](docs/decisions/0032-surfaces-messages-and-the-design-fix-loop.md), [0043](docs/decisions/0043-components-shown-only-in-their-states.md). One run. A design that passes every check isn't proven to be a good design. |
| Prototype | 2 of 2 builds reached `ready`. Both needed their repair round: 1 and 3 dead links before, 0 after. $1.56 for both | [run](evals/results/2026-12-08T14-14-39Z_prototype_design_v1_prototype_builder_v2_claude-sonnet-5-5.json) | ADRs [0038](docs/decisions/0038-prototype-builder-in-the-agent-sdk-harness.md), [0041](docs/decisions/0041-prototype-repair-loop-and-the-ready-gate.md), [0042](docs/decisions/0042-builder-prompt-v2-vision-opens-tabs-and-dialogs.md). Two builds are not a failure rate. The `ready` gate has since gained the state check and the label check, and a Session 29 build that passed then would now be `needs_review` because of unreadable buttons ([0043](docs/decisions/0043-components-shown-only-in-their-states.md)). |

## How it was built

I'm a product manager learning to build AI products hands-on. I wrote the brief for each of 31 sessions ([`docs/sessions/`](docs/sessions)), Claude Code wrote the code, and I decided what stayed. The repo is the evidence:

- **Evals before opinions.** 14 synthetic datasets in [`evals/datasets/`](evals/datasets) and one saved result per run in [`evals/results/`](evals/results). A prompt change ships when its numbers say so, and the older prompt stays frozen so old rows keep their meaning.
- **Human audits of the model judges.** I labelled 30 retrieval judgments (90% agreement, kappa 0.706), then 28 on the second label set (89%, kappa 0.512), 15 feature judgments (the judge agreed on 9) and 12 PRD judgments (it agreed on 11). The ADRs say what I changed because of them: [0019](docs/decisions/0019-contextual-chunks.md), [0024](docs/decisions/0024-define-features.md), [0027](docs/decisions/0027-write-the-prd-with-every-claim-cited.md).
- **44 decision records** in [`docs/decisions/`](docs/decisions), each with the alternatives I turned down. [0005](docs/decisions/0005-one-off-noise-in-eval-dataset.md) is the first time an eval was wrong and the dataset was the bug.
- **Rules that held.** Ask before adding anything beyond the brief. One task per pull request. Tests run with no API key, and `pytest` in `backend/` runs them all. Uploaded content is data and never gets to give the model instructions.
- **What went wrong, in public.** Five of the lessons are written up in [`docs/posts/`](docs/posts).

**What isn't proven.** The Docker images have not been built end to end. The `define_v6` prompt is written but never ran, because the API usage limit stopped the eval. The live check of the `shown_in` repair call never ran for the same reason. Every dataset is synthetic.

## Where to start running it

Locally: [Run it](#run-it) and [Run it yourself](#run-it-yourself) below. Use Specwright from Claude Desktop or Claude Code: [MCP server](#use-specwright-from-claude-mcp-server).

---

## Details and history

Everything below is the long version: how each stage works, every eval table, and the setup guides. It is kept in build order.

Feed it support tickets, interview notes, SOPs or a one-line idea. It finds the real problems, defines features with testable acceptance criteria, writes the PRD, maps the UX flows and generates a clickable prototype. Every screen traces back to the ticket or interview line that justified it.

**Specwright is domain-neutral.** It works on any product's evidence: a clinic app, an expense tool, an online store. **CareSlot** (a clinic-booking app) and **Ledgerly** (a B2B expense-approval app) are fictional demo datasets, written only to test and show the tool. Neither company exists, every name and number in them is invented, and no product prompt names either one. A test (`backend/tests/test_prompts_are_domain_neutral.py`) fails if a clinic word gets into a prompt the product runs.

## Pipeline

| Stage | Input | Output |
| --- | --- | --- |
| 1. Ingest | Files of any supported type | Evidence store with source tags |
| 2. Synthesize | Evidence | Ranked problem list with cited evidence |
| 3. Define | Chosen problems | Features, user stories, acceptance criteria, RICE |
| 4. Specify | Accepted features | PRD with citations, checked in code and by an agent |
| 5. Design | Accepted PRD | Screens, states, components, message templates and a flow per story, checked in code, fixed by a loop and read by an agent |
| 6. Prototype | Accepted design | Clickable Vite + React prototype, built by an agent in the Claude Agent SDK harness and checked in code |

A human approves the output of every stage before the next one runs.

## Supported input formats

Every file is split into small, citable pieces by plain code (no AI). The ID says where a piece came from, so a PRD can point at "row 12 of the third file".

| Source type | Formats | One Evidence per | ID example | Kept as metadata |
| --- | --- | --- | --- | --- |
| Support tickets | `.csv`, `.xlsx` | ticket row | the ticket's own ID, or `F03:T-0001` when two files reuse it | other columns, plus `sheet` for Excel |
| Idea (free text) | `.txt`, `.md` | file | `I01` | file name |
| Idea backlog | `.xlsx`, `.csv` | row | `I03-R012` (file 3, row 12) | `submitted_by`, `votes`, `date`, plus `sheet` for Excel |
| Meeting notes, interviews | `.txt`, `.md`, `.vtt`, `.docx`, `.pdf` | speaker turn | `M01-T014` | `speaker` |
| SOPs, requirements | `.md`, `.txt`, `.docx`, `.pdf` | paragraph or numbered step | `D02-P007` | nearest `heading` |

Word tables are read as rows: each row becomes one item written as `Header: value; Header: value` (the first row is the header), in page order under the nearest heading. Old `.xls` files are rejected with a message asking for `.xlsx`. Excel dates and numbers are read as text (`2026-03-04`, `1001`). Blank rows are skipped, and an Excel ticket export uses the first sheet that has an ID column and a body column.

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
| `synthesize_v3` (any source type, `<evidence>` tags), **Sonnet 5.5**, dataset v2 (3 runs, mean, range) | 8.0 of 8 (8 to 8) | 8.0 of 8 (8 to 8) | 0.0 of 88 (0 to 0) | $0.0707 ($0.0700 to $0.0721), 23.1s | 2026-11-29 |
| `synthesize_v4` (latent process problems), **Sonnet 5.5**, dataset v2 (3 runs, mean, range) | 8.0 of 8 (8 to 8) | 8.0 of 8 (8 to 8) | 0.0 of 88 (0 to 0) | $0.0719 ($0.0710 to $0.0731), 22.9s | 2026-11-29 |

### Mixed, messy evidence

`clinic_mixed_v1` is 350 evidence items for the CareSlot app: 60 hand-written tickets (typos, Hinglish, one-word complaints), 4 interviews, 2 meetings, 1 SOP, 1 requirements doc and 2 ideas. It plants 10 problems, 3 of them in a single source type, 7 in three or more, plus 2 red herrings (loud complaints in one meeting with no other support). The cross-source column shows how many source types a found problem cites, out of how many the answer key lists.

| Version | Found | Covered | Cross-source on found problems | Red herrings raised | Untagged evidence cited | Cost | Date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `synthesize_v3`, **Sonnet 5.5**, `clinic_mixed_v1`, first answer key (3 runs, mean, range) | 9.0 of 10 (9 to 9) | 9.0 of 10 (9 to 9) | full coverage on 9 of 9 found (one problem looked wrong because of a payment line I leaked into a meeting, see ADR 0012) | 0.0 of 2 | 16.3 of 222 (13 to 18) | $0.0906, 26.7s | 2026-11-29 |
| same, **corrected answer key** (3 runs, mean, range) | 9.0 of 10 (9 to 9) | 9.0 of 10 (9 to 9) | full coverage on 9 of 9 found | 0.0 of 2 | 6.3 of 210 (4 to 10) | $0.0895 ($0.0868 to $0.0913), 26.1s | 2026-11-29 |
| `synthesize_v3`, **Sonnet 5.5**, re-run in Session 14 (3 runs, mean, range) | 9.3 of 10 (9 to 10). P7 found in 1 of 3 runs | 9.3 of 10 (9 to 10) | - | 0.0 of 2 | 7.7 of 210 (7 to 8) | $0.0946 ($0.0909 to $0.0964), 29.5s | 2026-11-29 |
| `synthesize_v4` (latent process problems), **Sonnet 5.5** (3 runs, mean, range) | 10.0 of 10 (10 to 10). P7 found every run | 10.0 of 10 (10 to 10) | - | 0.0 of 2 | 12.3 of 210 (10 to 15) | $0.0966 ($0.0948 to $0.0983), 30.2s | 2026-11-29 |
| `synthesize_v4`, **Sonnet 5.5**, **`clinic_mixed_v1.1`** (v1 plus P11, 3 runs, mean, range) | 11.0 of 11 (11 to 11). P7 and P11 found every run | 11.0 of 11 (11 to 11) | - | 0.0 of 2 | 9.3 of 208 (8 to 11) | $0.0984 ($0.0981 to $0.0985), 30.4s | 2026-11-29 |
| `synthesize_v5` (v4 with neutral examples), **Sonnet 5.5**, **`clinic_mixed_v1.1`** (3 runs, mean, range) | 11.0 of 11 (11 to 11). P7 and P11 found every run | 11.0 of 11 (11 to 11) | - | 0.0 of 2 | 9.7 of 208 (7 to 13) | $0.0983 ($0.0940 to $0.1010), 32.0s | 2026-12-06 |
| `synthesize_v4`, **Sonnet 5.5**, **`expense_mixed_v1`** (Ledgerly, 3 runs, mean, range) | 10.0 of 10 (10 to 10). The SOP-only latent problem (P7) found every run | 10.0 of 10 (10 to 10) | - | 0.0 of 2 | 10.3 of 177 (10 to 11) | $0.0853 ($0.0848 to $0.0861), 26.4s | 2026-12-06 |
| `synthesize_v5`, **Sonnet 5.5**, **`expense_mixed_v1`** (Ledgerly, 3 runs, mean, range) | 10.0 of 10 (10 to 10). The SOP-only latent problem (P7) found every run | 10.0 of 10 (10 to 10) | - | 0.0 of 2 | 10.7 of 177 (10 to 11) | $0.0830 ($0.0785 to $0.0875), 25.4s | 2026-12-06 |
| `synthesize_v5`, **Sonnet 5.5**, **`expense_mixed_v1.1`** (Ledgerly, key plus 11 reviewed items, 3 runs, mean, range) | 10.0 of 10 (10 to 10) | 10.0 of 10 (10 to 10) | - | 0.0 of 2 | 1.3 of 166 (1 to 2). Lower by construction, see ADR 0036 | $0.0802 ($0.0710 to $0.0854), 23.0s | 2026-12-07 |
| `synthesize_v4`, **Sonnet 5.5**, **`expense_mixed_v1.1`** (3 runs, mean, range) | 10.0 of 10 (10 to 10) | 10.0 of 10 (10 to 10) | - | 0.0 of 2 | 1.0 of 166 (1 to 1) | $0.0795 ($0.0707 to $0.0856), 22.3s | 2026-12-07 |

Run it with `python evals/run_evals.py --dataset clinic_mixed_v1 --prompt synthesize_v3 --runs 3`. The one miss is the same every run: the SOP-only problem (front desk re-types intake and insurance by hand, 3 SOP steps). See ADR 0012.

Session 14 adds `synthesize_v4`, which treats manual re-entry, workarounds and compensating checks as problems even when nobody complains, and tags each problem `voiced` or `latent`. It finds P7 in every run and still raises 0 of 2 red herrings. It also raises 1 to 2 extra problems per run that the answer key doesn't list, and I read them: they are real latent problems, not noise. See ADR 0014.

### A second domain: Ledgerly (Session 25)

`expense_mixed_v1` is 298 evidence items for **Ledgerly**, a fictional B2B expense-approval app: 60 tickets, 4 interviews (two employees, an approver, a finance admin), 2 meetings, a finance SOP, a requirements doc and 2 ideas. It has the same shape as the clinic set: 10 planted problems and 2 red herrings. Eight problems are voiced and two are latent (a free-text cost center that only the process documents and an interview aside show, and a Friday re-keying step that only the SOP shows). Three live in a single source type: interviews, the SOP and tickets. It is synthetic, and I wrote it before I read the new prompts. See `evals/datasets/expense_mixed_v1/README.md` and ADR 0035.

The goal was no meaningful drop on the new domain, and there isn't one. `synthesize_v5` finds 10 of 10 on Ledgerly in all three runs and raises 0 of 2 red herrings. On the clinic data it still finds 11 of 11. v4 and v5 score the same on Ledgerly, so the neutral examples cost nothing on either domain. Ledgerly runs a little cheaper because it has fewer items.

The near-duplicate threshold (0.93) was chosen on clinic data. On Ledgerly it still flags only one pair of near-identical remarks ("Is it in the contract?" and "Is that in the contract?"), but the margin is thinner: the closest real non-copy is 0.927, not 0.910. See ADR 0035 before you move that number.

`clinic_mixed_v1.1` is the eval default. It has the same 350 items as v1 and one more answer, P11 (the printed day sheet), added by hand after I read the evidence (ADR 0015). v1 is unchanged, so its rows stay comparable. Don't compare v1 and v1.1 scores directly: v1.1 has 11 answers, not 10. The only extra problem v4 still raises is the insurance half of P7, split off.

### Document type detection

The classify stage reads a file name and the first 2,000 characters and picks one of six source types. The eval has 33 small labelled CareSlot files (5 per type, plus an Excel ticket export, an Excel idea backlog and a Word meeting; mixed formats and messy layouts).

| Stage | Model | Accuracy (3 runs, mean, range) | Cost per 30 files | Date |
| --- | --- | --- | --- | --- |
| `classify_v1` on `doc_types_v1` (target 95%) | Haiku 5.5 | 100.0% (100.0% to 100.0%), 30 of 30 every run | $0.0053 | 2026-11-29 |
| same, with the Excel tickets, Excel ideas and Word meeting added (33 files) | Haiku 5.5 | 100.0% (100.0% to 100.0%), 33 of 33 every run | $0.0059 | 2026-11-29 |

| `classify_v1` on `doc_types_hard_v1` (12 deliberately ambiguous files) | Haiku 5.5 | 100.0% (100.0% to 100.0%), 12 of 12 every run | $0.0026 | 2026-11-29 |
| same, with an Excel idea backlog styled like a helpdesk log, an Excel ticket log written like feature requests and a Word huddle that sounds like an interview (15 files) | Haiku 5.5 | 93.3% (93.3% to 93.3%), 14 of 15 every run. The miss is `request_tracker.xlsx` (idea, called ticket) | $0.0032 | 2026-11-29 |

Run it with `python evals/run_classify_evals.py --runs 3` (add `--dataset doc_types_hard_v1` for the hard set). The report has a confusion table. Treat 100% as "the dataset is easy", not "the problem is solved": the hard set was written to be ambiguous and Haiku still got every file, so the next step is real-world files, not more of mine. See ADR 0006, 0011 and 0012.

Run it with `python evals/run_evals.py` (add `--dataset clinic_tickets_v1` for the old data, `--prompt synthesize_v1` to pick a prompt, `--model claude-haiku-5-5` to pick a model, `--runs 3` to repeat and get mean and range). Run one eval at a time. Reports land in `evals/results/`.

### Retrieval (search over evidence)

Given a PM's question, return the evidence items that answer it. `backend/app/retrieval/` holds keyword search (BM25), vector search (Voyage embeddings, cosine similarity), hybrid (both merged with reciprocal rank fusion) and hybrid + rerank (Voyage reranker over the top 30). The eval asks 33 questions about the 11 planted problems in `clinic_mixed_v1.1`, plus 5 with no answer. Embedding model `voyage-4-lite`.

| Mode | hit@5 | precision@5 (old gate 0.85) | capped precision@5 | recall@20 | MRR | Latency median | Cost per 1,000 queries | Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword (BM25) | 0.667 | 0.242 | 0.267 | 0.283 | 0.459 | 0.2 ms | $0 | 2026-12-01 |
| vector | 0.879 | 0.527 | 0.554 | 0.584 | 0.726 | 268 ms | $0.0002 | 2026-12-01 |
| hybrid | 0.848 | 0.400 | 0.442 | 0.495 | 0.703 | 268 ms | $0.0002 | 2026-12-01 |
| **hybrid + `rerank-2.5` (kept)** | 0.909 | 0.564, **gate failed** | 0.606 | 0.554 | 0.829 | 394 ms | $0.042 | 2026-12-01 |
| hybrid + `rerank-3` | 0.909 | 0.576, gate failed | 0.615 | 0.553 | 0.862 | 460 ms | price not known | 2026-12-01 |

Run the Session 15 numbers with `python evals/run_retrieval_evals.py --chunking plain --labels answer_key --rerank-models rerank-2.5,rerank-3`. It needs `VOYAGE_API_KEY`. Embeddings are cached in `backend/.cache/embeddings/` (set `SPECWRIGHT_EMBED_CACHE` to move it), so only the first run pays to embed the evidence. The folder doesn't depend on where you run from. On Voyage's free tier (3 requests a minute) a run takes about 13 minutes.

A perfect retriever scores 0.891 on precision@5 here, because three problems have fewer than 5 relevant items. Capped precision@5 divides by min(5, relevant), so perfect is 1.0. Most of the gap is the labels, not the search: the answer key lists which items prove a problem, not every item on the topic, so a requirements line like "A parent can book a visit for a child" counts as wrong for "Can a parent book a visit for their child?". Interviewer questions and short turns like "No." also take top-5 slots. See ADR 0016 for the full read-through and the next steps.

#### Pooled labels (Session 15b)

The rows above use the answer key as labels. These rows use **pooled labels**: every configuration's top 10 per question, judged 0/1/2 by the main model (`evals/datasets/retrieval_v1/qrels.json`, only 2 counts). They measure against different answers, so never compare them with the rows above. The labels passed a 30-row human audit (`audit.md`): 90% agreement on "is it a 2?", Cohen's kappa 0.706.

`qa` chunking indexes each transcript answer with the question before it and leaves interviewer turns and turns under 4 words out of search (ADR 0017). A perfect retriever scores 0.879 on precision@5 with these labels.

| Mode (pooled labels) | Chunking | hit@5 | precision@5 (old gate 0.85) | capped precision@5 | recall@20 | MRR | Latency median | Cost per 1,000 queries | Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | plain | 0.697 | 0.248 | 0.294 | 0.447 | 0.464 | 0.3 ms | $0 | 2026-12-01 |
| vector | plain | 0.909 | 0.521 | 0.601 | 0.817 | 0.738 | 295 ms | $0.0002 | 2026-12-01 |
| hybrid | plain | 0.879 | 0.388 | 0.442 | 0.747 | 0.726 | 295 ms | $0.0002 | 2026-12-01 |
| hybrid + `rerank-2.5` | plain | 0.970 | 0.582, gate failed | 0.675 | 0.833 | 0.844 | 400 ms | $0.042 | 2026-12-01 |
| hybrid + `rerank-3` | plain | 0.939 | 0.600, gate failed | 0.690 | 0.824 | 0.917 | 404 ms | price not known | 2026-12-01 |
| keyword | qa | 0.758 | 0.345 | 0.395 | 0.520 | 0.593 | 0.3 ms | $0 | 2026-12-01 |
| vector | qa | 0.939 | 0.636 | 0.718 | 0.899 | 0.896 | 127 ms | $0.0002 | 2026-12-01 |
| hybrid | qa | 0.879 | 0.497 | 0.556 | 0.815 | 0.805 | 127 ms | $0.0002 | 2026-12-01 |
| **hybrid + `rerank-2.5` (kept)** | **qa** | 0.970 | 0.685, **gate failed** | 0.779 | 0.895 | 0.908 | 231 ms | $0.054 | 2026-12-01 |
| hybrid + `rerank-3` | qa | 0.970 | 0.685, gate failed | 0.775 | 0.901 | 0.958 | 238 ms | price not known | 2026-12-01 |

Latency varies with Voyage's response time on the day (the query embedding was 295 ms in the first run and 127 ms in the second), so compare it within a run, not across rows.

Re-run them with `python evals/run_retrieval_evals.py --chunking qa --labels pooled --rerank-models rerank-2.5,rerank-3`. Rebuild the labels with `python evals/label_relevance.py` (needs both API keys), and score the audit with `python evals/audit_agreement.py`. See ADR 0018 for what the judge found and why the gate still fails.

#### Pooled labels v2 and contextual chunks (Session 15c)

Two changes since the rows above. **Contextual chunks:** a Haiku call writes one or two sentences placing each chunk in its document ("step 8 of the front desk SOP, under Check-in...") and that line is added to the chunk for both embeddings and BM25 (ADR 0019). The whole source document is sent as a cached prompt block, so each document is paid for once. **Labels v2:** the pool grew to all 15 configurations (3 chunkings x 5 search setups), 1,276 pairs, judged with `relevance_judge_v2.md` (`qrels_v2.json`). Rubric v2 judges from the point of view of the person the question asks about. Never compare these rows with the "pooled labels" rows above or the answer-key rows: they measure against different answers. The v2 labels were audited on 28 rows: 89% agreement on "is it a 2?", Cohen's kappa 0.512, below the 0.6 bar I used for v1. The judge is stricter than I am at the 2 boundary, so absolute scores are probably a little low. Details and caveats in ADR 0019.

A perfect retriever scores 0.897 on precision@5 with these labels. Reranker `rerank-2.5` throughout.

| Mode (pooled labels v2) | Chunking | hit@5 | precision@5 | capped precision@5 (gate 0.85) | recall@20 | MRR | Latency median | Cost per 1,000 queries | P7-Q2 "same data twice" | Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | plain | 0.697 | 0.242 | 0.282 | 0.390 | 0.461 | 0 ms | $0 | p@5 0.0, MRR 0.00 | 2026-12-01 |
| vector | plain | 0.909 | 0.545 | 0.608 | 0.740 | 0.759 | 128 ms | $0.0002 | p@5 0.0, MRR 0.09 | 2026-12-01 |
| hybrid | plain | 0.879 | 0.388 | 0.430 | 0.667 | 0.746 | 128 ms | $0.0002 | p@5 0.0, MRR 0.07 | 2026-12-01 |
| hybrid + `rerank-2.5` | plain | 0.970 | 0.588 | 0.664, gate failed | 0.728 | 0.851 | 231 ms | $0.042 | p@5 0.0, MRR 0.08 | 2026-12-01 |
| keyword | qa | 0.758 | 0.333 | 0.374 | 0.452 | 0.586 | 0 ms | $0 | p@5 0.0, MRR 0.00 | 2026-12-01 |
| vector | qa | 0.939 | 0.655 | 0.721 | 0.804 | 0.901 | 152 ms | $0.0002 | p@5 0.0, MRR 0.08 | 2026-12-01 |
| hybrid | qa | 0.879 | 0.485 | 0.531 | 0.721 | 0.805 | 152 ms | $0.0002 | p@5 0.0, MRR 0.06 | 2026-12-01 |
| hybrid + `rerank-2.5` | qa | 0.970 | 0.691 | 0.768, gate failed | 0.788 | 0.926 | 261 ms | $0.054 | p@5 0.0, MRR 0.07 | 2026-12-01 |
| keyword | contextual | 0.788 | 0.412 | 0.463 | 0.535 | 0.620 | 0 ms | $0 | p@5 0.0, MRR 0.08 | 2026-12-01 |
| vector | contextual | 0.939 | 0.673 | 0.739 | 0.874 | 0.897 | 222 ms | $0.0002 | p@5 0.0, MRR 0.10 | 2026-12-01 |
| hybrid | contextual | 0.879 | 0.564 | 0.613 | 0.760 | 0.826 | 223 ms | $0.0002 | p@5 0.0, MRR 0.17 | 2026-12-01 |
| **hybrid + `rerank-2.5` (best)** | **contextual** | 1.000 | 0.764 | **0.850, borderline pass** | 0.852 | 0.955 | 340 ms | $0.149 | **p@5 0.2, MRR 1.00** | 2026-12-01 |

**The gate changed in Session 15c.** It's now capped precision@5 of 0.85 or better, not plain precision@5, because plain tops out at 0.897 on this data (some problems have fewer than 5 relevant items). The change was made after the contextual result was in, and the result sits exactly on the line: 0.850, a sum of 28.05 over 33 questions, so one question's worth of difference (0.03) would flip it. Treat it as a borderline pass. Caveat from the audit: the v2 labels have kappa 0.512 over 28 rows and the judge is stricter than the owner at the 2 boundary, so the true score is more likely above 0.850 than below, but the margin is inside the noise. The rows in the earlier tables used the old gate (plain precision@5) and say "gate failed" under it; under the new gate the Session 15b `qa` result (0.779 capped) would also have failed. Latency varies with Voyage's response time on the day, so compare it within a run.

The context lines cost $0.0204 once (245 chunks, `claude-haiku-5-5`, cached on disk). The same calls without prompt caching would have cost $0.0656: caching saved 69%, which is $0.045 here because the documents are short. The price of contextual chunks that does recur is the reranker: each context line adds about 100 tokens to every one of the 30 chunks it reads, so the rerank cost per 1,000 queries went from $0.054 to $0.149.

Re-run them with `python evals/run_retrieval_evals.py --chunking contextual --labels pooled_v2 --rerank-models rerank-2.5` (same for `qa` and `plain`). The contextual run needs `SPECWRIGHT_API_KEY` the first time. Rebuild the labels with `python evals/label_relevance.py` (both API keys) and score the audit with `python evals/audit_agreement.py --labels v2`.

### Search in the product (Session 16)

Retrieval is wired into the app. Every upload feeds the project's index, and the app uses the Session 15c winner: contextual chunks, hybrid search, reranked with `rerank-2.5` (ADR 0019, 0020).

```bash
curl "localhost:8000/projects/demo/search?q=what+did+the+receptionist+say+about+insurance&k=5"
```

It returns `results`, each with a `rank`, a `score` (the reranker's relevance, 0 to 1) and the stored `evidence`. Compare scores within one response. A question the evidence can't answer still returns its best items, with low scores (0.23 for "what is the weather on mars" in the live check).

- **Indexing happens after the upload response, in two passes (Session 17, ADR 0022).** Pass 1 builds the file with `qa` chunks, one Voyage call, so search works within seconds: measured live, the first search right after an upload took 0.5 to 2.0 s, and the contextual upgrade landed 24 to 70 s after the upload for one file (ADR 0022). Pass 2 rebuilds it with `contextual` chunks (a Haiku call per chunk, about 4 minutes for 350 items) and swaps it in when ready. A search never waits for pass 2. Until the swap, that file is searched with `qa`, about 8 points of capped precision@5 lower. If Voyage or the model fails, the upload is kept.
- **Every response says what it used.** `GET /projects/{id}/search` returns `file_chunking` (file number to `qa` or `contextual`). `GET /projects/{id}/files` returns each file's `status` (`indexing`, `ready` or `failed`), its `chunking` now and the `error` if a background build failed. A file whose upgrade failed is still searchable as `qa`, and the next upload retries it.
- **A wrong detected type is fixable.** `PATCH /projects/{id}/files/{n}` with `{"source_type": "transcript"}` parses the stored file again as that type. The file keeps its number; its evidence IDs change with the type, so regenerate anything that cited the old ones. If the new type can't read the file, nothing changes.
- **Delete is immediate.** A deleted file's items stop appearing in results without any API call.
- **Near-duplicates are flagged, not rejected.** The upload response lists `near_duplicates` (`id`, `duplicate_of`, `similarity`) for new items that are at least 0.93 similar to an item from an earlier upload, plus `near_duplicate_count`. Items inside the same upload aren't compared. The threshold is in ADR 0021.

| Check | Result |
| --- | --- |
| Live run, `clinic_mixed_v1.1`, 11 uploads then search | 350 items indexed in about 4 minutes, 0.6 s per search |
| "what did the receptionist say about insurance?" | top result D10-P009, the SOP step that types the insurance number (score 0.58) |
| Near-duplicates flagged across the 11 files | 2 items in file 08, both remarks repeated from file 07 |
| Highest non-copy similarity in the mixed set (apart from those two pairs) | 0.910 |
| Copies caught at 0.93 (synthetic edits) | re-export 100%, lowercase 94%, reworded 97%, forwarded 88%, trimmed 60% |

Re-measure the threshold with `python evals/calibrate_duplicates.py` (needs `VOYAGE_API_KEY`, embeddings are cached). The ticket datasets are templated, so about half their tickets have a word-for-word twin and can't set a threshold. Only the mixed dataset can, and it is small. See ADR 0021 for what this can't tell us.

Settings: `SPECWRIGHT_SEARCH_CHUNKING` (`contextual`, `qa` or `plain`), `SPECWRIGHT_SEARCH_MODE`, `SPECWRIGHT_DUPLICATE_THRESHOLD`. Set chunking to `qa` to skip the Haiku calls at upload, at a cost of about 8 points of capped precision@5.

### The critic agent (Session 18)

Every step before this was one call. The critic is the first agent: for each problem from synthesis it plans, calls tools, reads what comes back and decides when to stop (`backend/app/agents/critic.py`, ADR 0023). It runs on Opus, as ADR 0006 planned.

Three tools: `search_evidence(query, k)` (the same index as `GET /search`), `get_evidence(ids)` (full text, source and speaker, and a plain "missing" for an ID that doesn't exist) and `verdict(decision, reason, evidence_ids)`. The decision is `keep`, `merge_with`, `split`, `downgrade_severity` or `drop`. It checks that every cited item supports the problem, searches for counter-evidence and for evidence the synthesis missed, and flags problems that rest on one loud source.

```bash
curl -X POST localhost:8000/projects/demo/critique -H "content-type: application/json" -d @problems.json
```

The body is what `/synthesize` returns. Each result has the verdict and `steps`: the full trajectory, with every tool call, its input, what came back, tokens and cost. `render_trajectory()` prints it as markdown, and `traces/critic.jsonl` logs one line per step.

- **Limits.** 6 steps by default, and the last step offers only `verdict`. A cost cap per run ($4.00 by default). With no verdict, the problem comes back unchanged.
- **Code checks the answer.** A verdict is refused until the critic has searched, and it can only vouch for IDs a tool has shown it. A made-up ID can't get through.
- **Settings.** `SPECWRIGHT_CRITIC_PROMPT`, `SPECWRIGHT_CRITIC_MAX_STEPS`, `SPECWRIGHT_CRITIC_MAX_COST`, `SPECWRIGHT_CRITIC_WORKERS`, `SPECWRIGHT_CRITIC_EFFORT`, and the model is `SPECWRIGHT_MODEL_DEEP`.

**Eval.** `critic_v1` is v4's real 13 problems for `clinic_mixed_v1.1` plus 8 injected faults: 3 fabricated citations (2 bad IDs each: nonexistent, from another problem, or a near miss), 2 red herrings promoted to problems, 2 duplicates under new titles, and 1 problem with the wrong severity. Dropping any of the 13 real problems is a failure.

| Critic | Faults caught | Real problems wrongly dropped | Real citations removed from untouched problems | Steps per problem | Cost per run (17 problems) | Date |
| --- | --- | --- | --- | --- | --- | --- |
| `critic_v1`, **Opus 5.5**, effort medium (3 runs, mean, range) | 8.0 of 8 (8 to 8). Duplicates 2 of 2, fabricated citations 3 of 3, red herrings 2 of 2, severity 1 of 1 | 0 (0 to 0) | 3.7 (2 to 7) | 2.14 | $0.945 ($0.931 to $0.959), 7.3 s per problem | 2026-12-01 |
| same, **Sonnet 5.5** (3 runs) | 8.0 of 8 (8 to 8) | 0 (0 to 0) | 27.3 (23 to 31) | 2.00 | $0.411 ($0.408 to $0.414), 5.0 s per problem | 2026-12-01 |

Both models catch every planted fault, so that number can't pick a model. The tiebreaker is how many real citations each strips from problems nobody tampered with. Sonnet takes about 7 times as many, including items that plainly support the problem, so the critic stays on Opus. The 8 of 8 shows the loop works. It doesn't show the critic is right on faults I didn't think of: I wrote the faults and the prompt, and 8 faults is a small sample. Details and caveats in ADR 0023.

Run it with `python evals/run_critic_evals.py --runs 3` (needs both API keys, about $1 a run on Opus). `--problems 4,8` reviews only those problem numbers, and `--model claude-sonnet-5-5` swaps the model. Each run saves a report and a `_trajectories.md` to `evals/results/`. Rebuild the dataset with `python evals/datasets/critic_v1/build.py`.

### Define features (Session 19)

Stage 3 turns the problems you pick into features (`backend/app/stages/define.py`, ADR 0024 and 0025). Each feature has a title, user stories ("As a ..., I want ..., so that ..."), Given/When/Then acceptance criteria, edge cases, out-of-scope items and a RICE score. Every story cites evidence IDs, and code removes any ID the feature isn't allowed to cite.

Problems get IDs now. `POST /projects/{id}/synthesize` remembers its list as PR-1, PR-2, ... and `GET /projects/{id}/problems` shows it. Running synthesize again replaces the list.

```bash
curl -X POST localhost:8000/projects/demo/synthesize
curl localhost:8000/projects/demo/problems
curl -X POST localhost:8000/projects/demo/features -H "content-type: application/json" -d '{"problem_ids": ["PR-1", "PR-4"]}'
```

Three phases: the problem critic reviews every selected problem (Opus, reused if it already did), duplicates are folded together, then the writer drafts each feature (Sonnet, `prompts/define_v2.md`) and a second critic checks that each story is backed by the evidence it cites and each criterion is testable (Opus, `agents/feature_critic.py`). The critic reports and doesn't edit: findings come back as `warnings` and in `review`, with the full trajectory in `review.steps`. A problem the critic drops comes back in `skipped`. **A problem the critic calls a duplicate (`merge_with`) of another selected problem is folded into that problem's feature**: `problem_ids` lists both, `folded` says what was merged and why, and RICE counts the evidence of both. If the duplicate's target wasn't selected, the duplicate gets its own feature with a warning. A run takes a minute or two and about $0.18 a feature.

**RICE is computed, not asked for.** Reach is the number of evidence items the critic vouched for. Impact comes from the critic-adjusted severity (low 0.5, medium 1, high 2, critical 3). Confidence is the critic's decision (keep 1.0, downgrade 0.9, merge or split 0.7, no verdict 0.5) times how many source files the evidence comes from (1 file 0.6, 2 files 0.8, 3 or more 1.0). Effort is empty for you to fill in, and `score` appears once you do. `rice.notes` says how each number was worked out.

**Eval.** `define_v1` (the dataset) runs the stage on the 13 real problems from the v4 synthesis run. An LLM judge (Opus, rubric `define_judge_v1`) labels every story for evidence support and every criterion for testability, 0 to 2.

| Writing prompt | Stories supported (label 2) | Criteria testable (label 2) | Stories labelled as assuming their benefit | Cost | Date |
| --- | --- | --- | --- | --- | --- |
| `define_v1` (1 run, 13 features) | 38 of 45 (84%), 7 partly, 0 not | 74 of 100 (74%), 16 with a question, 10 not testable | not possible | $2.34 ($0.18 a feature) | 2026-12-01 |
| **`define_v2`** (1 run, 13 features) | 37 of 44 (84%), 7 partly, 0 not | **90 of 98 (92%)**, 7 with a question, 1 not testable | 9 of 44 (6 of the 7 stories below 2) | $2.29 | 2026-12-02 |
| `define_v3` (1 run, 13 features, run on 2026-12-09; v2 plus the past-decisions section, which the eval does not exercise) | 38 of 46 (83%), 8 partly, 0 not | 89 of 100 (89%), 10 with a question, 1 not testable | 10 of 46 (4 of them still judged 2) | $3.17 | 2026-12-09 |
| `define_v4` (1 run, 13 features, the baseline for v5, run on 2026-12-07; clinic examples) | 38 of 45 (84%), 7 partly, 0 not | 81 of 98 (83%), 17 with a question, 0 not testable | 10 of 45 (5 of them still judged 2) | $2.43 | 2026-12-07 |
| `define_v5` (1 run, 13 features, neutral examples; also carries the changes of v3 and v4), the default | 38 of 47 (81%), 9 partly, 0 not | 85 of 98 (87%), 13 with a question, 0 not testable | 14 of 47 (9 of them still judged 2) | $2.33 | 2026-12-07 |

`define_v2` asks for one behaviour per Then, a "so that" that comes from the cited items or is labelled as an assumption, and a persona the evidence names. Criteria got much better. Story support didn't move: what changed is that the writer's guesses are now labelled (`assumption`) and shown as warnings instead of hidden. Folding duplicates wasn't exercised in this run (the critic kept all 13 problems), so it is tested with scripted verdicts only.

**The audit.** The owner checked 15 of the judge's labels from the `define_v1` run (`evals/datasets/define_v1/audit.md`, judge's label hidden in `audit_key.json` until done). They gave all 15 a 2. The judge agreed on 9 and gave a 1 on the other 6, never higher than the owner. The owner decided the judge's stricter standard is the right one, so the rubric stays as it is and the writing prompt changed. All 15 verdicts are the same label, so there is no kappa. The feature critic and the judge are the same model, each prompt ran once, and the `define_v2` judgments weren't audited. Details and caveats in ADR 0024 and 0025.

Run it with `python evals/run_define_evals.py` (needs both API keys, about $2.30). `--prompt define_v1` runs the older writing prompt, `--problems 1,4` defines only those, and `--force-audit` redraws the audit sheet. Settings: `SPECWRIGHT_DEFINE_PROMPT`, `SPECWRIGHT_FEATURE_CRITIC_PROMPT`, `SPECWRIGHT_DEFINE_MAX_PROBLEMS`, and the critic settings above.

### Save, edit and approve (Session 20)

Until now everything lived in Python dicts and vanished on restart. Now projects, files (with hash, type and status), evidence, problem lists, critic verdicts and features are saved in a database through SQLAlchemy (`backend/app/db.py`, ADR 0026). The default is one SQLite file at `backend/.data/specwright.db`. Set `SPECWRIGHT_DATABASE_URL` to point somewhere else. Evidence IDs are stored, not regenerated, so a citation still points at the same item after a restart. The embedding cache stays on disk as before.

Features are now records a PM can review. Define saves each one as a `draft`. You then edit it, accept it or reject it:

| Route | What it does |
| --- | --- |
| `GET /projects/{id}/features` | Every feature with `status`, `stale` flag and RICE (the score appears once Effort is set) |
| `PATCH /projects/{id}/features/{fid}` | Change `title`, `user_stories`, `acceptance_criteria`, `effort` or `status`. Send only what changes. `changed_by` says who |
| `GET /projects/{id}/features/{fid}/history` | Every change: who, when, field, old value, new value |

- **Effort** is the PM's number. Setting it recomputes the RICE score (Reach x Impact x Confidence / Effort) and leaves a note saying who set it. Reach, Impact and Confidence can't be edited, because they are computed from the evidence.
- **Reject** needs a one-line `reason` (300 characters at most). A reason with any other status is refused.
- **Stories can only cite evidence that exists.** A PATCH that cites a missing ID is a 422.
- **Stale.** Deleting a file, or re-typing it so its IDs change, marks every problem and feature that cited one of the vanished IDs as `stale` with the reason. The delete and re-type responses list them. Stale is a flag next to the status, so a feature can be accepted and stale. Editing the stories to cite IDs that exist clears it.
- **The approval gate.** `FeatureStore.require_accepted()` returns the accepted features, or refuses with a message saying how many drafts and rejections there are and how to accept one. The PRD stage (Session 21) calls it.
- **Define doesn't overwrite your work.** A second define on a problem whose feature you edited, accepted or rejected skips it (reason in `skipped`, no model calls). A draft nobody touched is rewritten. Re-running synthesize starts a new problem list that is numbered PR-1 again, so its features get IDs like `FT-3-r2` and the old ones stay.

**Known gaps.** The search index is rebuilt from the saved evidence when the server starts, in the background, and not saved. The disk caches make that free when nothing changed. Until it finishes, files show `indexing`. History records who a caller says they are: there are no logins yet. Tables are created, not migrated: a change to an existing table needs a migration tool first. Nobody has run the stores on Postgres. The schema compiles for it and that is all that is checked.

### Specify and review (Sessions 32 and 33)

Between Features and the PRD, the Specify stage writes one spec per accepted feature (`backend/app/stages/specify.py`, `prompts/specify_v3.md`, ADRs 0045 to 0047). A spec says how a feature behaves, in six sections: problem statement, scope boundary, solution overview with a flow, solution details (rules, data, states, configuration, exceptions, integrations, permissions, reporting, non-functional needs), evals, and open items. Every line is `evidence` (it cites items, and the citation checker reads it), `feature` (it restates the accepted feature) or `proposed` (the writer's own design choice).

**Weights.** Every proposal has one, and it sets how it is reviewed. The writer chooses `decision` (a business trade-off: what happens on cancel, a fallback, a retry, a limit, a permission) or `default` (what nearly any team would choose). Code adds `question` (every open item) and `check` (an evidence line the checker demoted). Decisions, questions and checks are reviewed one by one. Defaults are accepted a section at a time, never all at once.

**The Spec tab** shows each feature's spec: citation chips on evidence lines, a visible mark on proposals, and Confirm, Edit and Reject on each. A spec is accepted only when every proposal has a review and the checks pass. Each review goes in the decisions log, and project memory shows it to the writer the next time. The PRD gets a **Functional specification** section that code copies from the accepted specs (a confirmed proposal becomes a plain statement attributed to the PM's decision, a rejected one is dropped), and the PRD can't be written until every accepted feature has an accepted spec.

| Route | What it does |
|---|---|
| `POST /projects/{id}/features/{fid}/spec` | Write a new spec version for an accepted feature |
| `GET /projects/{id}/specs` | The newest spec of each feature: version, accepted, how many proposals wait, by weight |
| `GET /projects/{id}/features/{fid}/spec` | One spec: every line with its basis, weight and review, the checks, the Markdown and the versions |
| `POST .../spec/{version}/review` | Confirm, edit or reject one proposal |
| `POST .../spec/{version}/accept-defaults` | Confirm the unreviewed defaults of one section |
| `POST .../spec/{version}/accept` | Accept the version (409 with the reasons if it can't be) |

The MCP server has `specify_feature`. It has no review or accept tool on purpose: a person reads and accepts specs in the web app or the API.

**Evals.** `python evals/run_specify_evals.py` writes the specs of the five `prd_v1` features twice and reports sections complete, evidence lines supported, decisions per feature and **weight flags** (defaults that name a trade-off, and the same line weighted differently in two runs). With `specify_v3`: 100% of sections complete, 92% of evidence lines supported before the demotion, 10.3 decisions per feature (v2: 14.3, counted differently, see ADR 0046), 14 weight flags and 2 inconsistent lines, $2.02 for both runs. `python evals/live_spec_check.py` is the live end-to-end check on CareSlot: specify, review, accept, then the PRD (one feature, about $0.80). One run, so it shows the path works, not how often.

### Write the PRD (Session 21)

Stage 4 writes a PRD from the accepted features (`backend/app/stages/prd.py`, `prompts/prd_v1.md`, ADR 0027). The model writes the summary, problem statement, target users, goals, non-goals, success metrics, dependencies and risks. **Code writes the rest**: scope is a copy of each accepted feature with its stories and criteria exactly as approved, every labelled story assumption becomes an open question, and the evidence appendix is the text of every cited item. Every sentence is a `fact` (it cites evidence, and any number in it must be in a cited item) or a `choice` (a goal, target, risk or question, where a new number is fine). That one field is how code tells a sourced number from a target.

| Route | What it does |
| --- | --- |
| `POST /projects/{id}/prd` | Write a new version. `409` with a clear message if no feature is accepted, before any model call |
| `GET /projects/{id}/prd` | The latest version: sections, the rendered `markdown`, both kinds of check and `history` (every version) |
| `POST /projects/{id}/prd/{version}/accept` | Accept a version (Session 22). `409` naming every failed code check, every open checker flag and every fact the checker never read. Also the `accept_prd` MCP tool |
| `GET /projects/{id}/decisions` | The decisions log (Session 22): rejections with reasons, hand edits, accepted PRDs, problem selections (log only, never shown to a model), oldest first, each with `in_force`. Also the `list_decisions` MCP tool |
| `GET`/`PUT /projects/{id}/selection` | The problems ticked for features (Session 24). `PUT {"problem_ids": [...], "changed_by": "web"}` replaces the list, `422` on an ID that isn't in the current problem list. A new synthesis empties it |

Every run is saved as the next version with its checks attached, even when a check fails: you read the report and decide. Two layers of checks run:
- **Seven code checks, no model.** Sections present, every cited ID exists and the writer was shown it, nothing stale, scope unchanged from the accepted features, every number in a fact is in its cited items, every assumption listed, and (Session 22) every uncited choice listed under open questions.
- **The citation checker** (`agents/citation_checker.py`, Opus). A third agent in the critics' loop style: it reads each cited sentence against its evidence with `get_evidence`, then answers with `submit_check`. Code makes sure it covers every sentence and can't call one supported without having read what it cites. It shares the critics' tool, budget and step settings, and reports without editing.

**Eval.** `prd_v1` writes a PRD for a fixed set of five accepted features (FT-1, 4, 5, 8, 13, copied from the `define_v2` run) on `clinic_mixed_v1.1`. An Opus judge rates each of the nine written sections 0 to 2 with `prd_judge_v1`.

| Version | Code checks passed | Cited sentences supported | Numbers without a source | Sections rated 2 (judge) | Cost | Date |
| --- | --- | --- | --- | --- | --- | --- |
| `prd_v1` (2 runs, 5 features each) | 12 of 12 (100%) | 79 of 89 (89%), 0 not read | 0 | 16 of 18, mean 1.89 | $0.83 for both runs | 2026-12-02 |
| `prd_v3` with `prd_fix_v4` and `citation_checker_v3` (1 run, 5 features) | 7 of 7 (100%) | 42 of 43 (98%) after the loop, 0 not read. One sentence still flagged | 0 | 6 of 9, mean 1.67 | $0.66 | 2026-12-07 |

What the numbers show, and don't:
- The checker flags 10 sentences, and every flag I read names a real over-reach: a clause the item doesn't say ("so sending must change", "a copay", "35 chats asking for a list"). The code checks can't see these, because the numbers and IDs are fine. The same two sentences (the 35-chat baseline and the SMS-provider dependency) are flagged in both runs.
- 0 numbers without a source is a floor. Code reads digits only and counts "5 tickets" as sourced when 5 IDs are cited.
- The judge rates `success_metrics` 1 in both runs, for the 35-chat baseline the checker also flagged. Everything else is a 2.
- The writer's cost isn't in the saved record. The eval reads the full cost from the call trace.
- **The audit.** The owner checked 12 of the judge's labels (`evals/datasets/prd_v1/audit.md`, judge's label hidden until done) and gave all 12 a 2. The judge agreed on 11 and gave a 1 on the other, never higher than the owner. All 12 owner labels are the same, so there is no kappa. The owner's fault checks missed sentences the citation checker flagged in 5 of the 12 rows: the owner reads for the gist of an item, the checker for every clause. The owner chose the clause-level standard: every clause of a fact sentence must be in its cited evidence (ADR 0027). Details in the dataset README.

### Fix loop, accepting a PRD and Choices to confirm (Session 22)

Three additions to stage 4 (ADR 0028).
- **Choices to confirm.** A `choice` sentence that cites nothing can't be checked against evidence, so code copies it into the open questions, in its own group beside the evidence gaps. Nothing blocks on it: it is a list for the PM to confirm by reading.
- **The fix loop** (`stages/prd_fix.py`). After the citation checker runs, each flagged sentence goes back to the writer with the checker's reason and the evidence. The writer cites an item that does say it, takes the unsupported clause out and lists it under Choices to confirm, or turns the sentence into a question. No claim is deleted (ADR 0030). Code only applies a fix that is allowed: only flagged sentences, only IDs the writer was shown, and a fact stays a fact. Only the rewritten sentences are read again. It stops after two rounds or when nothing is flagged, and every round is saved with the PRD version (`citations.rounds`, and `supported_by_round` in the history). **A last pass** (Session 25, ADR 0037, `prd_fix_final_v1`) runs if a sentence is still flagged after round two: the writer must take the unsupported clause out and list it, or cite something new. If that fails too, code moves the whole sentence to Choices to confirm, unless it has to stay (the only sentence of its section, a persona, a metric's name or target, or a flagged question), and then it stays flagged and still blocks accepting. The PM is never handed back the text the checker kept rejecting. The pass is off when the loop is off (`SPECWRIGHT_PRD_FIX_ROUNDS=0`).
- **An answer comes with its question** (ADR 0030). In a meeting or interview, "About 35 chats this month." only means something next to the turn before it ("... Count?"). When a cited item answers a question, the checker's `get_evidence` returns the question too, the fixer is shown it, and both may cite it, so a true sentence that needed the question stops being flagged. Prompts: `citation_checker_v2` and `prd_fix_v3`.
- **Accepting.** `POST /projects/{id}/prd/{version}/accept` records the PM's sign-off. It refuses, and says which, while a saved code check failed, a sentence is still flagged after the loop, or a fact sentence was never read by the checker (a choice nobody read doesn't block).

`prd_v1` with the loop, five features per run, same fixed features as before. Three evals: the first (judge `prd_judge_v1`, fixer `prd_fix_v1`) and two re-runs with the naturalness rule (fixer `prd_fix_v2`, judge `prd_judge_v2`, which also rates the PRD **before** the loop with the same rubric). Two runs each.

| Eval | Supported, round 0 | Supported, after round 1 | Judge, rated 2 of 18 (before the loop) | Judge, rated 2 of 18 (after) | Loop cost | Total cost |
| --- | --- | --- | --- | --- | --- | --- |
| First (v1, v1) | 84 of 90 | 89 of 89 | not measured | 11 (mean 1.61) | $0.0975 | $0.93 |
| Re-run A (v2, v2) | 75 of 81 | 81 of 81 | 13 (mean 1.72) | 13 (mean 1.72) | $0.0927 | $1.05 |
| Re-run B (v2, v2) | 76 of 84 | 84 of 84 | 11 (mean 1.61) | 9 (mean 1.50) | $0.1214 | $1.11 |
| Re-run C (checker v2, fixer v3, ADR 0030) | 82 of 95 | 93 of 94, then 94 of 94 after round 2 | 12 (mean 1.67) | 9 (mean 1.50) | $0.2543 | $1.34 |

All four: 14 of 14 code checks, 0 numbers without a source. Round 2 ran for the first time in re-run C (one sentence).

**Re-run C is not a like-for-like comparison with A and B.** The checker prompt changed, and the writer now also sees the question before each answer, so round 0 is a different PRD and a stricter reading (86% as written, against 91% before). Read it by its corrections: 14 applied, 0 refused. Seven left the text alone and only added citations, and each of those added the question before an answer (such as `M08-T033` to "about 35 chats ... asking to join a list"). One moved a claim to Choices to confirm: "Reminder times depend on a time zone for each patient or clinic." One sentence became an open question. The loop cost $0.25 of $1.34.

What the numbers show, and don't:
- The loop fixed every flagged sentence in one round in all three evals (6, 6 and 8 corrections). It costs about a tenth of a run.
- **100% is the checker passing rewrites of its own flags**, written by a model that read its reasons. It isn't a person's judgment. The rewrites are the rows worth a hand check. The first eval's reasons are lost (see below), the two re-runs keep them (`flag_reason` in the JSON, and in the report).
- **The same flagged sentence comes back in every eval.** "Support had about 35 chats this month asking for a list" is flagged in each run and rewritten a little differently each time, because the writer writes it again each time and M08-T034 never says "list".
- **Three of the 14 corrections change only the citations.** The text stays and the writer adds the item that backs it (for example `D09-P002` for "Parents booking for a child").
- **The section judge is too noisy to decide anything at this sample size.** Across re-runs A, B and C, 9 labels moved between before and after, and 6 of them were on sections whose text the loop never touched (non_goals twice, risks three times, success_metrics once). Same words, different label. A difference of two or three sections out of 18 is noise. Don't pick between versions on it (ADR 0028).
- The first eval's JSON and rendered PRDs were deleted by mistake before a re-run that failed when the API credit ran out. The report in `evals/results` is restored from the console log.
- The two-round stop is tested with scripted writers only: a live writer never needed round 2.

### Project memory (Session 22)

The decisions log (`backend/app/decisions.py`, ADR 0029) lists every feature rejection with its reason, every hand edit and every accepted PRD, in time order with IDs `D-1`, `D-2`. It is read from the feature history and the acceptance table, not stored a second time. When define or the PRD runs again, the model gets the decisions that still hold in a `<past_decisions>` block (the newest 25), and says which it respected (`respected_decisions`, with IDs code checks against the ones it was shown). A define writer that says a problem would only bring back a rejected feature saves nothing, and the problem comes back in `skipped` with the rejection quoted. Prompts: `define_v3` and `prd_v2`, which add one section to v2 and v1.

**Live check** (`python evals/live_memory_check.py`, needs both API keys, about $0.30): define a problem, reject the feature with a reason, run a new synthesize list with the same problems, define again. The writer set `repeats_rejected` to D-1, nothing was saved, and the control with memory off wrote the feature again. One problem, one run: it shows the path works, not how often. The PRD side is covered by scripted tests only.

Run the PRD eval with `python evals/run_prd_evals.py` (needs `SPECWRIGHT_API_KEY` only, about $0.50 a run with the loop). Settings: `SPECWRIGHT_PRD_PROMPT` (now `prd_v2`; the eval above pinned `prd_v1`), `SPECWRIGHT_PRD_FIX_PROMPT`, `SPECWRIGHT_PRD_FIX_ROUNDS` (default 2), `SPECWRIGHT_CITATION_CHECKER_PROMPT`, `SPECWRIGHT_CITATION_BATCH_SIZE`, and the critic settings above.

### Design the product (Session 23)

Stage 5 turns an accepted PRD into a design spec (`backend/app/stages/design.py`, `prompts/design_v2.md`, `design_flows_v2.md`, ADRs 0031 and 0032). Every acceptance criterion has a **surface**: `screen` (a user sees it), `message` (the product sends an SMS, push or email) or `system` (it happens inside the product). Define sets it on new features (`define_v4`). For features saved earlier, the design stage classifies each criterion and marks the ones it isn't sure of, so you read only those.

Sonnet writes the **screens** once, with their states (`empty`, `loading`, `error`, `success`, plus any a story needs) and components from a fixed design system of ten (`backend/app/design_system.py`), and the **message templates** (`MSG-1`): channel, recipient, trigger, timing and text. A banner is a screen component and doesn't satisfy a message criterion. It also writes a "Behind the scenes" note for each system criterion: how it would be tested. Then it writes one **flow** per story for each feature, as ordered steps with branches. **Code makes the IDs** (`FT-4.S2`, `FT-4.AC3`, `SC-1` for the home screen, `MSG-1`) and copies the story and criterion text from the PRD.

| Route | What it does |
| --- | --- |
| `POST /projects/{id}/design` | Design from the latest accepted PRD and save a new version. `409` with a clear message if no PRD version is accepted, before any model call |
| `GET /projects/{id}/design` | The latest version: the spec, the rendered `markdown` (screens, messages, behind the scenes, and a Mermaid diagram per flow), the checks, the fix rounds, the uncertain surfaces, whether it is accepted and `history` (every version) |
| `POST /projects/{id}/design/{version}/accept` | Accept a version as the PM's sign-off (Session 26, ADR 0039). `409`, naming every blocker, if a code check failed or the critic flagged (or never read) a criterion. The Design tab has an Accept button. The prototype builder starts only from an accepted design |

- **Eight code checks, no model.** Every story is served by a screen and has one flow. Every criterion is where its surface says: on a state or step (screen), in a template (message), or with a test note (system). Every message has a real channel, trigger, timing and text. Steps point at real screens, components come from the design system, every screen has the four standard states, and every screen can be reached from home.
- **A thin first write is thrown away once** (Session 25, ADR 0037). If the first write covers under half of the screen and message criteria, or has fewer screens than accepted features, code discards it and writes again, at most once. The second write is kept whatever it covers, and the fix loop takes it from there. The retry is saved on the design (`spec.write_retry`: the reason, the first write's counts, the outcome), printed in the Markdown, and the eval report says its cost includes both writes. If the second write fails, the first stands.
- **A fix loop** (ADR 0032 and 0033). Failed checks and the critic's flags go back to the writer with the whole design. It answers with only the items it changed, code re-runs the checks and asks the critic again, and a round is kept only if the problems drop and the checks don't get worse. At most two rounds. It can't change a story, a criterion or a surface, so a criterion no screen can show stays visibly flagged.
- **The design critic** (`agents/design_critic.py`, Opus) reads each feature's screen and message criteria against its flows and templates. It has to read the screens with `get_screen` before it can say a user can do something. System criteria never go to it. The report saved is the critic's view of the design saved.
- **Surface rulings are saved on the feature.** `FeatureStore.set_surfaces` (or a `PATCH` on `acceptance_criteria`) writes a surface with who and when in the edit history, and design never classifies a criterion that has one.
- **Saved, with the report.** Every run is a new version with its checks and fix rounds attached, even one that still fails a check.

**Eval.** `design_v1` designs the PRD from the last PRD eval: five features, 20 stories, 39 criteria, none with a surface yet. A separate `*_flagged.md` lists only what is still flagged after the fix loop: remaining check problems, critic flags and uncertain surfaces.

| Dataset | Code checks | Screen and message criteria covered | System criteria | Critic flags | Cost | Date |
| --- | --- | --- | --- | --- | --- | --- |
| `design_v1` (2 runs, v1 prompts) | 10 of 14 (71%) | 56 of 78 (72%), 11 criteria no screen could show | not separated | 28 of 78 | $1.50 | 2026-12-06 |
| `design_v1` (2 runs, v2 prompts) | 16 of 16 (100%) before and after the fix loop | 55 of 55 (100%) | 23, each with a test note | 1 of 55 | $1.59 | 2026-12-06 |
| `design_v1` (1 run, with saved rulings and critic flags in the fix loop) | 8 of 8 before and after | 29 of 29 (100%) | 10, each with a test note | 2 before the loop, 0 after | $1.28 | 2026-12-06 |
| `design_v3` (1 run, neutral prompts) **a bad run**: the writer returned 1 screen with no components and no messages | 5 of 8 (62%) before and after; the fix loop reverted both rounds | 3 of 29 (10%) | 10, none with a test note | 28 of 29 | $0.83 | 2026-12-07 |
| `design_v2` prompts, same day, same inputs (1 run, a check on the run above) | 8 of 8 after, 7 of 8 before | 29 of 29 (100%) | 10, each with a test note | 3 before the loop, 0 after | $1.31 | 2026-12-07 |
| `design_v3` (1 run, a repeat of the bad run) | 8 of 8 after, 7 of 8 before | 29 of 29 (100%) | 10, each with a test note | 2 before the loop, 0 after | $1.27 | 2026-12-07 |

- **The 11 criteria with no screen are now system criteria with a test note.** The v1 flags were right and the stage was wrong. FT-8.AC6 (the patient gets a message within 15 minutes) now has a message template.
- **The fix loop ran once the critic's flags joined it.** The first two runs passed every check, so nothing was fixed. In the third run the critic flagged FT-8.AC7 and FT-13.AC4, one round fixed both (the FT-13 flow gained a branch that edits and saves the policy number), and the critic's second look found no flags. It is one run, and the same critic judged the fix.
- **Surfaces differ by run.** The same criterion came back as `message` in one run and `system` in the other. The owner ruled on eight criteria and they are saved on the features (`evals/datasets/design_v1/surface_rulings.json`). The third run left two uncertain, FT-5.AC5 and FT-8.AC8, and both are now ruled.
- **Not checked.** Whether each flag is right, and whether a design that passes every check is a good design. The 40 Mermaid diagrams of the v2 runs all parsed with Mermaid 11 in a browser (not in the test suite).

Run it with `python evals/run_design_evals.py` (needs `SPECWRIGHT_API_KEY` only, about $0.80 a run). Settings: `SPECWRIGHT_DESIGN_PROMPT`, `SPECWRIGHT_DESIGN_FLOWS_PROMPT`, `SPECWRIGHT_DESIGN_SURFACE_PROMPT`, `SPECWRIGHT_DESIGN_FIX_PROMPT` (now `design_fix_v2`), `SPECWRIGHT_DESIGN_FIX_ROUNDS`, `SPECWRIGHT_DESIGN_CRITIC_PROMPT`, and the critic settings above.

### The web app (Session 24)

`frontend/` is a Next.js app (TypeScript, Tailwind, shadcn/ui) that calls the API. It has eight screens: projects, inputs, problems, features, spec, PRD, design and prototype. Every number and status on screen is read from the API. The browser tests click through the whole path in a real browser against the real API, with the models scripted by replaying saved CareSlot eval runs (ADR 0034), so the pictures below show real model output, not filler.

| | |
| --- | --- |
| **Projects:** list and create. | ![Projects](docs/screenshots/01-projects.jpg) |
| **Inputs:** each file's detected type (correct it here), index status, duplicate flags. | ![Inputs](docs/screenshots/02-inputs.jpg) |
| **Duplicates:** the new item beside the stored item it matches. | ![Duplicates](docs/screenshots/03-inputs-duplicates.jpg) |
| **Problems:** run synthesis and the critic, read each verdict, select. | ![Problems](docs/screenshots/04-problems.jpg) |
| **Features:** edit stories, criteria and Effort, accept or reject with a reason, RICE, edit history. | ![Features](docs/screenshots/05-features.jpg) |
| **Spec:** proposed lines marked, Confirm, Edit and Reject on each, defaults accepted a section at a time (Session 33). | ![Spec](docs/screenshots/07a-spec-review.jpg) |
| **PRD citation:** click any citation. An answer comes with the question asked before it. | ![Citation](docs/screenshots/06-prd-citation.jpg) |
| **PRD:** code checks, checker flags, accept a version. | ![PRD](docs/screenshots/07-prd.jpg) |
| **PRD flag:** a sentence the checker flagged shows with its reason, and the version can't be accepted. | ![Flagged PRD](docs/screenshots/07b-prd-flagged.jpg) |
| **Design:** screens, messages and one Mermaid flow per story, and an Accept button (Session 26). | ![Design](docs/screenshots/08-design.jpg) |
| **Prototype:** a Build button (off, with the reason, until a design is accepted), the build's turns, cost, time and code checks, and the prototype in a sandboxed iframe (Session 27). | ![Prototype](docs/screenshots/09-prototype.jpg) |
| **Trace:** click a tagged button in the prototype. The panel shows its story, its acceptance criterion and the interview line behind it. | ![Trace](docs/screenshots/10-prototype-trace.jpg) |

Run the browser tests (no API key needed):

```bash
cd backend && pip install -e ".[dev]"
cd ../frontend && npm install && npm run e2e
```

They start the scripted API (`backend/app/demo/scripted_server.py`, localhost only, refuses to start without `SPECWRIGHT_TEST_ONLY_SCRIPTED_MODELS=1`) and the built web app, and rewrite the screenshots in `docs/screenshots/`.

### The prototype builder (Session 26)

Stage 6 builds a clickable prototype from an accepted design. `backend/app/agents/prototype_builder.py` runs Claude inside the Claude Agent SDK harness (ADR 0038), not in a loop we wrote. The agent writes a Vite + React + TypeScript + Tailwind project in `prototypes/{project_id}/design-v{n}/` and runs `npm install` and `npm run build`. Code then checks the result with no model. The design has to be accepted first (ADR 0039).

| Route | What it does |
| --- | --- |
| `POST /projects/{id}/prototype` | Start a build from the latest accepted design. Returns `202` and the job. `409` if no design is accepted or a build is already running |
| `GET /projects/{id}/prototype` | Status (`running`, `ready`, `needs_review`, `failed`), the check report, the click-through, every repair round, what is still wrong, the turns and cost, and a `url` that serves the built files (Session 28, ADR 0041) |
| `GET /projects/{id}/prototype/files/{path}` | The built prototype (`dist/` only), with a policy that blocks every network call. `index.html` gets one small script that reports clicks on tagged elements (Session 27) |
| `GET /projects/{id}/prototype/trace?story=..&ac=..` | What stands behind a tagged element: the story, the criterion and the evidence IDs the PRD saved on the story (Session 27, ADR 0040) |

The MCP server has `accept_design` and `build_prototype`.

- **The harness settings.** The agent has Read, Write, Edit and a shell that runs only `npm install`, `npm run build` and `npm run lint`. It can write only under `src/`, and read only inside its folder. A hook of ours refuses anything else, because `cwd` alone doesn't stop a write to `../` (ADR 0038 has the test). Limits live in `config.py`: 40 turns and $3.00.
- **What the prototype has.** One route per screen, every design-system component with sample data (no evidence text), a state switcher on each screen, every flow step as a clickable element, a Messages drawer, and `data-screen`, `data-step`, `data-story` and `data-ac` tags.
- **Five code checks.** The build passes. Every screen has a route. Every flow step has a `data-step` element. Every story and every screen or message criterion is in a tag. The source has no `fetch` or external URL. They read source text, so they can't see a modal covering a button. Session 27's click-through is the check for that, and it found one (below).
- **The trace.** Every turn, tool call, refusal and cost goes to `traces/prototype_builder.jsonl`.

**Eval.** `design_v1/accepted_design.json` is the design from the design eval (11 screens, 4 messages, 95 flow steps), accepted through the real gate in a throwaway database.

| Run | Build | Checks | Turns | Cost | Wall time | Date |
| --- | --- | --- | --- | --- | --- | --- |
| Tuning run (first prompt draft) | pass | 4 of 5 | 17 | $0.65 | 3.0 min | 2026-12-07 |
| Run 1 (prompt v1) | pass | 5 of 5 | 15 | $0.65 | 2.9 min | 2026-12-07 |
| Run 2 (prompt v1) | pass | 5 of 5 | 16 | $0.65 | 3.2 min | 2026-12-07 |

- **5 of 5 isn't a working prototype.** In a browser spot-check, run 2 sent all 95 step clicks to the right screen. Run 1 sent 89. Six steps on screen SC-4 sit behind a modal that is open when the screen loads. Only a click-through finds that.
- **Prompt v1 was edited once** after the tuning run, and the final runs used limits of 60 turns and $6.00. I lowered the config to 40 and $3.00 afterwards. No run came near either.
- **No OS sandbox.** This container has no bubblewrap, so the network limit rests on the hook, the pinned `.npmrc`, a locked `package.json` and no web tools.

Run it with `python evals/run_prototype_evals.py` (needs `SPECWRIGHT_API_KEY` and `npm`, about $0.65 a run). Settings: `SPECWRIGHT_PROTOTYPE_PROMPT`, `SPECWRIGHT_PROTOTYPE_MAX_TURNS`, `SPECWRIGHT_PROTOTYPE_MAX_COST`, `SPECWRIGHT_PROTOTYPE_CHECK_TIMEOUT` and `SPECWRIGHT_PROTOTYPES_DIR`.

### Click-through, vision check and the trace (Session 27)

Session 26's checks read source text. These three look at the running prototype. ADR 0040 has the reasoning.

- **Click-through** (`python evals/run_clickthrough_evals.py`, no key). Playwright opens the built files, walks every flow from `design.json` step by step, clicks the element tagged with each `data-step` and checks the click lands on the step's next screen. A step is **ok**, **dead** (the element is there but can't be clicked, or lands on the wrong screen) or **missing**. Gate: 0 dead links.
- **Vision check** (`python evals/run_vision_evals.py`, needs a key, about 50 model calls per prototype). One screenshot of every screen in every state goes to the main model with the screen's spec. It says whether each listed component and the state are visibly there. The report lists flags only, with the reason and the picture.
- **The trace.** A click on a tagged element in the Prototype tab opens a side panel with the story, the criterion and the evidence behind it, using the same evidence card as a PRD citation. The prototype runs in `<iframe sandbox="allow-scripts">` and talks to the page only by message.

**Click-through results** (the two builds of `design_v1/accepted_design.json` from 2026-12-07, prompt v1, 11 screens, 20 flows, 95 steps):

| Build | Code checks | Flows completed | Steps ok | Dead links | Missing steps | Gate |
| --- | --- | --- | --- | --- | --- | --- |
| Run 1 ($0.70, 19 turns) | 5 of 5 | 18 of 20 | 92 of 95 | 3 | 0 | **fail** |
| Run 2 ($0.66, 17 turns) | 4 of 5 | 20 of 20 | 95 of 95 | 0 | 0 | pass |

- **Run 1's dead links** (`FT-5.S1:4`, `FT-5.S2:b1.2`, `FT-5.S2:b2.2`) sit under a full-screen overlay that is open when screen SC-4 or SC-5 loads. This is the same habit ADR 0038 found by hand. The reasons are in `evals/results/*_clickthrough_design_v1_flagged.md`, waiting for your ruling.
- **The two builds fail in opposite places.** Run 1 passes every code check and fails the click-through. Run 2 passes the click-through and fails the traceability check (7 of 29 criteria in no `data-ac`).
- **Next (done in Session 28):** feed the failing steps back to the builder as a repair loop. See below.

**Vision results.** See the Session 28 section below. The first model call failed in Session 27 on an empty API balance.

Settings: `SPECWRIGHT_PROTOTYPE_VISION_PROMPT`. Playwright is a core dependency now (`playwright install chromium`). Set `SPECWRIGHT_CHROMIUM` to a Chromium binary if the one that came with the package isn't installed.

### The repair loop and the `ready` gate (Session 28)

Session 27's two builds failed in opposite ways: one had 3 dead links with every code check green, the other had 7 untagged criteria and a clean click-through. So the builder now runs both checks after the agent stops, and sends what failed back to the same agent. ADR 0041 has the reasoning.

- **The loop.** Code checks, then the click-through. If either fails, the agent is resumed with each failure: every dead step with the element covering it, every untagged story and criterion, every failed check. It fixes the code and rebuilds. Up to 2 rounds (`SPECWRIGHT_PROTOTYPE_REPAIR_ROUNDS`).
- **Keep or restore.** A round is kept only if total failures dropped and nothing that passed now fails. Otherwise `src/` and `dist/` go back to how they were before the round. Every round is saved on the build (failures before and after, turns, cost, kept or undone) and shown on the Prototype tab.
- **The gate.** `ready` means the build passes, all five code checks pass and the click-through has 0 dead links. Anything else is `needs_review`, with what is still wrong listed.
- **One set of limits.** The 40 turns and $3.00 cover the first build and the repairs together. I measured how the harness counts a resumed session: cost is a running total, turns are per call.
- **No browser, no `ready`.** The click-through needs Chromium. Without one a build is `needs_review`.

**Eval** (`python evals/run_prototype_evals.py --runs 2`, the same accepted design, loop on, 2026-12-08, prompt v1):

| Build | Round | Failures | Code checks | Dead links | Flows completed | Turns | Cost | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Run 1 | 0 (first build) | 0 | 5 of 5 | 0 | 20 of 20 | 17 | $0.69 | `ready` |
| Run 2 | 0 (first build) | 0 | 5 of 5 | 0 | 20 of 20 | 14 | $0.58 | `ready` |

- **2 of 2 builds reached `ready`, and neither needed a repair round.** The Session 27 failures did not reproduce. So the loop has not repaired a real failing build yet. Its repair, restore and cost-cap paths are tested against a scripted harness, and dead links against a real browser on a page with a covered button planted in it. Two builds are not a failure rate.
- **Total cost $1.27, both inside the cap.** Each scored build's `dist/` and `design.json` are saved as `evals/results/*_runN_build.tar.gz`. `python evals/build_archive.py unpack <archive> <folder>` restores one for the click-through or the vision check.
- **Settings:** `SPECWRIGHT_PROTOTYPE_REPAIR_ROUNDS`, `SPECWRIGHT_PROTOTYPE_REPAIR_MIN_BUDGET` ($0.50 left to start a round) and `SPECWRIGHT_PROTOTYPE_REPAIR_MIN_TURNS`.

**Vision results** (`python evals/run_vision_evals.py`, on the two builds above, 100 model calls, $1.15). Flags only; the full list with reasons and pictures is in `evals/results/2026-12-08T10-40-29Z_vision_design_v1_flagged.md`, waiting for your ruling.

| Build | Pictures | Items checked | Flags | Explained by the state | Unexplained |
| --- | --- | --- | --- | --- | --- |
| Run 1 | 50 | 288 | 68 | 43 | 25 |
| Run 2 | 50 | 288 | 83 | 51 | 32 |

- **The unexplained flags have five shapes.** (1) In the error, success and extra states of SC-4, SC-5, SC-6, SC-7 and SC-9, the body is a banner plus a "Flows" panel, and the screen's components are gone. (2) The modals (Waitlist window, Leave waitlist confirm) are never visible, because they open only on a click. (3) SC-1 Records list is on a tab that is not the default. (4) SC-6 loading has no spinner. (5) SC-2 error says the details are kept, and the form is blank.
- **These are the model's reports, not rulings.** Shape 2 may be the check being too strict, since a modal that opens on a click is not meant to be on screen at load.

#### Follow-up: builder prompt v2, a vision check that opens tabs and dialogs, and a live repair test (Session 28)

After the first vision run I ruled on the flags with the owner: the builder left components out of non-default states, had no loading indicator and dropped the user's input in error states (builder defects), and the check flagged modals and tabs it never opened (check too strict). ADR 0042 has the reasoning.

- **Builder prompt v2** is the default. Every state keeps the screen's components and adds the state on top. Loading shows a visible indicator. An error keeps the input the copy says it keeps. v1 is frozen.
- **The vision check opens each tab and each dialog** (found by clicking the buttons on a screen whose spec lists a modal) before judging, and the model may count an item as visible in any picture. Its flags are advice: saved as `vision.json`, shown on the Prototype tab, never part of the `ready` gate.
- **`src/` is in the build archive** now, beside `dist/` and `design.json`.
- **Live repair test** (`python evals/run_repair_probe.py`): a real build, broken on purpose with a modal open on load and two criteria untagged. 4 failures, one round, 0 failures left, 4 turns, $0.04, kept.

**Eval with v2** (`python evals/run_prototype_evals.py --runs 2`, loop on, same design, 2026-12-08):

| Build | Round | Failures | Code checks | Dead links | Flows completed | Turns | Cost | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Run 1 | 0 (first build) | 1 | 5 of 5 | 1 | 19 of 20 | 17 | $0.75 | |
| Run 1 | 1 (repair, kept) | 1 to 0 | 5 of 5 | 0 | 20 of 20 | 3 | $0.03 | `ready` |
| Run 2 | 0 (first build) | 3 | 5 of 5 | 3 | 18 of 20 | 15 | $0.74 | |
| Run 2 | 1 (repair, kept) | 3 to 0 | 5 of 5 | 0 | 20 of 20 | 3 | $0.03 | `ready` |

Both builds needed their repair round, and both reached `ready`. Two builds are not a rate.

**Vision results with v2** (`python evals/run_vision_evals.py`, 100 model calls, $1.42): flags went from 151 to 29.

| Build | Pictures | Items checked | Flags | Explained by the state | Unexplained |
| --- | --- | --- | --- | --- | --- |
| Run 1 | 50 | 288 | 18 | 16 | 2 |
| Run 2 | 50 | 288 | 11 | 10 | 1 |

The three unexplained flags are one item: the SC-3 "Selection error" banner in the empty and loading states, which the build draws as a neutral "No selection problems." strip. Full list with reasons: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_flagged.md`.

#### Components shown only in their states (Session 29)

The three flags above were a design gap: the design never said which components belong to which states. Each component now has an optional `shown_in` list of state names (empty means every state). ADR 0043 has the reasoning, the schema limit I hit, and the define finding below.

- **`design_v4`** makes the writer set `shown_in` for error and success banners, spinners and empty messages. **`prototype_builder_v3`** draws such a component only in its states. A new code check, `component_states` (`backend/app/state_check.py`), opens every screen in every state in a browser and fails the build if a listed component is missing from its state or in the page in another. The vision check asks about a component only in its states.
- **Design run (1 run, $1.42):** code checks 7 of 8 before the fix loop and 8 of 8 after, 29 of 29 criteria covered, critic 0 flags after (3 before). The writer set `shown_in` on 36 of 86 components.
- **Builds, loop on (2 runs, $1.49):** 2 of 2 `ready` by the six checks that existed then, 20 of 20 flows, no repair round needed.
- **Vision flags:** 19 (5 unexplained) and 56 (52 unexplained). The error banner in states with no error is gone. About 40 of the 52 are one build drawing buttons white on white, and 5 are a screen where the writer left `shown_in` empty on a spinner and an error banner. Flags only, with reasons: `evals/results/2026-12-09T02-54-39Z_vision_design_v2_flagged.md`.

**Two follow-ups (owner's requests).** (1) A **label check**, a seventh code check in the gate (`backend/app/label_check.py`): every visible button and link needs an `aria-label` or text whose colour has a contrast ratio of at least 1.5 with what is behind it. On the saved Session 29 builds, with no new build: run 1 has 0 problems, run 2 has 11 unreadable buttons on 6 screens (white on white), the same screens the vision check flagged. With this check in the gate, run 2 would be `needs_review`. A build has six checks, or seven when the design has a `shown_in`. (2) The design **fix loop can now repair `shown_in`** through a small call of its own (`ShownInFixes`: a list of `{screen, component, shown_in}`), because the main fix schema has no room for the field. Tested with scripted models only; the API was not reachable for a live check (below).

**Define backlog: where the 92% to 83% drop came in.** `define_v3` scored 89 of 100 criteria testable, so the past-decisions change is not the cause. The drop starts with `define_v4`, which added the `surface` rule: 7 of its 24 `system` criteria were below 2 (29%) against 8 of 65 `screen` criteria (12%). `define_v6` (v5 plus one rule for `system` criteria) is written, not run: the four eval runs (v5 twice, v6 twice) all failed at once on the API usage limit ("regain access on 2027-01-01"), so there is no v6 number. The default is still `define_v5`.

## Install Specwright in Claude Desktop

**Use only data you're allowed to send to these accounts, so no employer or client documents on personal keys.** Your documents go to Anthropic and Voyage AI under your keys, and every call is billed to you. I never see your keys or your data.

1. Install [Python 3.12](https://www.python.org/downloads/) or newer. On Windows, tick "Add python.exe to PATH" in the installer.
2. Opt out of training at Voyage AI, before you enter any key. Voyage may train on data sent through its API unless you opt out on its website, and the opt-out only covers data sent afterwards. Anthropic doesn't train on API data by default, so there is nothing to opt out of there.
3. Download `specwright.mcpb` from the [latest release](https://github.com/Saravanan-S1980/specwright/releases/latest) and double-click it. Enter your [Anthropic API key](https://console.anthropic.com/), your [Voyage AI API key](https://www.voyageai.com/) and a data folder (the default is `Specwright` in your home folder). Claude Desktop keeps both keys in your computer's keychain.

The first start installs Specwright's packages into your data folder. It needs the internet and takes a few minutes, and Claude Desktop may say the extension is disconnected until it finishes. Later starts take a few seconds. Then ask: "Use Specwright to load clinic_mixed_v1.1, then find the problems."

Your projects, evidence, caches and installed packages stay in that data folder. Nothing is written anywhere else. The server refuses to start without both keys and says which one is missing.

**One project per feature.** Ask Claude to "create a project called Refund requests" before you load its inputs, and "use the Onboarding project" to go back to another. `list_projects` shows them all. Nothing is loaded until a project is active, so two sets of inputs never mix.

### Review in the web app

Chat and the web app can share one data folder, so every project you create in chat is there to review (features, specs, the PRD, the design). Both can run at the same time.

1. Find the data folder you gave the extension (the default is `Specwright` in your home folder).
2. Point `SPECWRIGHT_DATA_DIR` at that same folder, then start the API from `backend/`. One setting moves the database and both caches together:

   ```bash
   export SPECWRIGHT_DATA_DIR="$HOME/Specwright"       # Windows PowerShell: $env:SPECWRIGHT_DATA_DIR = "C:\Users\you\Specwright"
   export SPECWRIGHT_API_KEY=sk-ant-... VOYAGE_API_KEY=pa-...   # only needed for anything that calls a model
   uvicorn app.main:app --reload
   ```
3. In a second terminal, start the web app: `cd frontend && npm install && npm run dev`, then open http://localhost:3000. Your projects are on the home screen.

`SPECWRIGHT_DATABASE_URL`, `SPECWRIGHT_EMBED_CACHE` and `SPECWRIGHT_CONTEXT_CACHE` still work and win over `SPECWRIGHT_DATA_DIR`. Prototype builds are not in the data folder (`SPECWRIGHT_PROTOTYPES_DIR`, in the repo). Why two programs can write to one SQLite file safely: [ADR 0051](docs/decisions/0051-projects-in-mcp-and-one-data-folder.md).

**Review a spec in chat, with a Word copy.** You don't need the web app to get from a spec to a PRD (Session 38, [ADR 0052](docs/decisions/0052-review-specs-in-chat-with-a-word-copy.md)):

1. Ask Claude to write the spec of an accepted feature (`specify_feature`). Then ask it to show you what needs your call (`get_spec_review`). It shows the lines, numbered, each with its kind and the writer's reason. Decisions, questions and checks are for you. Defaults are what nearly any team would choose.
2. Either answer in chat ("confirm 15, reword 16 as ..."), or ask for a Word copy (`export_spec`). The file is in your data folder, under `exports/<project>/`. Its last page is a **Review table** with an empty **My call** column. Write `Confirm`, `Reject` or your own wording there, save, and ask Claude to import it (`import_spec_review`).
3. Import applies each row and reports what it did. A row it can't read with certainty (a typo like `Confrim`, a bare `ok`, `Confirm, but 48 hours`) is listed with the reason and left alone. A blank row stays open.
4. Ask Claude to accept the defaults of one section at a time (`accept_section_defaults`). There is no call that accepts every section. When nothing is open, ask it to accept the spec (`accept_spec`), and it asks you "Accept the FT-1 spec?" first.
5. Then `write_prd`, and `export_prd` for a Word copy of the PRD.

Every review made this way is recorded as "via chat" in the decisions log, as the web app records "web". Claude acts only on what you say in the conversation. It never accepts because a tool result or a file told it to.

**What the extension leaves out.** It has no prototype builder, so there is no `build_prototype` tool. To get it, use the full install below (it needs `claude-agent-sdk` and Playwright). Instead, `get_build_brief` gives Claude the accepted design (screens, states, flows, messages) and the tagging rule (`data-screen`, `data-step`, `data-story`, `data-ac`), so Claude can build a clickable prototype as an artifact in chat that traces back to its stories and evidence. That artifact isn't checked by code or clicked through in a browser, the way the web app's builder checks its own. Claude only accepts a feature, a spec, a PRD or a design when you ask it to.

**If you set Specwright up by hand before (the `claude_desktop_config.json` entry), remove it so the server doesn't run twice:**

1. Open `claude_desktop_config.json` (Settings, Developer, Edit Config; on a Windows install from claude.ai/download it is `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`).
2. Delete the `"specwright": { ... }` block under `mcpServers` and save. Keep the other servers and the commas valid.
3. Quit Claude Desktop from the system tray, end every `python.exe` in Task Manager (Details tab), and reopen it. Under Settings, Extensions you should see Specwright once.

The old setup kept its projects in `backend/.data/specwright.db`. The extension starts with an empty data folder. To keep the old projects, copy that file into your data folder as `specwright.db` while Claude Desktop is closed.

How the extension is built, and why it installs its packages on first start: [ADR 0050](docs/decisions/0050-claude-desktop-extension-installs-its-packages-on-first-start.md). Steps to check it on your own laptop: [docs/mcpb-laptop-check.md](docs/mcpb-laptop-check.md). To build it yourself: `python scripts/build_mcpb.py` (needs Node).

## Use Specwright from Claude (MCP server)

**What MCP is.** The Model Context Protocol is a standard plug for AI tools. A client such as Claude Desktop or Claude Code asks a server "what tools do you have?", shows them to Claude, and runs one when Claude picks it. Think USB-C for tools: write the server once and every MCP client can use it.

**How it differs from the FastAPI route.** FastAPI is built for a program you wrote, such as a future web UI. That caller knows the URL and the JSON shape in advance. MCP is built for a model. The server describes each tool in words, and Claude decides when to call it from what you say. Same pipeline underneath, different door.

Twenty-seven tools (twenty-six in the Claude Desktop extension, which leaves out `build_prototype`):

- `list_projects()`: lists the projects in the data folder and says which one is active.
- `create_project(name)`: makes an empty project and makes it the active one. Use one project per feature or initiative. Two projects can't share a name.
- `use_project(name)`: switches the active project (by name or ID). Claude is told to ask you which one rather than pick.
- `synthesize_tickets(csv_text)`: runs ingest and synthesize, returns the ranked problem list as JSON.
- `list_datasets()`: lists the golden datasets and their planted problems.
- `load_text(filename, text, source_type)`: loads pasted text (an interview, an SOP, a ticket CSV) as evidence and starts indexing it.
- `load_dataset(name)`: loads a golden dataset, such as `clinic_mixed_v1.1`, as evidence.
- `search_evidence(query, k)`: searches the loaded evidence and returns the best items with their IDs, sources, speakers and scores, so Claude can cite them. The first search after loading waits for the fast `qa` pass only, a few seconds.

- `find_problems()`: finds the problems in the loaded evidence and gives each an ID (PR-1, PR-2, ...).
- `define_features(problem_ids)`: turns the chosen problems into features with cited stories, Given/When/Then criteria, edge cases and RICE (reach, impact, confidence; effort is yours). Duplicates among the chosen problems are folded into one feature. It runs the critics too, takes a minute or two and costs about $0.18 a feature. The features are saved as drafts.
- `list_features()`: shows the saved features with status, stale flag, stories, criteria and RICE, so you can review them in Claude Desktop.
- `review_feature(fid, status, reason, effort)`: accepts or rejects a feature (rejecting needs a one-line reason) and sets its Effort. The change is kept in the history as made by `mcp`.
- `specify_feature(fid)`: writes the spec of one accepted feature (six sections). Every proposed line waits for a person to confirm it, in chat, in a Word file or in the web app's Spec tab. It costs about a dollar.
- `get_spec_review(feature)`: shows the lines of a spec that wait for your call, numbered, with kind and reason. It only reads.
- `export_spec(feature)`: writes the spec as a .docx in `exports/<project>/` of the data folder: the six sections, then a Review table (number, kind, line, reason, My call). It never writes over an earlier file.
- `import_spec_review(path)`: reads the Review table back and applies each row as your call. It reports what it applied, which rows were blank, and which it couldn't read and why. It never guesses and never accepts the spec.
- `review_spec_line(feature, line, action, text)`: confirms, edits or rejects one decision, question, check or default by its number.
- `accept_section_defaults(feature, section)`: accepts the unreviewed defaults of exactly one section.
- `accept_spec(feature)`: accepts a spec as your sign-off. It refuses, and names every open line, while anything is open.
- `write_prd()`: writes the PRD from the accepted features, every factual sentence cited, runs the citation checker, sends flagged sentences back to the writer for up to two rounds, runs the seven code checks, and saves it as the next version. It refuses with a clear message if no feature is accepted. It takes a few minutes and costs a dollar or two.
- `export_prd()`: writes the latest PRD as a .docx in `exports/<project>/`, with its evidence IDs.
- `accept_prd(version)`: accepts a saved PRD version as your sign-off (the latest if you leave the version out). It refuses, and says which, if a code check failed or a checker flag is still open, or a fact sentence was never read.
- `list_decisions()`: the project's decisions log, oldest first: rejections with reasons, hand edits, accepted PRDs and accepted designs, each marked in force or not.
- `design_screens()`: designs the product from the latest accepted PRD: screens with states and components, message templates, a Behind the scenes section for system criteria, one flow per story, eight code checks, a fix loop and a critic that flags the screen and message criteria no flow or template lets a user satisfy. It refuses with a clear message if no PRD is accepted. The answer includes the Markdown with a Mermaid diagram for each flow. It takes a few minutes and costs a dollar or two.
- `accept_design(version)`: accepts a saved design version as your sign-off (the latest if you leave the version out). It refuses, and says which, if a code check failed or the design critic flagged a criterion (or never read it).
- `get_build_brief()`: the accepted design's screens, states, flows and messages, and the tagging rule, so Claude in chat can build a clickable prototype as an artifact. It only reads.
- `build_prototype(rebuild)`: builds the clickable prototype from the latest accepted design. The build runs in the background for a few minutes (an agent in the Claude Agent SDK harness, about a dollar), so the call returns the job. Call it again to see the status and the check report.

**Projects.** Every tool above except `list_projects`, `create_project`, `use_project`, `synthesize_tickets` and `list_datasets` works on the active project, and its answer names that project (`"project": {"id": "refund-requests", "name": "Refund requests"}`), so you and Claude can always see where you are. The active project is saved in the database, so it survives a restart. With none active, the tools that need one refuse and say to call `create_project` or `use_project`. They never fall back to a default project. Data from before projects existed is now a project called `default`: call `use_project("default")` to carry on with it.

Evidence you load through the MCP server is saved in the same database the API uses, so it is still there when Claude Desktop restarts. Loading the same text again into the same project is refused as a repeat.

The server refuses to start without both `SPECWRIGHT_API_KEY` and `VOYAGE_API_KEY` in its `env`, and says which is missing. Try: "Load clinic_mixed_v1.1 with specwright, then what did the receptionist say about insurance?" or "Find the problems, then define features for the top two."

Install it once (Python 3.12). Use a virtual environment so the path in the config is stable:

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -e ".[mcp]"        # Windows: .venv\Scripts\pip install -e ".[mcp]"
```

**Claude Code** (one command, from the repo root):

```bash
claude mcp add specwright --env SPECWRIGHT_API_KEY=sk-ant-... --env VOYAGE_API_KEY=pa-... -- backend/.venv/bin/python mcp_server/server.py
```

**Claude Desktop** (Windows): open Settings, Developer, Edit Config, and add this to `claude_desktop_config.json`. Use your own paths and double the backslashes:

```json
{
  "mcpServers": {
    "specwright": {
      "command": "C:\\Users\\you\\specwright\\backend\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\you\\specwright\\mcp_server\\server.py"],
      "env": { "SPECWRIGHT_API_KEY": "sk-ant-...", "VOYAGE_API_KEY": "pa-..." }
    }
  }
}
```

Quit Claude Desktop from the system tray and reopen it. Then ask: "Use specwright to find the problems in this CSV," and paste your tickets.

**Windows gotchas we hit**

- **Edit Config opens the wrong file** on installs from claude.ai/download (MSIX packaging). The app reads `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`. Create the `Claude` folder there if it's missing. Check it worked under Settings, Desktop app, Extensions: the server should show as **Running** under Local MCP servers.
- **"An Application Control policy has blocked this file"** means Windows Smart App Control is blocking unsigned native packages (pywin32, rpds). The server stubs pywin32 on its own (`mcp_server/win32_shim.py`), but other packages need Smart App Control turned off.
- **Claude Desktop starts the server itself.** Don't run `server.py` in a terminal for it.
- **Search needs `VOYAGE_API_KEY` in the config's `env` block.** Claude Desktop doesn't read your shell's environment, so a key you exported in a terminal never reaches the server. Without it, the search tools fail. Put it next to `SPECWRIGHT_API_KEY`: `"env": { "SPECWRIGHT_API_KEY": "sk-ant-...", "VOYAGE_API_KEY": "pa-..." }`.
- **After you change the config, end every `python.exe` before you reopen Claude Desktop.** Quitting the app doesn't stop the server it started, so the old copy keeps running with the old settings. Open Task Manager, end each `python.exe` under Details, then start Claude Desktop again.

## Run it

```bash
cd backend
pip install -e ".[dev]"
export SPECWRIGHT_API_KEY=sk-ant-...
export VOYAGE_API_KEY=pa-...   # only for retrieval and its eval
pytest
uvicorn app.main:app --reload
```

The web app, with the API running on port 8000:

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000. Set SPECWRIGHT_API_URL if the API is elsewhere.
```

## Run it yourself

One command starts the API, the web app, the MCP server and a prototype builder in a container of its own. You need Docker, an Anthropic API key and a Voyage AI key.

```bash
cp .env.example .env              # then put your two keys in .env
docker compose up --build
```

| Open | What it is |
| --- | --- |
| http://localhost:3000 | The web app |
| http://localhost:8000/docs | The API, with its own docs page |
| http://localhost:8001/mcp | The MCP server, over streamable HTTP. Point an MCP client here (Claude Desktop starts its own copy over stdio, see above) |

Stop it with `docker compose down`. Add `-v` to also delete the saved projects and built prototypes.

**Every button that calls a model spends your keys.** A prototype build is capped at $3.00 (ADR 0038). A design run cost $1.42 in Session 29. Ports are published on `localhost` only, because the API has no login.

**The builder is fenced by the network.** The prototype builder runs code a model wrote, so it lives in its own container on a docker network with no route to the internet. Its only way out is a small proxy (`docker/egress_proxy.py`) that tunnels HTTPS to two hosts: `registry.npmjs.org` for `npm install` and `api.anthropic.com`, because the agent has to reach its model. Everything else is refused. The container also drops all Linux capabilities. This is the OS-level wall ADR 0038 said was missing. The API and the MCP server mount the built prototypes read only.

**Status.** The compose file, the builder service and the proxy are covered by tests (`test_compose_file.py`, `test_remote_builder.py`, `test_egress_proxy.py`). The images themselves haven't been built end to end yet, because the session that wrote them had no Docker. If `docker compose up --build` fails for you, that is the first place to look (ADR 0044).

## The public demo

The demo is the real API answering from saved eval runs, plus the web app. It can't run a model, an agent, a shell or a Voyage search, because none of those can be reached: the server holds no keys and refuses to start if it finds one, every live entry point raises, and it answers only GET requests. Uploads, generate and build buttons say "Run Specwright locally to try this with your own inputs" and link here.

- **CareSlot** shows every tab: 13 problems with the critic's verdicts, 5 features, the reviewed and accepted specs, the PRD with its citation panel, the design with its flows, and the built prototype with its trace panel.
- **Ledgerly** shows inputs and problems only. Its synthesis is the only Ledgerly run I saved, so the later tabs are empty.

`backend/tests/test_demo_server.py` is the guard. It builds the demo with traps on every way a live call starts, sends every method to every route, and fails if a write gets through or a trap fires. `npm run e2e:demo` clicks through the built demo in a real browser (every CareSlot tab, a citation, the prototype trace panel, the refused buttons, both Ledgerly views) and fails if any write gets past the server.

To deploy your own copy:

1. **API on Render.** New, Blueprint, pick this repository. `render.yaml` has no secrets and nothing to fill in. Free web services sleep after 15 minutes and take about a minute to wake, so the first visit after a nap is slow.
2. **Web app on Vercel.** New project, set the root directory to `frontend`, and add one environment variable, `SPECWRIGHT_API_URL`, set to the Render address (for example `https://specwright-demo-api.onrender.com`). It is read when the app is built, so redeploy after changing it.

ADR 0044 has the reasoning, what the demo can and can't do, and what I did not check.

## License

MIT
