# Remaining flags: design_v2 on design_v1

11 flags over 2 runs, after the fix loop. Nothing unflagged is listed. For each, rule: **right** (the design really falls short), **critic wrong** (the design does let a user do it), or **criterion wrong** (the criterion can't be done by any design). For a surface, say which of screen, message or system it is.

## 1. Run 1, surface classifier

FT-4.AC6: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**Why it was flagged:** Classified as system, not sure. Checks that nothing is sent, verified in send logs; could be read as a message-channel check.

**Your ruling:** 

## 2. Run 1, surface classifier

FT-4.AC7: Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report

**Why it was flagged:** Classified as screen, not sure. Staff report lists delayed reminder; a report is a screen, but could be a backend report.

**Your ruling:** 

## 3. Run 1, surface classifier

FT-5.AC4: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**Why it was flagged:** Classified as system, not sure. Notification order is a handling rule, but the check could be who receives a push.

**Your ruling:** 

## 4. Run 1, surface classifier

FT-5.AC6: Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.

**Why it was flagged:** Classified as system, not sure. Status change and alerts stopping could be seen on the waitlist screen or checked in records.

**Your ruling:** 

## 5. Run 1, surface classifier

FT-5.AC7: Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**Why it was flagged:** Classified as system, not sure. Entry removal could show on screen, but the main check is that no notifications are sent.

**Your ruling:** 

## 6. Run 2, design critic (FT-13)

FT-13.AC4: Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"

**Why it was flagged:** No flow has a step that edits a saved policy number and saves. S1 never reaches billing, and S2 never changes the record. The step 3 tag is unproven.

**Your ruling:** 

## 7. Run 2, surface classifier

FT-4.AC6: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**Why it was flagged:** Classified as system, not sure. Checks absence of a send, via logs; could also be read as what the patient receives.

**Your ruling:** 

## 8. Run 2, surface classifier

FT-4.AC8: Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

**Why it was flagged:** Classified as message, not sure. Concerns when one patient's reminder is sent; could be checked as internal scheduling instead.

**Your ruling:** 

## 9. Run 2, surface classifier

FT-5.AC4: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**Why it was flagged:** Classified as system, not sure. Notification order is internal handling, but could be checked via who receives a push.

**Your ruling:** 

## 10. Run 2, surface classifier

FT-5.AC6: Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.

**Why it was flagged:** Classified as system, not sure. Status change and stopped alerts are stored state; status might also be viewed on the waitlist screen.

**Your ruling:** 

## 11. Run 2, surface classifier

FT-5.AC7: Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**Why it was flagged:** Classified as system, not sure. Entry removal could be seen on screen, but the check is no further notifications sent.

**Your ruling:** 

