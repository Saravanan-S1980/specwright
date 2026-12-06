# Design from eval run 2

## Screens

### SC-1: Appointments (home)

**Purpose.** See the selected family member's appointments and records, and start a booking, payment or waitlist check.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.
- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** The selected profile has no appointments yet. The screen says so and offers to book a visit.
- **loading.** Appointments for the selected profile are loading.
- **error.** The appointments could not load. A banner says so and offers a retry.
- **success.** Only the selected profile's appointments are listed with day, date, time and zone label, and reminder status. No other profile's appointments appear. *(criteria: FT-1.AC5)*
- **records view.** The Records tab shows only the selected profile's records. Another profile's records are not shown. *(criteria: FT-1.AC6)*
- **single profile after release.** The account holder's own profile is the only profile. Old bookings with names in the notes show under it, unchanged. *(criteria: FT-1.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Appointments header | screen title; selected profile name | book a visit |
| field | Profile switcher | label; current profile; profiles under this login | pick a profile |
| tabs | Appointments and records tabs | Appointments; Records | pick a view |
| list | Appointment list | doctor; day and date; time with zone label; reminder status; copay status | open a row; pay copay |
| list | Records list | record title; date | open a row |
| button | Manage family | label | click |
| button | My waitlist | label | click |
| empty_state | No appointments | a sentence saying there are no appointments for this person | book a visit |
| banner | Load error banner | error message | dismiss |

### SC-2: Family profiles

**Purpose.** See everyone under this login and add a family member as their own profile.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's own profile is listed, with a prompt to add a family member.
- **loading.** The profile list is loading.
- **error.** The profiles could not load. A banner says so and offers a retry.
- **success.** All profiles under the login are listed, including a newly added family member. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Family profiles header | screen title | back; add family member |
| list | Profile list | profile name; date of birth; relation to account holder | open a row; add a row |
| empty_state | No family yet | a sentence saying only your own profile exists | add family member |
| banner | Profiles banner | error or success message | dismiss |

### SC-3: Add family member

**Purpose.** Create a separate profile for a child or relative who has no phone number.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**States**

- **empty.** A form nobody has touched yet, with name and date of birth blank. No phone number is asked.
- **loading.** The form is being submitted and the buttons are disabled.
- **error.** A banner or field message says what is missing or why saving failed.
- **success.** The profile is saved and the user returns to the profile list.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Add family member header | screen title | back |
| form | Family member form | name; date of birth | submit; cancel |
| field | Name field | label; value; required | type |
| field | Date of birth field | label; value; required date | type |
| banner | Form error banner | error message | dismiss |

### SC-4: Book a visit

**Purpose.** Choose who the visit is for, pick a doctor and slot, and join the waitlist if the doctor is fully booked.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.
- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** A booking form nobody has touched yet. The required 'Who is this visit for?' selector lists every profile under the login. *(criteria: FT-1.AC1)*
- **loading.** Doctors and slots are loading, or the booking is being sent.
- **error.** The booking is blocked and a banner says 'Select who the visit is for' when no profile is chosen. *(criteria: FT-1.AC7)*
- **success.** The booking is confirmed and names the profile it is for.
- **slots available.** The doctor has free slots in the next 30 days. Slots are listed and no 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*
- **fully booked.** The doctor has no free slots in the next 30 days. A message says so and a 'Join waitlist' button is shown.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Book a visit header | screen title | back |
| form | Booking form | selected profile; doctor; slot | submit; cancel |
| field | Who is this visit for? | label; profiles under the login; required | pick a profile |
| field | Doctor field | label; doctor name | pick a doctor |
| list | Free slot list | day and date; time | open a row |
| button | Join waitlist | label | click |
| modal | Waitlist window picker | question asking for the date window, such as next 14 days | confirm; cancel |
| empty_state | Fully booked notice | a sentence saying the doctor has no free slots in 30 days | join waitlist |
| banner | Booking error banner | error message | dismiss |

### SC-5: My waitlist

**Purpose.** See the waitlists I have joined, book an offered slot, or leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**States**

