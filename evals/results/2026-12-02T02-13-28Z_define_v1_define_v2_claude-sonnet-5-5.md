# Define eval: define_v2 on define_v1

- Writer claude-sonnet-5-5, critics claude-opus-5-5, judge claude-opus-5-5
- Run at: 2026-12-02T02-13-28Z
- Features: 13 written from 13 problems, 0 skipped
- **Stories judged supported (label 2): 37 of 44 (84%)**, partly 7, not 0, mean label 1.841
- **Criteria judged testable (label 2): 90 of 98 (92%)**, with a question 7, not testable 1, mean label 1.908
- Stories the writer labelled as assuming their benefit: 9 of 44, 3 of them still judged 2
- Feature critic against the judge, stories: flagged 5 of the 7 the judge rated below 2; 0 of its 5 flags were on stories the judge rated 2
- Feature critic against the judge, criteria: flagged 7 of the 8 the judge rated below 2; 9 of its 16 flags were on criteria the judge rated 2
- Citations removed from stories by code (not in the allowed evidence): 0
- Judge gaps (items it never labelled): 0
- Cost: $2.2867 for 79 calls (writer, both critics, judge)

| Feature | Problem | Stories (2/1/0) | Criteria (2/1/0) | Reach | Confidence | Critic flags |
| --- | --- | --- | --- | --- | --- | --- |
| FT-1 Manage multiple patient profiles under one login | PR-1 | 5/0/0 | 7/1/0 | 25 | 1.0 | 0 stories, 1 criteria |
| FT-2 Reschedule appointments in the app without losing the slot | PR-2 | 3/0/0 | 8/0/0 | 23 | 1.0 | 0 stories, 1 criteria |
| FT-3 Reliable slot booking with one confirmation per saved appointment | PR-3 | 3/0/0 | 8/0/0 | 20 | 1.0 | 0 stories, 0 criteria |
| FT-4 Send reminders on time, in the patient's local time | PR-4 | 4/1/0 | 7/0/1 | 21 | 1.0 | 0 stories, 3 criteria |
| FT-5 Waitlist with cancellation alerts for fully booked doctors | PR-5 | 3/1/0 | 5/3/0 | 15 | 1.0 | 1 stories, 3 criteria |
| FT-6 Login codes that still work when delivered late | PR-6 | 4/0/0 | 7/0/0 | 14 | 1.0 | 0 stories, 1 criteria |
| FT-7 Readable text that follows system font size | PR-7 | 3/1/0 | 6/0/0 | 10 | 0.8 | 0 stories, 0 criteria |
| FT-8 Prevent duplicate charges on appointment payments | PR-8 | 3/1/0 | 7/1/0 | 4 | 0.6 | 1 stories, 1 criteria |
| FT-9 Refund status tracking and support response after cancellation | PR-9 | 2/1/0 | 8/0/0 | 3 | 0.6 | 1 stories, 2 criteria |
| FT-10 Filter doctor search by language, gender and distance | PR-10 | 3/0/0 | 8/0/0 | 4 | 0.8 | 0 stories, 1 criteria |
| FT-11 Digital patient intake form that fills the record | PR-11 | 1/1/0 | 6/1/0 | 2 | 0.6 | 1 stories, 1 criteria |
| FT-12 Live day schedule view on waiting-room tablet | PR-12 | 1/1/0 | 6/1/0 | 2 | 0.6 | 1 stories, 1 criteria |
| FT-13 Save insurance details and pre-fill billing screen | PR-13 | 2/0/0 | 7/0/0 | 1 | 0.6 | 0 stories, 1 criteria |
