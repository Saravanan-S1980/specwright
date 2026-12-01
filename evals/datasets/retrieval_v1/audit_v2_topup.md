# Relevance audit v2: retrieval_v1 pooled labels (rubric v2)

8 judgments drawn at random (seed 1520) from `qrels_v2.json`, labelled by `claude-sonnet-5-5` with `relevance_judge_v2`. At least 8 rows are labels that changed from v1 or that v1 never judged.

The judge's labels are **not** on this sheet, so you decide first. They live in `audit_v2_key.json`; don't open it until you're done.

**How to fill it in.** Read the question and the item, then write your own label in the last column: `0` not relevant, `1` partly relevant, `2` clearly relevant (the item itself answers the question). Judge from the point of view of the person the question asks about. Then run:

```bash
python evals/audit_agreement.py --labels v2
```

| # | Question | Item | Item text | Your verdict |
| --- | --- | --- | --- | --- |
| 1 | NA-Q1: Do patients want video consultations instead of coming in? | M01-T040 (Ananya) | Just that I want to keep using it. When it works it's quicker than calling. | 1 |
| 2 | P10-Q3: Can people get notified when an earlier slot opens up? | M08-T013 (Meera) | Third, the cancel-and-lose-slot cases. We had 22 escalations from people who cancelled to reschedule and then couldn't get a slot back. | 0 |
| 3 | P10-Q3: Can people get notified when an earlier slot opens up? | M02-T040 (Walter) | I ring up. They usually squeeze me in. I don't use the app for that. | 1 |
| 4 | P4-Q3: What errors happen at the booking confirmation step? | M04-T004 (Priya) | Two or three a day. They show me a confirmation on their phone and I have nothing in the system. | 1 |
| 5 | P10-Q1: What happens when a doctor is fully booked? | M01-T008 (Ananya) | I go back, the same slot is still showing as free, I try again, same error. Once I did that four times and then gave up and called the clinic. | 2 |
| 6 | P1-Q2: Are our appointment reminders reaching people in time? | D09-P010 | Reminders name the person the visit is for. | 1 |
| 7 | P3-Q2: What problems do people have managing care for relatives? | M01-T030 (Ananya) | Not really, only me. | 0 |
| 8 | P1-Q1: Why do patients miss appointments? | T-019 | double booked?? I have two appointments at the exact same time with two different doctors. 9:30 Tuesday. How did the app allow this | 0 |