- **empty.** The patient is on no waitlists. The screen says so and offers to find a doctor.
- **loading.** Waitlist entries are loading.
- **error.** The entries could not load, or leaving failed. A banner says so and offers a retry.
- **success.** Each entry shows the doctor, status 'Waiting' and the date window, such as 14 days. *(criteria: FT-5.AC1)*
- **slot offered.** An entry shows the open slot time with a Book button, opened from the push notification.
- **fulfilled.** The entry's status is 'Fulfilled' after the slot is booked. *(criteria: FT-5.AC6)*
- **left waitlist.** After leaving, the entry is gone from the list. *(criteria: FT-5.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | My waitlist header | screen title | back |
| list | Waitlist entries | doctor name; status; date window; offered slot time | open a row; book offered slot; leave waitlist |
| modal | Leave waitlist confirm | question about leaving this doctor's waitlist; no more alerts will be sent | confirm; cancel |
| empty_state | No waitlists | a sentence saying you are not on any waitlist | find a doctor |
| banner | Waitlist banner | error or success message | dismiss |

### SC-6: Pay copay

**Purpose.** Pay the copay for one appointment once, and see what happened to any earlier payment.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** No earlier attempt exists. The appointment, the amount and an enabled Pay button are shown.
- **loading.** The payment was submitted and the page shows a spinner. The Pay button is disabled and takes no taps. *(criteria: FT-8.AC2)*
- **error.** The payment failed, for example a declined card. The page says so and offers Pay again with a different card. *(criteria: FT-8.AC8)*
- **success.** The payment shows as paid and no Pay button is offered, including after the bank returns the patient to the page. *(criteria: FT-8.AC7)*
- **earlier attempt status.** After a timeout or reopened page, the status of the earlier attempt (pending, paid or failed) is shown before Pay is offered. *(criteria: FT-8.AC4)*
- **duplicate refunded.** A message gives the refunded amount and the appointment it relates to. *(criteria: FT-8.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Pay copay header | screen title; appointment | back |
| card | Payment summary | appointment; patient name; copay amount; payment status |  |
| button | Pay button | label; disabled while submitted | click |
| banner | Payment status banner | status of earlier attempt; duplicate refund amount and appointment; error message | dismiss |

### SC-7: Booking details

**Purpose.** Check the actual patient's name on a booking and open that patient's chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**States**

- **empty.** No booking is selected, so a prompt asks staff to pick one.
- **loading.** The booking is loading.
- **error.** The booking or chart could not open. A banner says so.
- **success.** The patient name shows the booked profile and the account holder is shown separately. The chart opened is the patient's own. *(criteria: FT-1.AC3, FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | screen title | back |
| card | Booking card | patient name; date of birth; account holder name; doctor; appointment time | open chart |
| banner | Booking error banner | error message | dismiss |

### SC-8: Doctor waitlist (staff)

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor.
- **loading.** The waitlist is loading.
- **error.** The waitlist could not load. A banner says so and offers a retry.
- **success.** All waiting patient names are listed in join order with the join date and time of each. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor waitlist header | screen title; doctor name | back |
| list | Waiting patients | patient name; join date and time; date window; status | open a row |
| empty_state | Nobody waiting | a sentence saying no one is waiting for this doctor |  |
| banner | Waitlist error banner | error message | dismiss |

### SC-9: Reminder report

**Purpose.** See reminders that are still unsent past their time, so staff can follow up.

**Used by.** front-desk staff

**Serves**

- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report is loading.
- **error.** The report could not load. A banner says so and offers a retry.
- **success.** Reminders unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Reminder report header | screen title | back |
| list | Delayed reminders | patient name; appointment time; scheduled send time; status delayed | open a row |
| empty_state | No delayed reminders | a sentence saying no reminders are delayed |  |
| banner | Report error banner | error message | dismiss |

### SC-10: Patient insurance

**Purpose.** Save a patient's insurance policy number and group once.

**Used by.** front-desk staff

**Serves**

- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** A patient with no saved insurance. The policy number and group fields are blank.
- **loading.** The details are loading or being saved.
- **error.** An error message names the policy number field when it is blank, and nothing is saved. *(criteria: FT-13.AC6)*
- **success.** The patient record shows the saved policy number and group. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Patient insurance header | screen title; patient name | back |
| form | Insurance form | saved policy number; saved group | submit; cancel |
| field | Policy number field | label; value; required | type |
| field | Group field | label; value | type |
| banner | Insurance banner | error or success message | dismiss |

### SC-11: Billing

**Purpose.** Bill a visit with the patient's saved insurance pre-filled.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. The policy number and group fields are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** Billing details are loading or being saved.
- **error.** The billing could not load or save. A banner says so.
- **success.** Billing is complete and the visit stores the group and policy number as shown, including any overwritten value. *(criteria: FT-13.AC7)*
- **pre-filled.** The policy number and group fields show the saved values, including a newly changed policy number. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | screen title; patient name; visit date | back |
| form | Billing form | policy number; group; pre-filled saved values | submit; cancel |
| field | Policy number field | label; pre-filled value | type |
| field | Group field | label; pre-filled value | type |
| banner | Billing banner | error or success message | dismiss |

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book a visit"]
    SC1 -->|"Taps Book a visit"| SC4
    SC4 -->|"Picks a family member in 'Who is this visit for?'"| SC4
    SC4 -->|"Picks a doctor (slots available state)"| SC4
    SC4 -->|"Picks a slot and submits the booking (success state)"| SC4
    SC4 -.->|"If she submits without selecting a profile: Submits the booking wit... (error state)"| SC4
    SC4 -.->|"Picks a family member in 'Who is this visit for?'"| SC4
```

1. On Appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-4) *(criteria: FT-1.AC1)*
2. On Book a visit (SC-4): Picks a family member in 'Who is this visit for?'. Next: Book a visit (SC-4)
3. On Book a visit (SC-4): Picks a doctor. Next: Book a visit (SC-4), slots available state
4. On Book a visit (SC-4): Picks a slot and submits the booking. Next: Book a visit (SC-4), success state

*If she submits without selecting a profile (from step 2):*

1. On Book a visit (SC-4): Submits the booking with no profile chosen. Next: Book a visit (SC-4), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-4): Picks a family member in 'Who is this visit for?'. Next: Book a visit (SC-4)

*Criteria of FT-1, which this flow and its siblings must let a user satisfy:*

- FT-1.AC1: Given A logged-in account holder with 3 profiles: Deepa Nair, Arjun Nair (child) and a mother-in-law, when She starts a new booking, then The booking screen shows a required 'Who is this visit for?' selector listing all 3 profiles.
- FT-1.AC2: Given An account holder with one profile and no dependents, when She taps 'Add family member' and submits a name and date of birth for a child with no phone number, then A new profile for the child appears in the profile list within 5 seconds.
- FT-1.AC3: Given A booking made for the profile 'Arjun Nair', date of birth 4 Mar 2016, under Deepa's login, when Front-desk staff open the booking in the clinic system, then The patient name field shows 'Arjun Nair' and the account holder is shown separately as 'Deepa Nair'.
- FT-1.AC4: Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.
- FT-1.AC5: Given A login with two profiles, 'Asha' and 'Ravi', each with a booking, when Asha's profile is selected, then Only Asha's appointments are listed, with none of Ravi's.
- FT-1.AC6: Given A login with two profiles, Asha and Ravi, where Ravi has medical records on file, when Asha's profile is selected and she opens the records view, then Ravi's records are not displayed.
- FT-1.AC7: Given An account holder who has chosen to continue booking, when She tries to submit a booking without selecting a profile, then The booking is blocked and an error message 'Select who the visit is for' is shown.
- FT-1.AC8: Given An existing account with old bookings that have the patient's name only in the notes field, when The account holder opens the app after release, then The account holder's own profile is the only profile and the old bookings remain visible under it, unchanged.

### FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC2["Family profiles"]
    SC3["Add family member"]
    SC1 -->|"Taps Manage family (empty state)"| SC2
    SC2 -->|"Taps Add family member"| SC3
    SC3 -->|"Enters name and date of birth, then submits (success state)"| SC2
    SC3 -.->|"If name or date of birth is missing, or saving fails: Submits with... (error state)"| SC3
    SC3 -.->|"Fixes the form and submits again (success state)"| SC2
```

1. On Appointments (SC-1): Taps Manage family. Next: Family profiles (SC-2), empty state
2. On Family profiles (SC-2): Taps Add family member. Next: Add family member (SC-3)
3. On Add family member (SC-3): Enters name and date of birth, then submits. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If name or date of birth is missing, or saving fails (from step 3):*

1. On Add family member (SC-3): Submits with a missing field. Next: Add family member (SC-3), error state
2. On Add family member (SC-3): Fixes the form and submits again. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC7["Booking details"]
    SC7 -->|"Picks a booking to open (success state)"| SC7
    SC7 -->|"Opens the chart from the booking card (success state)"| SC7
    SC7 -.->|"If the booking or chart cannot open: Taps Open chart (error state)"| SC7
    SC7 -.->|"Dismisses the banner and tries again (success state)"| SC7
```

1. On Booking details (SC-7): Picks a booking to open. Next: Booking details (SC-7), success state *(criteria: FT-1.AC3)*
2. On Booking details (SC-7): Opens the chart from the booking card. Next: Booking details (SC-7), success state *(criteria: FT-1.AC4)*

*If the booking or chart cannot open (from step 2):*

1. On Booking details (SC-7): Taps Open chart. Next: Booking details (SC-7), error state
2. On Booking details (SC-7): Dismisses the banner and tries again. Next: Booking details (SC-7), success state

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC1 -->|"Picks own profile in the profile switcher (success state)"| SC1
    SC1 -->|"Taps the Records tab (records view state)"| SC1
    SC1 -.->|"If an existing account with old bookings opens the app after releas... (single profile af... state)"| SC1
    SC1 -.->|"If appointments fail to load: Opens the app and sees the load error (error state)"| SC1
    SC1 -.->|"Retries loading (success state)"| SC1
```

1. On Appointments (SC-1): Picks own profile in the profile switcher. Next: Appointments (SC-1), success state *(criteria: FT-1.AC5)*
2. On Appointments (SC-1): Taps the Records tab. Next: Appointments (SC-1), records view state *(criteria: FT-1.AC6)*

*If an existing account with old bookings opens the app after release (from step 1):*

1. On Appointments (SC-1): Opens the app and sees own profile only. Next: Appointments (SC-1), single profile after release state *(criteria: FT-1.AC8)*

*If appointments fail to load (from step 1):*

1. On Appointments (SC-1): Opens the app and sees the load error. Next: Appointments (SC-1), error state
2. On Appointments (SC-1): Retries loading. Next: Appointments (SC-1), success state

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book a visit"]
    SC1 -->|"Taps Book a visit"| SC4
    SC4 -->|"Picks the child's profile in 'Who is this visit for?'"| SC4
    SC4 -->|"Picks a doctor (slots available state)"| SC4
    SC4 -->|"Picks a slot and submits, booking names the child (success state)"| SC4
    SC4 -.->|"If she submits without selecting a profile: Submits the booking wit... (error state)"| SC4
    SC4 -.->|"Picks the child's profile"| SC4
```

1. On Appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-4) *(criteria: FT-1.AC1)*
2. On Book a visit (SC-4): Picks the child's profile in 'Who is this visit for?'. Next: Book a visit (SC-4)
3. On Book a visit (SC-4): Picks a doctor. Next: Book a visit (SC-4), slots available state
4. On Book a visit (SC-4): Picks a slot and submits; booking names the child. Next: Book a visit (SC-4), success state

*If she submits without selecting a profile (from step 2):*

1. On Book a visit (SC-4): Submits the booking with no profile chosen. Next: Book a visit (SC-4), error state *(criteria: FT-1.AC7)*
2. On Book a visit (SC-4): Picks the child's profile. Next: Book a visit (SC-4)

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC1 -->|"Opens Appointments for the selected profile (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Sees load error banner and retries (error state)"| SC1
    SC1 -.->|"If the profile has no appointments: Sees no appointments and the of... (empty state)"| SC1
```

1. On Appointments (SC-1): Opens Appointments for the selected profile. Next: Appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On Appointments (SC-1): Sees load error banner and retries. Next: Appointments (SC-1), error state

*If the profile has no appointments (from step 1):*

1. On Appointments (SC-1): Sees no appointments and the offer to book. Next: Appointments (SC-1), empty state

*Criteria of FT-4, which this flow and its siblings must let a user satisfy:*

- FT-4.AC1: Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05
- FT-4.AC2: Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time
- FT-4.AC3: Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm
- FT-4.AC4: Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May
- FT-4.AC5: Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label
- FT-4.AC6: Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient
- FT-4.AC7: Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report
- FT-4.AC8: Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

### FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC1 -->|"Opens Appointments and checks day, date, time and zone label (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Sees load error banner and retries (error state)"| SC1
```

1. On Appointments (SC-1): Opens Appointments and checks day, date, time and zone label. Next: Appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On Appointments (SC-1): Sees load error banner and retries. Next: Appointments (SC-1), error state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC1 -->|"Opens the child's appointments via profile switcher (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Sees load error banner and retries (error state)"| SC1
```

1. On Appointments (SC-1): Opens the child's appointments via profile switcher. Next: Appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On Appointments (SC-1): Sees load error banner and retries. Next: Appointments (SC-1), error state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC9["Reminder report"]
    SC9 -->|"Opens the reminder report and sees delayed reminders (success state)"| SC9
    SC9 -.->|"If no reminders are delayed: Sees no delayed reminders (empty state)"| SC9
    SC9 -.->|"If the report fails to load: Sees error banner and retries (error state)"| SC9
```

1. On Reminder report (SC-9): Opens the reminder report and sees delayed reminders. Next: Reminder report (SC-9), success state *(criteria: FT-4.AC7)*

*If no reminders are delayed (from step 1):*

1. On Reminder report (SC-9): Sees no delayed reminders. Next: Reminder report (SC-9), empty state

*If the report fails to load (from step 1):*

1. On Reminder report (SC-9): Sees error banner and retries. Next: Reminder report (SC-9), error state

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC1 -->|"Opens Appointments and checks reminder status on each row (success state)"| SC1
    SC1 -.->|"If appointments fail to load: Sees load error banner and retries (error state)"| SC1
```

1. On Appointments (SC-1): Opens Appointments and checks reminder status on each row. Next: Appointments (SC-1), success state

*If appointments fail to load (from step 1):*

1. On Appointments (SC-1): Sees load error banner and retries. Next: Appointments (SC-1), error state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book a visit"]
    SC5["My waitlist"]
    SC1 -->|"Taps Book a visit"| SC4
    SC4 -->|"Picks a doctor with no free slots in 30 days (fully booked state)"| SC4
    SC4 -->|"Taps Join waitlist"| SC4
    SC4 -->|"Selects next 14 days and confirms (success state)"| SC5
    SC4 -.->|"If the patient cancels the window picker: Cancels the window picker (fully booked state)"| SC4
```

1. On Appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-4)
2. On Book a visit (SC-4): Picks a doctor with no free slots in 30 days. Next: Book a visit (SC-4), fully booked state
3. On Book a visit (SC-4): Taps Join waitlist. Next: Book a visit (SC-4)
4. On Book a visit (SC-4): Selects next 14 days and confirms. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the patient cancels the window picker (from step 3):*

1. On Book a visit (SC-4): Cancels the window picker. Next: Book a visit (SC-4), fully booked state

*Criteria of FT-5, which this flow and its siblings must let a user satisfy:*

- FT-5.AC1: Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.
- FT-5.AC2: Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.
- FT-5.AC3: Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.
- FT-5.AC4: Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.
- FT-5.AC5: Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.
- FT-5.AC6: Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.
- FT-5.AC7: Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.
- FT-5.AC8: Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

### FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC5["My waitlist"]
    SC1 -->|"Taps My waitlist after the slot-open push notification (slot offered state)"| SC5
    SC5 -->|"Taps Book on the offered slot within 30 minutes (fulfilled state)"| SC5
    SC1 -.->|"If the waitlist entries fail to load: Taps My waitlist (error state)"| SC5
    SC5 -.->|"Retries loading (slot offered state)"| SC5
    SC1 -.->|"If the patient no longer wants the slot and leaves the waitlist: Ta... (slot offered state)"| SC5
    SC5 -.->|"Taps Leave waitlist"| SC5
    SC5 -.->|"Confirms leaving (left waitlist state)"| SC5
```

1. On Appointments (SC-1): Taps My waitlist after the slot-open push notification. Next: My waitlist (SC-5), slot offered state
2. On My waitlist (SC-5): Taps Book on the offered slot within 30 minutes. Next: My waitlist (SC-5), fulfilled state *(criteria: FT-5.AC6)*

*If the waitlist entries fail to load (from step 1):*

1. On Appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), error state
2. On My waitlist (SC-5): Retries loading. Next: My waitlist (SC-5), slot offered state

*If the patient no longer wants the slot and leaves the waitlist (from step 1):*

1. On Appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), slot offered state
2. On My waitlist (SC-5): Taps Leave waitlist. Next: My waitlist (SC-5)
3. On My waitlist (SC-5): Confirms leaving. Next: My waitlist (SC-5), left waitlist state *(criteria: FT-5.AC7)*

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC8["Doctor waitlist (staff)"]
    SC1 -->|"Opens the fully booked doctor's waitlist in the staff view (success state)"| SC8
    SC1 -.->|"If the waitlist fails to load: Opens the doctor's waitlist (error state)"| SC8
    SC8 -.->|"Retries loading (success state)"| SC8
    SC1 -.->|"If no one is waiting for the doctor: Opens the doctor's waitlist (empty state)"| SC8
