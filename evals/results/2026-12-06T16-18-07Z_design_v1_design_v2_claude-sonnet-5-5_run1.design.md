# Design from eval run 1

## Screens

### SC-1: My appointments (home)

**Purpose.** See the selected person's appointments and records, and reach booking, family profiles, waitlist, payment and the clinic desk.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** The selected profile has no appointments yet, with one action to book a visit.
- **loading.** The profile switcher is shown and the appointment rows are loading.
- **error.** A banner says appointments could not be loaded, with a retry link.
- **success.** Only the selected profile's appointments are listed with day, date, time and zone label. Old bookings stay visible under the account holder's own profile, unchanged. *(criteria: FT-1.AC5, FT-1.AC8)*
- **records view.** The records tab shows only the selected profile's records, none from other profiles on the login. *(criteria: FT-1.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Home header | screen title; selected person's name | open family profiles |
| field | Profile switcher | profiles under this login; current selection | pick a profile |
| tabs | Appointments and records tabs | Appointments; Records | pick a view |
| list | Appointment list | doctor; weekday and date; time with zone label; payment status | open payment for an appointment |
| list | Records list | record title; record date | open a record |
| button | Book a visit | label | start a new booking |
| button | Find a doctor | label | open doctor page |
| button | My waitlist | label | open my waitlist |
| button | Clinic desk | label | open clinic staff tools |

### SC-2: Book a visit

**Purpose.** Choose who the visit is for and submit a booking.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** A booking form nobody has touched yet, with a required 'Who is this visit for?' selector listing every profile under the login. *(criteria: FT-1.AC1)*
- **loading.** The form shows while profiles and slots load, and submit is waiting.
- **error.** The booking is blocked and the message 'Select who the visit is for' shows next to the selector. *(criteria: FT-1.AC7)*
- **success.** The booking is confirmed with the chosen person's name, doctor and slot.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | screen title | back |
| form | Booking form | person, doctor and slot choices | submit booking; cancel |
| field | Who is this visit for? | label; required rule; all profiles under the login | pick a profile |
| field | Slot choice | doctor; free slots | pick a slot |
| banner | Booking error banner | error message | dismiss |
| card | Booking confirmation | patient name; doctor; slot time | open appointments |

### SC-3: Family profiles

**Purpose.** See the profiles under this login and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's own profile is listed, with an 'Add family member' action. The add form is untouched.
- **loading.** The profile list is loading, or a new profile is being saved.
- **error.** A banner says the profile could not be saved, and the form keeps what was typed.
- **success.** The new profile appears in the profile list within 5 seconds of submitting. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Profiles header | screen title | back |
| list | Profile list | name; date of birth; own or family member | open a profile; add a row |
| form | Add family member form | name and date of birth fields, no phone number needed | submit; cancel |
| field | Name | label; required rule | type |
| field | Date of birth | label; required rule | pick a date |
| banner | Profile message banner | save error or success note | dismiss |

### SC-4: Doctor page

**Purpose.** See a doctor's free slots and join the waitlist when there are none.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. A 'Join waitlist' button and a date window choice are shown.
- **loading.** The doctor's details and slots are loading.
- **error.** A banner says the doctor's availability could not be loaded, with a retry link.
- **success.** The doctor has free slots in the next 30 days. Slots are listed and no 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor header | doctor name; specialty | back |
| list | Free slot list | date; time | open a slot to book |
| empty_state | Fully booked note | sentence saying no free slots in 30 days | join waitlist |
| field | Date window | window choices such as next 14 days | pick a window |
| button | Join waitlist | label | join the waitlist for this doctor |
| banner | Availability error banner | error message | dismiss |

### SC-5: My waitlist

**Purpose.** See waitlist entries and their status, and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**States**

