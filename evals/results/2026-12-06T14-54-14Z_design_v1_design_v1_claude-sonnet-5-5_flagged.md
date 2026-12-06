# Flagged items: design_v1 on design_v1

32 flags over 2 runs. Nothing unflagged is listed. For each, rule: **right** (the design really falls short), **critic wrong** (the design does let a user do it), or **criterion wrong** (the criterion can't be done by any design).

## 1. Run 1, code check `flow_steps_valid`

FT-5.S2 branch 1: starts on SC-5, but step 1 is on SC-1

**Your ruling:** 

## 2. Run 1, code check `flow_steps_valid`

FT-5.S3 branch 1: starts on SC-10, but step 1 is on SC-1

**Your ruling:** 

## 3. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC1: Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**Why it was flagged:** No step or screen shows when a reminder is handed to the SMS provider; flows only open the delayed-reminders report. The code check also found it on no screen state or step.

**Your ruling:** 

## 4. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC2: Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**Why it was flagged:** No screen shows delivery rates or the share delivered within 15 minutes for a batch of reminders. The code check also found it on no screen state or step.

**Your ruling:** 

## 5. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC3: Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm

**Why it was flagged:** No flow generates or shows the reminder text; no screen displays the reminder's time in the patient's time zone. The code check also found it on no screen state or step.

**Your ruling:** 

## 6. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC4: Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May

**Why it was flagged:** No screen shows reminder content with the weekday and date; reminder generation isn't in any flow. The code check also found it on no screen state or step.

**Your ruling:** 

## 7. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC5: Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label

**Why it was flagged:** The SC-11 staff list shows the zone label, but no flow shows the patient's reminder text with the clinic-zone time. The code check also found it on no screen state or step.

**Your ruling:** 

## 8. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC6: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**Why it was flagged:** No step or state shows that a reminder is suppressed once its send time passes the appointment start. The code check also found it on no screen state or step.

**Your ruling:** 

## 9. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC8: Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

**Why it was flagged:** No flow or screen shows quiet-hours holding to 08:00 or the exception for appointments before 10:00. The code check also found it on no screen state or step.

**Your ruling:** 

## 10. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC3: Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.

**Why it was flagged:** No step or screen shows a push notification arriving with the doctor name and slot time; S2 skips straight to booking. The code check also found it on no screen state or step.

**Your ruling:** 

## 11. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC4: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**Why it was flagged:** Notification order is a system event; no screen shows who was notified first, and the staff list has no notified status. The code check also found it on no screen state or step.

**Your ruling:** 

## 12. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC5: Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.

**Why it was flagged:** No branch or screen shows the 30-minute timeout or Patient B receiving the next notification. The code check also found it on no screen state or step.

**Your ruling:** 

## 13. Run 1, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC5: Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**Why it was flagged:** No step or state shows a duplicate being detected or a refund starting within 1 business day. S3 only shows a refund that already happened. The code check also found it on no screen state or step.

**Your ruling:** 

## 14. Run 1, design critic (FT-8)

FT-8.AC6: Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to

**Why it was flagged:** The refund message is only an SC-6 banner seen when the patient opens the page. No notification is sent, and nothing shows the 15-minute timing.

**Your ruling:** 

## 15. Run 1, design critic (FT-13)

FT-13.AC5: Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input

**Why it was flagged:** The 'no saved insurance' branch leaves step 4, after step 3 has saved a policy number, so the Given can't hold on that path.

**Your ruling:** 

## 16. Run 2, code check `screens_reachable`

SC-7 (Booking details) can't be reached from SC-1 by any flow

**Your ruling:** 

## 17. Run 2, code check `screens_reachable`

SC-9 (Reminder report) can't be reached from SC-1 by any flow

**Your ruling:** 

## 18. Run 2, design critic (FT-1)

FT-1.AC4: Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.

**Why it was flagged:** Step 2 'open chart' lands back on SC-7. No chart screen or component shows whose chart opened; only the state text claims it.

**Your ruling:** 

## 19. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC1: Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**Why it was flagged:** No step or component shows when a reminder is handed to the SMS provider; SC-1 shows only a reminder status, with no send time. The code check also found it on no screen state or step.

**Your ruling:** 

## 20. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC2: Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**Why it was flagged:** No screen shows delivery times or the percentage delivered within 15 minutes for a batch of reminders. The code check also found it on no screen state or step.

**Your ruling:** 

## 21. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC3: Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm

**Why it was flagged:** No screen shows the reminder text. SC-1 lists the in-app appointment time, not what the reminder says, so 2:30 pm in the reminder can't be checked. The code check also found it on no screen state or step.

**Your ruling:** 

## 22. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC4: Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May

**Why it was flagged:** SC-1 shows the day and date in the app, but no screen or step shows the reminder's content with Wednesday 14 May. The code check also found it on no screen state or step.

**Your ruling:** 

## 23. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC5: Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label

**Why it was flagged:** The zone label appears only on the SC-1 appointment list. The reminder text isn't shown, and no step covers a phone in a different time zone. The code check also found it on no screen state or step.

**Your ruling:** 

## 24. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC6: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**Why it was flagged:** No branch covers a reminder whose send time passes the appointment start, and no state shows that it was dropped. The code check also found it on no screen state or step.

**Your ruling:** 

## 25. Run 2, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC8: Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

**Why it was flagged:** No step or state shows a 02:00 reminder being held until 08:00, or the exception for appointments before 10:00. The code check also found it on no screen state or step.

**Your ruling:** 

## 26. Run 2, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC3: Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.

**Why it was flagged:** No step or screen shows the push notification itself, its content (Dr. Rao, slot time) or its 2-minute timing; S2 starts after the push. The code check also found it on no screen state or step.

**Your ruling:** 

## 27. Run 2, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC4: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**Why it was flagged:** No flow covers two patients on one waitlist or shows that only the earliest joiner is notified first. The code check also found it on no screen state or step.

**Your ruling:** 

## 28. Run 2, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC5: Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.

**Why it was flagged:** No step covers an offer expiring after 30 minutes or the next patient being notified; SC-5 has no expiry state. The code check also found it on no screen state or step.

**Your ruling:** 

## 29. Run 2, design critic (FT-5)

FT-5.AC8: Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

**Why it was flagged:** S3 starts on SC-1, a patient appointments screen with no component to open a doctor's staff waitlist, so SC-8 can't be reached.

**Your ruling:** 

## 30. Run 2, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC5: Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**Why it was flagged:** No step shows the duplicate being detected or the refund starting; no screen shows refund start timing or the 1-business-day window. The code check also found it on no screen state or step.

**Your ruling:** 

## 31. Run 2, design critic (FT-8)

FT-8.AC6: Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to

**Why it was flagged:** S3 only shows the refund message if the patient opens SC-6 themselves; no message is sent to them and nothing confirms the 15-minute timing.

**Your ruling:** 

## 32. Run 2, design critic (FT-13)

FT-13.AC4: Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"

**Why it was flagged:** No step edits an existing saved policy number then reopens billing; S1 only saves from empty, S2 never edits saved insurance.

**Your ruling:** 