```

1. On Appointments (SC-1): Opens the fully booked doctor's waitlist in the staff view. Next: Doctor waitlist (staff) (SC-8), success state *(criteria: FT-5.AC8)*

*If the waitlist fails to load (from step 1):*

1. On Appointments (SC-1): Opens the doctor's waitlist. Next: Doctor waitlist (staff) (SC-8), error state
2. On Doctor waitlist (staff) (SC-8): Retries loading. Next: Doctor waitlist (staff) (SC-8), success state

*If no one is waiting for the doctor (from step 1):*

1. On Appointments (SC-1): Opens the doctor's waitlist. Next: Doctor waitlist (staff) (SC-8), empty state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book a visit"]
    SC1 -->|"Taps Book a visit"| SC4
    SC4 -->|"Picks a fully booked doctor and sees Join waitlist (fully booked state)"| SC4
    SC4 -.->|"If the doctor has a free slot in the next 30 days: Picks a doctor w... (slots available state)"| SC4
```

1. On Appointments (SC-1): Taps Book a visit. Next: Book a visit (SC-4)
2. On Book a visit (SC-4): Picks a fully booked doctor and sees Join waitlist. Next: Book a visit (SC-4), fully booked state

*If the doctor has a free slot in the next 30 days (from step 2):*

1. On Book a visit (SC-4): Picks a doctor with free slots. Next: Book a visit (SC-4), slots available state *(criteria: FT-5.AC2)*

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on an appointment"| SC6
    SC6 -->|"Taps Pay once (loading state)"| SC6
    SC6 -->|"Taps Pay again while spinner shows, button takes no taps (loading state)"| SC6
    SC6 -.->|"If the card is declined: Taps Pay and the card is declined (error state)"| SC6
