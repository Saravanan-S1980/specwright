# PRD eval: prd_v3 on prd_v1

- Writer claude-sonnet-5-5, checker and judge claude-opus-5-5 (rubric `prd_judge_v3`, fixer `prd_fix_v4`, checker `citation_checker_v3`)
- Run at: 2026-12-07T01-49-48Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 1
- **Code checks passed: 7 of 7 (100%)**
- **Cited sentences the checker found supported, after the fix loop: 42 of 43 read (98%)**, 0 not read
- **Supported per round (round 0 is before any fix): 0: 39 of 43, 1: 42 of 43, 2: 42 of 43**
- Fix loop: 5 corrections applied, 0 refused, 2 claims moved to Choices to confirm, 1 sentences still flagged at the end. **Loop cost $0.1221** (6 calls)
- **Numbers without a source: 0**
- **Judge, after the loop: 6 of 9 sections rated 2**, mean label 1.667
- **Judge, before the loop (same PRDs, as first written): 6 of 9 rated 2**, mean label 1.667
- _Don't use the judge's section labels to decide anything: at this sample size they moved on sections whose text the loop never touched (ADR 0028). Read the corrections below instead._
- **Cost: $0.6581** (writer, checker and judge)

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
| open_questions | 2 |

## Run 1

- Code checks 7 of 7
- Checker: 42 of 43 supported, 0 not read
- Supported per round: 39 of 43 -> 42 of 43 -> 42 of 43. Loop cost $0.1221
- Numbers without a source: 0
- Judge labels after: summary 2, problem_statement 1, target_users 2, goals 1, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2
- Judge labels before: summary 1, problem_statement 2, target_users 2, goals 1, non_goals 2, success_metrics 1, dependencies 2, risks 2, open_questions 2

### Round 1: 4 flagged, 4 read again, 39 of 43 -> 42 of 43 supported
- `summary.4` corrected. Was: Two near-misses involving allergies have been logged at the clinic, which makes the family profile problem the most urgent. Checker: Two allergy near-misses are supported, but no cited item says this makes family profiles the most urgent problem. Now: Two near-misses involving allergies have been logged at the clinic. Moved to Choices to confirm: The family profile problem is the most urgent one.
- `problem_statement.5` corrected. Was: Patients cannot join a list for a fully booked doctor, so support gets about 35 chats this month asking for one and the front desk keeps a paper notebook. Checker: No item mentions a fully booked doctor or a cause; the waitlist topic needs M08-T033 cited for the 35 chats. Now: Support got about 35 chats this month asking whether patients can join a list, and the front desk keeps a paper notebook because the app has nothing for it. Moved to Choices to confirm: Patients cannot join a list for a fully booked doctor.
- `success_metrics.4.baseline` corrected. Was: Support had about 35 chats this month asking whether patients can join a list. Checker: M08-T034 gives only '35 chats this month'. The waitlist 'join a list' topic comes from question M08-T033, which should also be cited. Now: Support had about 35 chats this month asking whether patients can join a list.
- `open_questions.2` corrected. Was: How many no-shows come from late or missing reminders, when the front desk only sees the empty chair and has no idea why? Checker: M04-T030 only says 'didn't get them'; 'reminders' comes from question M04-T029, which should also be cited. Now: How many no-shows come from late or missing reminders, when the front desk only sees the empty chair and has no idea why?

### Round 2: 1 flagged, 1 read again, 42 of 43 -> 42 of 43 supported
- `open_questions.2` corrected. Was: How many no-shows come from late or missing reminders, when the front desk only sees the empty chair and has no idea why? Checker: The present-state claim 'has no idea why' needs the question 'Any clue why?' (M04-T031). M04-T032 alone doesn't say what is unknown. Add M04-T031. Now: How many no-shows come from late or missing reminders, when the front desk only sees the empty chair and has no idea why?

Judge labels that moved between before and after: summary 1 -> 2, problem_statement 2 -> 1.

- Still unsupported `open_questions.2`: How many no-shows come from late or missing reminders, when the front desk only sees the empty chair and has no idea why? [M04-T029, M04-T030, M04-T031, M04-T032]. Checker: Priya links late/missing reminders to no-shows and says she has no idea why. Nothing cited says she is front desk.

