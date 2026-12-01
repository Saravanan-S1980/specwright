# retrieval_v1

Questions for the retrieval eval (`evals/run_retrieval_evals.py`), built on `clinic_mixed_v1.1`. The evidence is that dataset's 350 items, ingested the same way.

- 33 answerable questions: 3 per planted problem (P1 to P11). Each question's relevant IDs are that problem's `evidence_ids` from the answer key.
- 5 no-answer questions (`NA-Q1` to `NA-Q5`). Nothing in the data talks about these topics, so a good system returns low scores. They set the score cut-off for "no good match".

The questions were written from the problem titles before the retrieval code existed, in the words a PM would use. Some of them use words the evidence doesn't (for example "elderly" or "dependants"), so keyword search can't win every question by matching terms.

Known limit: the relevant IDs are a problem's whole evidence set. A narrow question ("how long do refunds take?") counts any P8 item as relevant, even one about double charges. That makes precision a little generous.

## Pooled labels (Session 15b)

The answer-key labels above made correct results look wrong, so there's a second label set.

- `qrels.json`: for each question, the top 10 results from every configuration we measure (keyword, vector, hybrid, hybrid + `rerank-2.5`, hybrid + `rerank-3`, each with `plain` and `qa` chunking), de-duplicated and judged by the main model with `backend/app/prompts/relevance_judge_v1.md`. Each (question, item) pair has a label (0 not relevant, 1 partly, 2 clearly) and a one-line reason. Only 2 counts as relevant for precision@5. The judge saw items sorted by ID, never which mode returned them or at what rank. Built by `evals/label_relevance.py`.
- `audit.md`: 30 judgments drawn at random (seed 1515) for a human to check. Fill in the last column, then run `python evals/audit_agreement.py`.

**Status: audited** (2026-12-01). Agreement with the owner on "is it a 2?" was 90%, Cohen's kappa 0.706, recorded under `audit` in `qrels.json`. If any question is re-judged, `label_relevance.py` sets the status back to `pending_human_audit`.

Never compare numbers across the two label sets. They measure against different answers.