```

1. On Appointments (SC-1): Taps Pay copay on an appointment. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay once. Next: Pay copay (SC-6), loading state
3. On Pay copay (SC-6): Taps Pay again while spinner shows; button takes no taps. Next: Pay copay (SC-6), loading state *(criteria: FT-8.AC1, FT-8.AC2)*

*If the card is declined (from step 2):*

1. On Pay copay (SC-6): Taps Pay and the card is declined. Next: Pay copay (SC-6), error state

*Criteria of FT-8, which this flow and its siblings must let a user satisfy:*

- FT-8.AC1: Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100
- FT-8.AC2: Given A patient who tapped Pay once and the page has shown a spinner for 10 seconds, when the patient looks at the Pay button, then the Pay button is disabled
- FT-8.AC3: Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge
- FT-8.AC4: Given A payment request that timed out after 30 seconds with no response from the payment provider, when the patient reopens the payment page for the same appointment, then the page shows the status of the earlier attempt (pending, paid or failed) before offering Pay
- FT-8.AC5: Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking
- FT-8.AC6: Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to
- FT-8.AC7: Given A patient whose bank returns them to the merchant page after authorising a $30 payment, when the patient lands on the page and the payment is already recorded, then the page shows the payment as paid and offers no Pay button
- FT-8.AC8: Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

### FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on an appointment"| SC6
    SC6 -->|"Taps Pay, one charge is created (loading state)"| SC6
    SC6 -->|"Payment completes and shows as paid (success state)"| SC6
    SC1 -.->|"If an earlier attempt is still pending and the patient loads the pa... (earlier attempt s... state)"| SC6
    SC6 -.->|"Submits a second payment from the new page load, it is rejected, no... (earlier attempt s... state)"| SC6
    SC6 -.->|"If the first attempt fails with a declined card: Taps Pay and the c... (error state)"| SC6
    SC6 -.->|"Taps Pay again with a different card, one new charge (loading state)"| SC6
    SC6 -.->|"Payment completes and shows as paid (success state)"| SC6
```

