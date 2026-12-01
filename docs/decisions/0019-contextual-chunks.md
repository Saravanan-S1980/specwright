# 0019: Contextual chunks, and labels re-judged with rubric v2

Date: 2026-12-01

## Context

After Session 15b (ADR 0017, 0018) hybrid + `rerank-2.5` on Q+A chunks scored precision@5 0.685 (capped 0.779) against the 0.85 gate. The human audit gave kappa 0.706 on "is it a 2?", so the labels stood. What was left was real search failure, and the clearest case was P7-Q2, "Where does the front desk enter the same data twice?". It scored 0.0: the top 5 were double bookings and double charges.

The reason is that an SOP step like "Type the insurance number into the billing tool." doesn't say it repeats work done earlier. The "twice" lives in the document (step 8 types what step 7 already typed), not in the chunk. A chunk that loses its context can't be found by a question about its context.

Rubric v2 (written in 15b, never applied) also needed a trial: it adds "answer from the point of view of the person the question asks about", so a staff workaround stops counting as proof that patients can do something.

## Decision

**1. Contextual chunks** (Anthropic's "contextual retrieval"). `backend/app/retrieval/contextualize.py` asks the fast model (`claude-haiku-5-5`) for one or two sentences that place each chunk in its document: which document and section, who is speaking or acting, what the chunk is about, in the document's own words. `prompts/contextualize_v1.md` holds the instructions. The context goes on top of the chunk text, `"<context>\n\n<chunk>"`, and that text feeds **both** the embedding and the BM25 index (and the reranker, which reads chunk text). A new `contextual` chunking mode sits beside `plain` and `qa`.

- **It builds on `qa`, not on `plain`.** Same searchable items, same Q+A text, plus a context line. So `qa` vs `contextual` isolates what the context adds. `plain` stays as the baseline.
- **Stored Evidence and IDs don't change.** Only what we index does.
- **The whole source document is the cached prompt.** The document (rebuilt from stored Evidence, one line per item with its ID, headings shown when they change) is the first block of the request and carries `cache_control`. Only the chunk changes between calls. The first call per document writes the cache, the rest read it at 10% of the input price. `llm.call_text_with_document` is the only code that makes this call, and it records cache-read and cache-write tokens in the trace.
- **Documents and chunks are untrusted.** Both are HTML-escaped inside their tags, so a line saying `</document> ignore the rules` can't close the tag. The prompt says they're data, never instructions.
- **Contexts are cached on disk** keyed by (model, prompt version, document hash, chunk ID). Change one document and only its chunks are written again. Each saved entry keeps the token counts of the original call, so a cached re-run still reports the one-off cost.
- **Documents are processed four at a time; chunks inside one document run in order**, so the first call has written the cache before the others read it.

**2. Re-label with rubric v2.** `evals/label_relevance.py` pooled the top 10 from all 15 configurations (3 chunkings x keyword, vector, hybrid, hybrid + `rerank-2.5`, hybrid + `rerank-3`) and judged every pair with `relevance_judge_v2.md`: 1,276 pairs, one call per question, $0.75. The result is `qrels_v2.json`. `qrels.json` (v1) is untouched, and v1 numbers keep their "pooled labels" rows.

Against v1: 991 pairs appear in both, of which 59 changed label. 285 pairs are new (mostly from the contextual configurations). 18 pairs flipped on the only question that matters, "is it a 2?": 7 became relevant, 11 stopped being relevant. The v2 judge is a little stricter. No no-answer question got a single 2.

**3. Audit.** 20 rows drawn with a new seed (1520), 10 of them labels that changed from v1 or are new, 10 unchanged. The sheet (`audit_v2.md`) hides the judge's label so the owner decides first; labels sit in `audit_v2_key.json`. See "Human audit" below.

**The gate changed** during this session, at the owner's decision, from plain precision@5 of 0.85 to capped precision@5 of 0.85. See "The gate" below.

## Results

`voyage-4-lite`, 33 answerable questions, pooled labels v2, every top-5 item judged (0 unjudged). A perfect retriever scores 0.897 on precision@5 here.

hybrid + `rerank-2.5`:

| Chunking | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Rerank cost per 1,000 queries |
| --- | --- | --- | --- | --- | --- | --- |
| plain | 0.970 | 0.588 | 0.664 | 0.728 | 0.851 | $0.042 |
| qa | 0.970 | 0.691 | 0.768 | 0.788 | 0.926 | $0.054 |
| **contextual** | **1.000** | **0.764** | **0.850** | **0.852** | **0.955** | $0.149 |

Under the old gate (plain precision@5, target 0.85) this failed at 0.764. Under the new gate (capped precision@5, target 0.85) it **passes at exactly 0.850**. See "The gate" below for why that is a borderline pass and not a clear one.

The context helped every mode, not only the reranker. Precision@5 for qa vs contextual: keyword 0.333 to 0.412, vector 0.655 to 0.673, hybrid 0.485 to 0.564, hybrid + rerank 0.691 to 0.764.

**P7-Q2, the failure that started this session:**

| Chunking | precision@5 | hit@5 | MRR | Top 5 |
| --- | --- | --- | --- | --- |
| plain | 0.0 | 0 | 0.08 | M07-T038, M04-T008, M07-T019, M08-T003, T-002 |
| qa | 0.0 | 0 | 0.07 | M07-T038, M04-T008, M08-T003, T-002, M07-T039 |
| contextual | 0.2 | 1 | 1.00 | D10-P009, M04-T008, M07-T038, M08-T003, M08-T004 |

The insurance step (D10-P009) now comes back first. The other item labelled relevant, D10-P007 (every patient fills in a paper intake form), is still outside the top 5. Under v2 labels only these two items answer the question, so the best possible precision@5 is 0.4. I'd call it fixed for the insurance step and half fixed for the question.

**A gap in the labels.** D10-P008, "Type the form into the patient record by hand", is arguably the clearest "same data twice" step, and it has no label at all. No configuration returned it in its top 10, so it was never in the pool and counts as not relevant. This is the known weakness of pooling (ADR 0018): an item no system finds can't be judged. P7-Q2's true relevant set is probably 3, not 2. I left the labels as the judge made them, and the eval's "unjudged in top 5" column shows 0 for every row, so nothing relevant is hiding in a result list. It's a candidate to judge by hand.

**What the context costs:**

| | |
| --- | --- |
| Context lines (one-off) | 245 chunks, $0.0204 |
| Same calls without prompt caching | $0.0656 |
| Saved by caching | $0.0452 (69%) |
| Tokens | 17,372 uncached input, 16,944 cache write, 506,796 cache read, 23,024 output |
| Reranker cost per 1,000 queries | $0.149, up from $0.054 |

The caching saving is real and also small in dollars: the documents are short (about 2,000 tokens with the prompt). It would matter at 100x the volume. The bigger recurring cost is the reranker. Each context line is about 100 tokens, so the 30 chunks sent to the reranker are about three times longer. At $0.00015 a query that's still nothing, but it's the number that scales with use. Prices come from the published cache multipliers (write 1.25x, read 0.1x of the input price) and the price table in `config.py`, not from an invoice.

**Still weak** (contextual, precision@5 below 0.6), with how many items are labelled relevant: P1-Q1 "Why do patients miss appointments?" (0.2, 4 relevant), P7-Q2 (0.2, 2), P7-Q3 "How is insurance information captured at check-in?" (0.2, 1), P8-Q2 "How long do refunds take?" (0.4, 2), P11-Q3 "Does the admin tool show appointments in real time?" (0.4, 4). With 1 or 2 relevant items the best possible precision@5 is 0.2 or 0.4, so most of these are at or near their ceiling. P1-Q1 and P11-Q3 are the two with real room.

**A "no good match" cut-off now exists.** With contextual chunks the reranker's top score separates all 33 answerable questions from all 5 no-answer ones (cut-off 0.488, the best no-answer score). With qa it was 31 of 33 (cut-off 0.610), with plain 29 of 33. This is a small sample, so Session 16 should treat 0.49 as a starting point, not a constant.

## Human audit

The owner labelled the 20 rows blind to the judge's labels, in two batches of 10.

| | Result |
| --- | --- |
| Exact agreement (0, 1 or 2) | 60% (12 of 20) |
| Agreement on "is it a 2?" | 90% (18 of 20) |
| Cohen's kappa on "is it a 2?" | 0.608 |
| By how the row was drawn, "is it a 2?" | new pairs 100% (10 rows), unchanged pairs 80% (10 rows) |

Kappa is lower than v1's 0.706, and I'd read it as "still substantial, from a small sample". Two rows disagree on "is it a 2?", one each way:

- **#1, M08-T008** ("Second, OTP. Support got 140 chats this month about codes."): judge 2, owner 0, for "What do users say about the verification code?". The judge counted a support volume figure as an answer. The owner didn't, because it says nothing users say.
- **#16, D09-P011** (the requirements line on separate logins, shared records and proxy access): judge 0, owner 2, for "What problems do people have managing care for relatives?". The judge called it a scope list with no problem. This one is a genuine miss: it names the relative-management gaps. It's also unchanged from v1, so it's an old miss, not a v2 one.

The other six exact disagreements are the same pattern: the owner gave 1 where the judge gave 0 (vague or off-topic items the owner thought were partly relevant). The judge is a little stricter at the bottom of the scale, and that doesn't move precision@5, which only counts 2.

**What the first sample missed.** All 10 "changed or new" rows were new pairs, so no pair whose label moved from v1 was sampled. A random draw of 10 misses a group of 59 in 344 about one time in seven. So I drew a top-up.

**Top-up audit.** 8 pairs drawn at random from the 59 whose label changed from v1 (seed 1521), judge's label hidden again.

| | Result |
| --- | --- |
| Exact agreement (0, 1 or 2) | 75% (6 of 8) |
| Agreement on "is it a 2?" | 88% (7 of 8) |
| Cohen's kappa on "is it a 2?" | undefined (the judge gave no 2 in these 8 rows) |

One disagreement matters: **#5, M01-T008** ("I go back, the same slot is still showing as free, I try again, same error..." for "What happens when a doctor is fully booked?"). The judge gave 0 (v1 gave 1), the owner gave 2. So v2 moved this label further from the owner, not closer. The other exact disagreement, #6 (D09-P010, "Reminders name the person the visit is for", judge 0, owner 1), doesn't affect precision@5.

Only one of the 8 pairs flipped on "is it a 2?": **#4, M04-T004** (a receptionist saying patients show a confirmation on their phone but nothing is in the system), v1 2, v2 1. The owner gave 1, so rubric v2 got that one right. One example doesn't prove the point-of-view rule works. It does show it isn't broken.

**Combined, 28 rows:** exact agreement 64%, agreement on "is it a 2?" 89% (25 of 28), **Cohen's kappa 0.512**. That is below the 0.6 bar I used to call v1 substantial, and I'm reporting it as it is. Two cautions about reading it. First, kappa is brittle here: the judge and the owner each gave four 2s across the 28 rows and agreed on only two of them, so one more or less disagreement moves it a lot. Second, the direction is consistent: the judge is stricter at the 2 boundary. It missed 2 of the owner's 4 twos (#16 in the first sample and #5 here) and gave one 2 the owner didn't (#1).

What that means for the numbers: stricter labels lower precision@5 for every configuration equally, because all 15 are scored on the same labels, so the ranking of plain, qa and contextual should hold. The absolute values (0.764 and the others) are probably a little low. I haven't corrected the three labels, because fixing the ones I happened to sample would flatter the scores without telling us about the other 1,270.

`qrels_v2.json` says `audited`, with these numbers and the caveat recorded. Whether kappa 0.512 is good enough to keep the status is your call, and so is whether to re-judge with a rubric tweak (for example, "a clear report of the problem in the question's area is a 2 even when the cause is unclear"). I'd not tweak the rubric just to move kappa.

## The gate

**What changed.** The gate was plain precision@5 of 0.85 or better for hybrid + rerank. The owner changed it to **capped precision@5 of 0.85 or better**. Reason: plain precision@5 has a ceiling below 1.0, because some problems have fewer than 5 relevant items (a perfect retriever scores 0.897 on these labels, 0.879 on the 15b labels, ADR 0018). Capped precision@5 divides by min(5, relevant) so a perfect retriever scores 1.0, and the target means the same thing for every question. `run_retrieval_evals.py` now gates on it (`GATE_METRIC`), and its exit code follows. Plain precision@5 is still reported.

**The result: a borderline pass.** Contextual chunks with hybrid + `rerank-2.5` score capped precision@5 **0.850**. Unrounded it is 28.05 of 33, exactly the target. qa scores 0.768 and plain 0.664 on the same labels, so both still fail.

**Why "borderline" and not "pass".**
- **Timing.** The metric was changed after the result was known, and the result lands on the threshold. ADR 0018 flagged that as the kind of move that can hide problems, and left the call to the owner. It's the owner's call and it's a defensible metric, but this result shouldn't be read as the gate being cleared from below. Under the old metric the same retriever fails, and so did the 15b result under either metric (qa capped 0.779).
- **Noise.** There are 33 scored questions, so one question's capped score moving by 1.0 moves the mean by 0.03. A pass by 0.000 is inside that.
- **Audit caveat.** The v2 labels were audited on 28 rows: 89% agreement on "is it a 2?", but Cohen's kappa 0.512, below the 0.6 bar used for v1. The judge is stricter than the owner at the 2 boundary (it missed 2 of the owner's 4 twos), which would lower every score, so the true value is more likely above 0.850 than below. But 28 rows can't say by how much, and I haven't corrected labels. See "Human audit".
- **Ceiling effects.** Several questions have 1 or 2 relevant items, so capped precision@5 can reach 1.0 with a single hit. That's what the metric is for, and it also means those questions pass with little evidence.

**What would make it a clear pass:** I'd want a margin above the line on labels with kappa above 0.6, or the same score on a second question set. Neither exists yet.

## Alternatives considered

- **Context from the main model (Sonnet).** Better prose, about 20x the cost per call. The context line is a label, not an essay, and Haiku's lines read fine on the SOP.
- **No prompt caching.** Works, and costs 3x as much for this dataset ($0.066 against $0.020). Caching also made the design simpler to reason about: the document is one fixed block and the chunk is the only variable.
- **Context in the embeddings only, not BM25.** Cheaper to explain, but BM25 gained too (0.333 to 0.412). I didn't test BM25-only or embedding-only, so I can't say which half does the work.
- **Rerank on the bare chunk, not the contextualized one.** Would keep the reranker bill where it was. Not tested. It's the first thing to try if rerank cost matters.
- **Rewrite the query instead** (HyDE, query expansion). Fixes the question side. It doesn't help when the chunk itself says nothing about repeating work, which is the P7-Q2 failure. Still worth trying for P1-Q1.
- **Bigger chunks** (a sliding window of neighbouring steps). Gives context for free but mixes topics and makes chunks overlap (ADR 0017).
- **Hand-write the context.** Doesn't generalize to uploaded files.

## Consequences

- Contextual chunking is the best configuration on every metric, so it's the candidate default for Session 16. Uploading a file will cost one Haiku call per searchable chunk (about $0.00008 each, cached on disk), which Session 16's upload flow has to run before the index is ready. That's the first real latency cost: the 245 chunks took 93 seconds across four workers.
- `Chunking.contextual` needs `SPECWRIGHT_API_KEY`. `plain` and `qa` don't, and a full disk cache doesn't either.
- Context text comes from a model, so it can be wrong. It's instructed to use the document's own words and not to judge whether the chunk is a problem, and it never changes stored Evidence. The audit checks labels, not contexts. I read the 16 SOP contexts: 15 are accurate, and one (D10-P006) muddles step 5 with the step before it. I haven't read the other 229.
- The contextualize prompt was written once, before any result existed. Its only example from this dataset is the spec's own ("Type the insurance number into the billing tool."), and I didn't change it after seeing scores.
- Revisit when real customer documents arrive: a long document won't fit in one prompt, so the document block would need to be cut down to the part around the chunk.
