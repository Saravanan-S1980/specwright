# Retrieval eval: retrieval_v1 on clinic_mixed_v1.1

Embedding `voyage-4-lite`, reranker `rerank-3`. 33 answerable questions, 5 with no answer.
Index build: 350 items in 0.07s, 0 tokens billed this run (0 means every vector came from the cache).

precision@5 can't reach 1.0 here: P7, P9 and P11 have fewer than 5 relevant items, so a perfect retriever scores 0.891. Capped precision@5 divides by min(5, relevant) instead, so perfect is 1.0.

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR | Latency median (p95) | Cost per 1,000 queries |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.667 | 0.242 | 0.267 | 0.283 | 0.459 | 0.2 ms (0.3 ms) | $0.0000 |
| vector | 0.879 | 0.527 | 0.554 | 0.584 | 0.726 | 322.7 ms (322.8 ms) | $0.0002 |
| hybrid | 0.848 | 0.400 | 0.442 | 0.495 | 0.703 | 323.1 ms (323.2 ms) | $0.0002 |
| hybrid_rerank | 0.909 | 0.576 | 0.615 | 0.553 | 0.862 | 460.3 ms (925.5 ms) | $0.0002 |

**Gate:** hybrid_rerank precision@5 = 0.576, target 0.85: FAIL

## Top score: answerable vs no-answer questions

| Mode | Answerable min | Answerable median | No-answer scores | Answerable above the best no-answer score |
| --- | --- | --- | --- | --- |
| keyword | 4.7829 | 6.9848 | NA-Q1 6.8531, NA-Q2 None, NA-Q3 5.6149, NA-Q4 5.1365, NA-Q5 5.8677 | 17 of 33 (cut-off 6.8531) |
| vector | 0.3697 | 0.5588 | NA-Q1 0.496, NA-Q2 0.36, NA-Q3 0.4898, NA-Q4 0.4366, NA-Q5 0.4537 | 30 of 33 (cut-off 0.496) |
| hybrid | 0.0288 | 0.032 | NA-Q1 0.0315, NA-Q2 0.0164, NA-Q3 0.032, NA-Q4 0.0323, NA-Q5 0.0302 | 8 of 33 (cut-off 0.0323) |
| hybrid_rerank | 0.4495 | 0.7281 | NA-Q1 0.5895, NA-Q2 0.5512, NA-Q3 0.4892, NA-Q4 0.5592, NA-Q5 0.5159 | 30 of 33 (cut-off 0.5895) |

## Weakest questions (hybrid_rerank, precision@5 below 0.6)

- P1-Q1 "Why do patients miss appointments?": p@5 0.4, top 5 ['T-015', 'M04-T030', 'M04-T010', 'M07-T035', 'M01-T014']
- P3-Q2 "What problems do people have managing care for relatives?": p@5 0.2, top 5 ['M03-T011', 'M03-T018', 'M07-T034', 'T-040', 'M01-T014']
- P3-Q3 "Do we support family accounts or dependants?": p@5 0.0, top 5 ['M01-T032', 'M07-T011', 'D09-P011', 'M07-T001', 'M01-T030']
- P6-Q3 "Is the app accessible for people with poor eyesight?": p@5 0.2, top 5 ['M02-T008', 'M03-T034', 'M01-T004', 'M04-T034', 'D10-P007']
- P7-Q1 "What do receptionists type by hand?": p@5 0.2, top 5 ['D10-P008', 'M07-T019', 'D10-P006', 'M04-T036', 'M04-T034']
- P7-Q2 "Where does the front desk enter the same data twice?": p@5 0.0, top 5 ['M07-T038', 'D09-P003', 'M04-T008', 'M02-T012', 'M07-T039']
- P7-Q3 "How is insurance information captured at check-in?": p@5 0.4, top 5 ['D10-P009', 'M07-T019', 'D10-P008', 'M03-T007', 'D10-P005']
- P9-Q2 "How do people search for a doctor near them?": p@5 0.4, top 5 ['I06', 'M03-T038', 'M01-T020', 'T-029', 'M03-T037']
- P9-Q3 "What do users want from the find-a-doctor screen?": p@5 0.2, top 5 ['M04-T038', 'M01-T020', 'I06', 'M01-T040', 'M02-T034']
- P11-Q1 "How does the front desk know today's schedule?": p@5 0.0, top 5 ['D10-P006', 'M07-T019', 'D10-P002', 'M08-T034', 'M04-T036']
- P11-Q2 "Why do receptionists rely on paper printouts?": p@5 0.2, top 5 ['D10-P003', 'M04-T034', 'M07-T019', 'M04-T016', 'D10-P007']
- P11-Q3 "Does the admin tool show appointments in real time?": p@5 0.2, top 5 ['D10-P003', 'D10-P002', 'M03-T026', 'M08-T005', 'M08-T016']
