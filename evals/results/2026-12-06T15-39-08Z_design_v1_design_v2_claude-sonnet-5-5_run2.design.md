# Design from eval run 2

## Screens

### SC-1: My appointments (home)

**Purpose.** See the appointments and records of the selected family profile and start a booking, a payment or a waitlist.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** The selected profile has no appointments yet. An empty state offers 'Book a visit'.
- **loading.** The profile switcher is shown and the appointment list is loading.
- **error.** A banner says appointments could not be loaded, with a retry link.
- **success.** Only the selected profile's appointments are listed, each with weekday, date, time and time zone label. None of the other profiles' appointments show. *(criteria: FT-1.AC5)*
- **records view.** The Records tab shows only the selected profile's records. The other profiles' records are not shown. *(criteria: FT-1.AC6)*
- **existing account after release.** The account holder's own profile is the only profile. Old bookings, with names only in notes, are listed under it unchanged. *(criteria: FT-1.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Home header | screen title; selected profile name | open Family profiles; open Clinic staff tools |
| tabs | Profile switcher | name of each profile under the login | pick a profile |
| tabs | View tabs | Appointments; Records | pick a view |
| list | Appointment list | doctor name; weekday and date; time with zone label; payment status | open payment for an appointment; open a row |
| list | Records list | record title; record date | open a record |
| button | Book a visit | label | open New booking |
| button | My waitlist | label | open My waitlist |
| empty_state | No appointments | why the list is empty | Book a visit |
| banner | Load error banner | error message | retry |

### SC-2: Family profiles

**Purpose.** See all profiles under the login and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**States**

- **empty.** Only the account holder's own profile exists. The add-family-member form is untouched.
- **loading.** The profile list is loading, or a new profile is being saved.
- **error.** A banner says the profile could not be saved. Missing name or date of birth is marked on its field.
- **success.** The new profile, such as a child with no phone number, appears in the profile list within 5 seconds. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Profiles header | screen title | back; Add family member |
| list | Profile list | profile name; date of birth; own profile or family member | open a profile |
| form | Add family member form | empty fields | submit; cancel |
| field | Name | label; required rule | type |
| field | Date of birth | label; required rule | pick a date |
| banner | Save result banner | success or error message | dismiss |

### SC-3: New booking

**Purpose.** Choose who the visit is for, pick a doctor and slot, and submit the booking.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** A form nobody has touched. The required 'Who is this visit for?' selector lists all the profiles under the login. *(criteria: FT-1.AC1)*
- **loading.** Profiles and doctors are loading, or the booking is being submitted.
- **error.** The booking is blocked and the message 'Select who the visit is for' shows on the selector. *(criteria: FT-1.AC7)*
- **success.** The booking is saved for the chosen profile and its summary shows that profile's name.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | screen title | back |
| form | Booking form | selected profile; doctor; slot | submit; cancel |
| field | Who is this visit for? | label; required rule; all profiles under the login | pick a profile |
| field | Doctor | label; doctor names | pick a doctor |
| button | View doctor availability | label | open Doctor availability |
| card | Booking summary | profile name; doctor; slot time | open it |

### SC-4: Doctor availability

**Purpose.** See whether a doctor has free slots and join the waitlist if fully booked.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. The page says so and shows a 'Join waitlist' button.
- **loading.** The doctor's slots are loading.
- **error.** A banner says slots or the waitlist join failed, with a retry link.
- **success.** The doctor has free slots. They are listed and no 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*
- **joining waitlist.** A window picker (for example 'next 14 days') opens over the page. The patient confirms to join.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor header | doctor name | back |
| list | Free slot list | slot date; slot time | pick a slot |
| empty_state | Fully booked | no free slots in the next 30 days | Join waitlist |
| button | Join waitlist | label | open the window picker |
| modal | Waitlist window picker | date window choices such as next 14 days; doctor name | confirm; cancel |
| banner | Waitlist result banner | joined or error message | open My waitlist |

### SC-5: My waitlist

**Purpose.** See waitlist entries and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**States**

