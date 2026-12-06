# Design from eval run 1

## Screens

### SC-1: Appointments (home)

**Purpose.** See the selected person's appointments and records, and start a booking, payment or waitlist task.

**Used by.** a couple sharing a phone

**Serves**

- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** The selected profile has no appointments yet. The screen offers a way to book one.
- **loading.** Appointment rows and the profile name are loading.
- **error.** Appointments or records could not load. A banner says so and offers a retry link.
- **success.** Only the selected profile's appointments are listed. The Records tab shows only that profile's records and none of another profile's. *(criteria: FT-1.AC5, FT-1.AC6)*
- **single profile with old bookings.** The account holder's own profile is the only one. Old bookings, with names only in notes, are listed under it unchanged. *(criteria: FT-1.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Home header | Screen title; Name of the selected profile | Open family profiles |
| tabs | Appointments and records tabs | Appointments; Records | Pick a view |
| list | Appointment list | Doctor; Date and time; Payment status; Notes | Open the payment for a row; Book a new appointment |
| list | Records list | Record title; Record date |  |
| button | Book appointment | Book appointment | Click to start a booking |
| button | My waitlist | My waitlist | Click to open waitlist entries |
| list | Staff tools (front-desk staff only) | Clinic bookings; Doctor waitlists; Delayed reminders | Open a row |
| banner | Load error banner | Error message | Dismiss |
| empty_state | No appointments | Sentence saying there are no appointments for this person | Book an appointment |

### SC-2: Family profiles

**Purpose.** See all profiles under one login, pick which person to act for, and add a family member.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.
- FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

**States**

- **empty.** Only the account holder's own profile exists. A prompt invites adding a family member.
- **loading.** The profile list is loading.
- **error.** The profile list could not load. A banner offers a retry.
- **success.** The profile list shows every person under the login, including a newly added child, within 5 seconds of saving. *(criteria: FT-1.AC2)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Profiles header | Screen title | Back; Add family member |
| list | Profile list | Full name; Date of birth; Which profile is selected | Pick a profile; Add a profile |
| empty_state | No family members yet | Sentence saying only your own profile exists | Add family member |
| banner | Profiles error banner | Error message | Dismiss |

### SC-3: Add family member

**Purpose.** Create a separate profile for a child or relative who has no phone number.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S2: As a parent or carer booking for my mother and my kids from my own phone, I want to add each of them as a separate person with their own profile, so that I no longer type their names into a notes box.

**States**

- **empty.** An untouched form with name and date of birth blank. No phone number is asked for.
- **loading.** The form is being saved and submit is waiting.
- **error.** A banner or field message says what is missing or why saving failed. Nothing is saved.
- **success.** A note confirms the profile was added and the user returns to the profile list.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Add family member header | Screen title | Back |
| form | Family member form | Name; Date of birth | Submit; Cancel |
| field | Full name | Label; Typed value; Required | Type |
| field | Date of birth | Label; Chosen date; Required | Pick a date |
| banner | Save result banner | Error or success message | Dismiss |

### SC-4: Book appointment

**Purpose.** Choose who the visit is for, pick a doctor and slot, and book, or join the waitlist if the doctor is full.

**Used by.** a parent or carer booking for family

**Serves**

- FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.
- FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.
- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

**States**

- **empty.** An untouched booking form. The required 'Who is this visit for?' selector lists all profiles under the login. *(criteria: FT-1.AC1)*
- **loading.** Profiles, doctors or slots are loading.
- **error.** Booking is blocked and the message 'Select who the visit is for' shows when no profile is chosen. Other load or save failures show a banner. *(criteria: FT-1.AC7)*
- **success.** The booking is confirmed and names the chosen profile as the patient.
- **doctor has free slots.** The chosen doctor has a free slot in the next 30 days. Slots are listed and no 'Join waitlist' button is shown. *(criteria: FT-5.AC2)*
- **doctor fully booked.** The chosen doctor has no free slots in the next 30 days. A 'Join waitlist' button is shown in place of slots.

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Booking header | Screen title | Back |
| form | Booking form | Who the visit is for; Doctor; Slot | Submit; Cancel |
| field | Who is this visit for? | Label; Profiles under the login; Required | Pick a profile |
| field | Doctor | Label; Doctor names | Pick a doctor |
| field | Slot | Label; Free slots for the doctor | Pick a slot |
| button | Join waitlist | Join waitlist | Click to open the window choice |
| modal | Waitlist window choice | Question asking for the date window, such as the next 14 days; The doctor's name | Confirm; Cancel |
| banner | Booking message banner | Error or success message | Dismiss |

