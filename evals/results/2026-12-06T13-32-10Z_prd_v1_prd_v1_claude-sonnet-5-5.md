# PRD eval: prd_v1 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5 (rubric `prd_judge_v2`, fixer `prd_fix_v2`)
- Run at: 2026-12-06T13-32-10Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 14 of 14 (100%)**
- **Cited sentences the checker found supported, after the fix loop: 84 of 84 read (100%)**, 0 not read
- **Supported per round (round 0 is before any fix): 0: 76 of 84, 1: 84 of 84**
- Fix loop: 8 corrections applied, 0 refused, 0 sentences still flagged at the end. **Loop cost $0.1214** (6 calls)
- **Numbers without a source: 0**
- **Judge, after the loop: 9 of 18 sections rated 2**, mean label 1.5
- **Judge, before the loop (same PRDs, as first written): 11 of 18 rated 2**, mean label 1.611
- **Cost: $1.1136** (writer, checker and judge)

| Section | Mean label |
| --- | --- |
| summary | 1.5 |
| problem_statement | 1.5 |
| target_users | 2 |
| goals | 1.5 |
| non_goals | 1.5 |
| success_metrics | 1.5 |
| dependencies | 1.5 |
| risks | 1 |
| open_questions | 1.5 |

## Run 1

- Code checks 7 of 7
- Checker: 40 of 40 supported, 0 not read
- Supported per round: 36 of 40 -> 40 of 40. Loop cost $0.0605
- Numbers without a source: 0
- Judge labels after: summary 1, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 2, dependencies 2, risks 1, open_questions 1
- Judge labels before: summary 1, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 1

### Round 1: 4 flagged, 4 read again, 36 of 40 -> 40 of 40 supported
- `summary.2` corrected. Was: Parents booking for a child reach a clinic that opens the wrong chart, and two near-misses involving allergies have been logged. Checker: D09-P003 shows wrong chart and two allergy near-misses but never names parents booking for a child; that is in uncited D09-P002. Now: Parents booking for a child reach a clinic that opens the wrong chart, and two near-misses involving allergies have been logged.
- `success_metrics.3.baseline` corrected. Was: Support had about 35 chats this month asking for a list. Checker: M08-T034 gives about 35 chats this month but never says they asked for a list. Now: Support had about 35 chats this month asking to join a list.
- `dependencies.1` corrected. Was: Reminders go out through an SMS provider that queues the hourly batch, so the send changes depend on that provider's logs and limits. Checker: M07-T004 shows the provider queues the hourly batch; no item says the changes depend on its logs and limits. Now: Reminders go out in one batch at the top of the hour, and the SMS provider queues that batch.
- `open_questions.2` corrected. Was: Should reminders be held until 8:00 local time when one ticket complains of a reminder at 2 am but another patient needs a reminder before an early appointment? Checker: T-023 backs the 2 am reminder. M03-T020 is about a reminder arriving after the slot, not a need for one before an early appointment. Now: Should reminders be held until 8:00 local time, when one ticket complains of a reminder at 2 am but another patient got a reminder after the slot had passed?

Judge labels the loop changed: success_metrics 1 -> 2, risks 2 -> 1.


## Run 2

- Code checks 7 of 7
- Checker: 44 of 44 supported, 0 not read
- Supported per round: 40 of 44 -> 44 of 44. Loop cost $0.0609
- Numbers without a source: 0
- Judge labels after: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 1, success_metrics 1, dependencies 1, risks 1, open_questions 2
- Judge labels before: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 1, success_metrics 2, dependencies 1, risks 2, open_questions 2

### Round 1: 4 flagged, 4 read again, 40 of 44 -> 44 of 44 supported
- `summary.4` corrected. Was: Family profiles come first because a wrong chart is a patient-safety risk, and the other four fixes follow from repeated complaints and front-desk workload. Checker: D09-P003 backs the family-profile safety reason, but nothing cited supports the 'other four fixes' complaints and workload claim. Now: Family profiles come first because a wrong chart is a patient-safety risk.
- `target_users.4` corrected. Was: Gets reminders that arrive after the appointment or show the wrong time or day, and some now use their own calendar or diary instead. Checker: Reminder arriving late (M01-T010) and showing the wrong day (T-047) are supported, as is using own calendar/diary. No item shows a wrong time. Now: Gets reminders that arrive after the appointment or show the wrong time or day, and some now use their own calendar or diary instead.
- `target_users.6` corrected. Was: Pays a copay in the app and has been billed twice for the same appointment, then has to chase a refund through the bank or support. Checker: Tickets show double billing for one appointment and refund chasing via bank/support, but none mention a copay. Now: Has been billed twice for the same appointment, then has to chase a refund through the bank or support.
- `dependencies.1` corrected. Was: Reminders are handed to an SMS provider that queues them, so the send schedule must change before the provider's queue can stop causing late delivery. Checker: M07-T004 says reminders go out in one hourly batch and the provider queues them. It doesn't say the schedule must change first. Now: Reminders go out in one big batch at the top of the hour, and the SMS provider queues them, so the tail end can take two hours on busy mornings.

Judge labels the loop changed: success_metrics 2 -> 1, risks 2 -> 1.


