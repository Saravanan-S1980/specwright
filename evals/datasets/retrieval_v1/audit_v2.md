# Relevance audit v2: retrieval_v1 pooled labels (rubric v2)

20 judgments drawn at random (seed 1520) from `qrels_v2.json`, labelled by `claude-sonnet-5-5` with `relevance_judge_v2`. At least 8 rows are labels that changed from v1 or that v1 never judged.

The judge's labels are **not** on this sheet, so you decide first. They live in `audit_v2_key.json`; don't open it until you're done.

**How to fill it in.** Read the question and the item, then write your own label in the last column: `0` not relevant, `1` partly relevant, `2` clearly relevant (the item itself answers the question). Judge from the point of view of the person the question asks about. Then run:

```bash
python evals/audit_agreement.py --labels v2
```

| # | Question | Item | Item text | Your verdict |
| --- | --- | --- | --- | --- |
| 1 | P5-Q3: What do users say about the verification code? | M08-T008 (Meera) | Second, OTP. Support got 140 chats this month about codes. | 0 |
| 2 | P7-Q2: Where does the front desk enter the same data twice? | M07-T013 (Maya) | And that causes the wrong-record thing. | 1 |
| 3 | P11-Q3: Does the admin tool show appointments in real time? | M01-T026 (Ananya) | Check back every morning. I wish it would just tell me when something opens up with Dr. Rao. | 1 |
| 4 | P6-Q3: Is the app accessible for people with poor eyesight? | M04-T017 (Interviewer) | What can't they read? | 1 |
| 5 | NA-Q2: Is there demand for a loyalty or rewards programme? | M08-T033 (Meera) | Waitlist. We keep hearing 'can I join a list'. Count? | 0 |
| 6 | P8-Q2: How long do refunds take? | M01-T022 (Ananya) | The login is fine on mobile data. On wifi the OTP sometimes takes ten minutes. | 0 |
| 7 | P7-Q3: How is insurance information captured at check-in? | M07-T019 (Sana) | Interviews, tickets, the front desk keeps a paper notebook. | 1 |
| 8 | P7-Q2: Where does the front desk enter the same data twice? | D10-P001 | Owner: Front desk lead. Last reviewed: 4 March. Applies to all CareSlot partner clinics. | 0 |
| 9 | NA-Q1: Do patients want video consultations instead of coming in? | M08-T013 (Meera) | Third, the cancel-and-lose-slot cases. We had 22 escalations from people who cancelled to reschedule and then couldn't get a slot back. | 0 |
| 10 | NA-Q1: Do patients want video consultations instead of coming in? | M04-T010 (Priya) | That's my other pain. People can't reschedule in the app. They cancel and try to rebook, and then call me crying because the slot has gone. | 0 |
| 11 | P6-Q1: Is the app hard to read for elderly users? | M04-T034 (Priya) | All the time. We keep a paper list at the desk, honestly, because there's nothing in the app. | 1 |
| 12 | P2-Q3: What happens when someone needs a different time slot? | M01-T018 (Ananya) | I did, they said exactly that, cancel and rebook. I said that's a bad system, and the lady agreed with me. | 2 |
| 13 | P7-Q1: What do receptionists type by hand? | M08-T034 (Karthik) | About 35 chats this month. And front desk staff say they keep a notebook. | 1 |
| 14 | P10-Q1: What happens when a doctor is fully booked? | M04-T012 (Priya) | I move it for them in the admin screen. It takes me two minutes, but it's the fifth time today. | 1 |
| 15 | P6-Q1: Is the app hard to read for elderly users? | T-009 | reminder time wrong reminder says 3pm app says 2:30 which one is right?? | 0 |
| 16 | P3-Q2: What problems do people have managing care for relatives? | D09-P011 | Separate logins for each family member. Sharing records between profiles. Proxy access for people who are not family. | 2 |
| 17 | P9-Q2: How do people search for a doctor near them? | I05 | What if a patient could join a waitlist for a fully booked doctor and get a push the moment a slot opens up? | 0 |
| 18 | P10-Q3: Can people get notified when an earlier slot opens up? | D09-P007 | The account holder can add up to six profiles, each with name, date of birth and relationship. | 0 |
| 19 | P5-Q3: What do users say about the verification code? | M01-T022 (Ananya) | The login is fine on mobile data. On wifi the OTP sometimes takes ten minutes. | 2 |
| 20 | P4-Q1: Why do bookings disappear after people confirm them? | M07-T034 (Sana) | Can I flag one more thing? A few people said the reschedule thing is still a problem. | 1 |
