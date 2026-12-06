# expense_mixed_v1

A synthetic second domain for Specwright's evals. **Ledgerly** is a made-up B2B expense-approval app. Employees file claims with receipts, approvers approve them, and a finance admin reviews and pays. No real company, person or number appears here.

It has the same shape as `clinic_mixed_v1.1`, so scores on the two datasets can sit side by side:

| Files | Count |
| --- | --- |
| Tickets (one CSV) | 60 |
| Interviews (two employees, an approver, a finance admin) | 4 |
| Meetings (product sync, support escalation review) | 2 |
| SOP (finance weekly processing and Friday close) | 1 |
| Requirements doc (delegated approval) | 1 |
| Ideas | 2 |
| **Evidence items** | **298** |

`planted_problems.json` holds 10 planted problems and 2 red herrings:

| ID | Problem | Kind | Source types |
| --- | --- | --- | --- |
| P1 | Approvals stall: one email, no reminder or escalation | voiced | interview, ticket, transcript, SOP |
| P2 | Receipt photos fail to upload | voiced | interview, ticket, transcript |
| P3 | No delegate when the approver is away | voiced | interview, requirement, SOP, ticket, transcript |
| P4 | Foreign currency converts at the submission-date rate | voiced | interview, SOP, ticket, transcript |
| P5 | Cost center is free text, finance recodes by hand | latent | interview, requirement, SOP |
| P6 | App logs users out and loses the draft | voiced | interview only |
| P7 | Finance re-keys approved claims into accounting every Friday | latent | SOP only |
| P8 | Reimbursements paid to an old or closed bank account | voiced | ticket only |
| P9 | No policy-limit warning before submitting | voiced | idea, ticket |
| P10 | One receipt can't be split across projects | voiced | idea, interview, ticket, transcript |

Red herrings are each loud in one meeting and supported nowhere else: RH1 (one customer's VP wants approvals by WhatsApp voice note, product sync only) and RH2 (one finance controller wants a printable monthly PDF ledger book, escalation review only).

## Rebuilding

`python evals/datasets/expense_mixed_v1/generate.py` strips the hidden `{P1}` tags from `content_*.py`, writes `files/`, parses them with the real router and rebuilds the key, so the evidence IDs in the key can't drift from what the pipeline produces. The same pattern as `clinic_mixed_v1`.

## One-line description for judges

`manifest.json` has a `description` field. Eval judges read it, so their prompts name no product (ADR 0035).

## Scores

See the README table in the repo root and ADR 0035.
