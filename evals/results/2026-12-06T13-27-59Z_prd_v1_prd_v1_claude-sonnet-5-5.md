# PRD eval: prd_v1 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5 (rubric `prd_judge_v2`, fixer `prd_fix_v2`)
- Run at: 2026-12-06T13-27-59Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 14 of 14 (100%)**
- **Cited sentences the checker found supported, after the fix loop: 81 of 81 read (100%)**, 0 not read
- **Supported per round (round 0 is before any fix): 0: 75 of 81, 1: 81 of 81**
- Fix loop: 6 corrections applied, 0 refused, 0 sentences still flagged at the end. **Loop cost $0.0927** (6 calls)
- **Numbers without a source: 0**
- **Judge, after the loop: 13 of 18 sections rated 2**, mean label 1.722
- **Judge, before the loop (same PRDs, as first written): 13 of 18 rated 2**, mean label 1.722
- **Cost: $1.0483** (writer, checker and judge)

| Section | Mean label |
| --- | --- |
| summary | 2 |
| problem_statement | 2 |
| target_users | 1.5 |
| goals | 2 |
| non_goals | 1.5 |
| success_metrics | 1.5 |
| dependencies | 1.5 |
| risks | 1.5 |
| open_questions | 2 |

## Run 1

- Code checks 7 of 7
- Checker: 40 of 40 supported, 0 not read
- Supported per round: 39 of 40 -> 40 of 40. Loop cost $0.0370
- Numbers without a source: 0
- Judge labels after: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 2, success_metrics 1, dependencies 2, risks 1, open_questions 2
- Judge labels before: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 2, success_metrics 1, dependencies 2, risks 1, open_questions 2

### Round 1: 1 flagged, 1 read again, 39 of 40 -> 40 of 40 supported
- `success_metrics.4.baseline` corrected. Was: Support had about 35 chats this month asking for a list. Checker: M08-T034 gives about 35 chats this month but never says they ask for a list; that clause is unsupported. Now: Support had about 35 chats this month from people asking if they can join a list.


## Run 2

- Code checks 7 of 7
- Checker: 41 of 41 supported, 0 not read
- Supported per round: 36 of 41 -> 41 of 41. Loop cost $0.0557
- Numbers without a source: 0
- Judge labels after: summary 2, problem_statement 2, target_users 1, goals 2, non_goals 1, success_metrics 2, dependencies 1, risks 2, open_questions 2
- Judge labels before: summary 2, problem_statement 2, target_users 1, goals 2, non_goals 2, success_metrics 1, dependencies 1, risks 2, open_questions 2

### Round 1: 5 flagged, 5 read again, 36 of 41 -> 41 of 41 supported
- `summary.2` corrected. Was: Two near-misses involving allergies have been logged because the front desk opened the wrong chart. Checker: D09-P003 puts the wrong chart and the two allergy near-misses next to each other but never says the chart caused them. Now: At the clinic the front desk opens the wrong chart, and two near-misses involving allergies have been logged.
- `success_metrics.4.baseline` corrected. Was: Support had about 35 chats this month asking for a list. Checker: Item gives about 35 chats this month but never says they asked for a list. That topic is missing. Now: Support had about 35 chats this month from people asking to join a list.
- `dependencies.2` corrected. Was: Appointment times are stored in UTC and the reminder text uses the server's time zone, so the reminder code needs a time zone for each patient. Checker: UTC storage and server time zone are stated. The item never says the reminder code needs a time zone for each patient. Now: Appointment times are stored in UTC, and the reminder text uses the server's time zone, not the patient's.
- `dependencies.3` corrected. Was: The SMS provider queues reminders sent in one batch, so the send schedule has to be agreed with engineering and the provider. Checker: Batch queuing is stated. Agreeing the schedule with engineering and the provider is not in the item. Now: Reminders go out in one big batch at the top of the hour, and the SMS provider queues them.
- `dependencies.4` corrected. Was: Push notification support is needed for waitlist alerts, and the payment provider must allow refunds to be started for a duplicate charge. Checker: I05 covers push for waitlist alerts only. Nothing about payment refunds or duplicate charges. Now: Push notification support is needed for waitlist alerts.

Judge labels the loop changed: non_goals 2 -> 1, success_metrics 1 -> 2.