### SC-5: My waitlist

**Purpose.** See waitlist entries and their status, and leave a waitlist.

**Used by.** a patient wanting an earlier slot

**Serves**

- FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.
- FT-5.S2: As a patient wanting an earlier slot, I want a push notification the moment a slot opens with my doctor, so that I can stop checking the app every morning or 10 times a day.

**States**

- **empty.** The patient is on no waitlists. A sentence says so and offers a way to find a doctor.
- **loading.** Waitlist entries are loading.
- **error.** Entries could not load, or leaving failed. A banner offers a retry.
- **success.** Each entry shows the doctor, the date window and a status such as Waiting or Fulfilled. A new entry appears with status 'Waiting' and its window; a left entry is gone. *(criteria: FT-5.AC1, FT-5.AC6, FT-5.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Waitlist header | Screen title | Back |
| list | Waitlist entries | Doctor; Date window; Status; Notified slot time, if any | Leave waitlist |
| modal | Leave waitlist confirmation | Question about leaving this doctor's waitlist; That alerts for this doctor will stop | Confirm; Cancel |
| empty_state | No waitlist entries | Sentence saying you are not waiting for any doctor | Book appointment |
| banner | Waitlist error banner | Error message | Dismiss |

### SC-6: Pay copay

**Purpose.** Pay the copay for one appointment once, and see what happened to any earlier attempt.

**Used by.** a patient paying for an appointment

**Serves**

- FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.
- FT-8.S2: As a patient paying for an appointment, I want only one charge to be created for one copay or appointment, so that I don't have to call my bank or support to get the second charge reversed.
- FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.
- FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

**States**

- **empty.** No earlier attempt exists. The copay amount and an enabled Pay button are shown.
- **loading.** The status of any earlier attempt is being checked and Pay is not yet offered.
- **error.** A banner says the payment failed, for example a declined card, or that a second payment was rejected with no new charge. Pay is offered again with a different card after a failure. *(criteria: FT-8.AC3, FT-8.AC8)*
- **success.** The payment shows as paid and there is no Pay button. *(criteria: FT-8.AC7)*
- **submitting.** The payment was submitted and a spinner shows. The Pay button is disabled and takes no taps. *(criteria: FT-8.AC2)*
- **earlier attempt status.** On reopening after a timeout, the page shows the earlier attempt as pending, paid or failed before any Pay button. *(criteria: FT-8.AC4)*
- **duplicate refunded.** A message states the refunded amount and the appointment it relates to. *(criteria: FT-8.AC6)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Payment header | Screen title; Appointment | Back |
| card | Copay summary | Appointment; Doctor; Date and time; Copay amount |  |
| banner | Payment status banner | Status of the earlier attempt; Failure or rejection message; Refund amount and appointment | Dismiss |
| button | Pay | Pay | Click to pay; disabled once submitted |

### SC-7: Clinic bookings

**Purpose.** See bookings with the actual patient name and open the patient's chart.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

**States**

- **empty.** There are no bookings to show.
- **loading.** Booking rows are loading.
- **error.** Bookings could not load. A banner offers a retry.
- **success.** Each row shows the patient name, with the account holder shown separately. Opening a booking opens that patient's record, not the account holder's. *(criteria: FT-1.AC3, FT-1.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Bookings header | Screen title | Back |
| list | Booking list | Patient name; Date of birth; Account holder; Doctor; Date and time | Open the patient's record |
| empty_state | No bookings | Sentence saying there are no bookings |  |
| banner | Bookings error banner | Error message | Dismiss |

### SC-8: Patient record

**Purpose.** Open one patient's record and save their insurance policy number and group.

**Used by.** front-desk staff

**Serves**

- FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.
- FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

**States**

- **empty.** The patient has no saved insurance. The insurance form is blank.
- **loading.** The record is loading.
- **error.** An error message names the blank policy number field and nothing is saved. A load failure shows a banner. *(criteria: FT-13.AC6)*
- **success.** The record is the booked patient's own. Saved policy number and group show as saved insurance details. *(criteria: FT-13.AC1)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Record header | Patient name; Account holder | Back; Open billing |
| card | Patient summary | Patient name; Date of birth; Account holder |  |
| form | Insurance form | Saved policy number; Saved group | Save; Cancel |
| field | Policy number | Label; Value; Required | Type |
| field | Group | Label; Value | Type |
| banner | Save result banner | Error or success message | Dismiss |

### SC-9: Billing

**Purpose.** Bill a visit with the patient's saved insurance pre-filled, and change it for this visit if needed.

**Used by.** front-desk staff

**Serves**

- FT-13.S2: As front-desk staff, I want saved insurance details to appear on the billing screen automatically, so that I no longer type the policy number and group by hand.

**States**

- **empty.** The patient has no saved insurance. Policy number and group are empty and accept typed input. *(criteria: FT-13.AC5)*
- **loading.** Billing details and saved insurance are loading.
- **error.** Billing could not load or be completed. A banner explains and the form keeps what was typed.
- **success.** Billing is complete. The visit's billing record keeps the group as typed, including an overwritten one. *(criteria: FT-13.AC7)*
- **pre-filled.** Policy number and group are filled from the saved insurance, including a changed policy number, and can be overwritten. *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Billing header | Screen title; Patient name; Visit date | Back |
| form | Billing form | Policy number; Group; Visit charges | Submit; Cancel |
| field | Policy number | Label; Pre-filled value; Rule | Type |
| field | Group | Label; Pre-filled value | Type |
| banner | Billing message banner | Error or success message | Dismiss |

### SC-10: Doctor waitlist

**Purpose.** See who is waiting for a fully booked doctor, in join order.

**Used by.** front-desk staff

**Serves**

- FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

**States**

- **empty.** No one is waiting for this doctor.
- **loading.** The waitlist is loading.
- **error.** The waitlist could not load. A banner offers a retry.
- **success.** All waiting patient names are listed in join order, each with the join date and time. *(criteria: FT-5.AC8)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Doctor waitlist header | Screen title; Doctor name | Back |
| field | Doctor | Label; Chosen doctor | Pick a doctor |
| list | Waiting patients | Patient name; Join date and time; Date window; Status |  |
| empty_state | No one waiting | Sentence saying nobody is waiting for this doctor |  |
| banner | Waitlist error banner | Error message | Dismiss |

### SC-11: Delayed reminders

**Purpose.** See reminders that are still unsent long after their scheduled time.

**Used by.** front-desk staff

**Serves**

- FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.
- FT-4.S2: As a patient, I want the reminder to show my appointment's correct time and day in my own time zone, so that I turn up at the right time instead of guessing which of the app and the reminder is right.
- FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.
- FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.
- FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

**States**

- **empty.** No reminders are delayed.
- **loading.** The report is loading.
- **error.** The report could not load. A banner offers a retry.
- **success.** Reminders unsent 30 minutes after their scheduled time are listed as delayed. *(criteria: FT-4.AC7)*

**Components**

| Component | Name | Shows | Actions |
| --- | --- | --- | --- |
| page_header | Report header | Screen title; One-line subtitle on what counts as delayed | Back |
| list | Delayed reminder list | Patient name; Appointment time with zone label; Scheduled send time; Minutes late; Status |  |
| empty_state | No delayed reminders | Sentence saying all reminders are on time |  |
| banner | Report error banner | Error message | Dismiss |

## Flows

### FT-1.S1: As a parent booking for a child, I want to pick which person in my family a visit is for from a list of profiles under my login, so that the clinic opens the child's chart and not mine.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book appointment"]
    SC1 -->|"Taps Book appointment"| SC4
    SC4 -->|"Picks a person in Who is this visit for?"| SC4
    SC4 -->|"Picks a doctor (doctor has free s... state)"| SC4
    SC4 -->|"Picks a slot and submits (success state)"| SC4
    SC4 -.->|"If no profile is selected before submitting: Submits without pickin... (error state)"| SC4
    SC4 -.->|"Picks a person in Who is this visit for?"| SC4
```

1. On Appointments (SC-1): Taps Book appointment. Next: Book appointment (SC-4) *(criteria: FT-1.AC1)*
2. On Book appointment (SC-4): Picks a person in Who is this visit for?. Next: Book appointment (SC-4)
3. On Book appointment (SC-4): Picks a doctor. Next: Book appointment (SC-4), doctor has free slots state
4. On Book appointment (SC-4): Picks a slot and submits. Next: Book appointment (SC-4), success state

*If no profile is selected before submitting (from step 2):*

1. On Book appointment (SC-4): Submits without picking a person. Next: Book appointment (SC-4), error state *(criteria: FT-1.AC7)*
2. On Book appointment (SC-4): Picks a person in Who is this visit for?. Next: Book appointment (SC-4)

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
    SC1 -->|"Opens family profiles from the header (empty state)"| SC2
    SC2 -->|"Taps Add family member"| SC3
    SC3 -->|"Types the child's name and picks date of birth"| SC3
    SC3 -->|"Submits the form (success state)"| SC2
    SC3 -.->|"If name or date of birth is missing: Submits with a required field... (error state)"| SC3
    SC3 -.->|"Fills the missing field and submits (success state)"| SC2
```

1. On Appointments (SC-1): Opens family profiles from the header. Next: Family profiles (SC-2), empty state
2. On Family profiles (SC-2): Taps Add family member. Next: Add family member (SC-3)
3. On Add family member (SC-3): Types the child's name and picks date of birth. Next: Add family member (SC-3)
4. On Add family member (SC-3): Submits the form. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

*If name or date of birth is missing (from step 4):*

1. On Add family member (SC-3): Submits with a required field blank. Next: Add family member (SC-3), error state
2. On Add family member (SC-3): Fills the missing field and submits. Next: Family profiles (SC-2), success state *(criteria: FT-1.AC2)*

### FT-1.S3: As front-desk staff, I want each booking to record the actual patient's name, so that I open the right chart and don't have to catch mismatches by hand.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC7["Clinic bookings"]
    SC8["Patient record"]
    SC1 -->|"Opens Clinic bookings from staff tools (success state)"| SC7
    SC7 -->|"Opens a booking's patient record (success state)"| SC8
    SC1 -.->|"If bookings fail to load: Opens Clinic bookings from staff tools (error state)"| SC7
    SC7 -.->|"Taps retry (success state)"| SC7
```

1. On Appointments (SC-1): Opens Clinic bookings from staff tools. Next: Clinic bookings (SC-7), success state *(criteria: FT-1.AC3)*
2. On Clinic bookings (SC-7): Opens a booking's patient record. Next: Patient record (SC-8), success state *(criteria: FT-1.AC4)*

*If bookings fail to load (from step 1):*

1. On Appointments (SC-1): Opens Clinic bookings from staff tools. Next: Clinic bookings (SC-7), error state
2. On Clinic bookings (SC-7): Taps retry. Next: Clinic bookings (SC-7), success state *(criteria: FT-1.AC3)*

### FT-1.S4: As one of a couple sharing a phone, I want my own profile separate from my partner's, so that we don't see each other's appointments and records.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC2["Family profiles"]
    SC1 -->|"Opens family profiles from the header (success state)"| SC2
    SC2 -->|"Picks own profile (success state)"| SC1
    SC1 -->|"Opens the Records tab (success state)"| SC1
    SC1 -.->|"If account has only the holder's own profile and old bookings: Open... (single profile wi... state)"| SC1
```

1. On Appointments (SC-1): Opens family profiles from the header. Next: Family profiles (SC-2), success state
2. On Family profiles (SC-2): Picks own profile. Next: Appointments (SC-1), success state *(criteria: FT-1.AC5)*
3. On Appointments (SC-1): Opens the Records tab. Next: Appointments (SC-1), success state *(criteria: FT-1.AC6)*

*If account has only the holder's own profile and old bookings (from step 1):*

1. On Appointments (SC-1): Opens the app and sees old bookings listed. Next: Appointments (SC-1), single profile with old bookings state *(criteria: FT-1.AC8)*

### FT-1.S5: As a parent booking for a child, I want the booking to carry the child's profile, so that the doctor does not see the wrong history or prescribe for the wrong person.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book appointment"]
    SC1 -->|"Taps Book appointment"| SC4
    SC4 -->|"Picks the child's profile"| SC4
    SC4 -->|"Picks a doctor (doctor has free s... state)"| SC4
    SC4 -->|"Picks a slot and submits (success state)"| SC4
    SC4 -.->|"If no profile is selected before submitting: Submits without pickin... (error state)"| SC4
    SC4 -.->|"Picks the child's profile"| SC4
```

1. On Appointments (SC-1): Taps Book appointment. Next: Book appointment (SC-4)
2. On Book appointment (SC-4): Picks the child's profile. Next: Book appointment (SC-4)
3. On Book appointment (SC-4): Picks a doctor. Next: Book appointment (SC-4), doctor has free slots state
4. On Book appointment (SC-4): Picks a slot and submits. Next: Book appointment (SC-4), success state

*If no profile is selected before submitting (from step 2):*

1. On Book appointment (SC-4): Submits without picking a person. Next: Book appointment (SC-4), error state *(criteria: FT-1.AC7)*
2. On Book appointment (SC-4): Picks the child's profile. Next: Book appointment (SC-4)

### FT-4.S1: As a patient relying on appointment reminders, I want each reminder to arrive at its scheduled time, so that I am told before the appointment and not after it.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC11["Delayed reminders"]
    SC1 -->|"Opens Delayed reminders in staff tools (success state)"| SC11
```

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), success state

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
    SC11["Delayed reminders"]
    SC1 -->|"Opens Delayed reminders in staff tools (success state)"| SC11
```

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), success state

### FT-4.S3: As a parent booking a child's vaccination, I want the reminder to arrive before the slot, so that we do not miss it and wait three weeks for the next one.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC11["Delayed reminders"]
    SC1 -->|"Opens Delayed reminders in staff tools (success state)"| SC11
```

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), success state