- **empty.** No waitlist entries yet, with a way to find a doctor.
- **loading.** Waitlist entries are loading.
- **error.** A banner says the waitlist could not be loaded or the entry could not be changed.
- **success.** The list shows an entry for the doctor with status 'Waiting' and the chosen date window, such as 14 days. *(criteria: FT-5.AC1)*
- **fulfilled.** After the patient books the offered slot within 30 minutes, the entry shows status 'Fulfilled' and gets no more alerts. *(criteria: FT-5.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | screen title | back |
| list | Waitlist entries | doctor; date window; status | leave waitlist; open the doctor page |
| modal | Leave waitlist confirmation | question about leaving the doctor's waitlist; no more alerts for that doctor | confirm; cancel |
| empty_state | No waitlist entries | sentence saying nothing is on the waitlist | find a doctor |
| banner | Waitlist message banner | error or success note | dismiss |

### SC-6: Payment

**Purpose.** Pay a copay once and see what happened to an earlier payment attempt.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** Nothing paid or pending yet. The copay amount, the appointment and an enabled Pay button are shown.
- **loading.** After Pay is tapped a spinner shows and the Pay button is disabled, including after 10 seconds. *(criteria: FT-8.AC2)*
- **error.** A banner says the payment failed, such as a declined card, and Pay is offered again.
- **success.** The payment shows as paid and no Pay button is offered, including when the patient returns from the bank page with the payment already recorded. *(criteria: FT-8.AC7)*
- **earlier attempt found.** After a timeout or reopening the page, the status of the earlier attempt (pending, paid or failed) shows before Pay is offered. *(criteria: FT-8.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back |
| card | Copay summary | appointment; copay amount; payment status |  |
| banner | Earlier attempt status | status of earlier attempt: pending, paid or failed | dismiss |
| button | Pay | label; disabled while a payment is in progress | pay the copay |
| banner | Refund note | duplicate charge refunded, amount and appointment | dismiss |

### SC-7: Booking details (clinic)

**Purpose.** Check who a booking is for and open that patient's chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** No booking is selected, with a prompt to pick one.
- **loading.** The booking and chart are loading.
- **error.** A banner says the booking or chart could not be opened.
- **success.** The patient name field shows the booked profile, such as 'Arjun Nair', with the account holder shown separately, such as 'Deepa Nair'. Opening the chart shows that patient's chart, not the account holder's. *(criteria: FT-1.AC3, FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | booking; slot time | back |
| card | Booking facts | patient name; date of birth; account holder; doctor; slot time | open chart; open patient insurance; open billing |
| card | Patient chart | chart owner name; chart history |  |
| banner | Booking error banner | error message | dismiss |

### SC-8: Doctor waitlist (staff)

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** Nobody is waiting for this doctor.
- **loading.** The waitlist is loading.
- **error.** A banner says the waitlist could not be loaded, with a retry link.
- **success.** All waiting patient names are listed in join order, each with its join date and time. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Staff waitlist header | doctor name; screen title | back |
| field | Doctor choice | doctors; current doctor | pick a doctor |
| list | Waiting patients | position; patient name; join date and time; date window |  |
| empty_state | No one waiting | sentence saying the waitlist is empty |  |

### SC-9: Delayed reminders report

**Purpose.** See reminders that are still unsent 30 minutes after their scheduled time.

**Used by.** front-desk staff

**Serves**

- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report is loading.
- **error.** A banner says the report could not be loaded, with a retry link.
- **success.** Reminders still unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | screen title | back |
| list | Delayed reminder list | patient name; appointment time; scheduled reminder time; status 'Delayed' | open the booking |
| empty_state | No delayed reminders | sentence saying no reminders are delayed |  |

### SC-10: Patient insurance

**Purpose.** Save or change a patient's policy number and group once.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance. The insurance form is untouched with blank policy number and group.
- **loading.** The record is loading or the details are being saved.
- **error.** An error message names the policy number field and nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The patient record shows the saved policy number and group as saved insurance details. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Patient record header | patient name | back |
| form | Insurance form | saved policy number and group, if any | save; cancel |
| field | Policy number | label; required rule; current value | type |
| field | Group | label; current value | type |
| card | Saved insurance | policy number; group | edit |
| banner | Insurance error banner | error message naming the field | dismiss |

### SC-11: Billing

**Purpose.** Bill a visit with the saved insurance details pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** The billing screen is loading the visit and saved insurance.
- **error.** A banner says billing could not be completed, and the fields keep their values.
- **success.** The policy number and group fields are pre-filled with the latest saved details and can be overwritten for this visit. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | patient name; visit date | back |
| form | Billing form | visit charges; insurance fields | complete billing; cancel |
| field | Policy number | label; pre-filled saved policy number or empty | type |
| field | Group | label; pre-filled saved group or empty | type |
| banner | Billing message banner | error or success note | dismiss |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder's scheduled time arrives
- **Timing:** immediately when due
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5

> Reminder: {patient_name} sees {doctor_name} on {weekday} {date} at {appointment_time} {clinic_zone_label}.

### MSG-2: Overnight appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** a reminder is due at 02:00 local time
- **Timing:** held until 08:00 local time, unless the appointment starts before 10:00, then sent immediately
- **Satisfies:** FT-4.AC8

> Reminder: {patient_name} sees {doctor_name} on {weekday} {date} at {appointment_time} {clinic_zone_label}.

### MSG-3: Waitlist slot opened

- **Channel:** push
- **To:** the waiting patient first in line
- **Trigger:** another patient cancels a slot with the doctor on the waitlist
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot opened with {doctor_name}. Body: {slot_time} is free. Book within 30 minutes before it goes to the next person.

### MSG-4: Waitlist slot passed on

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the earlier patient has not booked the open slot
- **Timing:** 30 minutes after the earlier patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot opened with {doctor_name}. Body: {slot_time} is free for you now. Open the app to book it.

### MSG-5: Duplicate charge refund

- **Channel:** email
- **To:** patient
- **Trigger:** a refund for a duplicate charge is created
- **Timing:** within 15 minutes of the refund being created
- **Satisfies:** FT-8.AC6

> Subject: Your duplicate charge is being refunded. Body: We charged you twice for your appointment with {doctor_name} on {appointment_date} ({appointment_id}). We have started a refund of {refund_amount}. You do not need to do anything.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Schedule one 08:00 reminder plus 500 others for the same hour in a test environment, then read the SMS provider hand-off log. Pass if the target reminder's hand-off time is 08:05 or earlier.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders scheduled in one hour, then compare scheduled time to the provider's delivery report. Pass if at least 990 are delivered within 15 minutes of their scheduled time.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Block sending for a reminder until after the appointment start time, then check the send log and provider report. Pass if no SMS is sent for it and it is logged as skipped.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Join Patient A at 09:00 and Patient B at 09:30 with matching windows, open a slot, and read the push log. Pass if only Patient A has a notification at first.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** Tap 'Leave waitlist' on a 'Waiting' entry, query the database for the entry, then open a Dr. Rao slot and read the push log. Pass if the entry is gone and no push goes to that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** Send two Pay requests for a $30 copay on A-100 within 2 seconds in a test with the payment provider's sandbox, then count charges. Pass if exactly one $30 charge exists for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Leave a first payment for A-100 pending in the sandbox, submit a second from a fresh page load, then check the response and charge records. Pass if the second is rejected and no new charge is created.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for the same A-100 copay in the sandbox, then check the refund records after detection. Pass if a refund of the second charge starts within 1 business day with no patient request.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Decline the first attempt for A-100 in the sandbox, then pay again with a different card and count charges. Pass if exactly one new $30 charge is created.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Open billing for a patient with saved insurance, overwrite the group, complete billing, and query that visit's billing record. Pass if the record stores the overwritten group.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC2["Book a visit"]
    SC1 -->|"Taps Book a visit (empty state)"| SC2
    SC2 -->|"Picks a profile in 'Who is this visit for?' and a slot, then submits (success state)"| SC2
    SC2 -.->|"If no profile is selected on submit: Submits without picking a profile (error state)"| SC2
    SC2 -.->|"Picks a profile and submits again (success state)"| SC2
```

1. On My appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-2), empty state *(criteria: FT-1.AC1)*
2. On Book a visit (SC-2): Picks a profile in 'Who is this visit for?' and a slot, then submits. Next: Book a visit (SC-2), success state

*If no profile is selected on submit (from step 2):*

1. On Book a visit (SC-2): Submits without picking a profile. Next: Book a visit (SC-2), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-2): Picks a profile and submits again. Next: Book a visit (SC-2), success state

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
    SC3["Family profiles"]
    SC1 -->|"Opens family profiles from the header (empty state)"| SC3
    SC3 -->|"Taps Add family member, enters name and date of birth with no phone... (success state)"| SC3
    SC3 -.->|"If the profile could not be saved: Submits the form and the save fails (error state)"| SC3
    SC3 -.->|"Submits the kept form again (success state)"| SC3
```

1. On My appointments (SC-1): Opens family profiles from the header. Next: Family profiles (SC-3), empty state
2. On Family profiles (SC-3): Taps Add family member, enters name and date of birth with no phone, submits. Next: Family profiles (SC-3), success state *(criteria: FT-1.AC2)*

*If the profile could not be saved (from step 2):*

1. On Family profiles (SC-3): Submits the form and the save fails. Next: Family profiles (SC-3), error state
2. On Family profiles (SC-3): Submits the kept form again. Next: Family profiles (SC-3), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Booking details (clinic)"]
    SC1 -->|"Taps Clinic desk (empty state)"| SC7
    SC7 -->|"Picks a booking for Arjun Nair (success state)"| SC7
    SC7 -->|"Taps open chart (success state)"| SC7
    SC7 -.->|"If the booking or chart could not be opened: Picks a booking and it... (error state)"| SC7
    SC7 -.->|"Picks the booking again (success state)"| SC7
```

1. On My appointments (SC-1): Taps Clinic desk. Next: Booking details (clinic) (SC-7), empty state
2. On Booking details (clinic) (SC-7): Picks a booking for Arjun Nair. Next: Booking details (clinic) (SC-7), success state *(criteria: FT-1.AC3)*
3. On Booking details (clinic) (SC-7): Taps open chart. Next: Booking details (clinic) (SC-7), success state *(criteria: FT-1.AC4)*

*If the booking or chart could not be opened (from step 2):*

1. On Booking details (clinic) (SC-7): Picks a booking and it fails to open. Next: Booking details (clinic) (SC-7), error state
2. On Booking details (clinic) (SC-7): Picks the booking again. Next: Booking details (clinic) (SC-7), success state *(criteria: FT-1.AC3)*

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks own profile in the profile switcher (success state)"| SC1
    SC1 -->|"Opens the Records tab (records view state)"| SC1
    SC1 -.->|"If an existing account has only old bookings with names in notes: O... (success state)"| SC1
    SC1 -.->|"If appointments could not be loaded: Picks a profile and loading fails (error state)"| SC1
    SC1 -.->|"Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Picks own profile in the profile switcher. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*
2. On My appointments (SC-1): Opens the Records tab. Next: My appointments (SC-1), records view state *(criteria: FT-1.AC6)*

*If an existing account has only old bookings with names in notes (from step 1):*

1. On My appointments (SC-1): Opens the app and sees own profile with old bookings. Next: My appointments (SC-1), success state *(criteria: FT-1.AC8)*

*If appointments could not be loaded (from step 1):*

1. On My appointments (SC-1): Picks a profile and loading fails. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC2["Book a visit"]
    SC1 -->|"Taps Book a visit (empty state)"| SC2
    SC2 -->|"Picks the child's profile and a slot, then submits (success state)"| SC2
    SC2 -->|"Opens appointments from the confirmation (success state)"| SC1
    SC2 -.->|"If no profile is selected on submit: Submits without picking a profile (error state)"| SC2
    SC2 -.->|"Picks the child's profile and submits again (success state)"| SC2
```

1. On My appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-2), empty state *(criteria: FT-1.AC1)*
2. On Book a visit (SC-2): Picks the child's profile and a slot, then submits. Next: Book a visit (SC-2), success state
3. On Book a visit (SC-2): Opens appointments from the confirmation. Next: My appointments (SC-1), success state

*If no profile is selected on submit (from step 2):*

1. On Book a visit (SC-2): Submits without picking a profile. Next: Book a visit (SC-2), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-2): Picks the child's profile and submits again. Next: Book a visit (SC-2), success state

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens My appointments to check upcoming visits (success state)"| SC1
    SC1 -.->|"If appointments could not be loaded: Taps retry on the banner (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments to check upcoming visits. Next: My appointments (SC-1), success state

*If appointments could not be loaded (from step 1):*

1. On My appointments (SC-1): Taps retry on the banner. Next: My appointments (SC-1), success state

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
    SC1 -->|"Opens My appointments and reads day, date, time and zone label (success state)"| SC1
    SC1 -.->|"If appointments could not be loaded: Taps retry on the banner (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments and reads day, date, time and zone label. Next: My appointments (SC-1), success state

*If appointments could not be loaded (from step 1):*

1. On My appointments (SC-1): Taps retry on the banner. Next: My appointments (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks the child's profile in the switcher (success state)"| SC1
    SC1 -.->|"If the child has no appointments yet: Picks the child's profile in... (empty state)"| SC1
```

1. On My appointments (SC-1): Picks the child's profile in the switcher. Next: My appointments (SC-1), success state

*If the child has no appointments yet (from step 1):*

1. On My appointments (SC-1): Picks the child's profile in the switcher. Next: My appointments (SC-1), empty state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC9["Delayed reminders report"]
    SC1 -->|"Taps Clinic desk and opens the delayed reminders report (success state)"| SC9
    SC1 -.->|"If no reminders are delayed: Taps Clinic desk and opens the delayed... (empty state)"| SC9
    SC1 -.->|"If the report could not be loaded: Taps Clinic desk and opens the d... (error state)"| SC9
    SC9 -.->|"Taps retry on the banner (success state)"| SC9
```

1. On My appointments (SC-1): Taps Clinic desk and opens the delayed reminders report. Next: Delayed reminders report (SC-9), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 1):*

1. On My appointments (SC-1): Taps Clinic desk and opens the delayed reminders report. Next: Delayed reminders report (SC-9), empty state

*If the report could not be loaded (from step 1):*

1. On My appointments (SC-1): Taps Clinic desk and opens the delayed reminders report. Next: Delayed reminders report (SC-9), error state
2. On Delayed reminders report (SC-9): Taps retry on the banner. Next: Delayed reminders report (SC-9), success state *(criteria: FT-4.AC7)*

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens My appointments and compares the time with the reminder (success state)"| SC1
    SC1 -.->|"If appointments could not be loaded: Taps retry on the banner (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments and compares the time with the reminder. Next: My appointments (SC-1), success state

*If appointments could not be loaded (from step 1):*

1. On My appointments (SC-1): Taps retry on the banner. Next: My appointments (SC-1), success state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor and opens the fully booked doctor (empty state)"| SC4
    SC4 -->|"Picks the date window 'next 14 days' (empty state)"| SC4
    SC4 -->|"Taps Join waitlist (success state)"| SC5
    SC1 -.->|"If the doctor's availability cannot be loaded: Taps Find a doctor a... (error state)"| SC4
    SC4 -.->|"Taps the retry link (empty state)"| SC4
    SC4 -.->|"If the waitlist entry cannot be saved: Taps Join waitlist (error state)"| SC5
```

1. On My appointments (SC-1): Taps Find a doctor and opens the fully booked doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Picks the date window 'next 14 days'. Next: Doctor page (SC-4), empty state
3. On Doctor page (SC-4): Taps Join waitlist. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the doctor's availability cannot be loaded (from step 1):*

1. On My appointments (SC-1): Taps Find a doctor and opens the doctor. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps the retry link. Next: Doctor page (SC-4), empty state

*If the waitlist entry cannot be saved (from step 3):*

1. On Doctor page (SC-4): Taps Join waitlist. Next: My waitlist (SC-5), error state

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
    SC2["Book a visit"]
    SC1 -->|"Opens the app from the alert and taps My waitlist (success state)"| SC5
    SC5 -->|"Opens the doctor page from the waitlist entry (success state)"| SC4
    SC4 -->|"Opens the freed slot to book"| SC2
    SC2 -->|"Submits the booking for the slot (success state)"| SC2
    SC2 -->|"Taps open appointments (success state)"| SC1
    SC1 -->|"Taps My waitlist (fulfilled state)"| SC5
    SC1 -.->|"If the waitlist cannot be loaded: Taps My waitlist (error state)"| SC5
```

1. On My appointments (SC-1): Opens the app from the alert and taps My waitlist. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Opens the doctor page from the waitlist entry. Next: Doctor page (SC-4), success state
3. On Doctor page (SC-4): Opens the freed slot to book. Next: Book a visit (SC-2)
4. On Book a visit (SC-2): Submits the booking for the slot. Next: Book a visit (SC-2), success state
5. On Book a visit (SC-2): Taps open appointments. Next: My appointments (SC-1), success state
6. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), fulfilled state *(criteria: FT-5.AC6)*

