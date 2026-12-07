# Design from eval run 1

## Screens

### SC-1: My appointments (home)

**Purpose.** See the appointments and records of one chosen family profile, with reminders matching the times shown.

**Used by.** a couple sharing a phone

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** The chosen profile has no appointments yet. An empty state offers to book a visit.
- **loading.** The profile switcher is shown and the appointment list is loading.
- **error.** A banner says appointments could not load, with a retry link.
- **success.** Only the chosen profile's appointments are listed, each with weekday, date and time with its zone label. A parent with only their own profile sees their old bookings unchanged. *(criteria: FT-1.AC5, FT-1.AC8)*
- **records view.** The Records tab shows only the chosen profile's records. Other profiles' records do not appear. *(criteria: FT-1.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Appointments header | screen title; name of chosen profile | open Book a visit |
| list | Profile switcher | profile name | pick a profile; open Family profiles |
| tabs | Appointments and records tabs | Appointments; Records | pick a view |
| list | Appointment list | doctor; weekday and date; time with zone label; payment status | open Pay for appointment; open a row |
| list | Records list | record title; record date | open a record |
| button | My waitlist link | label | open My waitlist |
| empty_state | No appointments | why the list is empty | book a visit |
| button | Delayed reminders report link (staff) | label | open Delayed reminders report |
| button | Booking lookup link (staff) | label | open Booking detail (staff) |
| button | Patient insurance link (staff) | label | open Patient insurance |
| button | Doctor waitlist link (staff) | label | open Doctor waitlist (staff) |

### SC-2: Family profiles

**Purpose.** See the profiles under this login and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**States**

- **empty.** Only the account holder's own profile exists. The add family member form is untouched.
- **loading.** The profile list is loading, or the new profile is being saved.
- **error.** A banner says the profile could not be saved. The form keeps what was typed.
- **success.** The new profile for the child appears in the profile list within 5 seconds. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Family profiles header | screen title | back |
| list | Profile list | profile name; date of birth | open a row; add a row |
| form | Add family member form | name and date of birth fields, no phone number needed | submit; cancel |
| field | Name | label; value; required | type |
| field | Date of birth | label; value; required | pick a date |
| button | Add family member | label | click |

### SC-3: Book a visit

**Purpose.** Choose who the visit is for and book it.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** A new booking with a required 'Who is this visit for?' selector listing all profiles under the login, none picked. *(criteria: FT-1.AC1)*
- **loading.** Profiles and slots are loading, or the booking is being submitted.
- **error.** The booking is blocked and the message 'Select who the visit is for' is shown by the selector. *(criteria: FT-1.AC7)*
- **success.** The booking is confirmed and names the chosen profile, with the account holder shown separately.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Book a visit header | screen title | back |
| form | Booking form | doctor; slot; chosen profile | submit; cancel |
| field | Who is this visit for? | label; all profiles under the login; required | pick a profile |
| banner | Selection error | error message | dismiss |

### SC-4: Doctor page

**Purpose.** See a doctor's free slots, or join the waitlist when the doctor is fully booked.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- **loading.** The doctor's details and slots are loading.
- **error.** A banner says the page or the waitlist request failed, with a retry link.
- **success.** The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears. *(criteria: FT-5.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor header | doctor name; specialty | back |
| list | Free slots | slot date and time | open Book a visit for a slot |
| empty_state | Fully booked | a sentence saying no free slots in the next 30 days | join waitlist |
| button | Join waitlist | label | click |
| modal | Waitlist window | date window choice such as next 14 days | confirm; cancel |

### SC-5: My waitlist

**Purpose.** See waitlist entries with their status and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**States**

- **empty.** The patient is on no waitlists. An empty state says so and points to finding a doctor.
- **loading.** The entries are loading.
- **error.** A banner says the waitlist could not load or the entry could not be removed.
- **success.** Each entry shows the doctor, the status 'Waiting' and the date window, such as 14 days. *(criteria: FT-5.AC1)*
- **fulfilled.** After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts. *(criteria: FT-5.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | My waitlist header | screen title | back |
| list | Waitlist entries | doctor name; status; date window | leave waitlist; open the doctor page |
| modal | Leave waitlist confirm | question about leaving this doctor's waitlist; alerts will stop | confirm; cancel |
| empty_state | No waitlists | why the list is empty | find a doctor |

### SC-6: Pay for appointment

**Purpose.** Pay the copay once and see what happened to the payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** Nothing paid or pending for this appointment. The copay amount and an enabled Pay button are shown.
- **loading.** After Pay is tapped a spinner shows and the Pay button is disabled, even after 10 seconds. *(criteria: FT-8.AC2)*
- **error.** A banner says the payment failed, such as a declined card, and offers Pay again with another card.
- **success.** The payment shows as paid with the amount and appointment.
- **earlier attempt.** On reopening after a timeout, the status of the earlier attempt (pending, paid or failed) is shown before Pay is offered. *(criteria: FT-8.AC4)*
- **already paid.** After returning from the bank with a recorded payment, the page shows paid and has no Pay button. *(criteria: FT-8.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back |
| card | Copay summary | appointment; copay amount |  |
| banner | Payment status | pending, paid or failed; refund note if a duplicate was refunded | dismiss |
| button | Pay | label; disabled once submitted | click |

### SC-7: Booking detail (staff)

**Purpose.** Check the patient name on a booking and open the right chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**States**

- **empty.** No booking is open yet. A search or pick prompt is shown.
- **loading.** The booking is loading.
- **error.** A banner says the booking or chart could not be opened.
- **success.** The patient name field shows the booked profile (such as Arjun Nair), with the account holder shown separately (such as Deepa Nair). *(criteria: FT-1.AC3)*
- **chart opened.** The chart opened from the booking is the booked patient's, not the account holder's. *(criteria: FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | booking; date and time | back |
| card | Booking facts | patient name; date of birth; account holder; doctor; slot | open chart |
| button | Open chart | label | click |

### SC-8: Patient insurance

**Purpose.** Save or change a patient's policy number and group on the patient record.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance. The insurance form is untouched.
- **loading.** The record is loading or the insurance details are being saved.
- **error.** An error message names the policy number field and nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The patient record shows the saved policy number and group. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Patient record header | patient name | back; open billing |
| card | Saved insurance | policy number; group | edit |
| form | Insurance form | policy number and group, pre-filled if saved | submit; cancel |
| field | Policy number | label; value; required | type |
| field | Group | label; value | type |

### SC-9: Billing

**Purpose.** Bill a visit with insurance details pre-filled from the patient record.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance, so policy number and group are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** Billing details and saved insurance are loading.
- **error.** A banner says billing could not be completed.
- **success.** Billing is complete for the visit.
- **pre-filled.** The policy number and group fields show the saved values, including a changed policy number on the next visit. Staff can overwrite them for this visit. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | patient name; visit date | back |
| form | Billing form | visit charges; insurance fields | submit; cancel |
| field | Policy number | label; saved value or blank | type |
| field | Group | label; saved value or blank | type |

### SC-10: Doctor waitlist (staff)

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor.
- **loading.** The waitlist is loading.
- **error.** A banner says the waitlist could not load, with a retry link.
- **success.** All waiting patient names are listed in join order, each with the join date and time. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor waitlist header | doctor name | back |
| list | Waiting patients | patient name; join date and time; date window | open a row |
| empty_state | Nobody waiting | a sentence saying no one is waiting |  |

### SC-11: Delayed reminders report

**Purpose.** See reminders that are still unsent 30 minutes after their scheduled time.

**Used by.** front-desk staff

**Serves**

- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report is loading.
- **error.** A banner says the report could not load, with a retry link.
- **success.** Reminders unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | screen title | back |
| list | Delayed reminders | patient name; appointment time; scheduled send time; status 'Delayed' | open the booking |
| empty_state | No delays | a sentence saying no reminders are delayed |  |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** the patient (or the account holder for a profile with no phone)
- **Trigger:** a reminder's scheduled send time arrives
- **Timing:** at the scheduled send time. A reminder due at 02:00 local time is held until 08:00 local time, unless the appointment starts before 10:00
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5, FT-4.AC8

> Reminder: {patient_name} has an appointment with {doctor_name} on {weekday} {day_month} at {time} {clinic_time_zone_label}.

### MSG-2: Waitlist slot open

- **Channel:** push
- **To:** the first waiting patient on the doctor's waitlist
- **Trigger:** another patient cancels a slot with the doctor and the waiting patient's window matches
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot opened with {doctor_name}. Body: {doctor_name} has a slot on {slot_date} at {slot_time}. Open the app to book it within 30 minutes.

### MSG-3: Waitlist slot offered to next patient

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the patient notified before has not booked the slot after 30 minutes
- **Timing:** 30 minutes after the previous patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot opened with {doctor_name}. Body: {doctor_name} has a slot on {slot_date} at {slot_time}. Open the app to book it.

### MSG-4: Duplicate charge refunded

- **Channel:** email
- **To:** the patient who paid twice
- **Trigger:** a refund of a duplicate charge is created
- **Timing:** within 15 minutes of the refund being created
- **Satisfies:** FT-8.AC6

> Subject: We refunded a duplicate charge. Body: Hi {patient_name}, you were charged twice for your appointment with {doctor_name} on {appointment_date}. We have started a refund of {refund_amount}. You don't need to do anything.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Schedule one 08:00 reminder plus 500 others for the same hour in a test run. Check the SMS provider hand-off log. Pass if the patient's reminder is handed over by 08:05.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders scheduled for one hour. Compare provider delivery reports with scheduled times. Pass if at least 990 are delivered within 15 minutes of their scheduled time.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Block sending for a reminder until after the appointment start time. Check the send log and provider report. Pass if no SMS is sent for it.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Add Patient A at 09:00 and Patient B at 09:30 with matching windows, then open a slot. Check the push log. Pass if only Patient A gets a notification at first.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** With a 'Waiting' entry, tap Leave waitlist. Query the database, then open and cancel a Dr. Rao slot. Pass if the entry is gone and the push log shows nothing sent to that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** Tap Pay twice within 2 seconds on a $30 copay for A-100 in a test run. Query the payment provider's charges. Pass if there is exactly one $30 charge for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Keep a first payment for A-100 pending, then submit a second from a new page load. Check the response and the provider's charges. Pass if the second is rejected and no new charge exists.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for one copay on A-100 in a test account. Check the refund records. Pass if a refund of the second charge starts within 1 business day with no patient request.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Decline the first card for A-100, then pay with a different card. Query the provider's charges. Pass if one new $30 charge exists.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Open billing with saved insurance, overwrite the group, and complete billing. Query the billing record for that visit. Pass if it holds the overwritten group.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["Book a visit"]
    SC1 -->|"Taps Book a visit (empty state)"| SC3
    SC3 -->|"Picks the child from Who is this visit for, then doctor and slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If no profile is selected: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks the child and submits again (success state)"| SC3
```

1. On My appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-3), empty state *(criteria: FT-1.AC1)*
2. On Book a visit (SC-3): Picks the child from Who is this visit for, then doctor and slot. Next: Book a visit (SC-3)
3. On Book a visit (SC-3): Submits the booking. Next: Book a visit (SC-3), success state

*If no profile is selected (from step 3):*

1. On Book a visit (SC-3): Submits without picking a profile. Next: Book a visit (SC-3), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-3): Picks the child and submits again. Next: Book a visit (SC-3), success state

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
    SC1 -->|"Opens Family profiles from the profile switcher"| SC2
    SC2 -->|"Types the child's name and picks date of birth, no phone number"| SC2
    SC2 -->|"Taps Add family member (success state)"| SC2
    SC2 -.->|"If the profile could not be saved: Taps Add family member (error state)"| SC2
    SC2 -.->|"Taps Add family member again with the typed details kept (success state)"| SC2
```

1. On My appointments (SC-1): Opens Family profiles from the profile switcher. Next: Family profiles (SC-2)
2. On Family profiles (SC-2): Types the child's name and picks date of birth, no phone number. Next: Family profiles (SC-2)
3. On Family profiles (SC-2): Taps Add family member. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If the profile could not be saved (from step 3):*

1. On Family profiles (SC-2): Taps Add family member. Next: Family profiles (SC-2), error state
2. On Family profiles (SC-2): Taps Add family member again with the typed details kept. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC7["Booking detail (staff)"]
    SC1 -->|"Opens Booking lookup from the staff links (empty state)"| SC7
    SC7 -->|"Picks the booking for Arjun Nair (success state)"| SC7
    SC7 -->|"Taps Open chart (chart opened state)"| SC7
    SC7 -.->|"If the booking could not be opened: Picks the booking (error state)"| SC7
    SC7 -.->|"If the chart could not be opened: Taps Open chart (error state)"| SC7
```

1. On My appointments (SC-1): Opens Booking lookup from the staff links. Next: Booking detail (staff) (SC-7), empty state
2. On Booking detail (staff) (SC-7): Picks the booking for Arjun Nair. Next: Booking detail (staff) (SC-7), success state *(criteria: FT-1.AC3)*
3. On Booking detail (staff) (SC-7): Taps Open chart. Next: Booking detail (staff) (SC-7), chart opened state *(criteria: FT-1.AC4)*

*If the booking could not be opened (from step 2):*

1. On Booking detail (staff) (SC-7): Picks the booking. Next: Booking detail (staff) (SC-7), error state

*If the chart could not be opened (from step 3):*

1. On Booking detail (staff) (SC-7): Taps Open chart. Next: Booking detail (staff) (SC-7), error state

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens the app and sees own profile with old bookings (success state)"| SC1
    SC1 -->|"Picks Asha in the profile switcher (success state)"| SC1
    SC1 -->|"Opens the Records tab (records view state)"| SC1
    SC1 -.->|"If the chosen profile has no appointments: Picks a profile with no... (empty state)"| SC1
    SC1 -.->|"If appointments could not load: Picks a profile (error state)"| SC1
    SC1 -.->|"Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Opens the app and sees own profile with old bookings. Next: My appointments (SC-1), success state *(criteria: FT-1.AC8)*
2. On My appointments (SC-1): Picks Asha in the profile switcher. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*
3. On My appointments (SC-1): Opens the Records tab. Next: My appointments (SC-1), records view state *(criteria: FT-1.AC6)*

*If the chosen profile has no appointments (from step 2):*

1. On My appointments (SC-1): Picks a profile with no bookings. Next: My appointments (SC-1), empty state

*If appointments could not load (from step 2):*

1. On My appointments (SC-1): Picks a profile. Next: My appointments (SC-1), error state
2. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state *(criteria: FT-1.AC5)*

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC3["Book a visit"]
    SC1 -->|"Taps Book a visit (empty state)"| SC3
    SC3 -->|"Picks the child's profile, doctor and slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If no profile is selected: Submits without picking a profile (error state)"| SC3
    SC3 -.->|"Picks the child's profile and submits again (success state)"| SC3
```

1. On My appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-3), empty state *(criteria: FT-1.AC1)*
2. On Book a visit (SC-3): Picks the child's profile, doctor and slot. Next: Book a visit (SC-3)
3. On Book a visit (SC-3): Submits the booking. Next: Book a visit (SC-3), success state

*If no profile is selected (from step 3):*

1. On Book a visit (SC-3): Submits without picking a profile. Next: Book a visit (SC-3), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-3): Picks the child's profile and submits again. Next: Book a visit (SC-3), success state

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens My appointments and checks the appointment time against the r... (success state)"| SC1
    SC1 -.->|"If the appointments fail to load: Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments and checks the appointment time against the reminder. Next: My appointments (SC-1), success state

*If the appointments fail to load (from step 1):*

1. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state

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
    SC1 -->|"Opens My appointments and reads weekday, date and time with zone label (success state)"| SC1
    SC1 -.->|"If the appointments fail to load: Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments and reads weekday, date and time with zone label. Next: My appointments (SC-1), success state

*If the appointments fail to load (from step 1):*

1. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Picks the child's profile in the switcher (success state)"| SC1
    SC1 -->|"Checks the child's vaccination slot time and zone label (success state)"| SC1
    SC1 -.->|"If the child's profile has no appointments: Picks the child's profi... (empty state)"| SC1
```

1. On My appointments (SC-1): Picks the child's profile in the switcher. Next: My appointments (SC-1), success state
2. On My appointments (SC-1): Checks the child's vaccination slot time and zone label. Next: My appointments (SC-1), success state

*If the child's profile has no appointments (from step 1):*

1. On My appointments (SC-1): Picks the child's profile and sees nothing booked. Next: My appointments (SC-1), empty state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC11["Delayed reminders report"]
    SC1 -->|"Opens the delayed reminders report (success state)"| SC11
    SC1 -.->|"If no reminders are delayed: Opens the delayed reminders report (empty state)"| SC11
    SC1 -.->|"If the report fails to load: Opens the delayed reminders report (error state)"| SC11
    SC11 -.->|"Taps the retry link (success state)"| SC11
```

1. On My appointments (SC-1): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 1):*

1. On My appointments (SC-1): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), empty state

*If the report fails to load (from step 1):*

1. On My appointments (SC-1): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), error state
2. On Delayed reminders report (SC-11): Taps the retry link. Next: Delayed reminders report (SC-11), success state *(criteria: FT-4.AC7)*

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC1 -->|"Opens My appointments and checks the upcoming times with zone labels (success state)"| SC1
    SC1 -.->|"If the appointments fail to load: Taps the retry link (success state)"| SC1