### FT-4.S4: As front-desk staff, I want patients to receive their reminders before the appointment, so that fewer patients become no-shows, which cost the clinic money.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC11["Delayed reminders"]
    SC1 -->|"Opens Delayed reminders in staff tools (success state)"| SC11
    SC1 -.->|"If the report cannot load: Opens Delayed reminders in staff tools (error state)"| SC11
    SC11 -.->|"Taps retry on the banner (success state)"| SC11
    SC1 -.->|"If no reminders are delayed: Opens Delayed reminders in staff tools (empty state)"| SC11
```

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), success state *(criteria: FT-4.AC7)*

*If the report cannot load (from step 1):*

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), error state
2. On Delayed reminders (SC-11): Taps retry on the banner. Next: Delayed reminders (SC-11), success state

*If no reminders are delayed (from step 1):*

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), empty state

### FT-4.S5: As a patient who stopped trusting the app's reminders, I want to be able to rely on them, so that I do not need to keep my own calendar or diary.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC11["Delayed reminders"]
    SC1 -->|"Opens Delayed reminders in staff tools (success state)"| SC11
```

1. On Appointments (SC-1): Opens Delayed reminders in staff tools. Next: Delayed reminders (SC-11), success state

### FT-5.S1: As a patient wanting an earlier slot, I want to join a waitlist for a fully booked doctor for a date window such as the next two weeks, so that I get a cancelled slot instead of being too late after checking the app by hand.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book appointment"]
    SC5["My waitlist"]
    SC1 -->|"Taps Book appointment"| SC4
    SC4 -->|"Picks who the visit is for and a fully booked doctor (doctor fully booked state)"| SC4
    SC4 -->|"Taps Join waitlist, window choice opens"| SC4
    SC4 -->|"Selects next 14 days and confirms (success state)"| SC5
    SC4 -.->|"If the patient cancels the window choice: Taps Cancel in the window... (doctor fully booked state)"| SC4
    SC4 -.->|"If joining the waitlist fails: Selects next 14 days and confirms (error state)"| SC4
