# Eval report: synthesize_v5 on expense_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-12-06T17-51-08Z
- **Found: 10 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 10 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 10
- Noise tickets wrongly cited: 10 of 177 (D10-P008, M02-T004, M04-T016, M07-T002, M07-T003, M07-T013, M07-T025, M07-T026, M08-T002, M08-T006)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 21,828 in, 3,920 out over 1 call(s)
- Cost: $0.0829
- Latency: 25.2s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Approvals stall: approvers get one email and no reminder or escalation | 23 | 1 | 1 | yes | 100% | yes | 100% | 4 of 4 |
| P2 Receipt photos fail to upload or are rejected as unreadable | 22 | 2 | 2 | yes | 96% | yes | 96% | 3 of 3 |
| P3 No delegate: claims freeze when the approver is away | 22 | 3 | 3 | yes | 91% | yes | 91% | 5 of 5 |
| P4 Foreign-currency claims convert at the submission-date rate, not the payment date | 14 | 4 | 5 | yes | 100% | yes | 100% | 4 of 4 |
| P5 Cost center is free text, so finance recodes claims by hand | 4 | 9 | 9 | yes | 100% | yes | 100% | 3 of 3 |
| P6 Mobile app logs users out and loses the draft claim | 6 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Finance re-keys approved claims into the accounting system by hand every Friday | 3 | 10 | 10 | yes | 100% | yes | 100% | 1 of 1 |
| P8 Reimbursements are paid to an old or closed bank account | 8 | 6 | 6 | yes | 100% | yes | 100% | 1 of 1 |
| P9 No warning about the policy limit until after the claim is submitted | 5 | 8 | 8 | yes | 100% | yes | 100% | 3 of 2 |
| P10 One receipt can't be split across projects or cost centers | 14 | 5 | 4 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems that match nothing in the answer key

None.

## Returned problems

1. Submitted claims sit unapproved because approvers get no reminder (26 tickets, high)
   - variant: Employees chase their own manager on chat (5 tickets)
   - variant: Finance and support manually chase approvers (no tool reminder/escalation) (5 tickets)
2. Receipt photo upload fails with unhelpful generic error (22 tickets, high)
   - variant: Large phone photos exceed size cap or compression times out (10 tickets)
   - variant: HEIC iPhone photos not supported (2 tickets)
   - variant: PDF invoices not accepted, only photos (1 tickets)
3. No way to delegate approval when the approver is away (21 tickets, high)
   - variant: Employees' claims frozen while approver is on leave (7 tickets)
   - variant: Shared logins as workaround (4 tickets)
   - variant: Finance emails approver's manager and attaches email for audit (4 tickets)
4. Cannot split one receipt across projects or cost centers (15 tickets, medium)
5. Foreign currency claims converted at submission-date rate, employees out of pocket (14 tickets, high)
   - variant: Employees lose money and dispute amounts (10 tickets)
   - variant: Finance manually compares to statements and adjusts amounts (3 tickets)
6. Reimbursements paid to old bank account after details updated (8 tickets, critical)
7. Claim drafts lost and user logged out when switching apps (7 tickets, high)
8. No policy-limit warning when entering a claim; rejected a week later (6 tickets, medium)
9. Free-text cost center needs manual cleanup and can misroute claims (5 tickets, medium)
10. Finance re-keys approved claims into accounting system by hand (3 tickets, medium)