```

1. On My appointments (SC-1): Opens My appointments and checks the upcoming times with zone labels. Next: My appointments (SC-1), success state

*If the appointments fail to load (from step 1):*

1. On My appointments (SC-1): Taps the retry link. Next: My appointments (SC-1), success state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC5["My waitlist"]
    SC4["Doctor page"]
    SC1 -->|"Taps My waitlist link (empty state)"| SC5
    SC5 -->|"Taps Find a doctor and opens the fully booked doctor (empty state)"| SC4
    SC4 -->|"Taps Join waitlist"| SC4
    SC4 -->|"Picks 'next 14 days' and confirms (success state)"| SC5
    SC4 -.->|"If the waitlist request fails: Confirms the date window (error state)"| SC4
    SC4 -.->|"Taps retry link"| SC4
```

1. On My appointments (SC-1): Taps My waitlist link. Next: My waitlist (SC-5), empty state
2. On My waitlist (SC-5): Taps Find a doctor and opens the fully booked doctor. Next: Doctor page (SC-4), empty state
3. On Doctor page (SC-4): Taps Join waitlist. Next: Doctor page (SC-4)
4. On Doctor page (SC-4): Picks 'next 14 days' and confirms. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the waitlist request fails (from step 4):*

1. On Doctor page (SC-4): Confirms the date window. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps retry link. Next: Doctor page (SC-4)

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
    SC3["Book a visit"]
    SC1 -->|"Taps My waitlist link (success state)"| SC5
    SC5 -->|"Opens the doctor page after a slot opens (success state)"| SC4
    SC4 -->|"Opens Book a visit for the offered slot (empty state)"| SC3
    SC3 -->|"Picks profile and confirms the booking (success state)"| SC3
    SC3 -->|"Goes back to home (success state)"| SC1
    SC1 -->|"Taps My waitlist link (fulfilled state)"| SC5
    SC5 -.->|"If the patient no longer wants the slot and leaves the waitlist: Ta..."| SC5
    SC5 -.->|"Confirms leaving (empty state)"| SC5
    SC5 -.->|"If the entry could not be removed: Taps Leave waitlist on the entry"| SC5
    SC5 -.->|"Confirms leaving (error state)"| SC5
