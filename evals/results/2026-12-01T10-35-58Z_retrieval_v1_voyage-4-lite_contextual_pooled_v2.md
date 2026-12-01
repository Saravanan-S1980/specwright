# Retrieval eval: retrieval_v1 on clinic_mixed_v1.1

Embedding `voyage-4-lite`, rerankers `rerank-2.5`. Chunking `contextual`, pooled labels v2 (judge label 2 = relevant, rubric v2, see qrels_v2.json).
33 answerable questions scored, 5 with no answer.
Index build: 350 items, 245 searchable, in 0.1s, 0 tokens billed this run (0 means every vector came from the cache).
Context lines (`claude-haiku-5-5`): 245 chunks, 0 written this run, 245 read from the disk cache. One-off cost $0.0204 ($0.0656 without prompt caching, saving $0.0452). Tokens: 17372 uncached input, 16944 cache write, 506796 cache read, 23024 output.

A perfect retriever scores 0.897 on precision@5 with these labels (some questions have fewer than 5 relevant items). Capped precision@5 divides by min(5, relevant) instead, so perfect is 1.0.

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries | Unjudged in top 5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.788 | 0.412 | 0.463 | 0.535 | 0.620 | 0.4 ms (0.6 ms) | $0.0000 | 0 |
| vector | 0.939 | 0.673 | 0.739 | 0.874 | 0.897 | 222.3 ms (222.4 ms) | $0.0002 | 0 |
| hybrid | 0.879 | 0.564 | 0.613 | 0.760 | 0.826 | 222.8 ms (223.0 ms) | $0.0002 | 0 |
| hybrid_rerank:rerank-2.5 | 1.000 | 0.764 | 0.850 | 0.852 | 0.955 | 340.3 ms (410.8 ms) | $0.1491 | 0 |

**Gate:** hybrid_rerank:rerank-2.5 capped_precision@5 = 0.850, target 0.85: PASS

## Top score: answerable vs no-answer questions

| Mode | Answerable min | Answerable median | No-answer scores | Answerable above the best no-answer score |
| --- | --- | --- | --- | --- |
| keyword | 3.8144 | 8.5146 | NA-Q1 8.8971, NA-Q2 4.5767, NA-Q3 5.7427, NA-Q4 3.834, NA-Q5 6.782 | 16 of 33 (cut-off 8.8971) |
| vector | 0.3768 | 0.5405 | NA-Q1 0.4716, NA-Q2 0.3132, NA-Q3 0.4257, NA-Q4 0.3694, NA-Q5 0.4062 | 29 of 33 (cut-off 0.4716) |
| hybrid | 0.0279 | 0.0323 | NA-Q1 0.0302, NA-Q2 0.032, NA-Q3 0.0273, NA-Q4 0.0312, NA-Q5 0.0253 | 19 of 33 (cut-off 0.032) |
| hybrid_rerank:rerank-2.5 | 0.5381 | 0.7909 | NA-Q1 0.488, NA-Q2 0.3742, NA-Q3 0.38, NA-Q4 0.3509, NA-Q5 0.409 | 33 of 33 (cut-off 0.488) |

## Questions reported on their own

| Question | Mode | precision@5 | hit@5 | MRR | Top 5 |
| --- | --- | --- | --- | --- | --- |
| P7-Q2 "Where does the front desk enter the same data twice?" | keyword | 0.0 | 0 | 0.08 | T-002, M04-T008, T-021, M08-T003, T-036 |
| P7-Q2 "Where does the front desk enter the same data twice?" | vector | 0.0 | 0 | 0.10 | M08-T003, M04-T008, M07-T040, M08-T005, M07-T039 |
| P7-Q2 "Where does the front desk enter the same data twice?" | hybrid | 0.0 | 0 | 0.17 | M04-T008, M08-T003, M08-T005, M07-T038, T-002 |
| P7-Q2 "Where does the front desk enter the same data twice?" | hybrid_rerank:rerank-2.5 | 0.2 | 1 | 1.00 | D10-P009, M04-T008, M07-T038, M08-T003, M08-T004 |

## Weakest questions (hybrid_rerank:rerank-2.5, precision@5 below 0.6)

- P1-Q1 "Why do patients miss appointments?": p@5 0.2, top 5 ['M04-T030', 'M04-T032', 'M04-T010', 'M04-T008', 'M08-T013']
- P7-Q2 "Where does the front desk enter the same data twice?": p@5 0.2, top 5 ['D10-P009', 'M04-T008', 'M07-T038', 'M08-T003', 'M08-T004']
- P7-Q3 "How is insurance information captured at check-in?": p@5 0.2, top 5 ['D10-P009', 'D10-P011', 'D10-P008', 'D10-P007', 'D10-P005']
- P8-Q2 "How long do refunds take?": p@5 0.4, top 5 ['T-058', 'T-012', 'T-037', 'T-028', 'D10-P014']
- P11-Q3 "Does the admin tool show appointments in real time?": p@5 0.4, top 5 ['D10-P003', 'D10-P002', 'M08-T016', 'D10-P006', 'D10-P012']