- **empty.** No waitlist entries. The page says so and offers a way to find a doctor.
- **loading.** Waitlist entries are loading.
- **error.** A banner says the waitlist could not be loaded or left, with a retry link.
- **success.** The list shows an entry for the doctor, such as Dr. Rao, with status 'Waiting' and the 14-day window. *(criteria: FT-5.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | screen title | back |
| list | Waitlist entries | doctor name; status (Waiting or Fulfilled); date window | Leave waitlist; open the doctor |
| modal | Leave waitlist confirm | doctor name; that alerts will stop | confirm; cancel |
| empty_state | No waitlist entries | why the list is empty | open New booking |

### SC-6: Payment

**Purpose.** Pay the copay for one appointment once, and see what happened to the payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** Nothing paid yet. The copay amount, the appointment and an active Pay button are shown.
- **loading.** The page is loading, or the payment is being sent.
- **error.** A banner says the payment failed, for example a declined card. The patient can pay again with a different card.
- **success.** The payment shows as paid and the appointment is marked paid.
- **paying.** A spinner shows after Pay is tapped. The Pay button stays disabled, even after 10 seconds. *(criteria: FT-8.AC2)*
- **earlier attempt status.** On reopening after a timeout, the page shows the earlier attempt's status (pending, paid or failed) before it offers Pay. *(criteria: FT-8.AC4)*
- **already paid.** After the bank returns the patient and the payment is recorded, the page shows paid and has no Pay button. *(criteria: FT-8.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back |
| card | Payment summary | copay amount; appointment doctor and time; status of the latest attempt | open it |
| button | Pay | label; disabled while a payment is in progress or recorded | click |
| banner | Payment status banner | pending, paid, failed or refund message | dismiss |

### SC-7: Clinic bookings

**Purpose.** Find a booking and reach the other clinic desk tools.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**States**

- **empty.** No bookings to show. The page says so.
- **loading.** The booking list is loading.
- **error.** A banner says bookings could not be loaded, with a retry link.
- **success.** Bookings are listed, each with the patient name and the account holder name shown separately.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Desk header | screen title | back |
| list | Booking list | patient name; account holder name; doctor; appointment time | open a booking |
| button | Reminder report | label | open Reminder report |
| button | Doctor waitlists | label | open Doctor waitlist |
| empty_state | No bookings | why the list is empty | go back |

### SC-8: Booking detail

**Purpose.** Check the patient name on a booking and open the right chart or billing.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** No booking is selected, so the page has nothing to show.
- **loading.** The booking is loading.
- **error.** A banner says the booking could not be opened, with a retry link.
- **success.** The patient name field shows the profile name, for example 'Arjun Nair'. The account holder is shown separately, for example 'Deepa Nair'. *(criteria: FT-1.AC3)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | booking date and doctor | back |
| card | Booking facts | patient name; date of birth; account holder; doctor; appointment time | open chart |
| button | Open chart | label | open Patient record |
| button | Open billing | label | open Billing |

### SC-9: Patient record

**Purpose.** Open the patient's chart and save the insurance policy number and group once.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.
- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance. The insurance form is untouched.
- **loading.** The chart or the insurance save is loading.
- **error.** An error message names the policy number field when it is blank, and nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The chart opened is the booked patient's, not the account holder's. Saved policy number and group show as the saved insurance details. *(criteria: FT-1.AC4, FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Record header | patient name; date of birth | back |
| card | Saved insurance | policy number; group | edit |
| form | Insurance form | saved values if any | Save; cancel |
| field | Policy number | label; required rule; current value | type |
| field | Group | label; current value | type |

### SC-10: Billing

**Purpose.** Complete billing for a visit with saved insurance pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** Billing and saved insurance are loading, or billing is being completed.
- **error.** A banner says billing could not be completed, with a retry link.
- **success.** Billing is complete for the visit and the summary shows the policy number and group used.
- **pre-filled.** The policy number and group fields are pre-filled with the saved values, including a changed policy number. Both can be overwritten for this visit. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | patient name; visit date | back |
| form | Billing form | pre-filled insurance if saved | submit; cancel |
| field | Policy number | label; saved or typed value | type |
| field | Group | label; saved or typed value | type |

### SC-11: Reminder report

**Purpose.** See which reminders are late so staff can act before patients miss visits.

**Used by.** front-desk staff

**Serves**

- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**States**

- **empty.** No reminders are delayed. The report says so.
- **loading.** The report is loading.
- **error.** A banner says the report could not be loaded, with a retry link.
- **success.** Reminders still unsent 30 minutes after their scheduled time are listed as delayed, with the patient, appointment time and scheduled time. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | screen title | back |
| list | Delayed reminders | patient name; appointment time; scheduled reminder time; delayed label | open the booking |
| empty_state | No delayed reminders | that all reminders are on time | go back |

### SC-12: Doctor waitlist

**Purpose.** See who waits for a fully booked doctor, in the order they joined.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor. The page says so.
- **loading.** The waitlist is loading.
- **error.** A banner says the waitlist could not be loaded, with a retry link.
- **success.** All waiting patient names are listed in join order, with the join date and time of each. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | doctor name | back |
| list | Waiting patients | patient name; join date and time; date window; status | open a row |
| empty_state | No one waiting | why the list is empty | go back |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder's scheduled send time arrives
- **Timing:** immediately at the scheduled reminder time (handed to the SMS provider within 5 minutes)
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5

> Reminder: {patient_name} sees {doctor_name} on {weekday} {day_month} at {time_12h} {clinic_zone_label}. Reply to the clinic if you need to change it.

### MSG-2: Overnight appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder is due at 02:00 local time
- **Timing:** held until 08:00 local time, unless the appointment starts before 10:00
- **Satisfies:** FT-4.AC8

> Reminder: {patient_name} sees {doctor_name} on {weekday} {day_month} at {time_12h} {clinic_zone_label}.

### MSG-3: Waitlist slot opened

- **Channel:** push
- **To:** the first waiting patient on the doctor's waitlist
- **Trigger:** another patient cancels a slot with the doctor
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot opened with {doctor_name}. Body: {slot_date} at {slot_time} is free. Open the app to book it within 30 minutes.

### MSG-4: Waitlist slot offered to next patient

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the first patient was notified and has not booked the slot
- **Timing:** 30 minutes after the first patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot is open with {doctor_name}. Body: {slot_date} at {slot_time} is still free. Open the app to book it.

### MSG-5: Duplicate charge refunded

- **Channel:** email
- **To:** patient
- **Trigger:** a refund of a duplicate charge is created
- **Timing:** within 15 minutes of the refund
- **Satisfies:** FT-8.AC6

> Subject: Your duplicate charge is being refunded. Body: We charged you twice for your appointment with {doctor_name} on {appointment_date}. We started a refund of {refund_amount} for appointment {appointment_id}. You do not need to do anything.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Schedule the 08:00 reminder plus 500 others for the same hour, then read the send log. Pass if the patient's reminder has a provider hand-off timestamp of 08:05 or earlier.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders for one hour, then compare scheduled time with the SMS provider's delivery report. Pass if at least 990 are delivered within 15 minutes; this needs the provider to give delivery timestamps, which the PRD does not mention.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Hold a reminder in the queue until after the appointment start time, then check the send log and provider report. Pass if no message went to the patient and the reminder is marked not sent.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Add Patient A at 09:00 and Patient B at 09:30 with matching windows, then open a slot and read the push log. Pass if only Patient A has a notification at that point.

### FT-5.AC6

Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.

**How it would be tested.** Notify a waiting patient, book the slot within 30 minutes, then query the waitlist entry and the push log. Pass if the status is 'Fulfilled' and no later alert goes to that entry.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** Tap 'Leave waitlist' on a 'Waiting' entry, query the database, then cancel a Dr. Rao slot. Pass if the entry is gone and the push log shows no notification to that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** Send two Pay requests for A-100 within 2 seconds against the payment provider's test mode, then count charges. Pass if exactly one $30 charge exists for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Leave the first attempt for A-100 pending, then submit a second payment from a new page load and check the response and charge list. Pass if the second is rejected and no new charge exists.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for one copay on A-100, run duplicate detection, then check the refund records. Pass if a refund of the second charge is started within 1 business day with no patient action.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Decline the first attempt on A-100, then pay again with a different test card and count charges. Pass if one new $30 charge is created.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Open billing with pre-filled insurance, change the group, complete billing, then query the visit's billing record. Pass if it stores the changed group; the saved insurance on the patient record is not required to change.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC1 -->|"Taps Book a visit (empty state)"| SC3
    SC3 -->|"Picks a family profile, doctor and slot, then submits (success state)"| SC3
    SC3 -.->|"If no profile is selected on submit: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks a profile and submits again (success state)"| SC3
```

1. On My appointments (SC-1): Taps Book a visit. Next: New booking (SC-3), empty state *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks a family profile, doctor and slot, then submits. Next: New booking (SC-3), success state

*If no profile is selected on submit (from step 2):*

1. On New booking (SC-3): Submits without picking a profile. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks a profile and submits again. Next: New booking (SC-3), success state

*Criteria of FT-1, and where each one is covered:*

- FT-1.AC1 (screen): Given A logged-in account holder with 3 profiles: Deepa Nair, Arjun Nair (child) and a mother-in-law, when She starts a new booking, then The booking screen shows a required 'Who is this visit for?' selector listing all 3 profiles.
- FT-1.AC2 (screen): Given An account holder with one profile and no dependents, when She taps 'Add family member' and submits a name and date of birth for a child with no phone number, then A new profile for the child appears in the profile list within 5 seconds.
- FT-1.AC3 (screen): Given A booking made for the profile 'Arjun Nair', date of birth 4 Mar 2016, under Deepa's login, when Front-desk staff open the booking in the clinic system, then The patient name field shows 'Arjun Nair' and the account holder is shown separately as 'Deepa Nair'.
- FT-1.AC4 (screen): Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.
- FT-1.AC5 (screen): Given A login with two profiles, 'Asha' and 'Ravi', each with a booking, when Asha's profile is selected, then Only Asha's appointments are listed, with none of Ravi's.
- FT-1.AC6 (screen): Given A login with two profiles, Asha and Ravi, where Ravi has medical records on file, when Asha's profile is selected and she opens the records view, then Ravi's records are not displayed.
- FT-1.AC7 (screen): Given An account holder who has chosen to continue booking, when She tries to submit a booking without selecting a profile, then The booking is blocked and an error message 'Select who the visit is for' is shown.
- FT-1.AC8 (screen): Given An existing account with old bookings that have the patient's name only in the notes field, when The account holder opens the app after release, then The account holder's own profile is the only profile and the old bookings remain visible under it, unchanged.

### FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC2["Family profiles"]
    SC1 -->|"Opens Family profiles from the header (empty state)"| SC2
    SC2 -->|"Taps Add family member, enters name and date of birth, submits (success state)"| SC2
    SC2 -.->|"If name or date of birth is missing, or the save fails: Submits wit... (error state)"| SC2
    SC2 -.->|"Fills the missing field and submits again (success state)"| SC2
```

1. On My appointments (SC-1): Opens Family profiles from the header. Next: Family profiles (SC-2), empty state
2. On Family profiles (SC-2): Taps Add family member, enters name and date of birth, submits. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If name or date of birth is missing, or the save fails (from step 2):*

1. On Family profiles (SC-2): Submits with a missing field. Next: Family profiles (SC-2), error state
2. On Family profiles (SC-2): Fills the missing field and submits again. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Clinic bookings"]
    SC8["Booking detail"]
    SC9["Patient record"]
    SC1 -->|"Opens Clinic staff tools (success state)"| SC7
    SC7 -->|"Opens a booking from the list (success state)"| SC8
    SC8 -->|"Taps Open chart (success state)"| SC9
    SC1 -.->|"If bookings cannot be loaded: Opens Clinic staff tools (error state)"| SC7
    SC7 -.->|"Taps retry (success state)"| SC7
    SC7 -.->|"If the booking cannot be opened: Opens a booking from the list (error state)"| SC8
    SC8 -.->|"Taps retry (success state)"| SC8
```

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7), success state
2. On Clinic bookings (SC-7): Opens a booking from the list. Next: Booking detail (SC-8), success state *(criteria: FT-1.AC3)*
3. On Booking detail (SC-8): Taps Open chart. Next: Patient record (SC-9), success state *(criteria: FT-1.AC4)*

*If bookings cannot be loaded (from step 1):*

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7), error state
2. On Clinic bookings (SC-7): Taps retry. Next: Clinic bookings (SC-7), success state

*If the booking cannot be opened (from step 2):*

1. On Clinic bookings (SC-7): Opens a booking from the list. Next: Booking detail (SC-8), error state
2. On Booking detail (SC-8): Taps retry. Next: Booking detail (SC-8), success state *(criteria: FT-1.AC3)*

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks own profile in the profile switcher (success state)"| SC1
    SC1 -->|"Opens the Records tab (records view state)"| SC1
    SC1 -.->|"If existing account opens the app after release: Opens the app and... (existing account... state)"| SC1
    SC1 -.->|"If the selected profile has no appointments: Picks a profile with n... (empty state)"| SC1
    SC1 -.->|"If appointments cannot be loaded: Picks a profile (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On My appointments (SC-1): Picks own profile in the profile switcher. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*
2. On My appointments (SC-1): Opens the Records tab. Next: My appointments (SC-1), records view state *(criteria: FT-1.AC6)*

*If existing account opens the app after release (from step 1):*

1. On My appointments (SC-1): Opens the app and sees own profile with old bookings. Next: My appointments (SC-1), existing account after release state *(criteria: FT-1.AC8)*

*If the selected profile has no appointments (from step 1):*

1. On My appointments (SC-1): Picks a profile with no bookings. Next: My appointments (SC-1), empty state

*If appointments cannot be loaded (from step 1):*

1. On My appointments (SC-1): Picks a profile. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps retry. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC1 -->|"Taps Book a visit (empty state)"| SC3
    SC3 -->|"Picks the child's profile, doctor and slot, then submits (success state)"| SC3
    SC3 -.->|"If no profile is selected on submit: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks the child's profile and submits again (success state)"| SC3
```

1. On My appointments (SC-1): Taps Book a visit. Next: New booking (SC-3), empty state *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks the child's profile, doctor and slot, then submits. Next: New booking (SC-3), success state

*If no profile is selected on submit (from step 2):*

1. On New booking (SC-3): Submits without picking a profile. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks the child's profile and submits again. Next: New booking (SC-3), success state

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens the appointment list to check the appointment time (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Opens the appointment list (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On My appointments (SC-1): Opens the appointment list to check the appointment time. Next: My appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On My appointments (SC-1): Opens the appointment list. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps retry. Next: My appointments (SC-1), success state

*Criteria of FT-4, and where each one is covered:*

- FT-4.AC1 (system): Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05
- FT-4.AC2 (system): Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time
- FT-4.AC3 (message): Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm
- FT-4.AC4 (message): Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May
- FT-4.AC5 (message): Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label
- FT-4.AC6 (system): Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient
- FT-4.AC7 (screen): Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report
- FT-4.AC8 (message): Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

### FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Checks weekday, date, time and zone label on an appointment (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Opens the appointment list (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On My appointments (SC-1): Checks weekday, date, time and zone label on an appointment. Next: My appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On My appointments (SC-1): Opens the appointment list. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps retry. Next: My appointments (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks the child's profile in the switcher (success state)"| SC1
    SC1 -->|"Checks the vaccination slot time and date (success state)"| SC1
    SC1 -.->|"If the child has no appointments: Picks the child's profile in the... (empty state)"| SC1
```

1. On My appointments (SC-1): Picks the child's profile in the switcher. Next: My appointments (SC-1), success state
2. On My appointments (SC-1): Checks the vaccination slot time and date. Next: My appointments (SC-1), success state

*If the child has no appointments (from step 1):*

1. On My appointments (SC-1): Picks the child's profile in the switcher. Next: My appointments (SC-1), empty state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Clinic bookings"]
    SC11["Reminder report"]
    SC1 -->|"Opens Clinic staff tools (success state)"| SC7
    SC7 -->|"Taps Reminder report (success state)"| SC11
    SC7 -.->|"If no reminders are delayed: Taps Reminder report (empty state)"| SC11
    SC7 -.->|"If the report fails to load: Taps Reminder report (error state)"| SC11
    SC11 -.->|"Taps retry (success state)"| SC11
```

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7), success state
2. On Clinic bookings (SC-7): Taps Reminder report. Next: Reminder report (SC-11), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 2):*

1. On Clinic bookings (SC-7): Taps Reminder report. Next: Reminder report (SC-11), empty state

*If the report fails to load (from step 2):*

1. On Clinic bookings (SC-7): Taps Reminder report. Next: Reminder report (SC-11), error state
2. On Reminder report (SC-11): Taps retry. Next: Reminder report (SC-11), success state *(criteria: FT-4.AC7)*

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Checks upcoming appointments against the reminders received (success state)"| SC1
    SC1 -.->|"If the profile has no appointments: Opens the appointment list (empty state)"| SC1
```

1. On My appointments (SC-1): Checks upcoming appointments against the reminders received. Next: My appointments (SC-1), success state

*If the profile has no appointments (from step 1):*

1. On My appointments (SC-1): Opens the appointment list. Next: My appointments (SC-1), empty state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC4["Doctor availability"]
    SC5["My waitlist"]
    SC1 -->|"Taps Book a visit"| SC3
    SC3 -->|"Taps View doctor availability for Dr. Rao (empty state)"| SC4
    SC4 -->|"Taps Join waitlist (joining waitlist state)"| SC4
    SC4 -->|"Picks 'next 14 days' and confirms"| SC4
    SC4 -->|"Taps open My waitlist on the joined banner (success state)"| SC5
    SC4 -.->|"If joining the waitlist fails: Picks a window and confirms (error state)"| SC4
    SC4 -.->|"Taps retry (joining waitlist state)"| SC4
    SC4 -.->|"If the patient cancels the window picker: Taps cancel (empty state)"| SC4
```

1. On My appointments (SC-1): Taps Book a visit. Next: New booking (SC-3)
2. On New booking (SC-3): Taps View doctor availability for Dr. Rao. Next: Doctor availability (SC-4), empty state
3. On Doctor availability (SC-4): Taps Join waitlist. Next: Doctor availability (SC-4), joining waitlist state
4. On Doctor availability (SC-4): Picks 'next 14 days' and confirms. Next: Doctor availability (SC-4)
5. On Doctor availability (SC-4): Taps open My waitlist on the joined banner. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If joining the waitlist fails (from step 4):*

1. On Doctor availability (SC-4): Picks a window and confirms. Next: Doctor availability (SC-4), error state
2. On Doctor availability (SC-4): Taps retry. Next: Doctor availability (SC-4), joining waitlist state

*If the patient cancels the window picker (from step 4):*

1. On Doctor availability (SC-4): Taps cancel. Next: Doctor availability (SC-4), empty state

*Criteria of FT-5, and where each one is covered:*

- FT-5.AC1 (screen): Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.
- FT-5.AC2 (screen): Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.
- FT-5.AC3 (message): Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.
- FT-5.AC4 (system): Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.
- FT-5.AC5 (message): Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.
- FT-5.AC6 (system): Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.
- FT-5.AC7 (system): Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.
- FT-5.AC8 (screen): Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

### FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC5["My waitlist"]
    SC1 -->|"Taps My waitlist (success state)"| SC5
    SC5 -->|"Taps Leave waitlist on an entry"| SC5
    SC5 -->|"Confirms leaving, alerts stop (empty state)"| SC5
    SC1 -.->|"If the waitlist cannot be loaded: Taps My waitlist (error state)"| SC5
    SC5 -.->|"If leaving the waitlist fails: Confirms leaving (error state)"| SC5
    SC5 -.->|"If the patient cancels leaving: Taps cancel in the confirm (success state)"| SC5
```

1. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Taps Leave waitlist on an entry. Next: My waitlist (SC-5)
3. On My waitlist (SC-5): Confirms leaving; alerts stop. Next: My waitlist (SC-5), empty state

*If the waitlist cannot be loaded (from step 1):*

1. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), error state

*If leaving the waitlist fails (from step 3):*

1. On My waitlist (SC-5): Confirms leaving. Next: My waitlist (SC-5), error state

*If the patient cancels leaving (from step 3):*

1. On My waitlist (SC-5): Taps cancel in the confirm. Next: My waitlist (SC-5), success state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Clinic bookings"]
    SC12["Doctor waitlist"]
    SC1 -->|"Opens Clinic staff tools (success state)"| SC7
    SC7 -->|"Taps Doctor waitlists for Dr. Iyer (success state)"| SC12
    SC7 -.->|"If no one is waiting for the doctor: Taps Doctor waitlists (empty state)"| SC12
    SC7 -.->|"If the waitlist cannot be loaded: Taps Doctor waitlists (error state)"| SC12
```

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7), success state
2. On Clinic bookings (SC-7): Taps Doctor waitlists for Dr. Iyer. Next: Doctor waitlist (SC-12), success state *(criteria: FT-5.AC8)*

*If no one is waiting for the doctor (from step 2):*

1. On Clinic bookings (SC-7): Taps Doctor waitlists. Next: Doctor waitlist (SC-12), empty state

*If the waitlist cannot be loaded (from step 2):*

1. On Clinic bookings (SC-7): Taps Doctor waitlists. Next: Doctor waitlist (SC-12), error state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC4["Doctor availability"]
    SC1 -->|"Taps Book a visit"| SC3
    SC3 -->|"Taps View doctor availability for a fully booked doctor (empty state)"| SC4
    SC3 -.->|"If the doctor has a free slot in the next 30 days: Taps View doctor... (success state)"| SC4
    SC3 -.->|"If slots cannot be loaded: Taps View doctor availability (error state)"| SC4
```

1. On My appointments (SC-1): Taps Book a visit. Next: New booking (SC-3)
2. On New booking (SC-3): Taps View doctor availability for a fully booked doctor. Next: Doctor availability (SC-4), empty state

*If the doctor has a free slot in the next 30 days (from step 2):*

1. On New booking (SC-3): Taps View doctor availability. Next: Doctor availability (SC-4), success state *(criteria: FT-5.AC2)*

*If slots cannot be loaded (from step 2):*

1. On New booking (SC-3): Taps View doctor availability. Next: Doctor availability (SC-4), error state

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for an appointment"| SC6
    SC6 -->|"Taps Pay once (paying state)"| SC6
    SC6 -->|"Waits on the spinner, sees Pay stay disabled (paying state)"| SC6
    SC6 -->|"Sees payment confirmed as paid (success state)"| SC6
    SC6 -.->|"If the payment fails, for example a declined card: Sees the payment... (error state)"| SC6
```

1. On My appointments (SC-1): Opens payment for an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), paying state
3. On Payment (SC-6): Waits on the spinner, sees Pay stay disabled. Next: Payment (SC-6), paying state *(criteria: FT-8.AC2)*
4. On Payment (SC-6): Sees payment confirmed as paid. Next: Payment (SC-6), success state

*If the payment fails, for example a declined card (from step 3):*

1. On Payment (SC-6): Sees the payment failed banner. Next: Payment (SC-6), error state

*Criteria of FT-8, and where each one is covered:*

- FT-8.AC1 (system): Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100
- FT-8.AC2 (screen): Given A patient who tapped Pay once and the page has shown a spinner for 10 seconds, when the patient looks at the Pay button, then the Pay button is disabled
- FT-8.AC3 (system): Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge
- FT-8.AC4 (screen): Given A payment request that timed out after 30 seconds with no response from the payment provider, when the patient reopens the payment page for the same appointment, then the page shows the status of the earlier attempt (pending, paid or failed) before offering Pay
- FT-8.AC5 (system): Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking
- FT-8.AC6 (message): Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to
- FT-8.AC7 (screen): Given A patient whose bank returns them to the merchant page after authorising a $30 payment, when the patient lands on the page and the payment is already recorded, then the page shows the payment as paid and offers no Pay button
- FT-8.AC8 (system): Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

### FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for an appointment"| SC6
    SC6 -->|"Taps Pay once (paying state)"| SC6
    SC6 -->|"Sees one payment recorded as paid (success state)"| SC6
    SC6 -.->|"If the user leaves while the first attempt is pending and reopens t..."| SC1
    SC1 -.->|"Opens payment for the same appointment (earlier attempt s... state)"| SC6
```

1. On My appointments (SC-1): Opens payment for an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), paying state
3. On Payment (SC-6): Sees one payment recorded as paid. Next: Payment (SC-6), success state

*If the user leaves while the first attempt is pending and reopens the page (from step 2):*

1. On Payment (SC-6): Goes back to appointments. Next: My appointments (SC-1)
2. On My appointments (SC-1): Opens payment for the same appointment. Next: Payment (SC-6), earlier attempt status state

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for the appointment (success state)"| SC6
    SC6 -->|"Reads the refund message in the status banner (success state)"| SC6
```

1. On My appointments (SC-1): Opens payment for the appointment. Next: Payment (SC-6), success state
2. On Payment (SC-6): Reads the refund message in the status banner. Next: Payment (SC-6), success state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Reopens payment after a timeout (earlier attempt s... state)"| SC6
    SC6 -->|"Reads earlier status, then taps Pay (paying state)"| SC6
    SC6 -->|"Sees payment confirmed as paid (success state)"| SC6
    SC1 -.->|"If the bank returned the patient and the payment is already recorde... (already paid state)"| SC6
    SC6 -.->|"If the payment is declined: Sees the payment failed banner (error state)"| SC6
```

1. On My appointments (SC-1): Reopens payment after a timeout. Next: Payment (SC-6), earlier attempt status state *(criteria: FT-8.AC4)*
2. On Payment (SC-6): Reads earlier status, then taps Pay. Next: Payment (SC-6), paying state
3. On Payment (SC-6): Sees payment confirmed as paid. Next: Payment (SC-6), success state

*If the bank returned the patient and the payment is already recorded (from step 1):*

1. On My appointments (SC-1): Opens payment for the appointment. Next: Payment (SC-6), already paid state *(criteria: FT-8.AC7)*

*If the payment is declined (from step 2):*

1. On Payment (SC-6): Sees the payment failed banner. Next: Payment (SC-6), error state

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Clinic bookings"]
    SC8["Booking detail"]
    SC9["Patient record"]
    SC1 -->|"Opens Clinic staff tools"| SC7
    SC7 -->|"Opens a booking"| SC8
    SC8 -->|"Taps Open chart"| SC9
    SC9 -->|"Enters policy number and group, taps Save (success state)"| SC9
    SC9 -.->|"If the policy number is blank: Taps Save with policy number blank (error state)"| SC9
    SC9 -.->|"Types the policy number and taps Save (success state)"| SC9
```

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7)
2. On Clinic bookings (SC-7): Opens a booking. Next: Booking detail (SC-8)
3. On Booking detail (SC-8): Taps Open chart. Next: Patient record (SC-9)
4. On Patient record (SC-9): Enters policy number and group, taps Save. Next: Patient record (SC-9), success state *(criteria: FT-13.AC1)*