```

1. On My appointments (SC-1): Taps My waitlist link. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Opens the doctor page after a slot opens. Next: Doctor page (SC-4), success state
3. On Doctor page (SC-4): Opens Book a visit for the offered slot. Next: Book a visit (SC-3), empty state
4. On Book a visit (SC-3): Picks profile and confirms the booking. Next: Book a visit (SC-3), success state
5. On Book a visit (SC-3): Goes back to home. Next: My appointments (SC-1), success state
6. On My appointments (SC-1): Taps My waitlist link. Next: My waitlist (SC-5), fulfilled state *(criteria: FT-5.AC6)*

*If the patient no longer wants the slot and leaves the waitlist (from step 2):*

1. On My waitlist (SC-5): Taps Leave waitlist on the entry. Next: My waitlist (SC-5)
2. On My waitlist (SC-5): Confirms leaving. Next: My waitlist (SC-5), empty state

*If the entry could not be removed (from step 2):*

1. On My waitlist (SC-5): Taps Leave waitlist on the entry. Next: My waitlist (SC-5)
2. On My waitlist (SC-5): Confirms leaving. Next: My waitlist (SC-5), error state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC10["Doctor waitlist (staff)"]
    SC1 -->|"Opens the fully booked doctor's waitlist from the staff links (success state)"| SC10
    SC1 -.->|"If no one is waiting for the doctor: Opens the doctor's waitlist fr... (empty state)"| SC10
    SC1 -.->|"If the waitlist cannot load: Opens the doctor's waitlist from the s... (error state)"| SC10
    SC10 -.->|"Taps retry link (success state)"| SC10
```