```

1. On Appointments (SC-1): Taps Book appointment. Next: Book appointment (SC-4)
2. On Book appointment (SC-4): Picks who the visit is for and a fully booked doctor. Next: Book appointment (SC-4), doctor fully booked state
3. On Book appointment (SC-4): Taps Join waitlist, window choice opens. Next: Book appointment (SC-4)
4. On Book appointment (SC-4): Selects next 14 days and confirms. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC1)*

*If the patient cancels the window choice (from step 4):*

1. On Book appointment (SC-4): Taps Cancel in the window choice. Next: Book appointment (SC-4), doctor fully booked state

*If joining the waitlist fails (from step 4):*

1. On Book appointment (SC-4): Selects next 14 days and confirms. Next: Book appointment (SC-4), error state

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
    SC4["Book appointment"]
    SC1 -->|"Taps My waitlist (success state)"| SC5
    SC5 -->|"Goes back after seeing the Waiting entry"| SC1
    SC1 -->|"Taps Book appointment"| SC4
    SC4 -->|"Picks profile and the notified doctor (doctor has free s... state)"| SC4
    SC4 -->|"Picks the notified slot and submits (success state)"| SC4
    SC4 -->|"Goes back to home"| SC1
    SC1 -->|"Taps My waitlist to check the entry (success state)"| SC5
    SC5 -.->|"If the patient no longer wants alerts for the doctor: Taps Leave wa..."| SC5
    SC5 -.->|"Confirms leaving (success state)"| SC5
    SC4 -.->|"If the slot was taken before submitting: Submits the booking (error state)"| SC4
```

