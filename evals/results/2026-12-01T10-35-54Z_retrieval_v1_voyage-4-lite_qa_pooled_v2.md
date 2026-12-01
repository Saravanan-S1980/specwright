# Retrieval eval: retrieval_v1 on clinic_mixed_v1.1

Embedding `voyage-4-lite`, rerankers `rerank-2.5`. Chunking `qa`, pooled labels v2 (judge label 2 = relevant, rubric v2, see qrels_v2.json).
33 answerable questions scored, 5 with no answer.
Index build: 350 items, 245 searchable, in 0.04s, 0 tokens billed this run (0 means every vector came from the cache).

A perfect retriever scores 0.897 on precision@5 with these labels (some questions have fewer than 5 relevant items). Capped precision@5 divides by min(5, relevant) instead, so perfect is 1.0.

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries | Unjudged in top 5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.758 | 0.333 | 0.374 | 0.452 | 0.586 | 0.3 ms (0.5 ms) | $0.0000 | 0 |
| vector | 0.939 | 0.655 | 0.721 | 0.804 | 0.901 | 151.8 ms (152.0 ms) | $0.0002 | 0 |
| hybrid | 0.879 | 0.485 | 0.531 | 0.721 | 0.805 | 152.2 ms (152.5 ms) | $0.0002 | 0 |
| hybrid_rerank:rerank-2.5 | 0.970 | 0.691 | 0.768 | 0.788 | 0.926 | 260.6 ms (370.6 ms) | $0.0545 | 0 |

**Gate:** hybrid_rerank:rerank-2.5 capped_precision@5 = 0.768, target 0.85: FAIL

## Top score: answerable vs no-answer questions

| Mode | Answerable min | Answerable median | No-answer scores | Answerable above the best no-answer score |
| --- | --- | --- | --- | --- |
| keyword | 4.2824 | 6.8496 | NA-Q1 5.6441, NA-Q2 None, NA-Q3 3.7909, NA-Q4 5.1359, NA-Q5 5.4691 | 25 of 33 (cut-off 5.6441) |
| vector | 0.3602 | 0.5483 | NA-Q1 0.4976, NA-Q2 0.3602, NA-Q3 0.4692, NA-Q4 0.4352, NA-Q5 0.4045 | 26 of 33 (cut-off 0.4976) |
| hybrid | 0.0289 | 0.0323 | NA-Q1 0.0313, NA-Q2 0.0164, NA-Q3 0.0313, NA-Q4 0.0323, NA-Q5 0.0311 | 13 of 33 (cut-off 0.0323) |
| hybrid_rerank:rerank-2.5 | 0.4238 | 0.7248 | NA-Q1 0.5242, NA-Q2 0.4283, NA-Q3 0.6099, NA-Q4 0.3942, NA-Q5 0.4829 | 31 of 33 (cut-off 0.6099) |

## Questions reported on their own

| Question | Mode | precision@5 | hit@5 | MRR | Top 5 |
| --- | --- | --- | --- | --- | --- |
| P7-Q2 "Where does the front desk enter the same data twice?" | keyword | 0.0 | 0 | 0.00 | T-002, M08-T015, D10-P014, M04-T008, M08-T016 |
| P7-Q2 "Where does the front desk enter the same data twice?" | vector | 0.0 | 0 | 0.08 | M04-T008, M07-T038, M07-T039, M08-T003, M03-T028 |
| P7-Q2 "Where does the front desk enter the same data twice?" | hybrid | 0.0 | 0 | 0.06 | M04-T008, T-002, M08-T015, M08-T016, M07-T038 |
| P7-Q2 "Where does the front desk enter the same data twice?" | hybrid_rerank:rerank-2.5 | 0.0 | 0 | 0.07 | M07-T038, M04-T008, M08-T003, T-002, M07-T039 |

## Weakest questions (hybrid_rerank:rerank-2.5, precision@5 below 0.6)

- P1-Q1 "Why do patients miss appointments?": p@5 0.4, top 5 ['M04-T030', 'T-015', 'M04-T010', 'M07-T035', 'M08-T002']
- P6-Q3 "Is the app accessible for people with poor eyesight?": p@5 0.2, top 5 ['M02-T008', 'M02-T036', 'M03-T034', 'M03-T044', 'M02-T028']
- P7-Q2 "Where does the front desk enter the same data twice?": p@5 0.0, top 5 ['M07-T038', 'M04-T008', 'M08-T003', 'T-002', 'M07-T039']
- P7-Q3 "How is insurance information captured at check-in?": p@5 0.2, top 5 ['D10-P009', 'D10-P008', 'D10-P001', 'D09-P009', 'D10-P007']
- P8-Q2 "How long do refunds take?": p@5 0.4, top 5 ['T-058', 'T-012', 'T-028', 'M07-T004', 'T-037']
- P11-Q3 "Does the admin tool show appointments in real time?": p@5 0.4, top 5 ['D10-P003', 'D10-P002', 'M07-T006', 'D10-P006', 'M08-T016']
