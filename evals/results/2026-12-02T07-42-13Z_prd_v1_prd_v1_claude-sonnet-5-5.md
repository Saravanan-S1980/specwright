# PRD eval: prd_v1 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5
- Run at: 2026-12-02T07-42-13Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 12 of 12 (100%)**
- **Cited sentences the checker found supported: 79 of 89 read (89%)**, 0 not read
- **Numbers without a source: 0**
- **Judge: 16 of 18 sections rated 2**, mean label 1.889
- **Cost: $0.8252** (writer, checker and judge)

| Section | Mean label |
| --- | --- |
| summary | 2 |
| problem_statement | 2 |
| target_users | 2 |
| goals | 2 |
| non_goals | 2 |
| success_metrics | 1 |
| dependencies | 2 |
| risks | 2 |
| open_questions | 2 |

## Run 1

- Code checks 6 of 6
- Checker: 36 of 42 supported, 0 not read
- Numbers without a source: 0
- Judge labels: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2

- Unsupported `problem_statement.4`: When doctors are fully booked, patients check the app every day and are usually too late for a cancellation, and the front desk rings the next name in a paper notebook. [M03-T024, M04-T036]. Checker: Neither item mentions doctors being fully booked or a 'paper' notebook. Deepa checks daily and is too late; Priya rings names from a notebook.
- Unsupported `target_users.4`: They depend on reminders to turn up on time, and some have stopped trusting them and use their own calendar or diary instead. [M01-T012, M02-T020]. Checker: Cited items show distrust and use of a calendar or diary; none says they depend on reminders to arrive on time.
- Unsupported `success_metrics.3.baseline`: Support had about 35 chats this month asking for a list. [M08-T034]. Checker: M08-T034 gives about 35 chats this month but doesn't say they asked for a list.
- Unsupported `dependencies.1`: Reminders go through an SMS provider whose queue delays the tail of the hourly batch, so sending must change as well as time formatting. [M07-T004]. Checker: M07-T004 covers the batch and the provider queue delay. It says nothing about time formatting or that sending must change as well.
- Unsupported `open_questions.1`: Should a reminder show the appointment in the patient's own time zone or the clinic's, given that the story says patient and the criteria say clinic for a travelling patient? [T-038, M07-T006]. Checker: No cited item says the story uses patient time and the criteria use clinic time; M07-T006 mentions the server's time zone, not the clinic's.
- Unsupported `open_questions.4`: Are the 35 monthly support chats about the waitlist from different patients or repeat askers? [M08-T034]. Checker: M08-T034 says about 35 chats this month but doesn't say they're about the waitlist, or that the number recurs monthly.

## Run 2

- Code checks 6 of 6
- Checker: 43 of 47 supported, 0 not read
- Numbers without a source: 0
- Judge labels: summary 2, problem_statement 2, target_users 2, goals 2, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2

- Unsupported `target_users.6`: Pays a copay in the app and has pressed Pay again when the page was stuck on a spinner, then been billed twice. [T-022]. Checker: T-022 shows the spinner, the second press of Pay and the double bill, but never says the payment was a copay.
- Unsupported `success_metrics.3.baseline`: Support had about 35 chats in the month reviewed. [M08-T034, M08-T033]. Checker: M08-T034/T033 give about 35 waitlist-request chats this month, not 35 support chats overall.
- Unsupported `dependencies.1`: The SMS provider queues reminders that are sent in one big batch at the top of the hour, so the send schedule must change with it. [M07-T004]. Checker: M07-T004 shows the top-of-hour batch and provider queue, but never says the send schedule must change.
- Unsupported `risks.3`: A push notification can arrive the next morning while the SMS arrives on time, leaving patients with two conflicting signals. [T-027]. Checker: T-027 shows a push notification arriving the next morning, but nothing about an SMS arriving on time or conflicting signals.