*If the waitlist cannot be loaded (from step 1):*

1. On My appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), error state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC8["Doctor waitlist (staff)"]
    SC1 -->|"Taps Clinic desk and opens the doctor's waitlist (success state)"| SC8
    SC1 -.->|"If nobody is waiting for the doctor: Taps Clinic desk and opens the... (empty state)"| SC8
    SC1 -.->|"If the waitlist cannot be loaded: Taps Clinic desk and opens the do... (error state)"| SC8
    SC8 -.->|"Taps the retry link (success state)"| SC8
```

1. On My appointments (SC-1): Taps Clinic desk and opens the doctor's waitlist. Next: Doctor waitlist (staff) (SC-8), success state *(criteria: FT-5.AC8)*

*If nobody is waiting for the doctor (from step 1):*

1. On My appointments (SC-1): Taps Clinic desk and opens the doctor's waitlist. Next: Doctor waitlist (staff) (SC-8), empty state

*If the waitlist cannot be loaded (from step 1):*

1. On My appointments (SC-1): Taps Clinic desk and opens the doctor's waitlist. Next: Doctor waitlist (staff) (SC-8), error state
2. On Doctor waitlist (staff) (SC-8): Taps the retry link. Next: Doctor waitlist (staff) (SC-8), success state *(criteria: FT-5.AC8)*

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor and opens the fully booked doctor (empty state)"| SC4
    SC4 -->|"Sees the Join waitlist option and taps it (success state)"| SC5
    SC1 -.->|"If the doctor has free slots in the next 30 days: Taps Find a docto... (success state)"| SC4
    SC1 -.->|"If the doctor's availability cannot be loaded: Taps Find a doctor a... (error state)"| SC4
    SC4 -.->|"Taps the retry link (empty state)"| SC4
```

