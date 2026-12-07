# Design from eval run 1

## Screens

### SC-1: My appointments (home)

**Purpose.** See the appointments and records of the selected family profile.

**Used by.** a couple sharing a phone

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

**States**

- **empty.** The selected profile has no appointments yet. The empty state offers a way to book.
- **loading.** Profile switcher and list show a loading indicator while appointments load.
- **error.** A banner says appointments could not load, with a retry link.
- **success.** Only the selected profile's appointments are listed. A profile with only old bookings shows them unchanged under the account holder's own profile. *(criteria: FT-1.AC5, FT-1.AC8)*
- **records view.** The records tab shows only the selected profile's records. No other profile's records appear. *(criteria: FT-1.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Appointments header | screen title; selected profile name | start a new booking |
| field | Profile switcher | profiles under this login; selected profile | pick a profile |
| tabs | Appointments and records tabs | Appointments; Records | pick a view |
| list | Appointment list | doctor; date and time; status | open an appointment |
| list | Records list | record title; record date | open a record |
| button | Family profiles button | Family profiles | go to family profiles |
| button | Find a doctor button | Find a doctor | go to doctor page |
| button | My waitlist button | My waitlist | go to my waitlist |
| button | Clinic staff home button | Clinic staff home | go to clinic staff home |

### SC-2: Family profiles

**Purpose.** See the people under this login and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's own profile is listed. The add family member form is untouched.
- **loading.** The profile list shows a loading indicator; after submit the form shows it is saving.
- **error.** A banner says the profile could not be added. Missing name or date of birth is flagged on its field.
- **success.** The new profile, such as a child with no phone number, appears in the profile list within 5 seconds. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Family profiles header | screen title | back |
| list | Profile list | profile name; date of birth | add family member |
| form | Add family member form | name; date of birth | submit; cancel |
| field | Name field | name, required | type |
| field | Date of birth field | date of birth, required | pick a date |
| banner | Result banner | success or error note | dismiss |

### SC-3: New booking

**Purpose.** Choose who the visit is for and book it.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.
- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**States**

- **empty.** A booking form nobody has touched. The required 'Who is this visit for?' selector lists all profiles under the login. *(criteria: FT-1.AC1)*
- **loading.** The form shows a loading indicator while profiles and slots load or the booking is sent.
- **error.** The booking is blocked and the message 'Select who the visit is for' shows at the selector. *(criteria: FT-1.AC7)*
- **success.** The booking is made for the chosen profile, and the profile's name is shown on the confirmation.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | New booking header | screen title | back |
| form | Booking form | who the visit is for; doctor; date and time | submit; cancel |
| field | Who is this visit for selector | all profiles under the login; required rule | pick a profile |
| field | Slot field | available date and time | pick a slot |
| banner | Booking error banner | error message | dismiss |

### SC-4: Doctor page

**Purpose.** See a doctor's availability and join the waitlist if fully booked.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. The Join waitlist button and date window choice are shown.
- **loading.** Doctor details and slots show a loading indicator.
- **error.** A banner says the doctor's availability or the waitlist join failed, with a retry link.
- **success.** The doctor has at least one free slot in the next 30 days. Slots are listed and no Join waitlist button is shown. *(criteria: FT-5.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor header | doctor name; specialty | back |
| list | Free slots list | slot date and time | book a slot |
| empty_state | Fully booked note | no free slots in the next 30 days | join waitlist |
| form | Join waitlist form | date window choices such as next 14 days | submit; cancel |
| field | Date window field | date window, required | pick a window |
| button | Join waitlist button | Join waitlist | open join form |

### SC-5: My waitlist

**Purpose.** See waitlist entries and their status, and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The patient is on no waitlists. The empty state points to finding a doctor.
- **loading.** The entries list shows a loading indicator.
- **error.** A banner says the waitlist could not load or leaving failed.
- **success.** The entry for the doctor shows status 'Waiting' and the chosen window, such as 14 days. *(criteria: FT-5.AC1)*
- **fulfilled.** After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts. *(criteria: FT-5.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | screen title | back |
| list | Waitlist entries | doctor name; date window; status | leave waitlist; open the doctor page |
| modal | Leave waitlist confirm | doctor name; alerts will stop | confirm; cancel |
| empty_state | No waitlists note | not on any waitlist | find a doctor |

### SC-6: Payment

**Purpose.** Pay the copay once and see what happened to the payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** A payment page not yet submitted. It shows the appointment and copay amount with an active Pay button.
- **loading.** After Pay is tapped a spinner shows and the Pay button is disabled, including after 10 seconds. *(criteria: FT-8.AC2)*
- **error.** A banner says the payment failed, such as a declined card, and Pay is offered again.
- **success.** The payment shows as paid and there is no Pay button. This also shows when the bank returns the patient after authorising. *(criteria: FT-8.AC7)*
- **earlier attempt status.** After a timed-out request, the page first shows the earlier attempt as pending, paid or failed before offering Pay. *(criteria: FT-8.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back |
| card | Payment summary | appointment; copay amount; payment status |  |
| banner | Payment status banner | status of earlier attempt; refund note if a duplicate was refunded | dismiss |
| button | Pay button | Pay | pay |

### SC-7: Booking detail

**Purpose.** Check the booking's patient name and account holder, and open the chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** No booking is selected. The screen asks staff to pick a booking.
- **loading.** Booking details show a loading indicator.
- **error.** A banner says the booking could not be opened.
- **success.** The patient name field shows the actual patient, such as 'Arjun Nair'. The account holder, 'Deepa Nair', is shown separately. *(criteria: FT-1.AC3)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | screen title; booking date and time | back |
| card | Booking card | patient name; date of birth; account holder; doctor; date and time | open chart |
| button | Open chart button | Open chart | open patient record |
| button | Open billing button | Billing | open billing screen |

### SC-8: Patient record

**Purpose.** Read the patient's chart and save insurance details once.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.
- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**States**

- **empty.** The insurance form is untouched with no saved policy number or group.
- **loading.** The chart and insurance details show a loading indicator.
- **error.** An error message names the policy number field when it is blank, and nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The chart shown is the booked patient's own, not the account holder's. Saved policy number and group appear as the patient's insurance details. *(criteria: FT-1.AC4, FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Patient header | patient name; date of birth | back |
| card | Chart summary | patient's chart details | open it |
| card | Saved insurance card | policy number; group | edit |
| form | Insurance form | policy number; group | submit; cancel |
| field | Policy number field | policy number, required | type |
| field | Group field | group | type |

### SC-9: Billing

**Purpose.** Bill a visit with insurance details pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** The billing form shows a loading indicator while saved details load or billing is completed.
- **error.** A banner says billing could not be completed or a required field is missing.
- **success.** The policy number and group fields are pre-filled with the saved values, including a newly changed policy number. Staff can overwrite them for this visit. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | screen title; patient name; visit date | back |
| form | Billing form | policy number; group; visit charges | submit; cancel |
| field | Billing policy number field | saved policy number if any | type |
| field | Billing group field | saved group if any | type |

### SC-10: Doctor waitlist (staff)

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** Nobody is waiting for this doctor.
- **loading.** The waitlist shows a loading indicator.
- **error.** A banner says the waitlist could not load, with a retry link.
- **success.** All waiting patient names are listed in join order, each with the join date and time. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Staff waitlist header | doctor name; number waiting | back |
| list | Waiting patients list | patient name; join date and time; date window |  |

### SC-11: Reminder report

**Purpose.** Spot reminders that are late so staff can act before no-shows.

**Used by.** front-desk staff

**Serves**

- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report shows a loading indicator.
- **error.** A banner says the report could not load.
- **success.** Reminders still unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | screen title | back |
| list | Delayed reminders list | patient name; appointment time; scheduled send time; status 'Delayed' | open the booking |

### SC-12: Clinic staff home

**Purpose.** Front-desk staff start here to open a booking, a doctor's waitlist or the reminder report.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.
- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** There are no bookings to show. The reports and waitlist buttons are still available.
- **loading.** The bookings list shows a loading indicator.
- **error.** A banner says the clinic bookings could not load, with a retry link.
- **success.** Today's bookings are listed with patient name and time, next to buttons for the reminder report and the doctor waitlist.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Clinic home header | screen title | back |
| list | Clinic bookings list | patient name; doctor; date and time | open a booking |
| button | Reminder report button | Reminder report | open the reminder report |
| button | Doctor waitlist button | Doctor waitlist | open a doctor's waitlist |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder's scheduled send time arrives
- **Timing:** at the scheduled reminder time, for example 2 hours before the appointment
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5

> Reminder: {patient_name} sees {doctor_name} on {weekday} {date} at {appointment_time} {clinic_zone_label} (clinic time).

### MSG-2: Overnight appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder is due at 02:00 local time
- **Timing:** held until 08:00 local time, unless the appointment starts before 10:00, then sent immediately
- **Satisfies:** FT-4.AC8

> Reminder: {patient_name} sees {doctor_name} on {weekday} {date} at {appointment_time} {clinic_zone_label} (clinic time).

### MSG-3: Waitlist slot open

- **Channel:** push
- **To:** the waiting patient
- **Trigger:** another patient cancels a slot with the doctor on the waitlist
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot opened with {doctor_name} Body: {slot_time} is free. Open the app to book it within 30 minutes.

### MSG-4: Waitlist slot passed on

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the first notified patient has not booked the slot after 30 minutes
- **Timing:** 30 minutes after the first patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot is open with {doctor_name} Body: {slot_time} is free now. Open the app to book it.

### MSG-5: Duplicate charge refunded

- **Channel:** email
- **To:** patient
- **Trigger:** a refund of a duplicate charge is created
- **Timing:** within 15 minutes of the refund being created
- **Satisfies:** FT-8.AC6

> Subject: Your duplicate charge is being refunded Body: We charged you twice for your appointment with {doctor_name} on {appointment_date} ({appointment_id}). We have started a refund of {refund_amount}. You don't need to do anything.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Schedule the 08:00 reminder plus 500 others for the same hour, then read the SMS provider hand-off log. Pass if the test patient's reminder is handed over by 08:05.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders scheduled in one hour. Compare the provider delivery report with scheduled times. Pass if at least 990 are delivered within 15 minutes.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Block sending for a reminder until after the appointment start, then check the provider log. Pass if no SMS is handed over for it after the start time.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Add Patient A at 09:00 and B at 09:30 with matching windows, open a slot, and read the notification log. Pass if only A has a notification at first.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** Tap 'Leave waitlist' on a Waiting entry, query the database, then open and cancel a Dr. Rao slot. Pass if the entry is gone and no notification is logged for that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** Tap Pay twice within 2 seconds on a $30 copay for A-100, then check the payment provider's charges and database. Pass if exactly one $30 charge exists for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Keep a first attempt for A-100 pending, then submit a second payment from a fresh page load. Pass if it is rejected and the charge count for A-100 stays the same.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for one copay on A-100, then check refund records. Pass if a refund of the second charge starts within 1 business day with no patient action.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Fail a first attempt with a declined test card, then pay again with a different card. Pass if exactly one new $30 charge is created.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Pre-fill billing from saved insurance, overwrite the group, complete billing, and query that visit's billing record. Pass if it stores the overwritten group.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC1 -->|"Taps start a new booking (empty state)"| SC3
    SC3 -->|"Picks the child in 'Who is this visit for?'"| SC3
    SC3 -->|"Picks a slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If no profile is selected: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks the child in the selector"| SC3
```

1. On My appointments (SC-1): Taps start a new booking. Next: New booking (SC-3), empty state *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks the child in 'Who is this visit for?'. Next: New booking (SC-3)
3. On New booking (SC-3): Picks a slot. Next: New booking (SC-3)
4. On New booking (SC-3): Submits the booking. Next: New booking (SC-3), success state

*If no profile is selected (from step 4):*

1. On New booking (SC-3): Submits without picking a profile. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks the child in the selector. Next: New booking (SC-3)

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
    SC1 -->|"Taps Family profiles (empty state)"| SC2
    SC2 -->|"Types name and picks date of birth"| SC2
    SC2 -->|"Submits the add family member form (success state)"| SC2
    SC2 -.->|"If name or date of birth is missing, or saving fails: Submits the f... (error state)"| SC2
    SC2 -.->|"Fills the flagged field and submits again (success state)"| SC2
```

1. On My appointments (SC-1): Taps Family profiles. Next: Family profiles (SC-2), empty state
2. On Family profiles (SC-2): Types name and picks date of birth. Next: Family profiles (SC-2)
3. On Family profiles (SC-2): Submits the add family member form. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If name or date of birth is missing, or saving fails (from step 3):*

1. On Family profiles (SC-2): Submits the form with a missing field. Next: Family profiles (SC-2), error state
2. On Family profiles (SC-2): Fills the flagged field and submits again. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC12["Clinic staff home"]
    SC7["Booking detail"]
    SC8["Patient record"]
    SC1 -->|"Taps Clinic staff home (success state)"| SC12
    SC12 -->|"Opens a booking from the clinic bookings list (success state)"| SC7
    SC7 -->|"Taps Open chart (success state)"| SC8
    SC12 -.->|"If the booking cannot be opened: Opens a booking from the clinic bo... (error state)"| SC7
```

1. On My appointments (SC-1): Taps Clinic staff home. Next: Clinic staff home (SC-12), success state
2. On Clinic staff home (SC-12): Opens a booking from the clinic bookings list. Next: Booking detail (SC-7), success state *(criteria: FT-1.AC3)*
3. On Booking detail (SC-7): Taps Open chart. Next: Patient record (SC-8), success state *(criteria: FT-1.AC4)*

*If the booking cannot be opened (from step 2):*

1. On Clinic staff home (SC-12): Opens a booking from the clinic bookings list. Next: Booking detail (SC-7), error state

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens the app and sees own profile's appointments (success state)"| SC1
    SC1 -->|"Picks own profile in the switcher (success state)"| SC1
    SC1 -->|"Opens the Records tab (records view state)"| SC1
    SC1 -.->|"If appointments fail to load: Opens the app and sees the load error (error state)"| SC1
    SC1 -.->|"Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Opens the app and sees own profile's appointments. Next: My appointments (SC-1), success state *(criteria: FT-1.AC8)*
2. On My appointments (SC-1): Picks own profile in the switcher. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*
3. On My appointments (SC-1): Opens the Records tab. Next: My appointments (SC-1), records view state *(criteria: FT-1.AC6)*

*If appointments fail to load (from step 1):*

1. On My appointments (SC-1): Opens the app and sees the load error. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["New booking"]
    SC1 -->|"Taps start a new booking (empty state)"| SC3
    SC3 -->|"Picks the child's profile"| SC3
    SC3 -->|"Picks a slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If no profile is selected: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks the child's profile"| SC3
```

1. On My appointments (SC-1): Taps start a new booking. Next: New booking (SC-3), empty state *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks the child's profile. Next: New booking (SC-3)
3. On New booking (SC-3): Picks a slot. Next: New booking (SC-3)
4. On New booking (SC-3): Submits the booking. Next: New booking (SC-3), success state

*If no profile is selected (from step 4):*

1. On New booking (SC-3): Submits without picking a profile. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks the child's profile. Next: New booking (SC-3)

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Checks the upcoming appointment in the list (success state)"| SC1
```

1. On My appointments (SC-1): Checks the upcoming appointment in the list. Next: My appointments (SC-1), success state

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
    SC1 -->|"Checks the appointment date and time in the app (success state)"| SC1
```

1. On My appointments (SC-1): Checks the appointment date and time in the app. Next: My appointments (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks the child's profile and checks the vaccination slot (success state)"| SC1
```

1. On My appointments (SC-1): Picks the child's profile and checks the vaccination slot. Next: My appointments (SC-1), success state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC12["Clinic staff home"]
    SC11["Reminder report"]
    SC1 -->|"Taps Clinic staff home (success state)"| SC12
    SC12 -->|"Opens the reminder report (success state)"| SC11
    SC11 -->|"Opens a delayed reminder's booking to act on it (success state)"| SC11
    SC12 -.->|"If no reminders are delayed: Opens the reminder report (empty state)"| SC11
    SC12 -.->|"If the report could not load: Opens the reminder report (error state)"| SC11
```

1. On My appointments (SC-1): Taps Clinic staff home. Next: Clinic staff home (SC-12), success state
2. On Clinic staff home (SC-12): Opens the reminder report. Next: Reminder report (SC-11), success state *(criteria: FT-4.AC7)*
3. On Reminder report (SC-11): Opens a delayed reminder's booking to act on it. Next: Reminder report (SC-11), success state

*If no reminders are delayed (from step 2):*

1. On Clinic staff home (SC-12): Opens the reminder report. Next: Reminder report (SC-11), empty state

*If the report could not load (from step 2):*

1. On Clinic staff home (SC-12): Opens the reminder report. Next: Reminder report (SC-11), error state

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Checks the appointment in the app instead of a own calendar (success state)"| SC1
```

1. On My appointments (SC-1): Checks the appointment in the app instead of a own calendar. Next: My appointments (SC-1), success state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor (empty state)"| SC4
    SC4 -->|"Taps Join waitlist"| SC4
    SC4 -->|"Picks 'next 14 days' and submits (success state)"| SC5
    SC4 -.->|"If no date window is picked: Submits without a window (error state)"| SC4
    SC4 -.->|"Picks a window and submits again (success state)"| SC5
    SC4 -.->|"If joining the waitlist fails: Submits the window (error state)"| SC4
```

1. On My appointments (SC-1): Taps Find a doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Taps Join waitlist. Next: Doctor page (SC-4)
3. On Doctor page (SC-4): Picks 'next 14 days' and submits. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If no date window is picked (from step 3):*

1. On Doctor page (SC-4): Submits without a window. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Picks a window and submits again. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If joining the waitlist fails (from step 3):*

1. On Doctor page (SC-4): Submits the window. Next: Doctor page (SC-4), error state

*Criteria of FT-5, and where each one is covered:*

- FT-5.AC1 (screen): Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.
- FT-5.AC2 (screen): Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.
- FT-5.AC3 (message): Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.
- FT-5.AC4 (system): Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.
- FT-5.AC5 (message): Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.
- FT-5.AC6 (screen): Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.
- FT-5.AC7 (system): Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.
- FT-5.AC8 (screen): Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

### FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC5["My waitlist"]
    SC4["Doctor page"]
    SC3["New booking"]
    SC1 -->|"Taps My waitlist (success state)"| SC5
    SC5 -->|"Opens the doctor page from the entry after the alert (success state)"| SC4
    SC4 -->|"Taps the freed slot to book it"| SC3
    SC3 -->|"Picks who the visit is for and submits (success state)"| SC3
    SC3 -->|"Goes back to My appointments"| SC1
    SC1 -->|"Taps My waitlist (fulfilled state)"| SC5
    SC1 -.->|"If the waitlist cannot load: Taps My waitlist (error state)"| SC5
```

1. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Opens the doctor page from the entry after the alert. Next: Doctor page (SC-4), success state
3. On Doctor page (SC-4): Taps the freed slot to book it. Next: New booking (SC-3)
4. On New booking (SC-3): Picks who the visit is for and submits. Next: New booking (SC-3), success state
5. On New booking (SC-3): Goes back to My appointments. Next: My appointments (SC-1)
6. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), fulfilled state *(criteria: FT-5.AC6)*

*If the waitlist cannot load (from step 1):*

1. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), error state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC12["Clinic staff home"]
    SC10["Doctor waitlist (staff)"]
    SC1 -->|"Taps Clinic staff home (success state)"| SC12
    SC12 -->|"Opens Dr. Iyer's waitlist (success state)"| SC10
    SC12 -.->|"If nobody is waiting for the doctor: Opens the doctor waitlist (empty state)"| SC10
    SC12 -.->|"If the waitlist cannot load: Opens the doctor waitlist (error state)"| SC10
```

1. On My appointments (SC-1): Taps Clinic staff home. Next: Clinic staff home (SC-12), success state
2. On Clinic staff home (SC-12): Opens Dr. Iyer's waitlist. Next: Doctor waitlist (staff) (SC-10), success state *(criteria: FT-5.AC8)*

*If nobody is waiting for the doctor (from step 2):*

1. On Clinic staff home (SC-12): Opens the doctor waitlist. Next: Doctor waitlist (staff) (SC-10), empty state

*If the waitlist cannot load (from step 2):*

1. On Clinic staff home (SC-12): Opens the doctor waitlist. Next: Doctor waitlist (staff) (SC-10), error state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor (empty state)"| SC4
    SC4 -->|"Sees fully booked note and taps Join waitlist"| SC4
    SC4 -->|"Picks a date window and submits (success state)"| SC5
    SC1 -.->|"If the doctor has a free slot in the next 30 days: Taps Find a doctor (success state)"| SC4
    SC1 -.->|"If the doctor's availability fails to load: Taps Find a doctor (error state)"| SC4
```

1. On My appointments (SC-1): Taps Find a doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Sees fully booked note and taps Join waitlist. Next: Doctor page (SC-4)
3. On Doctor page (SC-4): Picks a date window and submits. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the doctor has a free slot in the next 30 days (from step 1):*

1. On My appointments (SC-1): Taps Find a doctor. Next: Doctor page (SC-4), success state *(criteria: FT-5.AC2)*

*If the doctor's availability fails to load (from step 1):*

1. On My appointments (SC-1): Taps Find a doctor. Next: Doctor page (SC-4), error state

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens the appointment to pay"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Waits and sees Pay stay disabled until the result (success state)"| SC6
    SC6 -.->|"If the payment fails, such as a declined card: Sees the payment fai... (error state)"| SC6
    SC6 -.->|"Taps Pay again (loading state)"| SC6
```

1. On My appointments (SC-1): Opens the appointment to pay. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), loading state *(criteria: FT-8.AC2)*
3. On Payment (SC-6): Waits and sees Pay stay disabled until the result. Next: Payment (SC-6), success state

*If the payment fails, such as a declined card (from step 2):*

1. On Payment (SC-6): Sees the payment failed, with Pay offered again. Next: Payment (SC-6), error state
2. On Payment (SC-6): Taps Pay again. Next: Payment (SC-6), loading state *(criteria: FT-8.AC2)*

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
    SC1 -->|"Opens the appointment to pay"| SC6
    SC6 -->|"Taps Pay (loading state)"| SC6
    SC6 -->|"Waits for the one charge to confirm (success state)"| SC6
    SC6 -.->|"If the patient taps Pay twice in quick succession: Taps Pay a secon... (loading state)"| SC6
    SC6 -.->|"If the patient reopens the page while the first attempt is pending:... (earlier attempt s... state)"| SC6
```

1. On My appointments (SC-1): Opens the appointment to pay. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay. Next: Payment (SC-6), loading state
3. On Payment (SC-6): Waits for the one charge to confirm. Next: Payment (SC-6), success state

*If the patient taps Pay twice in quick succession (from step 2):*

1. On Payment (SC-6): Taps Pay a second time while the spinner shows. Next: Payment (SC-6), loading state

*If the patient reopens the page while the first attempt is pending (from step 2):*

1. On Payment (SC-6): Reopens the payment page. Next: Payment (SC-6), earlier attempt status state *(criteria: FT-8.AC4)*

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens the appointment that was charged twice (success state)"| SC6
    SC6 -->|"Reads the paid status and the duplicate refund note (success state)"| SC6
    SC6 -->|"Dismisses the refund note (success state)"| SC6
```

1. On My appointments (SC-1): Opens the appointment that was charged twice. Next: Payment (SC-6), success state
2. On Payment (SC-6): Reads the paid status and the duplicate refund note. Next: Payment (SC-6), success state
3. On Payment (SC-6): Dismisses the refund note. Next: Payment (SC-6), success state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Reopens the appointment after a timed-out payment (earlier attempt s... state)"| SC6
    SC6 -->|"Sees the earlier attempt failed and taps Pay (loading state)"| SC6
    SC6 -.->|"If the bank returns the patient after authorising and the payment i... (success state)"| SC6
```

1. On My appointments (SC-1): Reopens the appointment after a timed-out payment. Next: Payment (SC-6), earlier attempt status state *(criteria: FT-8.AC4)*
2. On Payment (SC-6): Sees the earlier attempt failed and taps Pay. Next: Payment (SC-6), loading state

*If the bank returns the patient after authorising and the payment is recorded (from step 2):*

1. On Payment (SC-6): Lands back on the payment page and sees it is paid. Next: Payment (SC-6), success state *(criteria: FT-8.AC7)*

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Booking detail"]
    SC8["Patient record"]
    SC1 -->|"Opens a booking from the list (success state)"| SC7
    SC7 -->|"Taps Open chart (empty state)"| SC8
    SC8 -->|"Enters policy number and group, taps Save (success state)"| SC8
    SC8 -.->|"If the policy number is left blank: Taps Save with policy number blank (error state)"| SC8
    SC8 -.->|"Types the policy number and taps Save (success state)"| SC8
```

1. On My appointments (SC-1): Opens a booking from the list. Next: Booking detail (SC-7), success state
2. On Booking detail (SC-7): Taps Open chart. Next: Patient record (SC-8), empty state
3. On Patient record (SC-8): Enters policy number and group, taps Save. Next: Patient record (SC-8), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 3):*

1. On Patient record (SC-8): Taps Save with policy number blank. Next: Patient record (SC-8), error state *(criteria: FT-13.AC6)*
2. On Patient record (SC-8): Types the policy number and taps Save. Next: Patient record (SC-8), success state *(criteria: FT-13.AC1)*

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
    SC7["Booking detail"]
    SC9["Billing"]
    SC8["Patient record"]
    SC1 -->|"Opens a booking from the list (success state)"| SC7
    SC7 -->|"Taps Billing (success state)"| SC9
    SC7 -.->|"If the patient has no saved insurance: Taps Billing (empty state)"| SC9
    SC7 -.->|"If front desk changes the saved policy number first: Taps Open chart (success state)"| SC8
    SC8 -.->|"Edits policy number and taps Save (success state)"| SC8
    SC8 -.->|"Goes back to the booking (success state)"| SC7
    SC7 -.->|"Taps Billing (success state)"| SC9
```

1. On My appointments (SC-1): Opens a booking from the list. Next: Booking detail (SC-7), success state
2. On Booking detail (SC-7): Taps Billing. Next: Billing (SC-9), success state *(criteria: FT-13.AC2, FT-13.AC3)*

*If the patient has no saved insurance (from step 2):*

1. On Booking detail (SC-7): Taps Billing. Next: Billing (SC-9), empty state *(criteria: FT-13.AC5)*

*If front desk changes the saved policy number first (from step 2):*

1. On Booking detail (SC-7): Taps Open chart. Next: Patient record (SC-8), success state
2. On Patient record (SC-8): Edits policy number and taps Save. Next: Patient record (SC-8), success state
3. On Patient record (SC-8): Goes back to the booking. Next: Booking detail (SC-7), success state
4. On Booking detail (SC-7): Taps Billing. Next: Billing (SC-9), success state *(criteria: FT-13.AC4)*
