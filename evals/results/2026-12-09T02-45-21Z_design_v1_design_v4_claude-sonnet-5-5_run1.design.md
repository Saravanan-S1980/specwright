# Design from eval run 1

## Screens

### SC-1: Appointments and records (home)

**Purpose.** See the appointments and records of the selected family member and start anything else from here.

**Used by.** a couple sharing a phone

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.

**States**

- **empty.** The selected profile has no appointments or records yet. The empty message is what the user sees, with the action to book a visit.
- **loading.** A loading spinner banner is shown while the selected profile's appointments and records load.
- **error.** An error banner says the appointments could not be loaded, with a link to try again.
- **success.** The selected profile's own appointments and records are listed, with times in the patient's time zone. Old bookings with names in notes show unchanged under the account holder's own profile. Nothing from other profiles is listed. *(criteria: FT-1.AC5, FT-1.AC6, FT-1.AC8)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Home header | screen title; selected profile name | open family profiles | every state |
| field | Profile picker | profiles under this login; currently selected profile | pick a profile | every state |
| tabs | Appointments or records tabs | Appointments view; Records view | pick a view | every state |
| list | Appointment list | doctor; day and date; time in the patient's time zone; payment status | open an appointment; pay copay | every state |
| list | Records list | record title; record date | open a record | every state |
| empty_state | No appointments message | a sentence saying this profile has nothing booked | book a visit | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Load error banner | could not load message | try again; dismiss | error |
| button | Book a visit | label | start a new booking | every state |
| button | Find a doctor | label | open a doctor's page | every state |
| button | My waitlist | label | open my waitlist | every state |
| button | Staff area | label | open the staff area | every state |

### SC-2: Family profiles

**Purpose.** See the people under this login and add a family member with their own profile.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's own profile is listed and the add-family-member form is untouched.
- **loading.** A loading spinner banner is shown while profiles load or a new profile is saved.
- **error.** An error banner says the profile could not be saved or loaded. The form keeps what was typed.
- **success.** The new family member appears in the profile list within 5 seconds, with no phone number needed. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Profiles header | screen title | back | every state |
| list | Profile list | profile name; date of birth; own profile marker | select a profile | every state |
| button | Add family member | label | open the add form | every state |
| form | Add family member form | name; date of birth; optional phone number | submit; cancel | every state |
| field | Name field | name, required | type | every state |
| field | Date of birth field | date of birth, required | pick a date | every state |
| banner | Loading spinner | loading message |  | loading |
| banner | Profile error banner | error message | dismiss | error |
| banner | Profile added banner | profile added note | dismiss | success |

### SC-3: New booking

**Purpose.** Choose who the visit is for and book it.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** An untouched booking form. The required 'Who is this visit for?' selector lists all profiles under the login. *(criteria: FT-1.AC1)*
- **loading.** A loading spinner banner is shown while the booking is sent.
- **error.** The booking is blocked and an error banner says 'Select who the visit is for' when no profile is chosen. *(criteria: FT-1.AC7)*
- **success.** A success banner confirms the booking for the chosen profile.

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Booking header | screen title | back | every state |
| form | Booking form | who the visit is for; doctor; date and time | submit; cancel | every state |
| field | Who is this visit for selector | all profiles under the login; required rule | pick a profile | every state |
| field | Doctor and slot field | doctor; available slots | pick a slot | every state |
| button | Add family member | label | open family profiles | every state |
| banner | Loading spinner | loading message |  | loading |
| banner | Booking error banner | error message | dismiss | error |
| banner | Booking success banner | booking confirmed for the chosen profile | dismiss | success |

### SC-4: Doctor page

**Purpose.** See a doctor's free slots, or join the waitlist when there are none.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The doctor has no free slots in the next 30 days. The empty message is shown with the 'Join waitlist' form and date window choice.
- **loading.** A loading spinner banner is shown while the doctor's page loads.
- **error.** An error banner says the page or the waitlist request failed.
- **success.** The doctor has at least one free slot in the next 30 days. Slots are listed and no 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Doctor header | doctor name; speciality | back | every state |
| card | Doctor card | doctor name; clinic |  | every state |
| list | Free slots list | slot day and time | book a slot | every state |
| empty_state | Fully booked message | a sentence saying no free slots in the next 30 days | join waitlist | empty |
| form | Join waitlist form | date window choice such as next 14 days | submit with Join waitlist; cancel | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Page error banner | error message | try again; dismiss | error |