1. On My appointments (SC-1): Taps Find a doctor and opens the fully booked doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Sees the Join waitlist option and taps it. Next: My waitlist (SC-5), success state

*If the doctor has free slots in the next 30 days (from step 1):*

1. On My appointments (SC-1): Taps Find a doctor and opens a doctor with free slots. Next: Doctor page (SC-4), success state *(criteria: FT-5.AC2)*

*If the doctor's availability cannot be loaded (from step 1):*

1. On My appointments (SC-1): Taps Find a doctor and opens the doctor. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps the retry link. Next: Doctor page (SC-4), empty state

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Waits 10 seconds and sees Pay disabled (loading state)"| SC6
    SC6 -.->|"If the card is declined: Taps Pay once (error state)"| SC6
    SC6 -.->|"Taps Pay again from the offered button (loading state)"| SC6
```

1. On My appointments (SC-1): Opens payment for an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), loading state
3. On Payment (SC-6): Waits 10 seconds and sees Pay disabled. Next: Payment (SC-6), loading state *(criteria: FT-8.AC2)*

*If the card is declined (from step 2):*

1. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), error state
2. On Payment (SC-6): Taps Pay again from the offered button. Next: Payment (SC-6), loading state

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
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Sees the copay shown as paid, no Pay button (success state)"| SC6
    SC6 -.->|"If the first card is declined: Taps Pay (error state)"| SC6
    SC6 -.->|"Taps Pay again with a different card (loading state)"| SC6
    SC6 -.->|"If the bank returns the patient to the merchant page after authoris... (success state)"| SC6
```

