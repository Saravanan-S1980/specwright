# Define eval: define_v1 on define_v1

- Writer claude-sonnet-5-5, critics claude-opus-5-5, judge claude-opus-5-5
- Run at: 2026-12-01T16-13-56Z
- Features: 13 written from 13 problems, 0 skipped
- **Stories judged supported (label 2): 38 of 45 (84%)**, partly 7, not 0, mean label 1.844
- **Criteria judged testable (label 2): 74 of 100 (74%)**, with a question 16, not testable 10, mean label 1.64
- Feature critic against the judge, stories: flagged 3 of the 7 the judge rated below 2; 2 of its 5 flags were on stories the judge rated 2
- Feature critic against the judge, criteria: flagged 21 of the 26 the judge rated below 2; 7 of its 28 flags were on criteria the judge rated 2
- Citations removed from stories by code (not in the allowed evidence): 0
- Judge gaps (items it never labelled): 0
- Cost: $2.3385 for 79 calls (writer, both critics, judge)

| Feature | Problem | Stories (2/1/0) | Criteria (2/1/0) | Reach | Confidence | Critic flags |
| --- | --- | --- | --- | --- | --- | --- |
| FT-1 Family profiles under one login, with patient chosen at booking | PR-1 | 4/0/0 | 6/1/1 | 25 | 1.0 | 0 stories, 1 criteria |
| FT-2 Reschedule an appointment without losing the slot | PR-2 | 3/1/0 | 6/1/1 | 23 | 1.0 | 0 stories, 1 criteria |
| FT-3 Reliable slot booking with slot lock and single confirmation | PR-3 | 5/0/0 | 6/2/0 | 22 | 1.0 | 0 stories, 3 criteria |
| FT-4 Reminders sent on schedule, in the patient's local time | PR-4 | 3/1/0 | 8/0/0 | 21 | 1.0 | 0 stories, 3 criteria |
| FT-5 Join a waitlist and get cancellation alerts | PR-5 | 3/0/0 | 7/0/1 | 16 | 1.0 | 0 stories, 1 criteria |
| FT-6 Login codes that survive delivery delays | PR-6 | 3/2/0 | 6/2/0 | 14 | 1.0 | 1 stories, 3 criteria |
| FT-7 Readable text that follows system font size | PR-7 | 3/1/0 | 6/1/0 | 10 | 0.8 | 0 stories, 2 criteria |
| FT-8 Prevent duplicate charges on appointment payments | PR-8 | 4/0/0 | 4/2/2 | 4 | 0.6 | 0 stories, 3 criteria |
| FT-9 Refund status tracking and support reply after cancellation | PR-9 | 2/1/0 | 4/0/3 | 3 | 0.54 | 1 stories, 3 criteria |
| FT-10 Filter doctor search by language, gender and distance | PR-10 | 3/0/0 | 6/2/0 | 4 | 0.8 | 0 stories, 3 criteria |
| FT-11 Digital patient intake form with direct record entry | PR-11 | 2/0/0 | 5/2/1 | 2 | 0.6 | 1 stories, 2 criteria |
| FT-12 Live day schedule view on waiting-room tablet | PR-12 | 2/0/0 | 6/1/0 | 2 | 0.6 | 1 stories, 0 criteria |
| FT-13 Save insurance details once and reuse them at billing | PR-13 | 1/1/0 | 4/2/1 | 1 | 0.6 | 1 stories, 3 criteria |
