# 0016: Hybrid retrieval with a reranker, measured before it ships

Date: 2026-12-01

## Context

Week 5 needs search over evidence: an MCP tool that answers "what did the receptionist say about insurance?", and a critic that checks each problem against the evidence. Before wiring search into the product, I built it as a standalone module (`backend/app/retrieval/`) with its own eval (`evals/run_retrieval_evals.py`, dataset `retrieval_v1`).

The eval asks 33 natural PM questions about the 11 planted problems in `clinic_mixed_v1.1` (3 each) plus 5 questions with no answer in the data. A question's relevant items are its problem's evidence IDs from the answer key.

## Decision

**Keep hybrid + rerank** as the search mode. It wins on the metrics that matter for "show me the evidence": hit@5, precision@5 and MRR.

**Models:** `voyage-4-lite` for embeddings, `rerank-2.5` for reranking. Both live in `config.py` and can be overridden with environment variables.

How I picked them: Voyage's docs site was blocked from the session (first by the network allowlist, then by the session's own safety check on fetching pages), so I couldn't read the model list. I checked which names the live API accepts instead. `voyage-4-lite` is the lite model of the newest family the `voyageai` package knows (it ships `voyage-4-nano`). For reranking, the API accepts both `rerank-2.5` and `rerank-3`. `rerank-3` scored slightly better (table below), but I couldn't confirm its price or whether it's generally available, so the default stays `rerank-2.5`. Switch with `SPECWRIGHT_RERANK_MODEL=rerank-3` once the docs confirm it. **The prices in `VOYAGE_PRICES` are also unverified.** Check them against Voyage's pricing page.

**The gate failed.** The target was precision@5 of 0.85 or better for hybrid + rerank. It reached 0.564 (`rerank-2.5`) and 0.576 (`rerank-3`).

## Results

`voyage-4-lite`, 350 evidence items, 33 answerable questions, one run (retrieval is deterministic). Latency includes one uncached query-embedding call and leaves out rate-limit waits.

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median | Cost per 1,000 queries |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword (BM25) | 0.667 | 0.242 | 0.267 | 0.283 | 0.459 | 0.2 ms | $0 |
| vector | 0.879 | 0.527 | 0.554 | **0.584** | 0.726 | 268 ms | $0.0002 |
| hybrid (RRF) | 0.848 | 0.400 | 0.442 | 0.495 | 0.703 | 268 ms | $0.0002 |
| hybrid + `rerank-2.5` | **0.909** | 0.564 | 0.606 | 0.554 | 0.829 | 394 ms | $0.042 |
| hybrid + `rerank-3` | **0.909** | **0.576** | **0.615** | 0.553 | **0.862** | 460 ms | not known |

Embedding all 350 items once is roughly 6K tokens by a 4-characters-per-token estimate, a fraction of a cent. (I didn't capture the billed count: the first run hit the rate limit partway, and every later run read the cache.) They're cached in `.cache/embeddings/`, so later runs bill 0 tokens for the index.

## Why the gate failed

I read every wrong item in hybrid + rerank's top 5. Four causes, roughly in order of size:

1. **The answer key isn't a retrieval key.** It was written for synthesis: which items prove a problem. Retrieval asks a wider question: which items are about this topic. "Can a parent book a visit for their child?" returns `D09-P013`: "A parent can book a visit for a child and the clinic schedule shows the child's name." That's a perfect answer, and it counts as wrong. The same goes for most of the family-accounts requirements doc (`D09-P006`, `D09-P007`, `D09-P011`).
2. **Interviewer questions.** The key lists only answer turns (even numbers). Interviewer turns like "What about changing an appointment?" match the question's topic closely, and they take top-5 slots without being evidence.
3. **Short turns with no context.** "No.", "It's her." and "When the app fails me, yes." are speaker turns cut away from the question they answer. Their embeddings mean little, and some still rank high.
4. **A ceiling.** P7, P9 and P11 have 3, 4 and 2 relevant items. A perfect retriever scores 0.891 precision@5 here, so 0.85 needed near-perfection. Capped precision@5 (divide by min(5, relevant)) removes that, and hybrid + rerank still reaches only 0.606, so causes 1 to 3 are real.

Some misses are plain failures: P7 and P11 questions about the front desk drift to "the front desk keeps a paper notebook" (that's the waitlist problem, P10).

## Other findings

- **Hybrid scored below vector alone.** Keyword search is weak on natural questions (hit@5 0.667), and RRF gives its list equal weight, so it pulls good vector results down. The reranker fixes the order, which is why hybrid + rerank still wins. I kept keyword search in because it's the only mode that finds exact codes (`T-0042`, `WELCOME10`), and these questions don't test that. A weighted RRF is a cheap thing to try.
- **No clean cut-off for "no answer".** With `rerank-2.5`, the five no-answer questions score 0.48 to 0.63. Answerable questions have a median top score of 0.71, but 4 of 33 score below 0.63. A cut-off at 0.63 rejects every no-answer question and loses 4 real ones. With `rerank-3`, a cut-off at 0.59 keeps 30 of 33. Treat a low top score as a "weak match" warning in the UI, not a hard filter. My starting point is 0.6 on the reranker score.
- **Voyage's free tier** (no payment method) allows 3 requests and 10K tokens a minute. `embed.py` batches by an estimated token count and waits 21 seconds on a rate-limit error. The eval takes about 13 minutes because of this, not because search is slow.

## Alternatives considered

- **Vector only.** Simplest, and best recall@20. I passed on it because hit@5 and MRR are lower, and it can't find exact IDs.
- **A vector database** (pgvector, Chroma). Not needed at this size: numpy compares a query with 350 vectors in under a millisecond. Revisit at hundreds of thousands of items.
- **Lowering the gate to pass.** No. The gate stays at 0.85 and this ADR records a fail.

## Consequences and next steps

Session 16 can wire in hybrid + rerank. Results will be useful (hit@5 0.909: 30 of 33 questions get a relevant item in the top 5), but they're noisier than the gate wanted. Before trusting precision numbers:

1. **Label `retrieval_v2` per question.** Read each question's top 20 across all modes and mark every relevant item, not just the answer key's.
2. **Contextual chunks.** Embed each answer turn together with the interviewer question before it, and keep interviewer turns out of the index (or let them stay only as context).
3. Then re-run, and decide whether the gate should be on capped precision@5.