1. On My appointments (SC-1): Opens the fully booked doctor's waitlist from the staff links. Next: Doctor waitlist (staff) (SC-10), success state *(criteria: FT-5.AC8)*

*If no one is waiting for the doctor (from step 1):*

1. On My appointments (SC-1): Opens the doctor's waitlist from the staff links. Next: Doctor waitlist (staff) (SC-10), empty state

*If the waitlist cannot load (from step 1):*

1. On My appointments (SC-1): Opens the doctor's waitlist from the staff links. Next: Doctor waitlist (staff) (SC-10), error state
2. On Doctor waitlist (staff) (SC-10): Taps retry link. Next: Doctor waitlist (staff) (SC-10), success state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC5["My waitlist"]
    SC4["Doctor page"]
    SC1 -->|"Taps My waitlist link (empty state)"| SC5
    SC5 -->|"Taps Find a doctor and opens a fully booked doctor (empty state)"| SC4
    SC4 -->|"Sees Join waitlist and taps it"| SC4
    SC5 -.->|"If the doctor has a free slot in the next 30 days: Opens the doctor... (success state)"| SC4
    SC5 -.->|"If the doctor page fails to load: Opens the doctor page (error state)"| SC4
    SC4 -.->|"Taps retry link"| SC4
```

1. On My appointments (SC-1): Taps My waitlist link. Next: My waitlist (SC-5), empty state
2. On My waitlist (SC-5): Taps Find a doctor and opens a fully booked doctor. Next: Doctor page (SC-4), empty state
3. On Doctor page (SC-4): Sees Join waitlist and taps it. Next: Doctor page (SC-4)

*If the doctor has a free slot in the next 30 days (from step 2):*

1. On My waitlist (SC-5): Opens the doctor page. Next: Doctor page (SC-4), success state *(criteria: FT-5.AC2)*

*If the doctor page fails to load (from step 2):*

1. On My waitlist (SC-5): Opens the doctor page. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps retry link. Next: Doctor page (SC-4)

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Pay for appointment"]
    SC1 -->|"Taps Pay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Waits for payment to finish (success state)"| SC6
    SC6 -.->|"If the card is declined: Sees payment failed banner (error state)"| SC6
    SC6 -.->|"Taps Pay again with another card (loading state)"| SC6
```

