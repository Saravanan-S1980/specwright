# Specify eval: specify_v2 on prd_v1

- Writer claude-sonnet-5-5, checker claude-opus-5-5 (`citation_checker_v3`)
- Run at: 2026-12-09T11-35-48Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2. Specs written: 10 of 10
- **Sections complete: 60 of 60 (100%)**
- Code checks passed: 50 of 50 as the writer left the specs, 50 of 50 after the demotion
- **`evidence` lines supported (checker), before the demotion: 111 of 120 read (92%)**, 0 not read, 120 written as evidence in all
- **Unlabelled proposals, before the demotion: 9** (an `evidence` line whose citations don't support it). All 9 flagged by the checker were then demoted to proposals, none dropped
- Feature lines (restate the accepted feature, need no confirmation): 136
- **Proposals per feature, after the demotion: 51.7** (517 lines)
- **Decisions per feature: 14.3** (aim 15 or fewer; the most any feature had: 20; 4 of 10 specs over the aim). Defaults: 374 lines in all
- **Cost: $2.0922** (writer and checker)

Only flagged lines are listed below.

## Run 1

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 55 of 60; demoted 5; proposals per feature 52.4; decisions per feature 13.8 {'FT-1': 15, 'FT-4': 18, 'FT-5': 15, 'FT-8': 10, 'FT-13': 11}; $1.0506
- FT-4: 18 decisions, over the aim of 15

Unlabelled proposals the checker flagged (each is now a `proposed` decision, with this reason as its rationale):

- `FT-1.problem_statement.challenges.4`: Deepa says the wrong chart opens maybe every third visit. Once the doctor started to prescribe for her, not her son. She says wrong history in front of a doctor is not a small thing. [M03-T009, M03-T010, M03-T012]. Checker: 'Wrong chart opens' and 'son' (Arjun) come from uncited M03-T008; T009 asks only 'that'. Cite M03-T008.
- `FT-1.evals.metrics.1.baseline`: Deepa says maybe every third visit opened the wrong chart when she booked for her son. [M03-T009, M03-T010]. Checker: T009/T010 give 'every third visit' for an unnamed 'that'; wrong chart and son booking aren't shown. Cite the earlier turn defining 'that'.
- `FT-4.problem_statement.challenges.4`: One interviewee's child's vaccination reminder came the evening after the slot. The family had missed it, and the next slot was in three weeks. [M03-T019, M03-T020]. Checker: M03-T020 mentions Arjun's vaccination reminder, missed slot, and three-week wait, but never says Arjun is her child.
- `FT-4.problem_statement.challenges.13`: Support has 18 escalations on reminders, about half 'late' and half 'wrong time'. [M08-T018]. Checker: M08-T018 gives 18 escalations, half late/half wrong time, but doesn't name reminders; that topic is in M08-T017, which should also be cited.
- `FT-4.open_items.dependencies.1`: Appointment times are already stored in UTC, so the fix builds on that and changes only how the time is shown. [M07-T006]. Checker: M07-T006 confirms UTC storage and server-time-zone formatting; nothing says the fix builds on that or changes only how the time is shown.

## Run 2

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 56 of 60; demoted 4; proposals per feature 51.0; decisions per feature 14.8 {'FT-1': 17, 'FT-4': 20, 'FT-5': 16, 'FT-8': 10, 'FT-13': 11}; $1.0416
- FT-1: 17 decisions, over the aim of 15
- FT-4: 20 decisions, over the aim of 15
- FT-5: 16 decisions, over the aim of 15

Unlabelled proposals the checker flagged (each is now a `proposed` decision, with this reason as its rationale):

- `FT-1.problem_statement.challenges.3`: One parent says the wrong record comes up maybe every third visit, and once the doctor started to prescribe for her, not for her child. [M03-T009, M03-T010]. Checker: The question 'How often does that happen?' points to the uncited M03-T008, where the wrong records are pulled up; the sentence should cite M03-T008 too.
- `FT-4.problem_statement.as_is.1`: The developer says reminders are sent in one big batch at the top of the hour, and the SMS provider queues them. The tail end can take two hours on busy mornings. [M07-T003, M07-T004]. Checker: M07-T004 says 'them' and 'the provider'; the cited items never mention 'reminders' or 'SMS'. Cite the earlier turn naming the topic, likely M07-T002.
- `FT-4.problem_statement.challenges.10`: One patient says she stopped trusting the reminders after a late one. [M01-T011, M01-T012]. Checker: M01-T012 shows she stopped trusting reminders, but neither cited item says a late reminder came first; the earlier turn describing it isn't cited.
- `FT-4.open_items.dependencies.1`: Appointment times are already stored in UTC, so the feature builds on that. [M07-T006]. Checker: M07-T006 confirms UTC storage but blames it for wrong-time reminders; it never says the feature builds on it.

