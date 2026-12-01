# retrieval_v1

Questions for the retrieval eval (`evals/run_retrieval_evals.py`), built on `clinic_mixed_v1.1`. The evidence is that dataset's 350 items, ingested the same way.

- 33 answerable questions: 3 per planted problem (P1 to P11). Each question's relevant IDs are that problem's `evidence_ids` from the answer key.
- 5 no-answer questions (`NA-Q1` to `NA-Q5`). Nothing in the data talks about these topics, so a good system returns low scores. They set the score cut-off for "no good match".

The questions were written from the problem titles before the retrieval code existed, in the words a PM would use. Some of them use words the evidence doesn't (for example "elderly" or "dependants"), so keyword search can't win every question by matching terms.

Known limit: the relevant IDs are a problem's whole evidence set. A narrow question ("how long do refunds take?") counts any P8 item as relevant, even one about double charges. That makes precision a little generous.