*If the policy number is blank (from step 4):*

1. On Patient record (SC-9): Taps Save with policy number blank. Next: Patient record (SC-9), error state *(criteria: FT-13.AC6)*
2. On Patient record (SC-9): Types the policy number and taps Save. Next: Patient record (SC-9), success state *(criteria: FT-13.AC1)*

*Criteria of FT-13, and where each one is covered:*

- FT-13.AC1 (screen): Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
- FT-13.AC2 (screen): Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
- FT-13.AC3 (screen): Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
- FT-13.AC4 (screen): Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
- FT-13.AC5 (screen): Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
- FT-13.AC6 (screen): Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
- FT-13.AC7 (system): Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

### FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Clinic bookings"]
    SC8["Booking detail"]
    SC10["Billing"]
    SC1 -->|"Opens Clinic staff tools"| SC7
    SC7 -->|"Opens a booking"| SC8
    SC8 -->|"Taps Open billing (pre-filled state)"| SC10
    SC10 -->|"Overwrites group if needed and submits billing (success state)"| SC10
    SC8 -.->|"If the patient has no saved insurance: Taps Open billing (empty state)"| SC10
    SC10 -.->|"Types policy number and group, submits billing (success state)"| SC10
```

1. On My appointments (SC-1): Opens Clinic staff tools. Next: Clinic bookings (SC-7)
2. On Clinic bookings (SC-7): Opens a booking. Next: Booking detail (SC-8)
3. On Booking detail (SC-8): Taps Open billing. Next: Billing (SC-10), pre-filled state *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*
4. On Billing (SC-10): Overwrites group if needed and submits billing. Next: Billing (SC-10), success state

*If the patient has no saved insurance (from step 3):*

1. On Booking detail (SC-8): Taps Open billing. Next: Billing (SC-10), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-10): Types policy number and group, submits billing. Next: Billing (SC-10), success state
