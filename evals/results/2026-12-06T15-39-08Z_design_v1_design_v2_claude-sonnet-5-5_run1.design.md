# Design from eval run 1

## Screens

### SC-1: Home: appointments and records (home)

**Purpose.** See the appointments and records of the selected family member, and go to every other part of the app.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** The selected profile has no appointments. An empty state offers to book one.
- **loading.** The profile switcher is shown and the appointment list is loading.
- **error.** A banner says the appointments could not be loaded, with a link to retry.
- **success.** The list shows only the selected profile's appointments, with time and day in the patient's time zone. For an old account, the only profile is the account holder's and old bookings show unchanged. *(criteria: FT-1.AC5, FT-1.AC8)*
- **records.** The records tab shows only the selected profile's records. Other profiles' records are not shown. *(criteria: FT-1.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Home header | screen title; selected profile name | book an appointment |
| tabs | Appointments and records tabs | Appointments; Records | pick a view |
| field | Profile switcher | profiles under this login; selected profile | pick a profile |
| list | Appointment list | doctor; day and date; time with zone; payment status | open an appointment; pay for an appointment |
| list | Records list | record title; record date | open a record |
| list | Places to go | Family profiles; Find a doctor; My waitlist; Clinic desk: bookings; Clinic desk: doctor waitlist; Clinic desk: reminder report; Clinic desk: patient insurance; Clinic desk: billing | open a place |
| empty_state | No appointments | why the list is empty | book an appointment |

### SC-2: Family profiles

**Purpose.** See the profiles under this login and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's profile exists. The add family member form has not been touched.
- **loading.** The profile list is loading, or a new profile is being saved.
- **error.** A banner says the profile could not be saved. The form keeps what was typed.
- **success.** The new profile for the child appears in the profile list within 5 seconds. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Profiles header | screen title | back; add family member |
| list | Profile list | name; date of birth; own profile or family member | open a profile; add a row |
| form | Add family member form | name; date of birth; phone number is optional | submit; cancel |
| field | Name field | name; required | type |
| field | Date of birth field | date of birth; required | pick a date |

### SC-3: Book appointment

**Purpose.** Choose who the visit is for and book it.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** A new booking form where nothing is chosen. A required 'Who is this visit for?' selector lists all profiles under the login. *(criteria: FT-1.AC1)*
- **loading.** Profiles and slots are loading, or the booking is being submitted.
- **error.** The booking is blocked and the message 'Select who the visit is for' shows by the selector. *(criteria: FT-1.AC7)*
- **success.** The booking is made and shows the chosen profile's name.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | screen title | back |
| form | Booking form | who the visit is for; doctor; slot | submit; cancel |
| field | Who is this visit for? selector | all profiles under the login; required | pick a profile |
| banner | Selection error | error message when no profile is chosen | dismiss |

### SC-4: Doctor page

**Purpose.** See a doctor's free slots and join the waitlist if the doctor is fully booked.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. A 'Join waitlist' button and a date window choice are shown.
- **loading.** The doctor's slots are loading.
- **error.** A banner says the doctor's page or the waitlist join failed, with a retry link.
- **success.** The patient has joined and is taken to the waitlist screen.
- **free slots.** The doctor has at least one free slot in the next 30 days. No 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor header | doctor name; speciality | back |
| list | Free slots list | slot day; slot time | open a slot to book |
| empty_state | Fully booked note | no free slots in the next 30 days | join waitlist |
| form | Join waitlist form | date window choice such as next 14 days | submit; cancel |
| field | Date window | window options; required | pick a window |

### SC-5: My waitlist

**Purpose.** See and leave the waitlists the patient has joined.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The patient is on no waitlist. An empty state points to finding a doctor.
- **loading.** Waitlist entries are loading.
- **error.** A banner says the waitlist could not be loaded or the entry could not be removed.
- **success.** An entry for the doctor shows with status 'Waiting' and the chosen window, such as 14 days. *(criteria: FT-5.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | screen title | back |
| list | Waitlist entries | doctor; status; date window | open the doctor; leave waitlist |
| modal | Leave waitlist confirm | question about leaving this doctor's waitlist; no more alerts for this doctor | confirm; cancel |
| empty_state | No waitlists | why the list is empty | find a doctor |

### SC-6: Payment

**Purpose.** Pay a copay once and see what happened to the payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** Nothing is paid yet. The copay amount, the appointment and an active Pay button are shown.
- **loading.** The payment was sent and a spinner is shown.
- **error.** A banner says the payment failed, such as a declined card. The Pay button is offered again so the patient can try another card.
- **success.** The payment is paid and shown as paid.
- **submitting too long.** The spinner has shown for 10 seconds and the Pay button is disabled. *(criteria: FT-8.AC2)*
- **earlier attempt found.** After a timed-out request, the page shows the earlier attempt's status (pending, paid or failed) before it offers Pay. *(criteria: FT-8.AC4)*
- **paid.** The patient returns from the bank. The payment is shown as paid and there is no Pay button. *(criteria: FT-8.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back |
| card | Payment summary | appointment; copay amount; payment status | pay |
| button | Pay button | Pay label; disabled once submitted | click |
| banner | Payment status banner | status of the earlier attempt; refund note if a duplicate was refunded | dismiss |

### SC-7: Clinic bookings

**Purpose.** Open a booking to see the actual patient and open the right chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** There are no bookings to show.
- **loading.** Bookings are loading.
- **error.** A banner says the booking or chart could not be opened.
- **success.** The booking shows the patient name 'Arjun Nair' and the account holder separately as 'Deepa Nair'. *(criteria: FT-1.AC3)*
- **chart opened.** The chart opened from the booking is the booked patient's, not the account holder's. *(criteria: FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Bookings header | screen title | back |
| list | Booking list | patient name; date of birth; account holder; slot | open a booking |
| card | Booking details | patient name; account holder; date of birth; slot | open chart |

### SC-8: Doctor waitlist (staff)

**Purpose.** See who waits for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor.
- **loading.** The waitlist is loading.
- **error.** A banner says the waitlist could not be loaded.
- **success.** All waiting patient names are listed in join order, each with join date and time. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Staff waitlist header | doctor name | back |
| list | Waiting patients | patient name; join date and time; date window | open a patient |
| empty_state | Nobody waiting | no one is on this waitlist |  |

### SC-9: Reminder report

**Purpose.** See reminders that are late so staff can act.

**Used by.** front-desk staff

**Serves**

- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report is loading.
- **error.** A banner says the report could not be loaded.
- **success.** Reminders still unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | screen title | back |
| list | Delayed reminders | patient name; appointment time; scheduled reminder time; status delayed | open the booking |
| empty_state | No delayed reminders | why the report is empty |  |

### SC-10: Patient insurance

**Purpose.** Save or change a patient's policy number and group once.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance and the form is untouched.
- **loading.** The insurance details are being saved.
- **error.** An error message names the policy number field. Nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The patient record shows the saved policy number and group. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Patient record header | patient name | back |
| form | Insurance form | saved policy number; saved group | submit; cancel |
| field | Policy number field | policy number; required | type |
| field | Group field | group | type |

### SC-11: Billing

**Purpose.** Bill a visit with the saved insurance details pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** Saved insurance is loading, or billing is being completed.
- **error.** A banner says billing could not be completed.
- **success.** The policy number and group fields are pre-filled with the saved values, including any changed value. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | patient name; visit date | back |
| form | Billing form | pre-filled policy number; pre-filled group | submit; cancel |
| field | Policy number field | saved policy number or empty | type |
| field | Group field | saved group or empty | type |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** patient
- **Trigger:** the scheduled reminder time arrives for an appointment
- **Timing:** immediately at the scheduled reminder time (no number in the criteria)
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5

> Reminder: {patient_name} has an appointment with {doctor_name} on {weekday} {date} at {appointment_time} {clinic_time_zone_label}.

### MSG-2: Waitlist slot open alert

- **Channel:** push
- **To:** the first matching patient on the waitlist
- **Trigger:** a slot with the doctor is cancelled and opens
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot is open with {doctor_name}. Body: {doctor_name} has a slot on {slot_time}. Open the app to book it.

### MSG-3: Waitlist slot offered to next patient

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the previous patient was notified and did not book the slot
- **Timing:** 30 minutes after the previous patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot is open with {doctor_name}. Body: {doctor_name} has a slot on {slot_time}. Open the app to book it.

### MSG-4: Duplicate charge refund

- **Channel:** email
- **To:** patient
- **Trigger:** a refund of a duplicate charge is created
- **Timing:** within 15 minutes of the refund
- **Satisfies:** FT-8.AC6

> Subject: We refunded a duplicate charge. Body: You were charged twice for your appointment with {doctor_name} on {appointment_date}. We refunded {refund_amount} for appointment {appointment_id}.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Schedule one 08:00 reminder plus 500 others for the same hour. Read the SMS provider hand-off log. Pass if the patient's reminder is handed over by 08:05.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders scheduled in one hour. Compare provider delivery reports to scheduled times. Pass if at least 990 are delivered within 15 minutes.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Block sending until the appointment start has passed, then check the provider log and the reminder record. Pass if nothing is sent and the reminder is marked not sent.

### FT-4.AC8

Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

**How it would be tested.** Create a reminder due at 02:00 local time, once for an appointment after 10:00 and once before 10:00. Check send logs. Pass if the first is sent at 08:00 and the second is sent at 02:00 as the exception requires.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Join Patient A at 09:00 and Patient B at 09:30 with matching windows, then open a slot. Read the notification log. Pass if only Patient A is notified.

### FT-5.AC6

Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.

**How it would be tested.** Notify a patient, book the slot within 30 minutes, then query the waitlist entry. Pass if the status is 'Fulfilled' and no later alerts are logged for it.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** Tap 'Leave waitlist' on a 'Waiting' entry, then query the database and open a slot with that doctor. Pass if the entry is gone and no notification goes to that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** On a $30 copay for A-100, send two Pay requests within 2 seconds. Check the payment provider's charges. Pass if exactly one $30 charge exists for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Leave a payment for A-100 pending, then submit another from a new page load. Check the response and provider charges. Pass if the second is rejected and no new charge exists.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for the same A-100 copay. Check refund records after duplicate detection. Pass if a refund of the second charge starts within 1 business day without patient action.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Decline the first card for A-100, then pay again with a different card. Check the provider's charges. Pass if exactly one new $30 charge is created.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Open billing with pre-filled insurance, change the group, complete billing, then query the visit's billing record. Pass if it stores the changed group.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC3["Book appointment"]
    SC1 -->|"Taps Book an appointment (empty state)"| SC3
    SC3 -->|"Picks the family member in 'Who is this visit for?'"| SC3
    SC3 -->|"Picks doctor and slot, submits booking (success state)"| SC3
    SC3 -.->|"If she submits without picking a profile: Submits with nothing chosen (error state)"| SC3
    SC3 -.->|"Picks the family member in the selector"| SC3
    SC3 -.->|"Submits booking again (success state)"| SC3
```

1. On Home: appointments and records (SC-1): Taps Book an appointment. Next: Book appointment (SC-3), empty state *(criteria: FT-1.AC1)*
2. On Book appointment (SC-3): Picks the family member in 'Who is this visit for?'. Next: Book appointment (SC-3)
3. On Book appointment (SC-3): Picks doctor and slot, submits booking. Next: Book appointment (SC-3), success state

*If she submits without picking a profile (from step 2):*

1. On Book appointment (SC-3): Submits with nothing chosen. Next: Book appointment (SC-3), error state *(criteria: FT-1.AC7)*
2. On Book appointment (SC-3): Picks the family member in the selector. Next: Book appointment (SC-3)
3. On Book appointment (SC-3): Submits booking again. Next: Book appointment (SC-3), success state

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
    SC1["Home: appointments and records"]
    SC2["Family profiles"]
    SC1 -->|"Opens Family profiles from Places to go (empty state)"| SC2
    SC2 -->|"Taps Add family member"| SC2
    SC2 -->|"Types name and picks date of birth, leaves phone empty"| SC2
    SC2 -->|"Submits the form (success state)"| SC2
    SC2 -.->|"If the profile could not be saved: Submits the form (error state)"| SC2
    SC2 -.->|"Submits again with the typed details kept (success state)"| SC2
```

1. On Home: appointments and records (SC-1): Opens Family profiles from Places to go. Next: Family profiles (SC-2), empty state
2. On Family profiles (SC-2): Taps Add family member. Next: Family profiles (SC-2)
3. On Family profiles (SC-2): Types name and picks date of birth, leaves phone empty. Next: Family profiles (SC-2)
4. On Family profiles (SC-2): Submits the form. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If the profile could not be saved (from step 4):*

1. On Family profiles (SC-2): Submits the form. Next: Family profiles (SC-2), error state
2. On Family profiles (SC-2): Submits again with the typed details kept. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC7["Clinic bookings"]
    SC1 -->|"Opens Clinic desk: bookings"| SC7
    SC7 -->|"Opens the booking for Arjun Nair (success state)"| SC7
    SC7 -->|"Taps Open chart (chart opened state)"| SC7
    SC7 -.->|"If the booking could not be opened: Opens the booking (error state)"| SC7
    SC7 -.->|"Opens the booking again (success state)"| SC7
    SC7 -.->|"If the chart could not be opened: Taps Open chart (error state)"| SC7
    SC7 -.->|"Taps Open chart again (chart opened state)"| SC7
```

1. On Home: appointments and records (SC-1): Opens Clinic desk: bookings. Next: Clinic bookings (SC-7)
2. On Clinic bookings (SC-7): Opens the booking for Arjun Nair. Next: Clinic bookings (SC-7), success state *(criteria: FT-1.AC3)*
3. On Clinic bookings (SC-7): Taps Open chart. Next: Clinic bookings (SC-7), chart opened state *(criteria: FT-1.AC4)*

*If the booking could not be opened (from step 2):*

1. On Clinic bookings (SC-7): Opens the booking. Next: Clinic bookings (SC-7), error state
2. On Clinic bookings (SC-7): Opens the booking again. Next: Clinic bookings (SC-7), success state *(criteria: FT-1.AC3)*

*If the chart could not be opened (from step 3):*

1. On Clinic bookings (SC-7): Taps Open chart. Next: Clinic bookings (SC-7), error state
2. On Clinic bookings (SC-7): Taps Open chart again. Next: Clinic bookings (SC-7), chart opened state *(criteria: FT-1.AC4)*

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC1 -->|"Picks own profile in the profile switcher (success state)"| SC1
    SC1 -->|"Opens the Records tab (records state)"| SC1
    SC1 -.->|"If appointments could not be loaded: Picks own profile (error state)"| SC1
    SC1 -.->|"Taps retry link (success state)"| SC1
    SC1 -.->|"If the profile has no appointments: Picks own profile (empty state)"| SC1
```

1. On Home: appointments and records (SC-1): Picks own profile in the profile switcher. Next: Home: appointments and records (SC-1), success state *(criteria: FT-1.AC5, FT-1.AC8)*
2. On Home: appointments and records (SC-1): Opens the Records tab. Next: Home: appointments and records (SC-1), records state *(criteria: FT-1.AC6)*

*If appointments could not be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Picks own profile. Next: Home: appointments and records (SC-1), error state
2. On Home: appointments and records (SC-1): Taps retry link. Next: Home: appointments and records (SC-1), success state *(criteria: FT-1.AC5)*

*If the profile has no appointments (from step 1):*

1. On Home: appointments and records (SC-1): Picks own profile. Next: Home: appointments and records (SC-1), empty state

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC3["Book appointment"]
    SC1 -->|"Taps Book an appointment (empty state)"| SC3
    SC3 -->|"Picks the child's profile in the selector"| SC3
    SC3 -->|"Picks doctor and slot, submits booking (success state)"| SC3
    SC3 -.->|"If she submits without picking a profile: Submits with nothing chosen (error state)"| SC3
    SC3 -.->|"Picks the child's profile"| SC3
    SC3 -.->|"Submits booking again (success state)"| SC3
```

1. On Home: appointments and records (SC-1): Taps Book an appointment. Next: Book appointment (SC-3), empty state *(criteria: FT-1.AC1)*
2. On Book appointment (SC-3): Picks the child's profile in the selector. Next: Book appointment (SC-3)
3. On Book appointment (SC-3): Picks doctor and slot, submits booking. Next: Book appointment (SC-3), success state

*If she submits without picking a profile (from step 2):*

1. On Book appointment (SC-3): Submits with nothing chosen. Next: Book appointment (SC-3), error state *(criteria: FT-1.AC7)*
2. On Book appointment (SC-3): Picks the child's profile. Next: Book appointment (SC-3)
3. On Book appointment (SC-3): Submits booking again. Next: Book appointment (SC-3), success state

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC1 -->|"Opens home and checks the appointment time (success state)"| SC1
    SC1 -.->|"If the appointments cannot be loaded: Sees the load error banner (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On Home: appointments and records (SC-1): Opens home and checks the appointment time. Next: Home: appointments and records (SC-1), success state

*If the appointments cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Sees the load error banner. Next: Home: appointments and records (SC-1), error state
2. On Home: appointments and records (SC-1): Taps retry. Next: Home: appointments and records (SC-1), success state

*Criteria of FT-4, and where each one is covered:*

- FT-4.AC1 (system): Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05
- FT-4.AC2 (system): Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time
- FT-4.AC3 (message): Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm
- FT-4.AC4 (message): Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May
- FT-4.AC5 (message): Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label
- FT-4.AC6 (system): Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient
- FT-4.AC7 (screen): Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report
- FT-4.AC8 (system): Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

### FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC1 -->|"Opens home and reads the appointment day and time with zone (success state)"| SC1
    SC1 -.->|"If the appointments cannot be loaded: Sees the load error banner (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On Home: appointments and records (SC-1): Opens home and reads the appointment day and time with zone. Next: Home: appointments and records (SC-1), success state

*If the appointments cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Sees the load error banner. Next: Home: appointments and records (SC-1), error state
2. On Home: appointments and records (SC-1): Taps retry. Next: Home: appointments and records (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC1 -->|"Opens home and checks the child's vaccination slot (success state)"| SC1
    SC1 -.->|"If the appointments cannot be loaded: Sees the load error banner (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On Home: appointments and records (SC-1): Opens home and checks the child's vaccination slot. Next: Home: appointments and records (SC-1), success state

*If the appointments cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Sees the load error banner. Next: Home: appointments and records (SC-1), error state
2. On Home: appointments and records (SC-1): Taps retry. Next: Home: appointments and records (SC-1), success state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC9["Reminder report"]
    SC1 -->|"Opens Clinic desk: reminder report (success state)"| SC9
    SC1 -.->|"If no reminders are delayed: Opens Clinic desk: reminder report (empty state)"| SC9
    SC1 -.->|"If the report cannot be loaded: Opens Clinic desk: reminder report (error state)"| SC9
    SC9 -.->|"Goes back to home"| SC1
```

1. On Home: appointments and records (SC-1): Opens Clinic desk: reminder report. Next: Reminder report (SC-9), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 1):*

1. On Home: appointments and records (SC-1): Opens Clinic desk: reminder report. Next: Reminder report (SC-9), empty state

*If the report cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Opens Clinic desk: reminder report. Next: Reminder report (SC-9), error state
2. On Reminder report (SC-9): Goes back to home. Next: Home: appointments and records (SC-1)

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC1 -->|"Opens home and checks the appointment time and day (success state)"| SC1
    SC1 -.->|"If the appointments cannot be loaded: Sees the load error banner (error state)"| SC1
    SC1 -.->|"Taps retry (success state)"| SC1
```

1. On Home: appointments and records (SC-1): Opens home and checks the appointment time and day. Next: Home: appointments and records (SC-1), success state

*If the appointments cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Sees the load error banner. Next: Home: appointments and records (SC-1), error state
2. On Home: appointments and records (SC-1): Taps retry. Next: Home: appointments and records (SC-1), success state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Opens Find a doctor and picks Dr. Rao (empty state)"| SC4
    SC4 -->|"Taps Join waitlist and picks next 14 days"| SC4
    SC4 -->|"Submits the waitlist form (success state)"| SC5
    SC1 -.->|"If the doctor's page fails to load: Opens Find a doctor and picks t... (error state)"| SC4
    SC4 -.->|"Taps retry link (empty state)"| SC4
    SC4 -.->|"If joining the waitlist fails: Submits the waitlist form (error state)"| SC4
    SC4 -.->|"Taps retry link and submits again (success state)"| SC5
```

1. On Home: appointments and records (SC-1): Opens Find a doctor and picks Dr. Rao. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Taps Join waitlist and picks next 14 days. Next: Doctor page (SC-4)
3. On Doctor page (SC-4): Submits the waitlist form. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the doctor's page fails to load (from step 1):*

1. On Home: appointments and records (SC-1): Opens Find a doctor and picks the doctor. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps retry link. Next: Doctor page (SC-4), empty state

*If joining the waitlist fails (from step 3):*

1. On Doctor page (SC-4): Submits the waitlist form. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps retry link and submits again. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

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
    SC1["Home: appointments and records"]
    SC5["My waitlist"]
    SC1 -->|"Opens My waitlist (success state)"| SC5
    SC5 -->|"Taps Leave waitlist on an entry and sees the confirm"| SC5
    SC5 -->|"Confirms leaving the waitlist (empty state)"| SC5
    SC1 -.->|"If the patient is on no waitlist: Opens My waitlist (empty state)"| SC5
    SC1 -.->|"If the waitlist cannot be loaded: Opens My waitlist (error state)"| SC5
    SC5 -.->|"If the entry cannot be removed: Confirms leaving the waitlist (error state)"| SC5
    SC5 -.->|"If the patient cancels the confirm and stays on the waitlist: Cance... (success state)"| SC5
```

1. On Home: appointments and records (SC-1): Opens My waitlist. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Taps Leave waitlist on an entry and sees the confirm. Next: My waitlist (SC-5)
3. On My waitlist (SC-5): Confirms leaving the waitlist. Next: My waitlist (SC-5), empty state

*If the patient is on no waitlist (from step 1):*

1. On Home: appointments and records (SC-1): Opens My waitlist. Next: My waitlist (SC-5), empty state

*If the waitlist cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Opens My waitlist. Next: My waitlist (SC-5), error state

*If the entry cannot be removed (from step 3):*

1. On My waitlist (SC-5): Confirms leaving the waitlist. Next: My waitlist (SC-5), error state

*If the patient cancels the confirm and stays on the waitlist (from step 2):*

1. On My waitlist (SC-5): Cancels the leave confirm. Next: My waitlist (SC-5), success state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC8["Doctor waitlist (staff)"]
    SC1 -->|"Opens Clinic desk: doctor waitlist for Dr. Iyer (success state)"| SC8
    SC1 -.->|"If no one is waiting for the doctor: Opens Clinic desk: doctor wait... (empty state)"| SC8
    SC1 -.->|"If the waitlist cannot be loaded: Opens Clinic desk: doctor waitlist (error state)"| SC8
```

1. On Home: appointments and records (SC-1): Opens Clinic desk: doctor waitlist for Dr. Iyer. Next: Doctor waitlist (staff) (SC-8), success state *(criteria: FT-5.AC8)*

*If no one is waiting for the doctor (from step 1):*

1. On Home: appointments and records (SC-1): Opens Clinic desk: doctor waitlist. Next: Doctor waitlist (staff) (SC-8), empty state

*If the waitlist cannot be loaded (from step 1):*

1. On Home: appointments and records (SC-1): Opens Clinic desk: doctor waitlist. Next: Doctor waitlist (staff) (SC-8), error state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Opens Find a doctor and picks a fully booked doctor (empty state)"| SC4
    SC4 -->|"Sees Join waitlist, taps it and picks a date window"| SC4
    SC4 -->|"Submits the waitlist form (success state)"| SC5
    SC1 -.->|"If the doctor has a free slot in the next 30 days: Opens Find a doc... (free slots state)"| SC4
    SC1 -.->|"If the doctor's page fails to load: Opens Find a doctor and picks t... (error state)"| SC4
    SC4 -.->|"If joining the waitlist fails: Submits the waitlist form (error state)"| SC4
```

1. On Home: appointments and records (SC-1): Opens Find a doctor and picks a fully booked doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Sees Join waitlist, taps it and picks a date window. Next: Doctor page (SC-4)
3. On Doctor page (SC-4): Submits the waitlist form. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the doctor has a free slot in the next 30 days (from step 1):*

1. On Home: appointments and records (SC-1): Opens Find a doctor and picks a doctor with free slots. Next: Doctor page (SC-4), free slots state *(criteria: FT-5.AC2)*

*If the doctor's page fails to load (from step 1):*

1. On Home: appointments and records (SC-1): Opens Find a doctor and picks the doctor. Next: Doctor page (SC-4), error state

*If joining the waitlist fails (from step 3):*

1. On Doctor page (SC-4): Submits the waitlist form. Next: Doctor page (SC-4), error state

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC6["Payment"]
    SC1 -->|"Taps Pay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Waits while the spinner keeps showing (submitting too long state)"| SC6
    SC6 -.->|"If the card is declined: Taps Pay once (error state)"| SC6
    SC6 -.->|"Taps Pay again to try another card (loading state)"| SC6
```

1. On Home: appointments and records (SC-1): Taps Pay on an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), loading state
3. On Payment (SC-6): Waits while the spinner keeps showing. Next: Payment (SC-6), submitting too long state *(criteria: FT-8.AC2)*

*If the card is declined (from step 2):*

1. On Payment (SC-6): Taps Pay once. Next: Payment (SC-6), error state
2. On Payment (SC-6): Taps Pay again to try another card. Next: Payment (SC-6), loading state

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
    SC1["Home: appointments and records"]
    SC6["Payment"]
    SC1 -->|"Taps Pay on an appointment"| SC6
    SC6 -->|"Taps Pay (loading state)"| SC6
    SC6 -->|"Sees the payment complete once (success state)"| SC6
    SC6 -.->|"If the request times out with no answer: Taps Pay and the request t..."| SC1
    SC1 -.->|"Taps Pay on the same appointment again (earlier attempt f... state)"| SC6
```

1. On Home: appointments and records (SC-1): Taps Pay on an appointment. Next: Payment (SC-6)
2. On Payment (SC-6): Taps Pay. Next: Payment (SC-6), loading state
3. On Payment (SC-6): Sees the payment complete once. Next: Payment (SC-6), success state

*If the request times out with no answer (from step 2):*

1. On Payment (SC-6): Taps Pay and the request times out. Next: Home: appointments and records (SC-1)
2. On Home: appointments and records (SC-1): Taps Pay on the same appointment again. Next: Payment (SC-6), earlier attempt found state *(criteria: FT-8.AC4)*

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC6["Payment"]
    SC1 -->|"Taps Pay on the appointment that was charged twice (paid state)"| SC6
    SC6 -->|"Reads the status and the refund note (paid state)"| SC6
```

1. On Home: appointments and records (SC-1): Taps Pay on the appointment that was charged twice. Next: Payment (SC-6), paid state
2. On Payment (SC-6): Reads the status and the refund note. Next: Payment (SC-6), paid state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC6["Payment"]
    SC1 -->|"Opens payment for an appointment after a timed-out attempt (earlier attempt f... state)"| SC6
    SC6 -->|"Reads the earlier attempt status, then taps Pay (loading state)"| SC6
    SC1 -.->|"If the bank returns the patient and the payment is already recorded... (paid state)"| SC6
```

1. On Home: appointments and records (SC-1): Opens payment for an appointment after a timed-out attempt. Next: Payment (SC-6), earlier attempt found state *(criteria: FT-8.AC4)*
2. On Payment (SC-6): Reads the earlier attempt status, then taps Pay. Next: Payment (SC-6), loading state

*If the bank returns the patient and the payment is already recorded (from step 1):*

1. On Home: appointments and records (SC-1): Opens payment after returning from the bank. Next: Payment (SC-6), paid state *(criteria: FT-8.AC7)*

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["Home: appointments and records"]
    SC10["Patient insurance"]
    SC11["Billing"]
    SC1 -->|"Opens Clinic desk: patient insurance"| SC10
    SC10 -->|"Enters policy number and group, taps Save (success state)"| SC10
    SC10 -.->|"If the policy number is left blank: Leaves policy number blank, tap... (error state)"| SC10
    SC10 -.->|"Types the policy number, taps Save (success state)"| SC10
    SC10 -.->|"If the patient already has saved insurance and the policy number is... (success state)"| SC10
    SC10 -.->|"Goes back to home"| SC1
    SC1 -.->|"Opens Clinic desk: billing (success state)"| SC11
```

1. On Home: appointments and records (SC-1): Opens Clinic desk: patient insurance. Next: Patient insurance (SC-10)
2. On Patient insurance (SC-10): Enters policy number and group, taps Save. Next: Patient insurance (SC-10), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 2):*

1. On Patient insurance (SC-10): Leaves policy number blank, taps Save. Next: Patient insurance (SC-10), error state *(criteria: FT-13.AC6)*
2. On Patient insurance (SC-10): Types the policy number, taps Save. Next: Patient insurance (SC-10), success state

*If the patient already has saved insurance and the policy number is changed (from step 2):*

1. On Patient insurance (SC-10): Changes the policy number, taps Save. Next: Patient insurance (SC-10), success state
2. On Patient insurance (SC-10): Goes back to home. Next: Home: appointments and records (SC-1)
3. On Home: appointments and records (SC-1): Opens Clinic desk: billing. Next: Billing (SC-11), success state *(criteria: FT-13.AC4)*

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
    SC1["Home: appointments and records"]
    SC11["Billing"]
    SC1 -->|"Opens Clinic desk: billing for a patient with saved insurance (success state)"| SC11
    SC1 -.->|"If the patient has no saved insurance: Opens Clinic desk: billing f... (empty state)"| SC11
    SC11 -.->|"Types policy number and group by hand"| SC11
```

1. On Home: appointments and records (SC-1): Opens Clinic desk: billing for a patient with saved insurance. Next: Billing (SC-11), success state *(criteria: FT-13.AC2, FT-13.AC3)*

*If the patient has no saved insurance (from step 1):*

1. On Home: appointments and records (SC-1): Opens Clinic desk: billing for a patient with no insurance. Next: Billing (SC-11), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-11): Types policy number and group by hand. Next: Billing (SC-11)