1. On My appointments (SC-1): Opens payment for an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), loading state
3. On Payment (SC-6): Sees the copay shown as paid, no Pay button. Next: Payment (SC-6), success state

*If the first card is declined (from step 2):*

1. On Payment (SC-6): Taps Pay. Next: Payment (SC-6), error state
2. On Payment (SC-6): Taps Pay again with a different card. Next: Payment (SC-6), loading state

*If the bank returns the patient to the merchant page after authorising and the payment is already recorded (from step 2):*

1. On Payment (SC-6): Lands back on the payment page from the bank and sees the payment as paid with no Pay button. Next: Payment (SC-6), success state *(criteria: FT-8.AC7)*

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for the appointment"| SC6
    SC6 -->|"Reads the refund note for the duplicate charge and the paid status (success state)"| SC6
    SC6 -.->|"If the patient dismisses the refund note: Dismisses the refund note (success state)"| SC6
```

1. On My appointments (SC-1): Opens payment for the appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Reads the refund note for the duplicate charge and the paid status. Next: Payment (SC-6), success state

*If the patient dismisses the refund note (from step 2):*

1. On Payment (SC-6): Dismisses the refund note. Next: Payment (SC-6), success state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Payment"]
    SC1 -->|"Opens payment for the appointment (earlier attempt f... state)"| SC6
    SC6 -->|"Reads the earlier attempt status, then taps Pay (loading state)"| SC6
    SC1 -.->|"If the earlier attempt was already paid: Opens payment for the appo... (success state)"| SC6
    SC6 -.->|"If the new payment is declined: Taps Pay (error state)"| SC6
```