### SC-5: My waitlist

**Purpose.** Follow waitlist entries and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** The patient is on no waitlists. The empty message is shown with a way to find a doctor.
- **loading.** A loading spinner banner is shown while entries load.
- **error.** An error banner says the waitlist could not be loaded or the entry could not be removed.
- **success.** An entry for the doctor shows status 'Waiting' and the chosen date window, such as 14 days. *(criteria: FT-5.AC1)*
- **fulfilled.** After the patient books the offered slot within 30 minutes, the entry shows status 'Fulfilled' and gets no more alerts. *(criteria: FT-5.AC6)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Waitlist header | screen title | back | every state |
| list | Waitlist entries | doctor name; status (Waiting or Fulfilled); date window | leave waitlist | every state |
| modal | Leave waitlist confirm | question about leaving this doctor's waitlist; no more alerts for this doctor | confirm; cancel | every state |
| empty_state | No waitlist message | a sentence saying no waitlist entries yet | find a doctor | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Waitlist error banner | error message | dismiss | error |

### SC-6: Pay copay

**Purpose.** Pay the copay for one appointment once and see the state of the payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** The payment page is open before any payment. The copay summary is shown with an active Pay button.
- **loading.** A loading spinner banner is shown after Pay is tapped. The Pay button is disabled, even after 10 seconds. *(criteria: FT-8.AC2)*
- **error.** An error banner says the payment failed, for example a declined card. The Pay button is offered again to try another card.
- **success.** The payment shows as paid, including when the patient returns from the bank and it is already recorded. No Pay button is shown. *(criteria: FT-8.AC7)*
- **earlier attempt.** After a timeout, reopening the page first shows the status of the earlier attempt (pending, paid or failed) in a banner before Pay is offered. *(criteria: FT-8.AC4)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Payment header | screen title; appointment | back | every state |
| card | Copay summary | appointment; doctor; copay amount |  | every state |
| banner | Earlier attempt status | status of the earlier attempt: pending, paid or failed |  | earlier attempt |
| banner | Loading spinner | payment in progress message |  | loading |
| banner | Payment error banner | payment failed message | dismiss | error |
| banner | Paid banner | payment recorded as paid | dismiss | success |
| button | Pay button | Pay label; disabled once submitted | pay | empty, loading, error, earlier attempt |

### SC-7: Clinic booking

**Purpose.** Check who a booking is for and open the right chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

**States**

