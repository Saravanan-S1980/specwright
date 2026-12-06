# PRD from eval run 2

## Summary

This document proposes five fixes: family profiles under one login, reminders that arrive on time in the patient's time zone, a waitlist with cancellation alerts, no duplicate payment charges, and saved insurance details. Parents booking for family, couples sharing a phone, patients waiting on reminders or cancellations, patients paying copays and front-desk staff are affected today. [D09-P002, D09-P004, M07-T002, M08-T033, M08-T034, T-022, T-002, D10-P009] The family profile gap has already led to two near-misses involving allergies at the clinic. [D09-P003] About one in five reminders goes out more than an hour after its scheduled time. [M07-T002]

## Problem statement

One phone number is one person today, so a parent booking for a child types the child's name into the notes box and the booking records only the account holder. [D09-P002, M07-T012] Front-desk staff then open the wrong chart, and two near-misses involving allergies have been logged. [D09-P003, M04-T022] Couples who share a phone also share one login, so each can see the other's appointments and records. [D09-P004, T-050] Appointment reminders go out in one batch at the top of the hour, and the provider queue can take two hours on busy mornings. [M07-T004] Reminder text also shows the wrong time because it uses the server's time zone, not the patient's. [M07-T006] When a doctor is fully booked, the app has no waitlist, so some patients check back every day, the front desk keeps a paper notebook, and support gets about 35 chats this month asking to join a list. [T-045, T-011, M04-T034, M03-T024, M01-T026, M04-T036, M08-T033, M08-T034]

## Target users

- **a parent or carer booking for family.** They book for their children and their mother from their own phone, and type the other person's name into the notes box because they cannot add them as separate people. [T-008, M03-T006, M03-T014]
- **couples sharing a phone.** They share one login because they cannot add a second person, so each can see the other's records. [T-050, D09-P004]
- **front-desk staff.** They check that the booked patient name matches the person present, photocopy insurance cards and type the details into the billing screen, and keep a paper notebook of people waiting for cancellations. [D10-P010, D10-P009, M04-T036]
- **a patient relying on appointment reminders.** They get SMS reminders that sometimes arrive after the appointment started, and some now keep their own calendar or diary instead. [M01-T010, M01-T012, M02-T020]
- **a patient wanting an earlier slot.** They check the app every morning or many times a day for a cancellation with a fully booked doctor and are usually too late. [M01-T026, M03-T024, T-030]
- **a patient paying for an appointment.** They pay a copay in the app, and a stuck payment page has led some to press Pay again and be billed twice. [T-022, T-002]

## Goals

- Let one login hold a profile for each family member, so every booking names the real patient and the clinic opens the right chart. [D09-P002, D09-P003, M03-T016]
- Make every reminder arrive before the appointment, showing the correct time and day for the patient. [M07-T002, M07-T006, T-047]
- Give patients a waitlist for fully booked doctors with a push alert when a slot opens, and move the front desk's paper list into the system. [M03-T024, M04-T036, I05]
- Make sure one copay or appointment creates only one charge, and refund any duplicate without the patient chasing it. [T-022, T-037, T-049]
- Let front-desk staff save a patient's insurance policy number and group once and see them pre-filled on the billing screen. [D10-P009]

## Non-goals

- This release will not guess patient names from old notes-box text or migrate them into profiles, because the real name in those bookings is unreliable free text. [M08-T031]
- This release will not set legal consent or proxy-access rules for adult dependents or children, and will not give each dependent their own login.
- This release will not book a waitlist slot for a patient automatically, suggest other doctors, or send waitlist alerts by SMS, WhatsApp or email. [I05]
- This release will not fix the root cause of the payment page hanging, change payment providers, or handle bank disputes and chargebacks. [T-022]
- This release will not scan insurance cards, check a policy with the insurer, or let patients enter their own insurance details. [D10-P009]

## Success metrics

### Wrong-chart near-misses from family bookings
- **Baseline:** Two near-misses involving allergies have been logged. [D09-P003]
- **Target:** Target: zero wrong-chart incidents on bookings made through a family profile within six months of release.
- **Measured by:** Count wrong-chart incidents logged by the clinic and the complaints desk, split by whether the booking used a profile. [M08-T030]

### Reminders delivered within 15 minutes of their scheduled time
- **Baseline:** About one in five reminders goes out more than an hour after its scheduled time. [M07-T002]
- **Target:** Target: at least 99% of reminders delivered within 15 minutes of their scheduled time, and none after the appointment starts.
- **Measured by:** Compare scheduled time with delivery time in the SMS provider logs, reviewed weekly. [M07-T002]