1. On My appointments (SC-1): Opens payment for the appointment. Next: Payment (SC-6), earlier attempt found state *(criteria: FT-8.AC4)*
2. On Payment (SC-6): Reads the earlier attempt status, then taps Pay. Next: Payment (SC-6), loading state

*If the earlier attempt was already paid (from step 1):*

1. On My appointments (SC-1): Opens payment for the appointment. Next: Payment (SC-6), success state

*If the new payment is declined (from step 2):*

1. On Payment (SC-6): Taps Pay. Next: Payment (SC-6), error state

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC9["Delayed reminders report"]
    SC7["Booking details (clinic)"]
    SC10["Patient insurance"]
    SC11["Billing"]
    SC1 -->|"Taps Clinic desk (success state)"| SC9
    SC9 -->|"Opens a booking from the list (success state)"| SC7
    SC7 -->|"Taps open patient insurance (empty state)"| SC10
    SC10 -->|"Enters policy number and group, taps Save (success state)"| SC10
    SC10 -.->|"If the policy number is left blank: Taps Save with policy number blank (error state)"| SC10
    SC10 -.->|"Types the policy number and taps Save (success state)"| SC10
    SC10 -.->|"If front desk changes an already saved policy number and then opens... (success state)"| SC10
    SC10 -.->|"Goes back to the booking (success state)"| SC7
    SC7 -.->|"Taps open billing and sees XYZ987654 pre-filled (success state)"| SC11
