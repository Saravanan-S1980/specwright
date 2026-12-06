# PRD eval: prd_v1 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5 (rubric `prd_judge_v2`, fixer `prd_fix_v3`, checker `citation_checker_v2`)
- Run at: 2026-12-06T14-29-56Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 14 of 14 (100%)**
- **Cited sentences the checker found supported, after the fix loop: 94 of 94 read (100%)**, 0 not read
- **Supported per round (round 0 is before any fix): 0: 82 of 95, 1: 93 of 94, 2: 94 of 94**
- Fix loop: 14 corrections applied, 0 refused, 1 claims moved to Choices to confirm, 0 sentences still flagged at the end. **Loop cost $0.2543** (11 calls)
- **Numbers without a source: 0**
- **Judge, after the loop: 9 of 18 sections rated 2**, mean label 1.5
- **Judge, before the loop (same PRDs, as first written): 12 of 18 rated 2**, mean label 1.667
- _Don't use the judge's section labels to decide anything: at this sample size they moved on sections whose text the loop never touched (ADR 0028). Read the corrections below instead._
- **Cost: $1.3383** (writer, checker and judge)

| Section | Mean label |
| --- | --- |
| summary | 1.5 |
| problem_statement | 1 |
| target_users | 1.5 |
| goals | 1.5 |
| non_goals | 1.5 |
| success_metrics | 1.5 |
| dependencies | 2 |
| risks | 1.5 |
| open_questions | 1.5 |

## Run 1

- Code checks 7 of 7
- Checker: 50 of 50 supported, 0 not read
- Supported per round: 41 of 50 -> 50 of 50. Loop cost $0.1230
- Numbers without a source: 0
- Judge labels after: summary 1, problem_statement 1, target_users 1, goals 2, non_goals 1, success_metrics 1, dependencies 2, risks 2, open_questions 2
- Judge labels before: summary 1, problem_statement 1, target_users 1, goals 2, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2

