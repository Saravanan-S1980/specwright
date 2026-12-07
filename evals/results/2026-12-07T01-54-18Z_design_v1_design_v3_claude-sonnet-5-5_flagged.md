# Remaining flags: design_v3 on design_v1

54 flags over 1 runs, after the fix loop. Nothing unflagged is listed. For each, rule: **right** (the design really falls short), **critic wrong** (the design does let a user do it), or **criterion wrong** (the criterion can't be done by any design). For a surface, say which of screen, message or system it is.

## 1. Run 1, code check `stories_have_screens`

FT-1.S2 is served by no screen: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**Your ruling:** 

## 2. Run 1, code check `stories_have_screens`

FT-1.S3 is served by no screen: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**Your ruling:** 

## 3. Run 1, code check `stories_have_screens`

FT-1.S5 is served by no screen: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**Your ruling:** 

## 4. Run 1, code check `stories_have_screens`

FT-4.S4 is served by no screen: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**Your ruling:** 

## 5. Run 1, code check `stories_have_screens`

FT-5.S1 is served by no screen: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

**Your ruling:** 

## 6. Run 1, code check `stories_have_screens`

FT-5.S2 is served by no screen: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**Your ruling:** 

## 7. Run 1, code check `stories_have_screens`

FT-5.S3 is served by no screen: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**Your ruling:** 

## 8. Run 1, code check `stories_have_screens`

FT-5.S4 is served by no screen: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**Your ruling:** 

## 9. Run 1, code check `stories_have_screens`

FT-8.S1 is served by no screen: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

**Your ruling:** 

## 10. Run 1, code check `stories_have_screens`

FT-8.S2 is served by no screen: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.

**Your ruling:** 

## 11. Run 1, code check `stories_have_screens`

FT-8.S3 is served by no screen: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

**Your ruling:** 

## 12. Run 1, code check `stories_have_screens`

FT-8.S4 is served by no screen: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**Your ruling:** 

## 13. Run 1, code check `stories_have_screens`

FT-13.S1 is served by no screen: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**Your ruling:** 

## 14. Run 1, code check `stories_have_screens`

FT-13.S2 is served by no screen: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**Your ruling:** 

## 15. Run 1, code check `criteria_mapped`

FT-4.AC1 (system) has no behind-the-scenes note: Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**Your ruling:** 

## 16. Run 1, code check `criteria_mapped`

FT-4.AC2 (system) has no behind-the-scenes note: Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**Your ruling:** 

## 17. Run 1, code check `criteria_mapped`

FT-4.AC6 (system) has no behind-the-scenes note: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**Your ruling:** 

## 18. Run 1, code check `criteria_mapped`

FT-5.AC4 (system) has no behind-the-scenes note: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**Your ruling:** 

## 19. Run 1, code check `criteria_mapped`

FT-5.AC7 (system) has no behind-the-scenes note: Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**Your ruling:** 

## 20. Run 1, code check `criteria_mapped`

FT-8.AC1 (system) has no behind-the-scenes note: Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**Your ruling:** 

## 21. Run 1, code check `criteria_mapped`

FT-8.AC3 (system) has no behind-the-scenes note: Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**Your ruling:** 

## 22. Run 1, code check `criteria_mapped`

FT-8.AC5 (system) has no behind-the-scenes note: Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**Your ruling:** 

## 23. Run 1, code check `criteria_mapped`

FT-8.AC8 (system) has no behind-the-scenes note: Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**Your ruling:** 

## 24. Run 1, code check `criteria_mapped`

FT-13.AC7 (system) has no behind-the-scenes note: Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**Your ruling:** 

## 25. Run 1, code check `components_in_design_system`

SC-1 has no components

**Your ruling:** 

## 26. Run 1, design critic (FT-1) and code check `criteria_mapped`

FT-1.AC1: Given A logged-in account holder with 3 profiles: Deepa Nair, Arjun Nair (child) and a mother-in-law, when She starts a new booking, then The booking screen shows a required 'Who is this visit for?' selector listing all 3 profiles.

**Why it was flagged:** No booking screen or 'Who is this visit for?' selector exists; S1's flow only opens My appointments. The code check also found it uncovered.

**Your ruling:** 

## 27. Run 1, design critic (FT-1) and code check `criteria_mapped`

FT-1.AC2: Given An account holder with one profile and no dependents, when She taps 'Add family member' and submits a name and date of birth for a child with no phone number, then A new profile for the child appears in the profile list within 5 seconds.

**Why it was flagged:** No 'Add family member' action, form or profile list anywhere; S2's flow only opens My appointments. The code check also found it uncovered.

**Your ruling:** 

## 28. Run 1, design critic (FT-1) and code check `criteria_mapped`

FT-1.AC3: Given A booking made for the profile 'Arjun Nair', date of birth 4 Mar 2016, under Deepa's login, when Front-desk staff open the booking in the clinic system, then The patient name field shows 'Arjun Nair' and the account holder is shown separately as 'Deepa Nair'.

**Why it was flagged:** No front-desk or clinic-system screen showing patient name separately from account holder. The code check also found it uncovered.

**Your ruling:** 

## 29. Run 1, design critic (FT-1) and code check `criteria_mapped`

FT-1.AC4: Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.

**Why it was flagged:** No step where staff open a chart from a booking; no chart screen designed. The code check also found it uncovered.

**Your ruling:** 

## 30. Run 1, design critic (FT-1)

FT-1.AC5: Given A login with two profiles, 'Asha' and 'Ravi', each with a booking, when Asha's profile is selected, then Only Asha's appointments are listed, with none of Ravi's.

**Why it was flagged:** SC-1 success state describes per-profile filtering, but SC-1 has no components, so no profile selector offers the S4 step 1 action.

**Your ruling:** 

## 31. Run 1, design critic (FT-1)

FT-1.AC6: Given A login with two profiles, Asha and Ravi, where Ravi has medical records on file, when Asha's profile is selected and she opens the records view, then Ravi's records are not displayed.

**Why it was flagged:** SC-1 records view state is described, but no component offers the records tab or a profile selector; SC-1 lists no components.

**Your ruling:** 

## 32. Run 1, design critic (FT-1) and code check `criteria_mapped`

FT-1.AC7: Given An account holder who has chosen to continue booking, when She tries to submit a booking without selecting a profile, then The booking is blocked and an error message 'Select who the visit is for' is shown.

**Why it was flagged:** No booking submission step and no 'Select who the visit is for' error state or branch. The code check also found it uncovered.

**Your ruling:** 

## 33. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC3: Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm

**Why it was flagged:** No message templates exist, so no reminder text shows 2:30 pm in Asia/Kolkata time. The code check also found it uncovered.

**Your ruling:** 

## 34. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC4: Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May

**Why it was flagged:** No reminder template exists to show the weekday and date; SC-1 shows them in the app, not in a reminder. The code check also found it uncovered.

**Your ruling:** 

## 35. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC5: Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label

**Why it was flagged:** No reminder template exists to show the time in the clinic's time zone with a zone label. The code check also found it uncovered.

**Your ruling:** 

## 36. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC7: Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report

**Why it was flagged:** No front-desk staff report screen or flow; SC-1 is a patient appointment list with no delayed-reminder listing. The code check also found it uncovered.

**Your ruling:** 

## 37. Run 1, design critic (FT-4) and code check `criteria_mapped`

FT-4.AC8: Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

**Why it was flagged:** No reminder template or send timing defined, so nothing holds a 02:00 reminder until 08:00. The code check also found it uncovered.

**Your ruling:** 

## 38. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC1: Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.

**Why it was flagged:** No doctor page, 'Join waitlist' action, date-window picker or waitlist screen exists. SC-1 only lists appointments. The code check also found it uncovered.

**Your ruling:** 

## 39. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC2: Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.

**Why it was flagged:** No doctor page is in any flow, so you can't check whether the waitlist button is hidden for doctors with free slots. The code check also found it uncovered.

**Your ruling:** 

## 40. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC3: Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.

**Why it was flagged:** There are no message templates, so no push names Dr. Rao and the slot time within 2 minutes. The code check also found it uncovered.

**Your ruling:** 

## 41. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC5: Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.

**Why it was flagged:** There are no message templates, so nothing alerts the next waitlisted patient after 30 minutes. The code check also found it uncovered.

**Your ruling:** 

## 42. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC6: Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.

**Why it was flagged:** No flow books from a notification, and no waitlist entry with a 'Fulfilled' status is shown anywhere. The code check also found it uncovered.

**Your ruling:** 

## 43. Run 1, design critic (FT-5) and code check `criteria_mapped`

FT-5.AC8: Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

**Why it was flagged:** There is no staff waitlist view. SC-1 is a patient or family appointment list with no join order or join times. The code check also found it uncovered.

**Your ruling:** 

## 44. Run 1, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC2: Given A patient who tapped Pay once and the page has shown a spinner for 10 seconds, when the patient looks at the Pay button, then the Pay button is disabled

**Why it was flagged:** No flow has a Pay tap or spinner. SC-1 has no Pay button or components, so the button can't be shown disabled. The code check also found it uncovered.

**Your ruling:** 

## 45. Run 1, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC4: Given A payment request that timed out after 30 seconds with no response from the payment provider, when the patient reopens the payment page for the same appointment, then the page shows the status of the earlier attempt (pending, paid or failed) before offering Pay

**Why it was flagged:** No payment page or reopen step. SC-1 shows no earlier attempt status (pending, paid or failed) and no branch handles a timeout. The code check also found it uncovered.

**Your ruling:** 

## 46. Run 1, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC6: Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to

**Why it was flagged:** No message templates exist, so nothing gives the refunded amount and appointment within 15 minutes. The code check also found it uncovered.

**Your ruling:** 

## 47. Run 1, design critic (FT-8) and code check `criteria_mapped`

FT-8.AC7: Given A patient whose bank returns them to the merchant page after authorising a $30 payment, when the patient lands on the page and the payment is already recorded, then the page shows the payment as paid and offers no Pay button

**Why it was flagged:** No step returns the patient from the bank. SC-1 has no paid status and no Pay button state. The code check also found it uncovered.

**Your ruling:** 

## 48. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC1: Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details

**Why it was flagged:** No patient record or insurance form exists. SC-1 has no inputs or Save action for policy number or group. The code check also found it uncovered.

**Your ruling:** 

## 49. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC2: Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number

**Why it was flagged:** No billing screen exists, so no policy number field can be pre-filled. The S2 flow only opens SC-1. The code check also found it uncovered.

**Your ruling:** 

## 50. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC3: Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group

**Why it was flagged:** No billing screen exists, so no group field can be pre-filled. The code check also found it uncovered.

**Your ruling:** 

## 51. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC4: Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"

**Why it was flagged:** No way to edit and save insurance, and no billing screen to show the updated pre-fill. The code check also found it uncovered.

**Your ruling:** 

## 52. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC5: Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input

**Why it was flagged:** No billing screen with empty, editable policy number and group fields exists. The code check also found it uncovered.

**Your ruling:** 

## 53. Run 1, design critic (FT-13) and code check `criteria_mapped`

FT-13.AC6: Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved

**Why it was flagged:** No insurance form, Save action, validation branch or error state exists in any flow. The code check also found it uncovered.

**Your ruling:** 

## 54. Run 1, surface classifier

FT-8.AC3: Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**Why it was flagged:** Classified as system, not sure. Server rejects the second payment and no charge is created, checked in records. A rejection message might also show on screen.

**Your ruling:** 