1. On Appointments (SC-1): Taps My waitlist. Next: My waitlist (SC-5), success state
2. On My waitlist (SC-5): Goes back after seeing the Waiting entry. Next: Appointments (SC-1)
3. On Appointments (SC-1): Taps Book appointment. Next: Book appointment (SC-4)
4. On Book appointment (SC-4): Picks profile and the notified doctor. Next: Book appointment (SC-4), doctor has free slots state
5. On Book appointment (SC-4): Picks the notified slot and submits. Next: Book appointment (SC-4), success state
6. On Book appointment (SC-4): Goes back to home. Next: Appointments (SC-1)
7. On Appointments (SC-1): Taps My waitlist to check the entry. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC6)*

*If the patient no longer wants alerts for the doctor (from step 1):*

1. On My waitlist (SC-5): Taps Leave waitlist, confirmation opens. Next: My waitlist (SC-5)
2. On My waitlist (SC-5): Confirms leaving. Next: My waitlist (SC-5), success state *(criteria: FT-5.AC7)*

*If the slot was taken before submitting (from step 5):*

1. On Book appointment (SC-4): Submits the booking. Next: Book appointment (SC-4), error state

### FT-5.S3: As front-desk staff, I want the waitlist for a fully booked doctor to be kept in the system instead of a paper notebook, so that cancellations don't depend on one person phoning the next name.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC10["Doctor waitlist"]
    SC1 -->|"Opens Doctor waitlists in staff tools"| SC10
    SC10 -->|"Picks Dr. Iyer (success state)"| SC10
    SC10 -.->|"If the waitlist cannot load: Sees the error banner and retries (error state)"| SC10
    SC10 -.->|"If no one is waiting for the doctor: Picks a doctor with no waiting... (empty state)"| SC10
