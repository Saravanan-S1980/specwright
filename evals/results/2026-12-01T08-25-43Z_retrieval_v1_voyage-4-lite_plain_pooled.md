# Retrieval eval: retrieval_v1 on clinic_mixed_v1.1

Embedding `voyage-4-lite`, rerankers `rerank-2.5`, `rerank-3`. Chunking `plain`, pooled labels (judge label 2 = relevant, see qrels.json).
33 answerable questions scored, 5 with no answer.
Index build: 350 items, 350 searchable, in 0.08s, 0 tokens billed this run (0 means every vector came from the cache).

A perfect retriever scores 0.879 on precision@5 with these labels (some questions have fewer than 5 relevant items). Capped precision@5 divides by min(5, relevant) instead, so perfect is 1.0.

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries | Unjudged in top 5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.697 | 0.248 | 0.294 | 0.447 | 0.464 | 0.3 ms (0.4 ms) | $0.0000 | 0 |
| vector | 0.909 | 0.521 | 0.601 | 0.817 | 0.738 | 294.8 ms (295.0 ms) | $0.0002 | 0 |
| hybrid | 0.879 | 0.388 | 0.442 | 0.747 | 0.726 | 295.2 ms (295.6 ms) | $0.0002 | 0 |
| hybrid_rerank:rerank-2.5 | 0.970 | 0.582 | 0.675 | 0.833 | 0.844 | 399.9 ms (436.0 ms) | $0.0424 | 0 |
| hybrid_rerank:rerank-3 | 0.939 | 0.600 | 0.690 | 0.824 | 0.917 | 403.5 ms (443.7 ms) | $0.0002 | 0 |

**Gate:** hybrid_rerank:rerank-2.5 precision@5 = 0.582, target 0.85: FAIL

## Top score: answerable vs no-answer questions

| Mode | Answerable min | Answerable median | No-answer scores | Answerable above the best no-answer score |
| --- | --- | --- | --- | --- |
| keyword | 4.7829 | 6.9848 | NA-Q1 6.8531, NA-Q2 None, NA-Q3 5.6149, NA-Q4 5.1365, NA-Q5 5.8677 | 17 of 33 (cut-off 6.8531) |
| vector | 0.3686 | 0.5583 | NA-Q1 0.4967, NA-Q2 0.3602, NA-Q3 0.4896, NA-Q4 0.4364, NA-Q5 0.4516 | 30 of 33 (cut-off 0.4967) |
| hybrid | 0.0288 | 0.032 | NA-Q1 0.0315, NA-Q2 0.0164, NA-Q3 0.032, NA-Q4 0.0323, NA-Q5 0.0302 | 8 of 33 (cut-off 0.0323) |
| hybrid_rerank:rerank-2.5 | 0.4448 | 0.7143 | NA-Q1 0.5782, NA-Q2 0.63, NA-Q3 0.6082, NA-Q4 0.567, NA-Q5 0.484 | 29 of 33 (cut-off 0.63) |
| hybrid_rerank:rerank-3 | 0.4487 | 0.7281 | NA-Q1 0.5886, NA-Q2 0.5511, NA-Q3 0.4889, NA-Q4 0.5578, NA-Q5 0.5165 | 30 of 33 (cut-off 0.5886) |

## Weakest questions (hybrid_rerank:rerank-2.5, precision@5 below 0.6)

- P1-Q1 "Why do patients miss appointments?": p@5 0.4, top 5 ['M04-T030', 'T-015', 'M08-T026', 'M07-T035', 'M08-T002']
- P3-Q2 "What problems do people have managing care for relatives?": p@5 0.4, top 5 ['M03-T011', 'M03-T014', 'D09-P006', 'M08-T030', 'M01-T014']
- P3-Q3 "Do we support family accounts or dependants?": p@5 0.2, top 5 ['M01-T032', 'D09-P011', 'M07-T011', 'D09-P007', 'D09-P006']
- P6-Q3 "Is the app accessible for people with poor eyesight?": p@5 0.2, top 5 ['M02-T008', 'M03-T034', 'M01-T004', 'M04-T034', 'M02-T028']
- P7-Q2 "Where does the front desk enter the same data twice?": p@5 0.0, top 5 ['M07-T038', 'M04-T008', 'M07-T019', 'M08-T003', 'T-002']
- P7-Q3 "How is insurance information captured at check-in?": p@5 0.2, top 5 ['D10-P009', 'M07-T019', 'D10-P008', 'D09-P009', 'M07-T016']
- P8-Q2 "How long do refunds take?": p@5 0.4, top 5 ['T-058', 'M03-T021', 'T-012', 'M07-T004', 'T-028']
- P9-Q2 "How do people search for a doctor near them?": p@5 0.2, top 5 ['I06', 'M01-T033', 'M01-T004', 'M01-T020', 'M03-T037']
- P11-Q1 "How does the front desk know today's schedule?": p@5 0.4, top 5 ['M07-T019', 'D10-P002', 'M08-T034', 'D10-P006', 'M04-T036']
- P11-Q3 "Does the admin tool show appointments in real time?": p@5 0.2, top 5 ['M03-T026', 'D10-P003', 'D10-P002', 'M08-T005', 'M01-T006']