### Round 1: 9 flagged, 9 read again, 41 of 50 -> 50 of 50 supported
- `summary.3` corrected. Was: The support log shows about one in five reminders going out more than an hour after its scheduled time. Checker: M07-T002 gives the one-in-five figure from the SMS provider logs, not a support log. Now: The SMS provider logs show about one in five reminders going out more than an hour after its scheduled time.
- `problem_statement.1` corrected. Was: Parents and carers type the real patient's name into a notes box, so the booking records the account holder and the front desk can open the wrong chart. Checker: The front desk opening the wrong chart is in D09-P003, which isn't cited. M04-T020 only says the record shows mum. Now: Parents who book for a child or an elderly relative type that person's name into a notes box, so the booking records only the account holder and the front desk opens the wrong chart.
- `problem_statement.3` corrected. Was: About one in five reminders goes out more than an hour after its scheduled time, because they are sent in one big batch at the top of the hour and the provider queues them. Checker: M07-T004 answers only 'Why?'. The causal link comes from question M07-T003, which should be cited too. Now: About one in five reminders goes out more than an hour after its scheduled time, because they are sent in one big batch at the top of the hour and the provider queues them.
- `problem_statement.5` corrected. Was: When doctors are fully booked, patients check the app every day and are usually too late for a cancellation, while the front desk keeps a paper notebook and rings the next name. Checker: No cited item mentions doctors being fully booked. 'Paper' comes from question M04-T035, which isn't cited. Now: When doctors are fully booked, patients check the app every day and are usually too late for a cancellation, while the front desk keeps a paper notebook and rings the next name.
- `problem_statement.6` corrected. Was: Support heard about 35 chats this month from patients asking to join a list. Checker: M08-T034 gives 35 chats but not the topic; the waitlist 'join a list' topic is in question M08-T033, which should also be cited. Now: Support heard about 35 chats this month from patients asking to join a list.
- `target_users.5` corrected. Was: They check the app every morning or every day for a cancellation with a fully booked doctor. Checker: 'Fully booked doctor' depends on the question M01-T025 (can't get a slot), which isn't cited; M03-T023 only asks 'What do you do?' Now: They check the app every morning or every day for a cancellation with a fully booked doctor.
- `success_metrics.3.baseline` corrected. Was: Support had about 35 chats this month asking whether they can join a list. Checker: M08-T034 gives only '35 chats'; the waitlist/'join a list' topic is in question M08-T033, which should also be cited. Now: Support had about 35 chats this month asking whether they can join a list.
- `dependencies.2` corrected. Was: Reminder times depend on appointment times stored in UTC and on a time zone for each patient or clinic. Checker: M07-T006 says times are formatted with the server's time zone, not the patient's; no per-patient or clinic time zone exists today. Now: Reminder times depend on appointment times stored in UTC, which the reminder text formats with the server's time zone. Moved to Choices to confirm: Reminder times depend on a time zone for each patient or clinic.
- `open_questions.5` corrected. Was: Do the 35 waitlist chats a month come from many patients or a few who ask repeatedly? Checker: M08-T034 gives 35 chats but not that they concern the waitlist; cite question M08-T033 as well. Source says 'this month', not monthly. Now: Do the 35 chats this month about joining a list come from many patients or a few who ask repeatedly?

Judge labels that moved between before and after: non_goals 2 -> 1.


## Run 2

- Code checks 7 of 7
- Checker: 44 of 44 supported, 0 not read
- Supported per round: 41 of 45 -> 43 of 44 -> 44 of 44. Loop cost $0.1313
- Numbers without a source: 0
- Judge labels after: summary 2, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 2, dependencies 2, risks 1, open_questions 1
- Judge labels before: summary 2, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 2, dependencies 2, risks 2, open_questions 2

### Round 1: 4 flagged, 3 read again, 41 of 45 -> 43 of 44 supported
- `summary.2` corrected. Was: Parents booking for family, couples sharing a phone, patients waiting on reminders or cancellations, patients paying copays and front-desk staff are affected today. Checker: Waitlist/cancellation group comes only from question M08-T033. M08-T034 alone says only '35 chats', so M08-T033 should also be cited. Now: Parents booking for family, couples sharing a phone, patients waiting on reminders or cancellations, patients paying copays and front-desk staff are affected today.
- `problem_statement.6` corrected. Was: When doctors are fully booked there is no waitlist, so patients check the app daily, the front desk keeps a paper notebook, and support gets about 35 chats this month asking for a list. Checker: The 35-chat count only means waitlist requests in the question M08-T033 ('can I join a list'), which the sentence doesn't cite. Now: When doctors are fully booked there is no waitlist, so patients check the app daily, the front desk keeps a paper notebook, and support gets about 35 chats this month asking for a list.
- `non_goals.3` to open questions. Was: This release will not change the SMS provider, add calendar sync, or let patients choose reminder channels or times. Checker: M01-T012 is a patient who stopped trusting reminders and uses her own calendar; nothing about the SMS provider, calendar sync or reminder channels. Now: Should this release leave the SMS provider as it is, skip calendar sync, and not let patients choose reminder channels or times?
- `success_metrics.3.baseline` corrected. Was: There were about 35 chats this month asking whether they can join a list. Checker: M08-T034 gives only '35 chats'; the 'join a list' topic comes from question M08-T033, which should also be cited. Now: There were about 35 chats this month asking whether they can join a list.

### Round 2: 1 flagged, 1 read again, 43 of 44 -> 44 of 44 supported
- `problem_statement.6` corrected. Was: When doctors are fully booked there is no waitlist, so patients check the app daily, the front desk keeps a paper notebook, and support gets about 35 chats this month asking for a list. Checker: No cited item mentions doctors being fully booked; 'patients check daily' rests on one patient (Deepa). Notebook and ~35 chats are supported. Now: When a doctor is fully booked, the app has no waitlist, so some patients check back every day, the front desk keeps a paper notebook, and support gets about 35 chats this month asking to join a list.

Judge labels that moved between before and after: risks 2 -> 1, open_questions 2 -> 1.