### Support chats asking for a waitlist
- **Baseline:** There were about 35 chats this month asking whether they can join a list. [M08-T033, M08-T034]
- **Target:** Target: under 10 waitlist chats a month within three months of release.
- **Measured by:** Count tagged support chats each month, and count waitlist joins and fulfilled entries from the app's own data.

### Duplicate charges per appointment payment
- **Baseline:** No baseline in the evidence.
- **Target:** Target: zero duplicate charges for one copay or appointment, and every duplicate that does occur refunded within 1 business day.
- **Measured by:** Match payment provider records by appointment to find multiple successful charges, and count duplicate-charge tickets in the support queue.

### Billing screens pre-filled with saved insurance details
- **Baseline:** No baseline in the evidence.
- **Target:** Target: insurance details pre-filled on at least 90% of repeat-visit billing screens for patients with insurance, six months after release.
- **Measured by:** Compare billing records that have saved insurance with those where staff typed the policy number by hand, from the billing database.

## Scope

### FT-1: Manage multiple patient profiles under one login

**User stories**

1. As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine. [M03-T016, M03-T008, T-040, D09-P005]
2. As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box. [T-008, M03-T006, M03-T014, M03-T040] *Assumption: Assumes a dependent's profile can be created without the dependent having their own phone number; Deepa says the kids and her mother-in-law have no phone.*
3. As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand. [D10-P010, M04-T020, M04-T022, D09-P003]
4. As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records. [T-050, D09-P004]
5. As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person. [M03-T010, M03-T012, M08-T030, M08-T031]

**Acceptance criteria**

1. Given A logged-in account holder with 3 profiles: Deepa Nair, Arjun Nair (child) and a mother-in-law, when She starts a new booking, then The booking screen shows a required 'Who is this visit for?' selector listing all 3 profiles.
2. Given An account holder with one profile and no dependents, when She taps 'Add family member' and submits a name and date of birth for a child with no phone number, then A new profile for the child appears in the profile list within 5 seconds.
3. Given A booking made for the profile 'Arjun Nair', date of birth 4 Mar 2016, under Deepa's login, when Front-desk staff open the booking in the clinic system, then The patient name field shows 'Arjun Nair' and the account holder is shown separately as 'Deepa Nair'.
4. Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.
5. Given A login with two profiles, 'Asha' and 'Ravi', each with a booking, when Asha's profile is selected, then Only Asha's appointments are listed, with none of Ravi's.
6. Given A login with two profiles, Asha and Ravi, where Ravi has medical records on file, when Asha's profile is selected and she opens the records view, then Ravi's records are not displayed.
7. Given An account holder who has chosen to continue booking, when She tries to submit a booking without selecting a profile, then The booking is blocked and an error message 'Select who the visit is for' is shown.
8. Given An existing account with old bookings that have the patient's name only in the notes field, when The account holder opens the app after release, then The account holder's own profile is the only profile and the old bookings remain visible under it, unchanged.

### FT-4: Send reminders on time, in the patient's local time

**User stories**

1. As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it. [M01-T038, M01-T010, M07-T005]
2. As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right. [T-009, T-047, T-038, M07-T006]
3. As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one. [M03-T020]
4. As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money. [M04-T030, M04-T032]
5. As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary. [M01-T012, M02-T020, M02-T018] *Assumption: Assumes reliable reminders would remove the need for a personal calendar or diary; no cited item says patients would stop using them.*

**Acceptance criteria**

1. Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05
2. Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time
3. Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm
4. Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May
5. Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label
6. Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient
7. Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report
8. Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

### FT-5: Waitlist with cancellation alerts for fully booked doctors

**User stories**

1. As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand. [M01-T028, M03-T024, T-011]
2. As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day. [M01-T026, T-030, I05]
3. As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name. [M04-T034, M04-T036, M07-T019]
4. As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list. [T-045, T-053, M08-T034] *Assumption: Assumes an in-app option cuts the chats to support (about 35 a month); no cited item says patients would stop asking once the option exists.*

**Acceptance criteria**

1. Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.
2. Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.
3. Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.
4. Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.
5. Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.
6. Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.
7. Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.
8. Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

### FT-8: Prevent duplicate charges on appointment payments

**User stories**

1. As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice. [T-022, T-002]
2. As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed. [T-022, T-037, T-049]
3. As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other. [T-037, T-049, T-022]
4. As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again. [T-049, T-022] *Assumption: Assumes a visible payment status would answer the 'why does this keep happening' question; no cited item asks for a status screen directly.*

**Acceptance criteria**

1. Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100
2. Given A patient who tapped Pay once and the page has shown a spinner for 10 seconds, when the patient looks at the Pay button, then the Pay button is disabled
3. Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge
4. Given A payment request that timed out after 30 seconds with no response from the payment provider, when the patient reopens the payment page for the same appointment, then the page shows the status of the earlier attempt (pending, paid or failed) before offering Pay
5. Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking
6. Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to
7. Given A patient whose bank returns them to the merchant page after authorising a $30 payment, when the patient lands on the page and the payment is already recorded, then the page shows the payment as paid and offers no Pay button
8. Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

### FT-13: Save insurance details and pre-fill billing screen

**User stories**

1. As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit. [D10-P009]
2. As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand. [D10-P009] *Assumption: Assumes pre-filling removes typing errors; the cited SOP step mentions the repeated work but not errors.*

**Acceptance criteria**

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## Dependencies

- Reminders depend on the SMS provider, which queues the batch sent at the top of the hour. [M07-T004]
- Correct reminder times depend on a time zone for each patient, because times are stored in UTC and the reminder text now uses the server's time zone. [M07-T006]
- Family profiles depend on the clinic system showing the booked patient's name, so that front-desk staff open the right chart. [D10-P010]
- Waitlist alerts depend on push notifications working on the patient's phone. [I05]
- Duplicate detection and automatic refunds depend on the payment provider returning the status of earlier attempts and supporting refunds, which the evidence does not confirm. [T-022]

## Risks

- Old bookings with the real patient name only in the notes box will still open the account holder's chart, so the wrong-chart problem will not end on day one. [M08-T031, D09-P002]
- Couples who already share a login have records mixed under it, and splitting them could expose or lose records. [T-050, D09-P004]
- A reminder that goes out at a bad hour is another way to lose trust, as one patient was woken at 2 am. [T-023]
- A push alert for a waitlist slot may arrive late or not be seen, as one patient got a push notification the next morning. [T-027]
- Blocking repeat payments could stop a legitimate second attempt after a declined card. [T-022]

## Open questions

### Evidence gaps

- How many patients are billed twice each month? No item gives a count, so the baseline for duplicate charges is missing. [T-049]
- How many accounts are shared by couples or used for several family members? No item gives a number. [T-050, D09-P004]
- Support escalations split about evenly between late and wrong-time reminders, so which fix should ship first? [M08-T018]
- How often do insurance typing errors happen? The front-desk step describes repeated work but gives no error rate. [D10-P009]
- Should a waitlist cover a specific doctor only, given that patients also ask about pediatricians and physio generally? [M03-T022, T-053]
- Should this release leave the SMS provider as it is, skip calendar sync, and not let patients choose reminder channels or times?
- FT-1, story 2: Assumes a dependent's profile can be created without the dependent having their own phone number; Deepa says the kids and her mother-in-law have no phone. [T-008, M03-T006, M03-T014, M03-T040] *(assumption in an approved story)*
- FT-4, story 5: Assumes reliable reminders would remove the need for a personal calendar or diary; no cited item says patients would stop using them. [M01-T012, M02-T020, M02-T018] *(assumption in an approved story)*
- FT-5, story 4: Assumes an in-app option cuts the chats to support (about 35 a month); no cited item says patients would stop asking once the option exists. [T-045, T-053, M08-T034] *(assumption in an approved story)*
- FT-8, story 4: Assumes a visible payment status would answer the 'why does this keep happening' question; no cited item asks for a status screen directly. [T-049, T-022] *(assumption in an approved story)*
- FT-13, story 2: Assumes pre-filling removes typing errors; the cited SOP step mentions the repeated work but not errors. [D10-P009] *(assumption in an approved story)*

### Choices to confirm

Nothing in the evidence backs these. Each was written by the model as a decision for the team.

- This document proposes five fixes: family profiles under one login, reminders that arrive on time in the patient's time zone, a waitlist with cancellation alerts, no duplicate payment charges, and saved insurance details. *(summary.1)*
- This release will not set legal consent or proxy-access rules for adult dependents or children, and will not give each dependent their own login. *(non_goals.2)*
- Target: zero wrong-chart incidents on bookings made through a family profile within six months of release. *(success_metrics.1.target)*
- Target: at least 99% of reminders delivered within 15 minutes of their scheduled time, and none after the appointment starts. *(success_metrics.2.target)*
- Target: under 10 waitlist chats a month within three months of release. *(success_metrics.3.target)*
- Count tagged support chats each month, and count waitlist joins and fulfilled entries from the app's own data. *(success_metrics.3.measurement)*
- Target: zero duplicate charges for one copay or appointment, and every duplicate that does occur refunded within 1 business day. *(success_metrics.4.target)*
- Match payment provider records by appointment to find multiple successful charges, and count duplicate-charge tickets in the support queue. *(success_metrics.4.measurement)*
- Target: insurance details pre-filled on at least 90% of repeat-visit billing screens for patients with insurance, six months after release. *(success_metrics.5.target)*
- Compare billing records that have saved insurance with those where staff typed the policy number by hand, from the billing database. *(success_metrics.5.measurement)*