1. On My appointments (SC-1): Taps Pay on an appointment. Next: Pay for appointment (SC-6)
2. On Pay for appointment (SC-6): Taps Pay once. Next: Pay for appointment (SC-6), loading state *(criteria: FT-8.AC2)*
3. On Pay for appointment (SC-6): Waits for payment to finish. Next: Pay for appointment (SC-6), success state

*If the card is declined (from step 2):*

1. On Pay for appointment (SC-6): Sees payment failed banner. Next: Pay for appointment (SC-6), error state
2. On Pay for appointment (SC-6): Taps Pay again with another card. Next: Pay for appointment (SC-6), loading state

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
    SC6["Pay for appointment"]
    SC1 -->|"Taps Pay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Sees one payment marked paid (success state)"| SC6
    SC6 -.->|"If the card is declined: Sees payment failed banner (error state)"| SC6
    SC6 -.->|"Taps Pay again with another card (loading state)"| SC6
```

1. On My appointments (SC-1): Taps Pay on an appointment. Next: Pay for appointment (SC-6)
2. On Pay for appointment (SC-6): Taps Pay once. Next: Pay for appointment (SC-6), loading state
3. On Pay for appointment (SC-6): Sees one payment marked paid. Next: Pay for appointment (SC-6), success state

*If the card is declined (from step 2):*

1. On Pay for appointment (SC-6): Sees payment failed banner. Next: Pay for appointment (SC-6), error state
2. On Pay for appointment (SC-6): Taps Pay again with another card. Next: Pay for appointment (SC-6), loading state

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Pay for appointment"]
    SC1 -->|"Taps Pay on the appointment that was charged twice"| SC6
    SC6 -->|"Reads payment status with the refund note for the duplicate (success state)"| SC6
```

