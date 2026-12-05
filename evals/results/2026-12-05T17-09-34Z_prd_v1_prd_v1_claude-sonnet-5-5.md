> Restored from the console output of the run: the JSON and the two rendered PRDs for this run were deleted by mistake before a re-run
> that was meant to add the checker's reason to each correction, and the re-run stopped when the API credit ran out.
> The numbers below are exactly what the run printed. The six flagged sentences below show before and after, without the checker's reasons.

# PRD eval: prd_v1 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5
- Run at: 2026-12-05T17-09-34Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 14 of 14 (100%)**
- **Cited sentences the checker found supported, after the fix loop: 89 of 89 read (100%)**, 0 not read
- **Supported per round (round 0 is before any fix): 0: 84 of 90, 1: 89 of 89**
- Fix loop: 6 corrections applied, 0 refused, 0 sentences still flagged at the end. **Loop cost $0.0975** (6 calls)
- **Numbers without a source: 0**
- **Judge: 11 of 18 sections rated 2**, mean label 1.611
- **Cost: $0.9289** (writer, checker and judge)

| Section | Mean label |
| --- | --- |
| summary | 2 |
| problem_statement | 1 |
| target_users | 2 |
| goals | 1 |
| non_goals | 2 |
| success_metrics | 1 |
| dependencies | 2 |
| risks | 2 |
| open_questions | 1.5 |

## Run 1

- Code checks 7 of 7
- Checker: 42 of 42 supported, 0 not read
- Supported per round: 40 of 43 -> 42 of 42. Loop cost $0.0468
- Numbers without a source: 0
- Judge labels: summary 2, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 1

### Round 1: 3 flagged, 2 read again, 40 of 43 -> 42 of 42 supported
- `non_goals.3` to open questions. Was: This release will not change the SMS provider, add calendar sync, or let patients choose reminder channels or times. Now: Should this release leave out a change of SMS provider, calendar sync, and patient choice of reminder channels or times?
- `target_users.4` corrected. Was: Patients rely on reminders to know when to attend, and some have stopped trusting them and use their own calendar or diary instead. Now: Some patients have stopped trusting reminders. One puts everything in her own calendar and ignores the app's reminders, and another writes the date in his diary and doesn't wait for the phone.
- `dependencies.1` corrected. Was: The SMS provider receives reminders in batches today and queues them, so the send schedule must change with it. Now: The SMS provider receives reminders in one big batch at the top of the hour today and queues them. The tail end can take two hours on busy mornings.


## Run 2

- Code checks 7 of 7
- Checker: 47 of 47 supported, 0 not read
- Supported per round: 44 of 47 -> 47 of 47. Loop cost $0.0507
- Numbers without a source: 0
- Judge labels: summary 2, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2

### Round 1: 3 flagged, 3 read again, 44 of 47 -> 47 of 47 supported
- `summary.4` corrected. Was: About one in five reminders goes out more than an hour after its scheduled time, so reminder reliability is the other urgent fix. Now: About one in five reminders goes out more than an hour after its scheduled time.
- `target_users.4` corrected. Was: They depend on reminders to turn up on time, and some have stopped trusting the app and use their own calendar or diary. Now: Some have stopped trusting the app's reminders. One puts everything in her own calendar, and one writes the date in a diary.
- `success_metrics.6.baseline` corrected. Was: Support had about 35 chats this month asking for a list. Now: Support had about 35 chats this month, in answer to the count of people asking to join a list.