```

1. On My appointments (SC-1): Taps Clinic desk. Next: Delayed reminders report (SC-9), success state
2. On Delayed reminders report (SC-9): Opens a booking from the list. Next: Booking details (clinic) (SC-7), success state
3. On Booking details (clinic) (SC-7): Taps open patient insurance. Next: Patient insurance (SC-10), empty state
4. On Patient insurance (SC-10): Enters policy number and group, taps Save. Next: Patient insurance (SC-10), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 4):*

1. On Patient insurance (SC-10): Taps Save with policy number blank. Next: Patient insurance (SC-10), error state *(criteria: FT-13.AC6)*
2. On Patient insurance (SC-10): Types the policy number and taps Save. Next: Patient insurance (SC-10), success state *(criteria: FT-13.AC1)*

*If front desk changes an already saved policy number and then opens billing (from step 4):*

1. On Patient insurance (SC-10): Taps edit on the saved insurance, changes the policy number from ABC123456 to XYZ987654 and taps Save. Next: Patient insurance (SC-10), success state
2. On Patient insurance (SC-10): Goes back to the booking. Next: Booking details (clinic) (SC-7), success state
3. On Booking details (clinic) (SC-7): Taps open billing and sees XYZ987654 pre-filled. Next: Billing (SC-11), success state *(criteria: FT-13.AC4)*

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
    SC9["Delayed reminders report"]
    SC7["Booking details (clinic)"]
    SC11["Billing"]
    SC1 -->|"Taps Clinic desk (success state)"| SC9
    SC9 -->|"Opens a booking from the list (success state)"| SC7
    SC7 -->|"Taps open billing (success state)"| SC11
    SC11 -->|"Overwrites the group if needed and completes billing (success state)"| SC11
    SC7 -.->|"If the patient has no saved insurance: Taps open billing (empty state)"| SC11
    SC11 -.->|"Types policy number and group, completes billing (success state)"| SC11
    SC11 -.->|"If billing could not be completed: Taps complete billing and it fails (error state)"| SC11
    SC11 -.->|"Retries completing billing with the kept values (success state)"| SC11
```

1. On My appointments (SC-1): Taps Clinic desk. Next: Delayed reminders report (SC-9), success state
2. On Delayed reminders report (SC-9): Opens a booking from the list. Next: Booking details (clinic) (SC-7), success state
3. On Booking details (clinic) (SC-7): Taps open billing. Next: Billing (SC-11), success state *(criteria: FT-13.AC2, FT-13.AC3)*
4. On Billing (SC-11): Overwrites the group if needed and completes billing. Next: Billing (SC-11), success state

*If the patient has no saved insurance (from step 3):*

1. On Booking details (clinic) (SC-7): Taps open billing. Next: Billing (SC-11), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-11): Types policy number and group, completes billing. Next: Billing (SC-11), success state

*If billing could not be completed (from step 4):*

1. On Billing (SC-11): Taps complete billing and it fails. Next: Billing (SC-11), error state
2. On Billing (SC-11): Retries completing billing with the kept values. Next: Billing (SC-11), success state