1. On My appointments (SC-1): Taps Pay on the appointment that was charged twice. Next: Pay for appointment (SC-6)
2. On Pay for appointment (SC-6): Reads payment status with the refund note for the duplicate. Next: Pay for appointment (SC-6), success state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC6["Pay for appointment"]
    SC1 -->|"Reopens the payment page after a timeout (earlier attempt state)"| SC6
    SC6 -->|"Reads earlier attempt status, then taps Pay (loading state)"| SC6
    SC6 -->|"Sees the payment result (success state)"| SC6
    SC1 -.->|"If the patient returns from the bank and the payment is already rec... (already paid state)"| SC6
    SC6 -.->|"If the new payment fails: Taps Pay and sees payment failed (error state)"| SC6
```

1. On My appointments (SC-1): Reopens the payment page after a timeout. Next: Pay for appointment (SC-6), earlier attempt state *(criteria: FT-8.AC4)*
2. On Pay for appointment (SC-6): Reads earlier attempt status, then taps Pay. Next: Pay for appointment (SC-6), loading state
3. On Pay for appointment (SC-6): Sees the payment result. Next: Pay for appointment (SC-6), success state

*If the patient returns from the bank and the payment is already recorded (from step 1):*

1. On My appointments (SC-1): Opens the payment page after returning from the bank. Next: Pay for appointment (SC-6), already paid state *(criteria: FT-8.AC7)*

*If the new payment fails (from step 2):*

1. On Pay for appointment (SC-6): Taps Pay and sees payment failed. Next: Pay for appointment (SC-6), error state

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["My appointments"]
    SC8["Patient insurance"]
    SC1 -->|"Opens Patient insurance from the staff links (empty state)"| SC8
    SC8 -->|"Types policy number and group in the insurance form"| SC8
    SC8 -->|"Taps Save (success state)"| SC8
    SC8 -.->|"If the policy number is left blank: Taps Save with policy number blank (error state)"| SC8
    SC8 -.->|"Types the policy number and taps Save (success state)"| SC8
```