```

1. On Appointments (SC-1): Opens Doctor waitlists in staff tools. Next: Doctor waitlist (SC-10)
2. On Doctor waitlist (SC-10): Picks Dr. Iyer. Next: Doctor waitlist (SC-10), success state *(criteria: FT-5.AC8)*

*If the waitlist cannot load (from step 1):*

1. On Doctor waitlist (SC-10): Sees the error banner and retries. Next: Doctor waitlist (SC-10), error state

*If no one is waiting for the doctor (from step 2):*

1. On Doctor waitlist (SC-10): Picks a doctor with no waiting patients. Next: Doctor waitlist (SC-10), empty state

### FT-5.S4: As a patient who is told everything is booked out for the next month, I want to see a waitlist option on a fully booked doctor, so that I have something to do other than ask support for a list.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC4["Book appointment"]
    SC1 -->|"Taps Book appointment"| SC4
    SC4 -->|"Picks profile and a doctor with no free slots (doctor fully booked state)"| SC4
    SC4 -->|"Sees and taps Join waitlist"| SC4
    SC4 -.->|"If the doctor has a free slot in the next 30 days: Picks a doctor w... (doctor has free s... state)"| SC4
```

1. On Appointments (SC-1): Taps Book appointment. Next: Book appointment (SC-4)
2. On Book appointment (SC-4): Picks profile and a doctor with no free slots. Next: Book appointment (SC-4), doctor fully booked state
3. On Book appointment (SC-4): Sees and taps Join waitlist. Next: Book appointment (SC-4)