- **empty.** No booking is open yet. An empty message asks staff to pick a booking.
- **loading.** A loading spinner banner is shown while the booking and chart load.
- **error.** An error banner says the booking or chart could not be opened.
- **success.** The patient name shows the actual patient (Arjun Nair) and the account holder (Deepa Nair) is shown separately. The chart that opens is the patient's, not the account holder's. *(criteria: FT-1.AC3, FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Booking header | screen title | back | every state |
| card | Booking card | patient name; date of birth; account holder name; doctor; appointment time | open chart | every state |
| card | Patient chart | chart owner name; chart summary | open patient insurance; open billing | every state |
| empty_state | No booking message | a sentence saying no booking is open | pick a booking | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Booking error banner | error message | try again; dismiss | error |

### SC-8: Patient insurance

**Purpose.** Save a patient's policy number and group once.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance. The insurance form is untouched.
- **loading.** A loading spinner banner is shown while the details are saved.
- **error.** An error banner names the policy number field when it is blank. Nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The patient record shows the saved policy number and group as saved insurance details. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Patient record header | patient name | back | every state |
| form | Insurance form | saved policy number; saved group | save; cancel | every state |
| field | Policy number field | policy number, required | type | every state |
| field | Group field | group | type | every state |
| card | Saved insurance details | policy number; group |  | success |
| banner | Loading spinner | loading message |  | loading |
| banner | Insurance error banner | error naming the policy number field | dismiss | error |
| button | Open billing | label | open billing for a visit | every state |

### SC-9: Billing

**Purpose.** Complete billing for a visit with insurance details pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** A loading spinner banner is shown while billing loads or is completed.
- **error.** An error banner says billing could not be loaded or completed.
- **success.** A success banner says billing is complete for the visit.
- **pre-filled.** The patient has saved insurance. The policy number and group fields are pre-filled with the saved values, including a changed policy number, and can be overwritten for this visit. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Billing header | screen title; patient name; visit date | back | every state |
| form | Billing form | policy number; group; visit charges | complete billing; cancel | every state |
| field | Policy number field | policy number, pre-filled if saved | type | every state |
| field | Group field | group, pre-filled if saved | type | every state |
| banner | Loading spinner | loading message |  | loading |
| banner | Billing error banner | error message | dismiss | error |
| banner | Billing complete banner | billing complete note | dismiss | success |

### SC-10: Doctor waitlist (staff)

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor. The empty message is shown.
- **loading.** A loading spinner banner is shown while the waitlist loads.
- **error.** An error banner says the waitlist could not be loaded.
- **success.** All waiting patients are listed in join order with the join date and time of each. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Staff waitlist header | doctor name; screen title | back | every state |
| list | Waiting patients | patient name; join date; join time; date window |  | every state |
| empty_state | Nobody waiting message | a sentence saying nobody is waiting for this doctor |  | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Waitlist error banner | error message | try again; dismiss | error |

### SC-11: Delayed reminders report

**Purpose.** See reminders that are still unsent 30 minutes after their scheduled time.

**Used by.** front-desk staff

**Serves**

- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** No reminders are delayed. The empty message is shown.
- **loading.** A loading spinner banner is shown while the report loads.
- **error.** An error banner says the report could not be loaded.
- **success.** Reminders still unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Report header | screen title | back | every state |
| list | Delayed reminders | patient name; appointment time; scheduled reminder time; status 'Delayed' | open the booking | every state |
| empty_state | No delayed reminders message | a sentence saying no reminders are delayed |  | empty |
| banner | Loading spinner | loading message |  | loading |
| banner | Report error banner | error message | try again; dismiss | error |

### SC-12: Staff area

**Purpose.** Front-desk staff start here to open a booking, the delayed reminders report or a doctor's waitlist.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.
- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** Nothing is waiting for staff. The buttons are still offered.
- **loading.** A loading spinner banner is shown while the staff area opens.
- **error.** An error banner says the staff area could not be opened.
- **success.** The staff area is open with a button for each staff task.

**Components**

| Component | Name | Shows | Actions | Shown in |
| --- | --- | --- | --- | --- |
| page_header | Staff area header | screen title | back | every state |
| button | Open a booking | label | open a booking in the clinic system | every state |
| button | Delayed reminders report | label | open the delayed reminders report | every state |
| button | Doctor waitlist | label | open a doctor's waitlist | every state |
| banner | Loading spinner | loading message |  | every state |
| banner | Staff area error banner | error message | try again; dismiss | every state |

## Messages

### MSG-1: Appointment reminder

- **Channel:** sms
- **To:** the patient with the appointment
- **Trigger:** a reminder comes due before an appointment
- **Timing:** at the scheduled reminder time; a reminder due at 02:00 local time is held until 08:00 local time, unless the appointment starts before 10:00
- **Satisfies:** FT-4.AC3, FT-4.AC4, FT-4.AC5, FT-4.AC8

> Reminder: {patient_name} sees {doctor_name} on {weekday} {date} at {appointment_time} {clinic_time_zone_label}.

### MSG-2: Waitlist slot open

- **Channel:** push
- **To:** the first matching patient on the waitlist
- **Trigger:** a slot opens with a doctor the patient is waiting for
- **Timing:** within 2 minutes of the cancellation
- **Satisfies:** FT-5.AC3

> Title: A slot opened with {doctor_name}. Body: {slot_time} is free. Book it within 30 minutes before it goes to the next person.

### MSG-3: Waitlist slot passed on

- **Channel:** push
- **To:** the next matching patient on the waitlist
- **Trigger:** the first patient did not book the open slot
- **Timing:** 30 minutes after the first patient was notified
- **Satisfies:** FT-5.AC5

> Title: A slot is open with {doctor_name}. Body: {slot_time} is free now. Book it in the app.

### MSG-4: Duplicate charge refunded

- **Channel:** email
- **To:** the patient who was charged twice
- **Trigger:** a refund for a duplicate charge is created
- **Timing:** within 15 minutes of the refund being created
- **Satisfies:** FT-8.AC6

> Subject: We refunded a duplicate charge. Body: Hi {patient_name}, you were charged twice for your appointment with {doctor_name} on {appointment_date} ({appointment_id}). We started a refund of {refund_amount}. You do not need to do anything.

## Behind the scenes

Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.

### FT-4.AC1

Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05

**How it would be tested.** Load test: schedule one 08:00 reminder plus 500 others in the same hour. Read the SMS provider hand-off log. Pass if the test reminder's hand-off time is at or before 08:05.

### FT-4.AC2

Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time

**How it would be tested.** Load test with 1,000 reminders scheduled in one hour. Compare provider delivery reports with scheduled times. Pass if at least 990 are delivered within 15 minutes of schedule.

### FT-4.AC6

Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient

**How it would be tested.** Hold a reminder past its appointment start time, for example by stopping the sender. Check the send log and provider report. Pass if no SMS is sent for it after the start time.

### FT-5.AC4

Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.

**How it would be tested.** Join Dr. Iyer's waitlist as Patient A at 09:00 and Patient B at 09:30 with matching windows. Open a slot and read the notification log. Pass if only Patient A is notified at first.

### FT-5.AC7

Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.

**How it would be tested.** Join Dr. Rao's waitlist, tap 'Leave waitlist', then check the database and open a Dr. Rao slot. Pass if the entry is gone and no push is sent to that patient.

### FT-8.AC1

Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100

**How it would be tested.** Automated test on a $30 copay for A-100. Send two Pay requests within 2 seconds and query the charges table. Pass if exactly one $30 charge exists for A-100.

### FT-8.AC3

Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge

**How it would be tested.** Leave a first payment for A-100 pending, then submit a second from a fresh page load. Check the response and the charges table. Pass if the second is rejected and no new charge exists.

### FT-8.AC5

Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking

**How it would be tested.** Create two successful charges for one copay on A-100 in a test setup and run duplicate detection. Check the refund records. Pass if a refund of the second charge is started within 1 business day with no patient request.

### FT-8.AC8

Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**How it would be tested.** Make the first attempt fail with a declined test card, then tap Pay with a different card. Query the charges table. Pass if one new $30 charge is created.

### FT-13.AC7

Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**How it would be tested.** Open billing with pre-filled insurance, change the group, and complete billing. Query the billing record for that visit. Pass if it stores the changed group.

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC3["New booking"]
    SC1 -->|"Taps Book a visit"| SC3
    SC3 -->|"Picks the child in 'Who is this visit for?' and chooses a slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If she submits without picking a profile: Submits with no profile p... (error state)"| SC3
    SC3 -.->|"Picks the child's profile"| SC3
    SC3 -.->|"Submits the booking again (success state)"| SC3
```

1. On Appointments and records (SC-1): Taps Book a visit. Next: New booking (SC-3) *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks the child in 'Who is this visit for?' and chooses a slot. Next: New booking (SC-3)
3. On New booking (SC-3): Submits the booking. Next: New booking (SC-3), success state

*If she submits without picking a profile (from step 2):*

1. On New booking (SC-3): Submits with no profile picked. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks the child's profile. Next: New booking (SC-3)
3. On New booking (SC-3): Submits the booking again. Next: New booking (SC-3), success state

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
    SC1["Appointments and records"]
    SC2["Family profiles"]
    SC1 -->|"Opens family profiles from the header"| SC2
    SC2 -->|"Taps Add family member and enters name and date of birth, no phone"| SC2
    SC2 -->|"Submits the form (success state)"| SC2
    SC2 -.->|"If the profile could not be saved: Submits the form (error state)"| SC2
    SC2 -.->|"Dismisses the error and submits again with the typed details kept (success state)"| SC2
```

1. On Appointments and records (SC-1): Opens family profiles from the header. Next: Family profiles (SC-2)
2. On Family profiles (SC-2): Taps Add family member and enters name and date of birth, no phone. Next: Family profiles (SC-2)
3. On Family profiles (SC-2): Submits the form. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If the profile could not be saved (from step 3):*

1. On Family profiles (SC-2): Submits the form. Next: Family profiles (SC-2), error state
2. On Family profiles (SC-2): Dismisses the error and submits again with the typed details kept. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC7["Clinic booking"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Taps Open a booking"| SC7
    SC7 -->|"Staff pick a booking to open (success state)"| SC7
    SC7 -->|"Opens the chart from the booking card (success state)"| SC7
    SC7 -.->|"If the booking could not be opened: Picks a booking (error state)"| SC7
    SC7 -.->|"Taps try again (success state)"| SC7
    SC7 -.->|"If the chart could not be opened: Opens the chart (error state)"| SC7
    SC7 -.->|"Taps try again (success state)"| SC7
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Taps Open a booking. Next: Clinic booking (SC-7)
3. On Clinic booking (SC-7): Staff pick a booking to open. Next: Clinic booking (SC-7), success state *(criteria: FT-1.AC3)*
4. On Clinic booking (SC-7): Opens the chart from the booking card. Next: Clinic booking (SC-7), success state *(criteria: FT-1.AC4)*

*If the booking could not be opened (from step 3):*

1. On Clinic booking (SC-7): Picks a booking. Next: Clinic booking (SC-7), error state
2. On Clinic booking (SC-7): Taps try again. Next: Clinic booking (SC-7), success state *(criteria: FT-1.AC3)*

*If the chart could not be opened (from step 4):*

1. On Clinic booking (SC-7): Opens the chart. Next: Clinic booking (SC-7), error state
2. On Clinic booking (SC-7): Taps try again. Next: Clinic booking (SC-7), success state *(criteria: FT-1.AC4)*

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC2["Family profiles"]
    SC1 -->|"Opens family profiles from the header"| SC2
    SC2 -->|"Selects own profile (success state)"| SC1
    SC1 -->|"Opens the Records tab (success state)"| SC1
    SC2 -.->|"If the appointments could not be loaded: Selects own profile (error state)"| SC1
    SC1 -.->|"Taps try again (success state)"| SC1
    SC1 -.->|"If an existing account with old bookings opens the app after releas... (success state)"| SC1
```

1. On Appointments and records (SC-1): Opens family profiles from the header. Next: Family profiles (SC-2)
2. On Family profiles (SC-2): Selects own profile. Next: Appointments and records (SC-1), success state *(criteria: FT-1.AC5)*
3. On Appointments and records (SC-1): Opens the Records tab. Next: Appointments and records (SC-1), success state *(criteria: FT-1.AC6)*

*If the appointments could not be loaded (from step 2):*

1. On Family profiles (SC-2): Selects own profile. Next: Appointments and records (SC-1), error state
2. On Appointments and records (SC-1): Taps try again. Next: Appointments and records (SC-1), success state *(criteria: FT-1.AC5)*

*If an existing account with old bookings opens the app after release (from step 1):*

1. On Appointments and records (SC-1): Opens the app after release and sees only own profile with the old bookings unchanged. Next: Appointments and records (SC-1), success state *(criteria: FT-1.AC8)*

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC3["New booking"]
    SC1 -->|"Taps Book a visit"| SC3
    SC3 -->|"Picks the child's profile and chooses doctor and slot"| SC3
    SC3 -->|"Submits the booking (success state)"| SC3
    SC3 -.->|"If she submits without picking a profile: Submits with no profile p... (error state)"| SC3
    SC3 -.->|"Picks the child's profile"| SC3
    SC3 -.->|"Submits the booking again (success state)"| SC3
```

1. On Appointments and records (SC-1): Taps Book a visit. Next: New booking (SC-3) *(criteria: FT-1.AC1)*
2. On New booking (SC-3): Picks the child's profile and chooses doctor and slot. Next: New booking (SC-3)
3. On New booking (SC-3): Submits the booking. Next: New booking (SC-3), success state

*If she submits without picking a profile (from step 2):*

1. On New booking (SC-3): Submits with no profile picked. Next: New booking (SC-3), error state *(criteria: FT-1.AC7)*
2. On New booking (SC-3): Picks the child's profile. Next: New booking (SC-3)
3. On New booking (SC-3): Submits the booking again. Next: New booking (SC-3), success state

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC11["Delayed reminders report"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Opens the delayed reminders report (success state)"| SC11
    SC12 -.->|"If the report fails to load: Opens the delayed reminders report (error state)"| SC11
    SC11 -.->|"Taps try again (success state)"| SC11
    SC12 -.->|"If no reminders are delayed: Opens the delayed reminders report (empty state)"| SC11
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), success state

*If the report fails to load (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), error state
2. On Delayed reminders report (SC-11): Taps try again. Next: Delayed reminders report (SC-11), success state

*If no reminders are delayed (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), empty state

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
    SC1["Appointments and records"]
    SC1 -->|"Opens the Appointments tab and reads the time and day (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Opens the Appointments tab (error state)"| SC1
    SC1 -.->|"Taps try again (success state)"| SC1
```

1. On Appointments and records (SC-1): Opens the Appointments tab and reads the time and day. Next: Appointments and records (SC-1), success state

*If appointments fail to load (from step 1):*

1. On Appointments and records (SC-1): Opens the Appointments tab. Next: Appointments and records (SC-1), error state
2. On Appointments and records (SC-1): Taps try again. Next: Appointments and records (SC-1), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC11["Delayed reminders report"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Opens the delayed reminders report (success state)"| SC11
    SC12 -.->|"If the report fails to load: Opens the delayed reminders report (error state)"| SC11
    SC11 -.->|"Taps try again (success state)"| SC11
    SC12 -.->|"If no reminders are delayed: Opens the delayed reminders report (empty state)"| SC11
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), success state

*If the report fails to load (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), error state
2. On Delayed reminders report (SC-11): Taps try again. Next: Delayed reminders report (SC-11), success state

*If no reminders are delayed (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), empty state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC11["Delayed reminders report"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Opens the delayed reminders report (success state)"| SC11
    SC12 -.->|"If the report fails to load: Opens the delayed reminders report (error state)"| SC11
    SC11 -.->|"Taps try again (success state)"| SC11
    SC12 -.->|"If no reminders are delayed: Opens the delayed reminders report (empty state)"| SC11
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), success state *(criteria: FT-4.AC7)*

*If the report fails to load (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), error state
2. On Delayed reminders report (SC-11): Taps try again. Next: Delayed reminders report (SC-11), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), empty state

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC11["Delayed reminders report"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Opens the delayed reminders report (success state)"| SC11
    SC12 -.->|"If the report fails to load: Opens the delayed reminders report (error state)"| SC11
    SC11 -.->|"Taps try again (success state)"| SC11
    SC12 -.->|"If no reminders are delayed: Opens the delayed reminders report (empty state)"| SC11
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), success state

*If the report fails to load (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), error state
2. On Delayed reminders report (SC-11): Taps try again. Next: Delayed reminders report (SC-11), success state

*If no reminders are delayed (from step 2):*

1. On Staff area (SC-12): Opens the delayed reminders report. Next: Delayed reminders report (SC-11), empty state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor and opens Dr. Rao (empty state)"| SC4
    SC4 -->|"Picks 'next 14 days' and taps Join waitlist (success state)"| SC5
    SC4 -.->|"If the waitlist request fails: Taps Join waitlist and the request f... (error state)"| SC4
    SC4 -.->|"Taps try again (empty state)"| SC4
```

1. On Appointments and records (SC-1): Taps Find a doctor and opens Dr. Rao. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Picks 'next 14 days' and taps Join waitlist. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the waitlist request fails (from step 2):*

1. On Doctor page (SC-4): Taps Join waitlist and the request fails. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps try again. Next: Doctor page (SC-4), empty state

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
    SC1["Appointments and records"]
    SC4["Doctor page"]
    SC3["New booking"]
    SC5["My waitlist"]
    SC1 -->|"Opens Find a doctor from the push alert and picks the doctor (success state)"| SC4
    SC4 -->|"Taps the opened slot to book it"| SC3
    SC3 -->|"Picks who the visit is for and submits the booking (success state)"| SC3
    SC3 -->|"Goes back to home (success state)"| SC1
    SC1 -->|"Taps My waitlist (fulfilled state)"| SC5
    SC1 -.->|"If the waitlist cannot be loaded: Taps My waitlist and it fails to... (error state)"| SC5
```

1. On Appointments and records (SC-1): Opens Find a doctor from the push alert and picks the doctor. Next: Doctor page (SC-4), success state
2. On Doctor page (SC-4): Taps the opened slot to book it. Next: New booking (SC-3)
3. On New booking (SC-3): Picks who the visit is for and submits the booking. Next: New booking (SC-3), success state
4. On New booking (SC-3): Goes back to home. Next: Appointments and records (SC-1), success state
5. On Appointments and records (SC-1): Taps My waitlist. Next: My waitlist (SC-5), fulfilled state *(criteria: FT-5.AC6)*

*If the waitlist cannot be loaded (from step 5):*

1. On Appointments and records (SC-1): Taps My waitlist and it fails to load. Next: My waitlist (SC-5), error state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC12["Staff area"]
    SC10["Doctor waitlist (staff)"]
    SC1 -->|"Staff open the Staff area (success state)"| SC12
    SC12 -->|"Opens Dr. Iyer's waitlist (success state)"| SC10
    SC12 -.->|"If no one is waiting for the doctor: Opens Dr. Iyer's waitlist (empty state)"| SC10
    SC12 -.->|"If the waitlist cannot be loaded: Opens Dr. Iyer's waitlist (error state)"| SC10
    SC10 -.->|"Taps try again (success state)"| SC10
```

1. On Appointments and records (SC-1): Staff open the Staff area. Next: Staff area (SC-12), success state
2. On Staff area (SC-12): Opens Dr. Iyer's waitlist. Next: Doctor waitlist (staff) (SC-10), success state *(criteria: FT-5.AC8)*

*If no one is waiting for the doctor (from step 2):*

1. On Staff area (SC-12): Opens Dr. Iyer's waitlist. Next: Doctor waitlist (staff) (SC-10), empty state

*If the waitlist cannot be loaded (from step 2):*

1. On Staff area (SC-12): Opens Dr. Iyer's waitlist. Next: Doctor waitlist (staff) (SC-10), error state
2. On Doctor waitlist (staff) (SC-10): Taps try again. Next: Doctor waitlist (staff) (SC-10), success state *(criteria: FT-5.AC8)*

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC4["Doctor page"]
    SC5["My waitlist"]
    SC1 -->|"Taps Find a doctor and opens a fully booked doctor (empty state)"| SC4
    SC4 -->|"Sees no free slots, picks a date window, taps Join waitlist (success state)"| SC5
    SC1 -.->|"If the doctor has a free slot in the next 30 days: Taps Find a doct... (success state)"| SC4
    SC1 -.->|"If the doctor's page fails to load: Taps Find a doctor and the page... (error state)"| SC4
    SC4 -.->|"Taps try again (empty state)"| SC4
```

1. On Appointments and records (SC-1): Taps Find a doctor and opens a fully booked doctor. Next: Doctor page (SC-4), empty state
2. On Doctor page (SC-4): Sees no free slots, picks a date window, taps Join waitlist. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the doctor has a free slot in the next 30 days (from step 1):*

1. On Appointments and records (SC-1): Taps Find a doctor and opens a doctor with free slots. Next: Doctor page (SC-4), success state *(criteria: FT-5.AC2)*

*If the doctor's page fails to load (from step 1):*

1. On Appointments and records (SC-1): Taps Find a doctor and the page fails. Next: Doctor page (SC-4), error state
2. On Doctor page (SC-4): Taps try again. Next: Doctor page (SC-4), empty state

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Waits and sees payment recorded as paid (success state)"| SC6
    SC6 -.->|"If the card is declined: Sees the payment failed and Pay offered again (error state)"| SC6
```

1. On Appointments and records (SC-1): Taps Pay copay on an appointment. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay once. Next: Pay copay (SC-6), loading state *(criteria: FT-8.AC2)*
3. On Pay copay (SC-6): Waits and sees payment recorded as paid. Next: Pay copay (SC-6), success state

*If the card is declined (from step 2):*

1. On Pay copay (SC-6): Sees the payment failed and Pay offered again. Next: Pay copay (SC-6), error state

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
    SC1["Appointments and records"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Sees one payment recorded as paid (success state)"| SC6
    SC6 -.->|"If the request times out and the user reopens the page: Reopens the... (earlier attempt state)"| SC6
    SC6 -.->|"If the first card is declined: Sees the payment failed (error state)"| SC6
    SC6 -.->|"Taps Pay again with another card (loading state)"| SC6
```

1. On Appointments and records (SC-1): Taps Pay copay on an appointment. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay once. Next: Pay copay (SC-6), loading state
3. On Pay copay (SC-6): Sees one payment recorded as paid. Next: Pay copay (SC-6), success state

*If the request times out and the user reopens the page (from step 2):*

1. On Pay copay (SC-6): Reopens the payment page for the same appointment. Next: Pay copay (SC-6), earlier attempt state *(criteria: FT-8.AC4)*

*If the first card is declined (from step 2):*

1. On Pay copay (SC-6): Sees the payment failed. Next: Pay copay (SC-6), error state
2. On Pay copay (SC-6): Taps Pay again with another card. Next: Pay copay (SC-6), loading state

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on an appointment (success state)"| SC6
```

1. On Appointments and records (SC-1): Taps Pay copay on an appointment. Next: Pay copay (SC-6), success state

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["Appointments and records"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay after an earlier timed-out attempt (earlier attempt state)"| SC6
    SC6 -->|"Reads the earlier status, then taps Pay (loading state)"| SC6
    SC6 -->|"Sees payment recorded as paid (success state)"| SC6
    SC1 -.->|"If the patient returns from the bank and the payment is already rec... (success state)"| SC6
    SC6 -.->|"If the new payment fails: Sees the payment failed and Pay offered a... (error state)"| SC6
```

1. On Appointments and records (SC-1): Taps Pay copay after an earlier timed-out attempt. Next: Pay copay (SC-6), earlier attempt state *(criteria: FT-8.AC4)*
2. On Pay copay (SC-6): Reads the earlier status, then taps Pay. Next: Pay copay (SC-6), loading state
3. On Pay copay (SC-6): Sees payment recorded as paid. Next: Pay copay (SC-6), success state

*If the patient returns from the bank and the payment is already recorded (from step 1):*

1. On Appointments and records (SC-1): Taps Pay copay after returning from the bank. Next: Pay copay (SC-6), success state *(criteria: FT-8.AC7)*

*If the new payment fails (from step 2):*

1. On Pay copay (SC-6): Sees the payment failed and Pay offered again. Next: Pay copay (SC-6), error state

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC7["Clinic booking"]
    SC8["Patient insurance"]
    SC7 -->|"Taps open patient insurance on the chart"| SC8
    SC8 -->|"Enters policy number and group, taps Save (success state)"| SC8
    SC8 -.->|"If the policy number is left blank: Leaves policy number blank, tap... (error state)"| SC8
    SC8 -.->|"Types the policy number and taps Save (success state)"| SC8
```

1. On Clinic booking (SC-7): Taps open patient insurance on the chart. Next: Patient insurance (SC-8)
2. On Patient insurance (SC-8): Enters policy number and group, taps Save. Next: Patient insurance (SC-8), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 2):*

1. On Patient insurance (SC-8): Leaves policy number blank, taps Save. Next: Patient insurance (SC-8), error state *(criteria: FT-13.AC6)*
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
    SC7["Clinic booking"]
    SC8["Patient insurance"]
    SC9["Billing"]
    SC7 -->|"Taps open patient insurance on the chart (success state)"| SC8
    SC8 -->|"Changes the policy number, taps Save (success state)"| SC8
    SC8 -->|"Taps Open billing for a new visit (pre-filled state)"| SC9
    SC7 -.->|"If the patient has no saved insurance: Taps open patient insurance... (empty state)"| SC8
    SC8 -.->|"Taps Open billing for a visit (empty state)"| SC9
```

1. On Clinic booking (SC-7): Taps open patient insurance on the chart. Next: Patient insurance (SC-8), success state
2. On Patient insurance (SC-8): Changes the policy number, taps Save. Next: Patient insurance (SC-8), success state
3. On Patient insurance (SC-8): Taps Open billing for a new visit. Next: Billing (SC-9), pre-filled state *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

*If the patient has no saved insurance (from step 1):*

1. On Clinic booking (SC-7): Taps open patient insurance on the chart. Next: Patient insurance (SC-8), empty state
2. On Patient insurance (SC-8): Taps Open billing for a visit. Next: Billing (SC-9), empty state *(criteria: FT-13.AC5)*