## Evidence appendix

- **D09-P002** (requirement, 09_requirements_family_accounts.md): Today one phone number is one person. A parent who books for a child or an elderly relative has to type that person's name into the notes box, and the booking itself records only the account holder.
- **D09-P004** (requirement, 09_requirements_family_accounts.md): Couples who share a phone also share one login, which means each can see the other's appointments and records.
- **M07-T002** (transcript, 07_meeting_product_sync.md, speaker Dev): Reminders first. I pulled the SMS provider logs. About one in five reminders is going out more than an hour after its scheduled time.
- **M08-T034** (transcript, 08_meeting_support_escalation.md, speaker Karthik): About 35 chats this month. And front desk staff say they keep a notebook.
- **T-022** (ticket): Payment page was stuck on a spinner so I pressed Pay again. Now I've been billed twice, two pending charges on my statement. Do I have to call my bank or can you reverse one?
- **D10-P009** (sop, 10_sop_front_desk.md): 8. Ask for the insurance card, photocopy it, and type the policy number and group into the billing screen. The app cannot save or send insurance details, so this is repeated at every visit.
- **D09-P003** (requirement, 09_requirements_family_accounts.md): At the clinic this means the front desk opens the wrong chart. Two near-misses involving allergies have been logged.
- **M07-T012** (transcript, 07_meeting_product_sync.md, speaker Sana): Requirements doc is drafted. The problem statement is simple: one phone number equals one person today, and parents book for kids by typing the name in a notes box.
- **M04-T022** (interview, 04_interview_priya.txt, speaker Priya): Wrong chart gets opened. We've had two near-misses with allergies.
- **T-050** (ticket): My husband and I share one login because there's no way to add a second person, so now I can see his records and he sees mine. Very awkward when it's a gynae visit. Is there a way to add family members?
- **M07-T004** (transcript, 07_meeting_product_sync.md, speaker Dev): We send them in one big batch at the top of the hour. The provider queues them and the tail end can take two hours on busy mornings.
- **M07-T006** (transcript, 07_meeting_product_sync.md, speaker Dev): Yes. And separately we store times in UTC and the reminder text formats them with the server's time zone, not the patient's. That's the wrong-time ones.
- **M03-T024** (interview, 03_interview_deepa.txt, speaker Deepa): I check the app during lunch, every day. If someone cancels I'm usually too late. I wish there was a list I could sit on.
- **M04-T036** (interview, 04_interview_priya.txt, speaker Priya): A notebook. If someone cancels I ring the next name. It works but it's me, not the system.
- **M03-T016** (interview, 03_interview_deepa.txt, speaker Deepa): One login, and a list of people under it. Pick who the visit is for. Like a streaming app with profiles.
- **T-047** (ticket): The reminder said Thursday, my appointment is on Wednesday. Luckily I double checked with the clinic. Not everyone would.
- **I05** (idea, 05_idea_waitlist.txt): What if a patient could join a waitlist for a fully booked doctor and get a push the moment a slot opens up?
- **T-037** (ticket): paisa kat gaya do baar, ek hi appointment ke liye. refund kab milega? bank wale bol rahe hain merchant se baat karo
- **T-049** (ticket): Charged twice AGAIN. Second time in two months. I've attached both bank messages. I want one refunded and I want to know why this keeps happening.
- **M08-T031** (transcript, 08_meeting_support_escalation.md, speaker Karthik): Both were bookings made by a parent where the patient's name was only in a notes field.
- **M01-T012** (interview, 01_interview_ananya.txt, speaker Ananya): Honestly, I stopped trusting them. Now I put everything in my own calendar and ignore the app's reminders.
- **T-008** (ticket): I book for my mother and my two kids from my own phone, but the app keeps asking for MY date of birth and I can't add them as separate people. I end up typing their names in the notes box and praying.
- **M03-T006** (interview, 03_interview_deepa.txt, speaker Deepa): I have to put his name into a notes box. The booking itself says Deepa Nair, my date of birth.
- **M03-T014** (interview, 03_interview_deepa.txt, speaker Deepa): The kids don't have phone numbers. And my mother-in-law doesn't use a phone. I'm using mine for all of them.
- **D10-P010** (sop, 10_sop_front_desk.md): 9. If the booking is for a child, check that the patient name matches the person present, because the app records only the account holder's name. Correct the record before the doctor opens the chart.
- **M01-T010** (interview, 01_interview_ananya.txt, speaker Ananya): Yes, an SMS. Well, sometimes. Last month it arrived two hours after my appointment had started.
- **M02-T020** (interview, 02_interview_walter.txt, speaker Walter): I write the date in my diary. I don't wait for the phone.
- **M01-T026** (interview, 01_interview_ananya.txt, speaker Ananya): Check back every morning. I wish it would just tell me when something opens up with Dr. Rao.
- **T-030** (ticket): jab koi cancel kare toh mujhe notify karo please. I check the app 10 times a day for an earlier slot with Dr. Iyer.
- **T-002** (ticket): charged twice for the same copay. please fix
- **M08-T030** (transcript, 08_meeting_support_escalation.md, speaker Meera): Next, parents booking for kids. We had two chart mix-ups reach the clinic's complaints desk.
- **T-023** (ticket): remindr came at 2 am lol who sends reminders at 2am. woke up the whole house
- **T-027** (ticket): Push notification for my appointment came the next morning. Useless.
- **M08-T018** (transcript, 08_meeting_support_escalation.md, speaker Karthik): 18 escalations, about half 'late', half 'wrong time'. We know why, engineering is on it.
- **M03-T022** (interview, 03_interview_deepa.txt, speaker Deepa): Pediatricians are always full. That's the other thing. There's never a gap and nobody tells you when one opens.
- **T-053** (ticket): No earlier slots ever. Let us join a queue for cancellations or something, I've been waiting for a physio slot since February.
- **M03-T040** (interview, 03_interview_deepa.txt, speaker Deepa): Let me add my family. Everything else I can live with.
- **M02-T018** (interview, 02_interview_walter.txt, speaker Walter): I get a message, sometimes. Once it came after the appointment. I only know because I'd already gone.
- **T-045** (ticket): waiting list option please. every doctor is full until next month
- **M03-T008** (interview, 03_interview_deepa.txt, speaker Deepa): They call out Deepa. I stand up, then I say no, it's for Arjun. They've pulled up my records instead of his.
- **T-040** (ticket): Booked for my daughter but when we reached the clinic they called out MY name and pulled up MY records. The receptionist was confused, I was confused, we lost 20 minutes. The booking has no field for who the patient is.
- **D09-P005** (requirement, 09_requirements_family_accounts.md): Let one login manage several people, each with their own profile, records and reminders.
- **M04-T020** (interview, 04_interview_priya.txt, speaker Priya): A lot of mums. They book a child and the record says mum. I catch it about half the time.
- **M03-T010** (interview, 03_interview_deepa.txt, speaker Deepa): Maybe every third visit. Once the doctor started to prescribe for me, not him.
- **M03-T012** (interview, 03_interview_deepa.txt, speaker Deepa): It's the records that worry me. Wrong history in front of a doctor, that's not a small thing.
- **M01-T038** (interview, 01_interview_ananya.txt, speaker Ananya): Make the reminder arrive when it says it will.
- **M07-T005** (transcript, 07_meeting_product_sync.md, speaker Maya): So the 10am appointment might get the reminder at 11:40.
- **T-009** (ticket): reminder says 3pm app says 2:30 which one is right??
- **T-038** (ticket): I travel for work and since last month all my reminders arrive in some other time zone, like 5 hours off. I land, the reminder says 'your appointment is in 1 hour', and the appointment was this morning. I haven't changed any setting. Could you check?
- **M03-T020** (interview, 03_interview_deepa.txt, speaker Deepa): Not always. Arjun's vaccination reminder came the evening after. We had already missed the slot and the next one was in three weeks.
- **M04-T030** (interview, 04_interview_priya.txt, speaker Priya): Patients say they didn't get them, or got them after. That's a no-show for us, which is money.
- **M04-T032** (interview, 04_interview_priya.txt, speaker Priya): No idea. I just see the empty chair.
- **M01-T028** (interview, 01_interview_ananya.txt, speaker Ananya): Yes. Exactly like a waitlist. I'd put my name down for any cancellation in the next two weeks.
- **T-011** (ticket): Everything is booked out for the next month. Is there a waitlist or something? I'd happily take a cancellation, I keep refreshing the page every morning like a lunatic.
- **M04-T034** (interview, 04_interview_priya.txt, speaker Priya): All the time. We keep a paper list at the desk, honestly, because there's nothing in the app.
- **M07-T019** (transcript, 07_meeting_product_sync.md, speaker Sana): Interviews, tickets, the front desk keeps a paper notebook.