*If the doctor has a free slot in the next 30 days (from step 2):*

1. On Book appointment (SC-4): Picks a doctor with free slots, no Join waitlist shown. Next: Book appointment (SC-4), doctor has free slots state *(criteria: FT-5.AC2)*

### FT-8.S1: As a patient paying for an appointment, I want the Pay button to stop accepting taps once my payment is submitted, so that a stuck spinner doesn't lead me to press Pay again and get billed twice.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Opens the payment for an appointment row"| SC6
    SC6 -->|"Taps Pay, then taps again within 2 seconds (submitting state)"| SC6
    SC6 -->|"Waits while the spinner shows, Pay stays disabled, payment completes (success state)"| SC6
    SC6 -.->|"If the card is declined: Taps Pay once (error state)"| SC6
```

1. On Appointments (SC-1): Opens the payment for an appointment row. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay, then taps again within 2 seconds. Next: Pay copay (SC-6), submitting state *(criteria: FT-8.AC1, FT-8.AC2)*
3. On Pay copay (SC-6): Waits while the spinner shows, Pay stays disabled, payment completes. Next: Pay copay (SC-6), success state

*If the card is declined (from step 2):*

1. On Pay copay (SC-6): Taps Pay once. Next: Pay copay (SC-6), error state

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
    SC1 -->|"Opens the payment for an appointment row"| SC6
    SC6 -->|"Taps Pay once (submitting state)"| SC6
    SC6 -->|"Sees the payment go through (success state)"| SC6
    SC6 -.->|"If an earlier attempt is still pending and the page was loaded anew... (error state)"| SC6
```

1. On Appointments (SC-1): Opens the payment for an appointment row. Next: Pay copay (SC-6)
2. On Pay copay (SC-6): Taps Pay once. Next: Pay copay (SC-6), submitting state *(criteria: FT-8.AC1)*
3. On Pay copay (SC-6): Sees the payment go through. Next: Pay copay (SC-6), success state

*If an earlier attempt is still pending and the page was loaded anew (from step 2):*

1. On Pay copay (SC-6): Taps Pay a second time for the same appointment. Next: Pay copay (SC-6), error state *(criteria: FT-8.AC3)*

### FT-8.S3: As a patient who was charged twice for one appointment, I want the duplicate charge to be refunded automatically and to be told it happened, so that I don't have to chase my bank and the merchant while each says to ask the other.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Opens the payment for the appointment that was charged twice (duplicate refunded state)"| SC6
    SC6 -->|"Reads the refunded amount and appointment, then goes Back"| SC1
```

1. On Appointments (SC-1): Opens the payment for the appointment that was charged twice. Next: Pay copay (SC-6), duplicate refunded state *(criteria: FT-8.AC6)*
2. On Pay copay (SC-6): Reads the refunded amount and appointment, then goes Back. Next: Appointments (SC-1)

### FT-8.S4: As a patient who was charged twice more than once, I want to see what happened to my payment on screen, so that I know whether it went through before I try again.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC6["Pay copay"]
    SC1 -->|"Reopens the payment after a timeout (earlier attempt s... state)"| SC6
    SC6 -->|"Reads the earlier attempt status, then taps Pay (submitting state)"| SC6
    SC6 -->|"Sees the payment confirmed (success state)"| SC6
    SC1 -.->|"If the bank returned the patient and the payment is already recorde... (success state)"| SC6
    SC6 -.->|"If the first attempt failed with a declined card: Taps Pay and the... (error state)"| SC6
    SC6 -.->|"Taps Pay again with a different card (submitting state)"| SC6
    SC6 -.->|"Sees the new payment confirmed (success state)"| SC6
```

