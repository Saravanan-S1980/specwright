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

## Pooled labels v2 (Session 15c)

A second label set, because the pool had to grow to include the new `contextual` chunking, and because rubric v2 needed its first trial.

- `qrels_v2.json`: the top 10 from all 15 configurations (3 chunkings x keyword, vector, hybrid, hybrid + `rerank-2.5`, hybrid + `rerank-3`), de-duplicated, 1,276 pairs, judged with `backend/app/prompts/relevance_judge_v2.md`. It adds "answer from the point of view of the person the question asks about". 745 pairs are 0, 261 are 1, 270 are 2. `changes_vs_v1` in the file counts what moved: of the 991 pairs v1 also judged, 59 changed label, and 18 flipped on "is it a 2?" (7 became relevant, 11 stopped). `qrels.json` (v1) is unchanged.
- `audit_v2.md`: 20 judgments (seed 1520) for a human to check, 10 of them labels that changed from v1 or are new, 10 unchanged. **The judge's label is not on the sheet**, so you decide first. The labels are in `audit_v2_key.json`; open it after. Score it with `python evals/audit_agreement.py --labels v2`, which also splits agreement by changed, new and unchanged rows. Because half the sample is the harder, changed rows, its kappa isn't comparable with v1's 0.706.

**Status: audited** (2026-12-01), with a weak kappa. Two samples, both blind to the judge's labels: 20 rows (seed 1520, 10 new pairs and 10 unchanged) and a top-up of 8 pairs whose label changed from v1 (seed 1521, `audit_v2_topup.md`). Over the 28 rows, agreement with the owner on "is it a 2?" was 89% (25 of 28) and Cohen's kappa 0.512, below the 0.6 bar used for v1. The judge is stricter at the 2 boundary: it missed 2 of the owner's 4 twos. Numbers are recorded under `audit` in `qrels_v2.json`; see ADR 0019.

Known gap: pooling can only label what some system returned. D10-P008 ("Type the form into the patient record by hand") answers P7-Q2 but never reached a top 10, so it has no label and counts as not relevant.