1. On Appointments (SC-1): Taps Pay copay on an appointment. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay; one charge is created. Next: Pay copay (SC-6), loading state *(criteria: FT-8.AC1)*
3. On Pay copay (SC-6): Payment completes and shows as paid. Next: Pay copay (SC-6), success state

*If an earlier attempt is still pending and the patient loads the page again (from step 1):*

1. On Appointments (SC-1): Taps Pay copay on the same appointment. Next: Pay copay (SC-6), earlier attempt status state
2. On Pay copay (SC-6): Submits a second payment from the new page load; it is rejected, no new charge. Next: Pay copay (SC-6), earlier attempt status state *(criteria: FT-8.AC3)*

*If the first attempt fails with a declined card (from step 2):*

1. On Pay copay (SC-6): Taps Pay and the card is declined. Next: Pay copay (SC-6), error state
2. On Pay copay (SC-6): Taps Pay again with a different card; one new charge. Next: Pay copay (SC-6), loading state *(criteria: FT-8.AC8)*
3. On Pay copay (SC-6): Payment completes and shows as paid. Next: Pay copay (SC-6), success state

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Taps Pay copay on the appointment that was charged twice (duplicate refunded state)"| SC6
```

1. On Appointments (SC-1): Taps Pay copay on the appointment that was charged twice. Next: Pay copay (SC-6), duplicate refunded state *(criteria: FT-8.AC6)*

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Reopens Pay copay after a timeout (earlier attempt s... state)"| SC6
    SC6 -->|"Reads earlier status, then taps Pay (loading state)"| SC6
    SC6 -.->|"If the bank returns the patient and the payment is already recorded... (success state)"| SC6
    SC6 -.->|"If the earlier attempt failed with a declined card: Taps Pay and th... (error state)"| SC6
    SC6 -.->|"Taps Pay again with a different card (loading state)"| SC6
```