1. On My appointments (SC-1): Opens Patient insurance from the staff links. Next: Patient insurance (SC-8), empty state
2. On Patient insurance (SC-8): Types policy number and group in the insurance form. Next: Patient insurance (SC-8)
3. On Patient insurance (SC-8): Taps Save. Next: Patient insurance (SC-8), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 3):*

1. On Patient insurance (SC-8): Taps Save with policy number blank. Next: Patient insurance (SC-8), error state *(criteria: FT-13.AC6)*
2. On Patient insurance (SC-8): Types the policy number and taps Save. Next: Patient insurance (SC-8), success state *(criteria: FT-13.AC1)*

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
    SC8["Patient insurance"]
    SC9["Billing"]
    SC1 -->|"Opens Patient insurance for a patient with saved insurance from the... (success state)"| SC8
    SC8 -->|"Taps open billing from the patient record (pre-filled state)"| SC9
    SC9 -->|"Keeps or overwrites the saved values and submits billing (success state)"| SC9
    SC8 -.->|"If front desk changes the saved policy number before billing: Taps... (success state)"| SC8
    SC8 -.->|"Taps open billing from the patient record (pre-filled state)"| SC9
    SC8 -.->|"If the patient has no saved insurance: Taps open billing from the p... (empty state)"| SC9
    SC9 -.->|"Types policy number and group by hand and submits billing (success state)"| SC9
    SC9 -.->|"If billing cannot be completed: Submits billing (error state)"| SC9
```

1. On My appointments (SC-1): Opens Patient insurance for a patient with saved insurance from the staff links. Next: Patient insurance (SC-8), success state
2. On Patient insurance (SC-8): Taps open billing from the patient record. Next: Billing (SC-9), pre-filled state *(criteria: FT-13.AC2, FT-13.AC3)*
3. On Billing (SC-9): Keeps or overwrites the saved values and submits billing. Next: Billing (SC-9), success state

*If front desk changes the saved policy number before billing (from step 2):*

1. On Patient insurance (SC-8): Taps edit on saved insurance, changes the policy number to the new value and taps Save. Next: Patient insurance (SC-8), success state
2. On Patient insurance (SC-8): Taps open billing from the patient record. Next: Billing (SC-9), pre-filled state *(criteria: FT-13.AC4)*

*If the patient has no saved insurance (from step 2):*

1. On Patient insurance (SC-8): Taps open billing from the patient record. Next: Billing (SC-9), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-9): Types policy number and group by hand and submits billing. Next: Billing (SC-9), success state

*If billing cannot be completed (from step 3):*

1. On Billing (SC-9): Submits billing. Next: Billing (SC-9), error state