1. On Appointments (SC-1): Reopens the payment after a timeout. Next: Pay copay (SC-6), earlier attempt status state *(criteria: FT-8.AC4)*
2. On Pay copay (SC-6): Reads the earlier attempt status, then taps Pay. Next: Pay copay (SC-6), submitting state
3. On Pay copay (SC-6): Sees the payment confirmed. Next: Pay copay (SC-6), success state

*If the bank returned the patient and the payment is already recorded (from step 1):*

1. On Appointments (SC-1): Opens the payment for the appointment. Next: Pay copay (SC-6), success state *(criteria: FT-8.AC7)*

*If the first attempt failed with a declined card (from step 2):*

1. On Pay copay (SC-6): Taps Pay and the card is declined. Next: Pay copay (SC-6), error state
2. On Pay copay (SC-6): Taps Pay again with a different card. Next: Pay copay (SC-6), submitting state *(criteria: FT-8.AC8)*
3. On Pay copay (SC-6): Sees the new payment confirmed. Next: Pay copay (SC-6), success state

### FT-13.S1: As front-desk staff, I want to save a patient's insurance policy number and group once, so that I don't have to retype them at every visit.

```mermaid
flowchart TD
    SC1["Appointments"]
    SC7["Clinic bookings"]
    SC8["Patient record"]
    SC1 -->|"Opens Clinic bookings from staff tools (success state)"| SC7
    SC7 -->|"Opens the patient's record (empty state)"| SC8
    SC8 -->|"Types policy number and group, taps Save (success state)"| SC8
    SC8 -.->|"If the policy number is left blank: Leaves policy number blank, tap... (error state)"| SC8
    SC8 -.->|"Types the policy number, taps Save (success state)"| SC8
```

1. On Appointments (SC-1): Opens Clinic bookings from staff tools. Next: Clinic bookings (SC-7), success state
2. On Clinic bookings (SC-7): Opens the patient's record. Next: Patient record (SC-8), empty state
3. On Patient record (SC-8): Types policy number and group, taps Save. Next: Patient record (SC-8), success state *(criteria: FT-13.AC1)*

*If the policy number is left blank (from step 3):*

1. On Patient record (SC-8): Leaves policy number blank, taps Save. Next: Patient record (SC-8), error state *(criteria: FT-13.AC6)*
2. On Patient record (SC-8): Types the policy number, taps Save. Next: Patient record (SC-8), success state *(criteria: FT-13.AC1)*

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
    SC7["Clinic bookings"]
    SC8["Patient record"]
    SC9["Billing"]
    SC1 -->|"Opens Clinic bookings from staff tools (success state)"| SC7
    SC7 -->|"Opens the patient's record (success state)"| SC8
    SC8 -->|"Changes the policy number, taps Save (success state)"| SC8
    SC8 -->|"Taps Open billing (pre-filled state)"| SC9
    SC9 -->|"Overwrites the group, completes billing (success state)"| SC9
    SC8 -.->|"If the patient has no saved insurance: Taps Open billing (empty state)"| SC9
    SC9 -.->|"Types policy number and group, completes billing (success state)"| SC9
```

1. On Appointments (SC-1): Opens Clinic bookings from staff tools. Next: Clinic bookings (SC-7), success state
2. On Clinic bookings (SC-7): Opens the patient's record. Next: Patient record (SC-8), success state
3. On Patient record (SC-8): Changes the policy number, taps Save. Next: Patient record (SC-8), success state *(criteria: FT-13.AC4)*
4. On Patient record (SC-8): Taps Open billing. Next: Billing (SC-9), pre-filled state *(criteria: FT-13.AC2, FT-13.AC3, FT-13.AC4)*
5. On Billing (SC-9): Overwrites the group, completes billing. Next: Billing (SC-9), success state *(criteria: FT-13.AC7)*

*If the patient has no saved insurance (from step 4):*

1. On Patient record (SC-8): Taps Open billing. Next: Billing (SC-9), empty state *(criteria: FT-13.AC5)*
2. On Billing (SC-9): Types policy number and group, completes billing. Next: Billing (SC-9), success state
