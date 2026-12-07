# Define eval: define_v4 on define_v1

- Writer claude-sonnet-5-5, critics claude-opus-5-5, judge claude-opus-5-5
- Run at: 2026-12-07T02-08-37Z
- Features: 13 written from 13 problems, 0 skipped
- **Stories judged supported (label 2): 38 of 45 (84%)**, partly 7, not 0, mean label 1.844
- **Criteria judged testable (label 2): 81 of 98 (83%)**, with a question 17, not testable 0, mean label 1.827
- Stories the writer labelled as assuming their benefit: 10 of 45, 5 of them still judged 2
- Feature critic against the judge, stories: flagged 5 of the 7 the judge rated below 2; 2 of its 7 flags were on stories the judge rated 2
- Feature critic against the judge, criteria: flagged 13 of the 17 the judge rated below 2; 1 of its 14 flags were on criteria the judge rated 2
- Citations removed from stories by code (not in the allowed evidence): 0
- Judge gaps (items it never labelled): 0
- Cost: $2.4262 for 82 calls (writer, both critics, judge)

| Feature | Problem | Stories (2/1/0) | Criteria (2/1/0) | Reach | Confidence | Critic flags |
| --- | --- | --- | --- | --- | --- | --- |
| FT-1 Manage multiple patient profiles under one login | PR-1 | 4/0/0 | 8/0/0 | 25 | 1.0 | 0 stories, 0 criteria |
| FT-2 Reschedule an appointment without losing the slot | PR-2 | 4/0/0 | 6/2/0 | 23 | 1.0 | 0 stories, 2 criteria |
| FT-3 Reliable slot booking with locked slots and true confirmations | PR-3 | 4/0/0 | 6/2/0 | 22 | 1.0 | 0 stories, 2 criteria |
| FT-4 Send reminders on time, in the patient's time zone | PR-4 | 3/1/0 | 5/3/0 | 22 | 1.0 | 1 stories, 2 criteria |
| FT-5 Join a waitlist and get alerted when a slot opens | PR-5 | 3/1/0 | 7/1/0 | 16 | 1.0 | 1 stories, 1 criteria |
| FT-6 Login codes that stay usable when delivery is late | PR-6 | 3/2/0 | 7/0/0 | 13 | 1.0 | 1 stories, 0 criteria |
| FT-7 Readable text that follows system font size | PR-7 | 3/1/0 | 5/2/0 | 10 | 0.8 | 1 stories, 3 criteria |
| FT-8 Prevent duplicate charges and auto-reverse double payments | PR-8 | 3/1/0 | 7/1/0 | 4 | 0.6 | 0 stories, 1 criteria |
| FT-9 Track refund status and get support answers after cancellation | PR-9 | 3/0/0 | 7/1/0 | 3 | 0.6 | 0 stories, 0 criteria |
| FT-10 Filter doctor search by language, gender and distance | PR-10 | 3/0/0 | 6/2/0 | 4 | 0.8 | 0 stories, 2 criteria |
| FT-11 Collect intake, allergies and consent in the app | PR-11 | 1/1/0 | 6/0/0 | 2 | 0.6 | 1 stories, 0 criteria |
| FT-12 Live day schedule view on waiting-room tablet | PR-12 | 2/0/0 | 6/1/0 | 2 | 0.6 | 1 stories, 0 criteria |
| FT-13 Save insurance details on the patient record | PR-13 | 2/0/0 | 5/2/0 | 1 | 0.6 | 1 stories, 1 criteria |
