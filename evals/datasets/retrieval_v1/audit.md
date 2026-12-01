# Relevance audit: retrieval_v1 pooled labels

30 judgments drawn at random (seed 1515) from `qrels.json`, labelled by `claude-sonnet-5-5` with `relevance_judge_v1`.

**How to fill it in.** Read the question and the item, then write your own label in the last column: `0` not relevant, `1` partly relevant, `2` clearly relevant (the item itself answers the question). Decide before you read the judge's label if you can. Leave the rest of the row alone. Then run:

```bash
python evals/audit_agreement.py
```

| # | Question | Item | Item text | Judge | Judge's reason | Your verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | P7-Q2: Where does the front desk enter the same data twice? | T-022 | Payment page was stuck on a spinner so I pressed Pay again. Now I've been billed twice, two pending charges on my statement. Do I have to call my bank or can you reverse one? | 0 | Patient billed twice after payment spinner | 1 |
| 2 | P8-Q1: Are patients being charged twice? | M08-T003 (Karthik) | I looked at six of those. Three were double submits, where the confirm button was tapped twice and one request failed halfway. | 1 | Double submits on confirm; booking not charges | 2 |
| 3 | P6-Q3: Is the app accessible for people with poor eyesight? | M01-T030 (Ananya) | Not really, only me. | 0 | Books only for self | 0 |
| 4 | P9-Q3: What do users want from the find-a-doctor screen? | M03-T038 (Deepa) | The pediatrician I've had since Arjun was born. I don't search. | 1 | Doesn't search; uses established pediatrician | 1 |
| 5 | P11-Q1: How does the front desk know today's schedule? | M03-T024 (Deepa) | I check the app during lunch, every day. If someone cancels I'm usually too late. I wish there was a list I could sit on. | 0 | Patient wants cancellation waitlist | 0 |
| 6 | NA-Q3: Are patients asking for medicines to be delivered from a pharmacy? | M04-T015 (Interviewer) | What about older patients? | 0 | Older patients prompt; unrelated | 1 |
| 7 | P4-Q1: Why do bookings disappear after people confirm them? | M07-T037 (Maya) | And the booking errors? | 1 | Question about booking errors | 0 |
| 8 | P4-Q3: What errors happen at the booking confirmation step? | M03-T026 (Deepa) | Yes. Last week I picked 5pm, pressed confirm, and it said sorry that slot isn't available. I'd chosen it two minutes before. | 2 | Confirm press gives slot unavailable error | 2 |
| 9 | P9-Q2: How do people search for a doctor near them? | T-016 | Search for a Hindi speaking doctor gives me everyone. No language filter?? My mother only speaks Hindi and Gujarati. | 2 | Doctor search lacks language filter | 2 |
| 10 | P3-Q1: Can a parent book a visit for their child? | M01-T009 (Interviewer) | Do you get a reminder before the visit? | 0 | Interviewer asks about reminders; unrelated | 0 |
| 11 | P5-Q2: Do one-time passwords arrive too late? | M01-T024 (Ananya) | By the time it comes, it's expired. I've learned to turn wifi off before I log in. | 2 | OTP expired before arrival; wifi workaround | 2 |
| 12 | P8-Q1: Are patients being charged twice? | M04-T015 (Interviewer) | What about older patients? | 0 | Interviewer question about older patients | 0 |
| 13 | P11-Q3: Does the admin tool show appointments in real time? | M04-T012 (Priya) | I move it for them in the admin screen. It takes me two minutes, but it's the fifth time today. | 0 | Moving bookings in admin screen as reschedule workaround | 0 |
| 14 | P8-Q3: What billing and payment complaints do we get? | M08-T002 (Meera) | First, bookings that don't show at the front desk. We had 31 this month. Patients show a confirmation, reception has nothing. | 0 | Bookings missing at front desk | 0 |
| 15 | P2-Q2: Why do people cancel instead of changing the booking time? | M02-T025 (Interviewer) | What about changing an appointment? | 1 | Interviewer prompt about changing appointments, no content | 1 |
| 16 | P5-Q3: What do users say about the verification code? | M02-T008 (Walter) | The writing is tiny. I've got a big phone already and I turn the text size up in the settings, and the app ignores it. | 0 | Text size complaint, not code | 1 |
| 17 | NA-Q1: Do patients want video consultations instead of coming in? | M08-T021 (Meera) | How many clinics have asked? | 0 | Vague question on clinics asking | 0 |
| 18 | P6-Q3: Is the app accessible for people with poor eyesight? | M04-T018 (Priya) | Everything is small and pale. One gentleman picked the wrong date on the calendar and showed up on a Thursday for a Tuesday booking. It's the font size. | 2 | Small pale text caused wrong date booking | 2 |
| 19 | P8-Q1: Are patients being charged twice? | M04-T030 (Priya) | Patients say they didn't get them, or got them after. That's a no-show for us, which is money. | 0 | Reminder notifications and no-shows, not charges | 0 |
| 20 | P3-Q3: Do we support family accounts or dependants? | M04-T019 (Interviewer) | What about the people who book for family? | 1 | Interviewer question about booking for family | 1 |
| 21 | P2-Q3: What happens when someone needs a different time slot? | M01-T036 (Ananya) | Reschedule button. Easy. Then fix the slots that disappear. | 1 | Wants reschedule button; brief wish | 2 |
| 22 | P6-Q2: What do older patients say about font size and contrast? | M07-T027 (Rohan) | No, but she was really loud about it. She also wants the logo bigger on the confirmation screen. | 1 | Wants bigger logo, loosely visual but not font/contrast or older patients | 1 |
| 23 | P9-Q1: Can patients filter doctors by language or gender? | I05 | What if a patient could join a waitlist for a fully booked doctor and get a push the moment a slot opens up? | 0 | Waitlist idea, not filtering | 0 |
| 24 | P2-Q1: Can patients move their appointment to another day? | M04-T015 (Interviewer) | What about older patients? | 0 | Question about older patients, unrelated | 0 |
| 25 | P10-Q3: Can people get notified when an earlier slot opens up? | M07-T035 (Maya) | Reschedule. Right. That's on the list. Everyone I speak to says they cancel and then lose the slot. | 1 | Reschedule loses slot, nearby | 0 |
| 26 | P2-Q1: Can patients move their appointment to another day? | D10-P013 | 12. Do the new booking first if the patient is on the phone, so the slot is not lost to another patient between the two steps. | 2 | SOP step on rebooking first when patient is on phone | 0 |
| 27 | P10-Q2: Do patients want a waitlist? | M01-T027 (Interviewer) | Like a waitlist? | 1 | Interviewer question about waitlist, no content | 1 |
| 28 | P5-Q1: Why can't people log in? | T-017 | login code never arrives. tried 5 times. now it says try again after 24 hours. locked out of my own appointments | 2 | Code never arrives, locked out for 24 hours | 2 |
| 29 | P9-Q2: How do people search for a doctor near them? | D09-P005 | Let one login manage several people, each with their own profile, records and reminders. | 0 | Family accounts requirement, not doctor search | 0 |
| 30 | P3-Q2: What problems do people have managing care for relatives? | M03-T036 (Deepa) | Yes, by card. No problems so far. | 0 | Payment by card, unrelated | 0 |