1. On Appointments (SC-1): Reopens Pay copay after a timeout. Next: Pay copay (SC-6), earlier attempt status state *(criteria: FT-8.AC4)*
2. On Pay copay (SC-6): Reads earlier status, then taps Pay. Next: Pay copay (SC-6), loading state

*If the bank returns the patient and the payment is already recorded (from step 2):*

1. On Pay copay (SC-6): Lands on the page after the bank; sees it paid, no Pay button. Next: Pay copay (SC-6), success state *(criteria: FT-8.AC7)*

*If the earlier attempt failed with a declined card (from step 2):*

1. On Pay copay (SC-6): Taps Pay and the card is declined. Next: Pay copay (SC-6), error state
2. On Pay copay (SC-6): Taps Pay again with a different card. Next: Pay copay (SC-6), loading state *(criteria: FT-8.AC8)*

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC10["Patient insurance"]
    SC1 -->|"Opens the patient's insurance details (empty state)"| SC10
    SC10 -->|"Enters policy number and group, taps Save (success state)"| SC10
    SC10 -.->|"If the policy number is left blank: Taps Save with policy number blank (error state)"| SC10
    SC10 -.->|"Types the policy number and group, taps Save (success state)"| SC10
```

1. On Appointments (SC-1): Opens the patient's insurance details. Next: Patient insurance (SC-10), empty state
2. On Patient insurance (SC-10): Enters policy number and group, taps Save. Next: Patient insurance (SC-10), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 2):*

1. On Patient insurance (SC-10): Taps Save with policy number blank. Next: Patient insurance (SC-10), error state *(criteria: FT-13.AC6)*
2. On Patient insurance (SC-10): Types the policy number and group, taps Save. Next: Patient insurance (SC-10), success state *(criteria: FT-13.AC1)*

*Criteria of FT-13, which this flow and its siblings must let a user satisfy:*

- FT-13.AC1: Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
- FT-13.AC2: Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
- FT-13.AC3: Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
- FT-13.AC4: Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
- FT-13.AC5: Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
- FT-13.AC6: Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
- FT-13.AC7: Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

### FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC11["Billing"]
    SC1 -->|"Opens billing for a new visit of a patient with saved insurance (pre-filled state)"| SC11
    SC11 -->|"Overwrites the group for this visit and completes billing (success state)"| SC11
    SC1 -.->|"If the patient has no saved insurance: Opens billing for a patient... (empty state)"| SC11
    SC11 -.->|"Types policy number and group, completes billing (success state)"| SC11
```

1. On Appointments (SC-1): Opens billing for a new visit of a patient with saved insurance. Next: Billing (SC-11), pre-filled state *(criteria: FT-13.AC2, FT-13.AC3)*
2. On Billing (SC-11): Overwrites the group for this visit and completes billing. Next: Billing (SC-11), success state *(criteria: FT-13.AC7)*

*If the patient has no saved insurance (from step 1):*

1. On Appointments (SC-1): Opens billing for a patient with no saved insurance. Next: Billing (SC-11), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-11): Types policy number and group, completes billing. Next: Billing (SC-11), success state
