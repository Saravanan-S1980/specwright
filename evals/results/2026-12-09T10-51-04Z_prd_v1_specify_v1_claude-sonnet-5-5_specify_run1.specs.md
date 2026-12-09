# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T004, D09-P002]
- A parent booking for a child or an elderly relative types that person's name into a notes box, and the booking records only the account holder's name and date of birth. [D09-P002, M03-T006]
- The front-desk SOP tells staff to check that the patient name matches the person present for a child's booking, and to correct the record before the doctor opens the chart. [D10-P010]

**Challenges**

- When the mismatch is missed, the wrong chart is opened. Two near-misses involving allergies have been logged. [M04-T022, D09-P003]
- Front-desk staff say they catch the mismatch about half the time. [M04-T020]
- One parent says the mix-up happens maybe every third visit, and once a doctor started to prescribe for the parent instead of the child. [M03-T010]
- Two chart mix-ups reached the clinic's complaints desk. Both were parent bookings where the patient's name was only in a notes field. [M08-T030, M08-T031]
- Separate accounts are not an option for some families: the children have no phone numbers and one mother-in-law does not use a phone. [M03-T014]
- Couples who share a phone share one login, so each can see the other's appointments and records. [T-050, D09-P004]
- The app keeps asking for the account holder's date of birth and gives no way to add other people as separate persons. [T-008]

**Opportunity**

- A parent says adding her family is the one change she wants most. [M03-T040]
- If bookings carry the real patient, the front desk no longer has to catch name mismatches by hand. **(Proposed.** *Why: Inferred from the SOP step that exists only because the app records the wrong name.***)**

## 2. Scope boundary

**In scope**

- In scope: several patient profiles under one login, with a required profile choice on every booking. **(Proposed.** *Why: Core of the approved stories.***)**
- In scope: adding a dependent with a name and date of birth and no phone number. **(Proposed.** *Why: Story 2 and the dependent edge case.***)**
- In scope: showing the patient's name, and the account holder separately, on the booking in the clinic system, and opening the patient's chart from it. **(Proposed.** *Why: Stories 3 and 5.***)**
- In scope: appointments, records and reminders kept apart for each profile. **(Proposed.** *Why: Story 4 and criteria 5 and 6.***)**
- In scope: reminders for a dependent's visit go to the account holder's phone and name the dependent. **(Proposed.** *Why: Edge case: reminders go to the account holder's phone and must name the dependent.***)**

**Out of scope**

- Out of scope: automatically migrating or guessing patient names from old notes-box text into profiles. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: legal consent or proxy-access rules for adult dependents, or for children at a given age. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: a separate login or phone number for each dependent. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: changes to the clinic's chart system beyond showing the booked patient's name. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: billing or insurance changes for family members. **(Proposed.** *Why: Feature out-of-scope list.***)**

## 3. Solution overview

- One login holds a list of patient profiles: the account holder and any family members she adds. **(Proposed.** *Why: Summary of the feature in plain words.***)**
- Every booking must say which profile the visit is for. The booking stores that profile, so the clinic sees the real patient's name and opens that person's chart. **(Proposed.** *Why: Summary of the feature in plain words.***)**
- Appointments, records and reminders are shown for the selected profile only. **(Proposed.** *Why: Summary of the feature in plain words.***)**

Flow **(Proposed.** *Why: No cited item describes the new process; this follows the approved criteria.***)**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    showSelector["Show 'Who is this visit for?' selector"]
    hasProfile{"Is the person already a profile?"}
    addMember["Add family member: name and date of birth"]
    pick["Select a profile"]
    submit{"Submit the booking"}
    showError["Show 'Select who the visit is for'"]
    store["Store booking with patient profile and account holder"]
    clinic["Clinic system shows patient name and account holder"]
    chart["Staff open the patient's chart"]
    done(["Booking complete"])
    start --> showSelector
    showSelector --> hasProfile
    hasProfile -->|"no"| addMember
    hasProfile -->|"yes"| pick
    addMember -->|"profile created"| pick
    pick --> submit
    submit -->|"no profile selected"| showError
    showError -->|"try again"| pick
    submit -->|"profile selected"| store
    store --> clinic
    clinic --> chart
    chart --> done
```

## 4. Solution details

**Business rules**

- A new booking shows a required 'Who is this visit for?' selector that lists every active profile under the login. **(Proposed.** *Why: Criterion 1 and the story 1 requirement.***)**
- A booking cannot be submitted without a selected profile. The app shows the error 'Select who the visit is for'. **(Proposed.** *Why: Criterion 7: stops the notes-box workaround.***)**
- A new profile needs a name and a date of birth. A phone number is not required. **(Proposed.** *Why: Criterion 2 and the story 2 assumption.***)**
- A booking stores the patient profile and the account holder as two separate values. The clinic system shows the profile's name as the patient and the account holder separately. **(Proposed.** *Why: Criteria 3 and 4.***)**
- Appointment and records views show data for the selected profile only. Data from other profiles under the same login is never shown. **(Proposed.** *Why: Criteria 5 and 6.***)**
- Wherever profiles are listed, in the app or on the staff screen, each shows its full date of birth next to its name so profiles with similar names can be told apart. **(Proposed.** *Why: Edge case: two children with the same name and birth month.***)**
- At release, each existing account gets one profile for the account holder, and all old bookings sit under it unchanged. **(Proposed.** *Why: Criterion 8.***)**
- A reminder for a dependent's visit names the dependent and is sent to the account holder's phone. **(Proposed.** *Why: Edge case on reminders.***)**

**Data**

- The feature reads and writes profile.name. Source: Entered by the account holder on the 'Add family member' screen [T-008, M03-T006]
- The feature reads and writes profile.date_of_birth. Source: Entered by the account holder on the 'Add family member' screen [T-008]
- The feature reads and writes profile.phone_number. Source: Optional; left empty for dependents with no phone [M03-T014]
- The feature writes booking.patient_profile. Source: Chosen by the account holder in the 'Who is this visit for?' selector [D09-P002, T-040]
- The feature reads booking.account_holder. Source: The logged-in account **(Proposed.** *Why: Criterion 3 needs the account holder shown separately from the patient.***)**
- The feature reads booking.notes. Source: Existing notes box; old bookings keep their text unchanged [D09-P002, M03-T006]
- The feature reads medical_record.profile. Source: Clinic record linked to the profile **(Proposed.** *Why: Needed to keep records apart per profile (criterion 6).***)**
- The feature reads and writes profile.status. Source: Set by the system on create; changed by the account holder **(Proposed.** *Why: Needed for the Active/Removed lifecycle.***)**

**States and transitions**

- A profile is Active when created. The account holder can mark it Removed, which hides it from the selector and from new bookings. Its past bookings stay on record. **(Proposed.** *Why: Profile lifecycle needed for the build; PM to confirm.***)**
- A booking starts as a draft with no profile. It moves to Submitted only after a profile is selected. **(Proposed.** *Why: Booking flow states needed for the build.***)**
- A booking made before release is linked to the account holder's profile and does not change state. **(Proposed.** *Why: Criterion 8: old bookings have no profile of their own.***)**

**Configuration**

- An admin can set the maximum number of profiles per login. The proposed default is 10. **(Proposed.** *Why: A cap is a build decision nobody has given; admin can change it.***)**
- An admin can set how long a new profile may take to appear in the list. The proposed default is 5 seconds. **(Proposed.** *Why: Gives the team a limit to test against; criterion 2 sets 5 seconds.***)**

**Exceptions**

- Two profiles under one login may share a name. The staff screen shows date of birth so staff can tell them apart, and the app does not block the duplicate. **(Proposed.** *Why: Edge case: two children with the same name and birth month.***)**
- A dependent with no phone is created by the account holder alone. The dependent does not confirm the profile. **(Proposed.** *Why: Edge case: dependent with no phone who cannot confirm.***)**
- For a couple who already share one login, the release gives one profile only. Mixed records are not split automatically, and the second person is added as a new profile. **(Proposed.** *Why: Edge case: couples with mixed records; migration guessing is out of scope.***)**
- An old booking with the real patient's name only in the notes box still opens the account holder's chart. The feature does not change it. **(Proposed.** *Why: Edge case: old notes-box bookings; guessing names is out of scope.***)**
- When a child turns 18 or a dependent gets a phone and wants their own login, this release does nothing special. The profile stays under the account holder until the PM decides the move process. **(Proposed.** *Why: Edge case: child turns 18 or dependent gets own phone; separate logins are out of scope.***)**

**Integrations**

- The booking passes the patient name, the patient's date of birth and the account holder's name to the clinic system as separate values. **(Proposed.** *Why: Criterion 3 requires the clinic system to show the patient and the account holder separately.***)**
- Reminders for a dependent use the existing reminder path to the account holder's phone, with the dependent's name added. **(Proposed.** *Why: Reminder edge case; no messaging system is named in the evidence.***)**

**Permissions and audit**

- The account holder can create, view and remove all profiles under her login. Nobody else can see them. **(Proposed.** *Why: Story 4 and criteria 5 and 6 need an access rule.***)**
- The system logs who created, edited or removed a profile and when. It also logs which profile each booking was made for. **(Proposed.** *Why: Records are sensitive; an audit trail helps settle disputes.***)**
- Front-desk staff see the patient name and the account holder on each booking. They cannot edit profiles. **(Proposed.** *Why: Staff need the account holder for contact but should work from the patient name.***)**

**Reporting**

- Report the number of bookings made with a selected profile, and how many were for a profile other than the account holder's. **(Proposed.** *Why: Lets the team see whether the feature removes the problem.***)**
- Report wrong-chart incidents and near-misses logged by the clinic, by month. **(Proposed.** *Why: The wrong-chart near-misses are the problem being fixed.***)**
- Report the number of accounts with more than one profile. **(Proposed.** *Why: Shows how many accounts adopt the feature.***)**

**Non functional**

- A new profile appears in the profile list within 5 seconds of submission. **(Proposed.** *Why: Criterion 2 sets 5 seconds.***)**
- Profile data is held with the same protection as existing patient records, and no query returns another profile's records. **(Proposed.** *Why: Records are medical data and the problem includes exposure between people.***)**
- Volume is not sized: no evidence gives the number of accounts or profiles per account. **(Proposed.** *Why: No volume figures in the evidence.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A logged-in account holder with 3 profiles: Deepa Nair, Arjun Nair (child) and a mother-in-law, when She starts a new booking, then The booking screen shows a required 'Who is this visit for?' selector listing all 3 profiles.
2. Given An account holder with one profile and no dependents, when She taps 'Add family member' and submits a name and date of birth for a child with no phone number, then A new profile for the child appears in the profile list within 5 seconds.
3. Given A booking made for the profile 'Arjun Nair', date of birth 4 Mar 2016, under Deepa's login, when Front-desk staff open the booking in the clinic system, then The patient name field shows 'Arjun Nair' and the account holder is shown separately as 'Deepa Nair'.
4. Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.
5. Given A login with two profiles, 'Asha' and 'Ravi', each with a booking, when Asha's profile is selected, then Only Asha's appointments are listed, with none of Ravi's.
6. Given A login with two profiles, Asha and Ravi, where Ravi has medical records on file, when Asha's profile is selected and she opens the records view, then Ravi's records are not displayed.
7. Given An account holder who has chosen to continue booking, when She tries to submit a booking without selecting a profile, then The booking is blocked and an error message 'Select who the visit is for' is shown.
8. Given An existing account with old bookings that have the patient's name only in the notes field, when The account holder opens the app after release, then The account holder's own profile is the only profile and the old bookings remain visible under it, unchanged.

## 5. Evals

- **Wrong-chart near-misses logged by the clinic.** Baseline: Two near-misses involving allergies have been logged. [D09-P003] Target: Zero wrong-chart near-misses from bookings made with a selected profile. **(Proposed.** *Why: The feature exists to stop these; zero is the safety goal.***)**
- **Share of family bookings where the front desk catches a name mismatch.** Baseline: Front-desk staff catch the mismatch about half the time. [M04-T020] Target: Fewer than 1 in 100 new bookings need the patient name corrected by staff. **(Proposed.** *Why: With the right name on the booking, no catch should be needed.***)**
- **Visits where the wrong person's chart is pulled up for a family booking.** Baseline: One parent says it happens maybe every third visit. [M03-T010] Target: Zero for bookings made with a selected profile. **(Proposed.** *Why: Chart should match the booked profile every time.***)**
- **Share of new bookings with a patient profile selected.** Baseline: No baseline in the evidence. Target: 100% of new bookings. **(Proposed.** *Why: The selector is required, so every new booking should have one.***)**
- **Time for a new profile to appear after submission.** Baseline: No baseline in the evidence. Target: Within 5 seconds for 95% of submissions. **(Proposed.** *Why: Taken from the approved criterion 2.***)**

## 6. Open items and dependencies

**Open items**

- Open: who decides consent and proxy-access rules for adult dependents and for children at a given age, and does release wait for them? **(Proposed.** *Why: Feature out of scope excludes consent rules, but they may block release.***)**
- Open: how are couples who share a login split, and who triggers it? **(Proposed.** *Why: Edge case with no stated answer.***)**
- Open: how does a dependent move to their own login at 18 or when they get a phone number? **(Proposed.** *Why: Edge case with no stated answer.***)**
- Open: what protects the front desk from old notes-box bookings that still open the account holder's chart? **(Proposed.** *Why: Old bookings stay risky after release.***)**
- Open: what is the right maximum number of profiles per login? **(Proposed.** *Why: No evidence gives a profile limit.***)**
- Open: does a dependent with no phone need any check before the clinic accepts the profile? **(Proposed.** *Why: Story 2 assumes this; Deepa's remarks are the only support.***)**

**Dependencies**

- Dependency: the clinic system must accept a patient name and an account holder name as separate values on a booking and open the chart for the patient. **(Proposed.** *Why: Criteria 3 and 4 depend on the clinic system.***)**
- Dependency: a release plan that creates one profile per existing account and attaches all old bookings to it. **(Proposed.** *Why: Criterion 8 needs a safe release path.***)**
- Dependency: the reminder service must be able to put a profile name into the message. **(Proposed.** *Why: Reminder edge case.***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- Reminders are sent in one big batch at the top of the hour. [M07-T004]
- The SMS provider queues the batch, and the tail end can take two hours on busy mornings. [M07-T004]
- Appointment times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]
- Patients get reminders by SMS and by push notification. [M01-T010, T-027]

**Challenges**

- About one in five reminders goes out more than an hour after its scheduled time. [M07-T002]
- Some reminders arrive after the appointment has started, for example an SMS at 11:40 for a 10:00 appointment. [M01-T010, M02-T018, T-001]
- A vaccination reminder came the evening after the slot, and the next slot was three weeks away. [M03-T020]
- Some reminders show the wrong day or a time that differs from the app, for example Thursday for a Wednesday appointment. [T-047, T-009]
- A patient who travels gets reminders about 5 hours off and was told the appointment was in 1 hour when it had been that morning. [T-038]
- A reminder arrived at 2 am and woke a household. [T-023]
- Front-desk staff hear that patients got reminders late or not at all, see the empty chair as a no-show, and do not know why. [M04-T030, M04-T032]
- Patients stop trusting the reminders and keep their own calendar or diary. [M01-T012, M02-T020]
- Support had 18 escalations, about half 'late' and half 'wrong time'. [M08-T018]

**Opportunity**

- If reminders arrive on time with the right time and day, patients can act on them, and fewer appointments end as no-shows. **(Proposed.** *Why: Infers the benefit from the stories; no item measures it.***)**
- A patient asked for the reminder to arrive when it says it will. [M01-T038]

## 2. Scope boundary

**In scope**

- In scope: sending each reminder at its scheduled time instead of in an hourly batch, and handing it to the SMS provider within the agreed window. **(Proposed.** *Why: Follows from stories 1 and 4 and criteria 1, 2, 6 and 7.***)**
- In scope: generating the reminder text with the correct local time, weekday, date and time zone label. **(Proposed.** *Why: Follows from story 2 and criteria 3, 4 and 5.***)**
- In scope: not sending after the appointment start, holding night-time reminders, and a delayed-reminder report for front-desk staff. **(Proposed.** *Why: Follows from criteria 6, 7 and 8.***)**
- In scope: applying the same send-by and no-send-after-start rules to push notifications, so the two channels do not conflict. **(Proposed.** *Why: Edge case lists a push arriving the next morning with an on-time SMS; the same timing rules should apply to both channels.***)**

**Out of scope**

- Out of scope: changing the SMS provider. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: calendar sync or adding appointments to a patient's own calendar. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: other ways to reduce no-shows, such as waitlists or overbooking. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: letting patients choose reminder channels or times. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: automatic rebooking of missed appointments. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**

## 3. Solution overview

- The feature sends each reminder at its own scheduled time and spreads the load, so a busy hour no longer queues at the provider. **(Proposed.** *Why: Summarises the feature in plain words.***)**
- It builds the reminder text from the stored UTC time, converted to the right local zone, with weekday, date and a zone label. **(Proposed.** *Why: Summarises the feature in plain words.***)**
- It never sends a reminder after the appointment has started, and it shows staff any reminder still unsent 30 minutes late. **(Proposed.** *Why: Summarises the feature in plain words.***)**

Flow **(Proposed.** *Why: No item describes the target process; this follows the criteria.***)**

```mermaid
flowchart TD
    start(["Reminder scheduled time arrives"])
    checkStart{"Appointment already started?"}
    cancel["Cancel reminder, log reason"]
    checkQuiet{"Due in quiet hours?"}
    checkEarly{"Appointment before 10:00?"}
    hold["Hold until 08:00 local"]
    build["Build text in local zone with label"]
    send["Hand to SMS provider"]
    checkLate{"Unsent 30 minutes after schedule?"}
    flag["List as delayed on staff report"]
    done(["Reminder sent"])
    stopped(["No reminder sent"])
    start --> checkStart
    checkStart -->|"yes"| cancel
    cancel --> stopped
    checkStart -->|"no"| checkQuiet
    checkQuiet -->|"no"| build
    checkQuiet -->|"yes"| checkEarly
    checkEarly -->|"yes, send now"| build
    checkEarly -->|"no"| hold
    hold -->|"08:00 reached"| checkStart
    build --> send
    send --> checkLate
    checkLate -->|"yes"| flag
    checkLate -->|"no"| done
    flag -->|"sent later"| done
```

## 4. Solution details

**Business rules**

- Each reminder is dispatched individually from its scheduled minute. The hourly batch send is removed. **(Proposed.** *Why: Fixes the root cause (hourly batch) so criteria 1 and 2 can be met.***)**
- Dispatch is paced so that the number of reminders handed to the provider per minute stays within a set limit, and the limit is high enough to clear 1,000 reminders in one hour well inside 15 minutes. **(Proposed.** *Why: Dispatch must keep up with a busy morning; the provider queue was the cause of the delay.***)**
- The reminder text is formatted in the appointment's time zone, never the server's time zone. [M07-T006]
- Weekday and date are taken from the local date after conversion, not from the UTC date. **(Proposed.** *Why: Needed to fix the wrong-day case when UTC and local dates differ (edge case, criterion 4).***)**
- Conversion uses the time zone database rules for the appointment's date, so the offset on a daylight saving change day is correct. **(Proposed.** *Why: Covers the daylight saving edge case.***)**
- The reminder always shows a time zone label next to the time. The phone's current zone is never used. **(Proposed.** *Why: Criterion 5 says the clinic's zone with a label is shown when the phone is elsewhere; the label stops the traveller guessing.***)**
- If the send time passes the appointment start, the reminder is cancelled and not sent on any channel. **(Proposed.** *Why: Criterion 6; a late reminder is worse than none (T-038 'appointment was this morning').***)**
- Reminders due in quiet hours are held until 08:00 local time, unless the appointment starts before 10:00. **(Proposed.** *Why: Criterion 8 and the 2 am complaint; the quiet-hours window is a decision for the PM.***)**
- A push notification follows the same rules as the SMS: it is not sent after the appointment start or after the delay limit. **(Proposed.** *Why: Edge case: a push arrived the next morning while the SMS was on time.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointment record; times are stored in UTC [M07-T006]
- The feature reads appointment.time_zone (clinic zone). Source: Clinic or appointment record **(Proposed.** *Why: Local conversion needs a zone for the appointment.***)**
- The feature reads patient.profile_time_zone. Source: Patient profile **(Proposed.** *Why: Criterion 3 uses the profile zone.***)**
- The feature reads and writes reminder.scheduled_at. Source: Scheduler, set when the appointment is booked or changed **(Proposed.** *Why: Each reminder needs its own send time.***)**
- The feature reads and writes reminder.status. Source: Dispatcher and provider receipts **(Proposed.** *Why: Drives states, report and audit.***)**
- The feature writes reminder.handed_to_provider_at. Source: Dispatcher **(Proposed.** *Why: Needed to check the 5-minute hand-off.***)**
- The feature writes reminder.delivered_at. Source: SMS provider delivery receipt **(Proposed.** *Why: Needed to check the 15-minute delivery target.***)**
- The feature writes reminder.text. Source: Reminder text generator **(Proposed.** *Why: Keeps the exact text sent for support questions.***)**
- The feature writes reminder.delayed_flag. Source: Dispatcher, set at 30 minutes after scheduled time **(Proposed.** *Why: Feeds the front-desk report.***)**

**States and transitions**

- States: Scheduled, Held, Sent (handed to provider), Delivered, Delayed, Cancelled, Failed. **(Proposed.** *Why: States needed to build and test the flow.***)**
- Scheduled moves to Sent when the scheduled time arrives and the provider accepts the message. **(Proposed.** *Why: Transition definition.***)**
- Scheduled moves to Held when the due time is in quiet hours; Held moves to Sent when quiet hours end. **(Proposed.** *Why: Transition definition from criterion 8.***)**
- Scheduled or Held shows as Delayed when the reminder is still unsent 30 minutes after its scheduled time; Delayed is a flag and the reminder can still move to Sent. **(Proposed.** *Why: Transition definition from criterion 7.***)**
- Scheduled, Held or Delayed moves to Cancelled when the appointment start time passes before it is sent. **(Proposed.** *Why: Transition definition from criterion 6.***)**
- Sent moves to Delivered on a provider delivery receipt, and to Failed if the provider reports it undeliverable. **(Proposed.** *Why: Transition definition; provider errors need a visible end state.***)**

**Configuration**

- Admin settings: hand-off window (default 5 minutes), delayed threshold (default 30 minutes), quiet-hours start and end (default end 08:00, start to be confirmed), early-appointment cut-off (default 10:00). **(Proposed.** *Why: Criteria give fixed values; admins may need to tune them.***)**
- Admin setting: dispatch rate limit per minute, default set after the provider's rate limit is known. **(Proposed.** *Why: Needed so pacing can match what the provider accepts.***)**

**Exceptions**

- Patient travels and the phone is in another zone: the reminder still shows the appointment time in the clinic's zone with its label. **(Proposed.** *Why: Edge case: traveller.***)**
- Appointment booked less than an hour before the start: the reminder is sent at once if the start has not passed; if the scheduled time is already past, the PM decides whether to send (see open items). **(Proposed.** *Why: Edge case: reminder window already passed.***)**
- Appointment on a daylight saving change day: the time is converted with the offset in force at the appointment time, and tested for both change days of the year. **(Proposed.** *Why: Edge case: daylight saving.***)**
- A reminder that would go out after the start (for example 11:40 for a 10:00 appointment) is cancelled, not sent. **(Proposed.** *Why: Edge case: 11:40 for a 10:00 appointment, criterion 6.***)**
- If one channel has sent and the other would send after the start or after the next morning, the second is cancelled so the patient gets no conflicting signal. **(Proposed.** *Why: Edge case: conflicting push and SMS.***)**
- Late-evening or early-morning appointment where UTC date and local date differ: the reminder shows the local date and weekday. **(Proposed.** *Why: Edge case: UTC and local dates differ.***)**

**Integrations**

- The SMS provider receives each reminder; today it queues them, and its logs show send delays. [M07-T002, M07-T004]
- Push notifications are a second reminder channel and must follow the same timing rules. [T-027]
- The provider's delivery receipts come back to the product and set the delivered time on each reminder. **(Proposed.** *Why: Needed to measure criterion 2 and show Delivered.***)**

**Permissions and audit**

- Front-desk staff can view the delayed-reminder report. Patients cannot see or change reminder timing. **(Proposed.** *Why: Criterion 7 names front-desk staff as the audience.***)**
- Every state change on a reminder is logged with the time, the old and new state, and the reason (for example 'cancelled: past start'). **(Proposed.** *Why: Front desk said they have no idea why reminders fail (no visibility today).***)**
- Changes to the admin settings are logged with who changed them and when. **(Proposed.** *Why: Admin changes to timing settings affect patient safety.***)**

**Reporting**

- A front-desk report lists reminders still unsent 30 minutes after their scheduled time, with patient, appointment time, scheduled time and state. **(Proposed.** *Why: Criterion 7.***)**
- A summary shows the count of reminders by outcome (delivered, cancelled, failed, delayed) per day. **(Proposed.** *Why: Lets the team see how often the cancel rule fires.***)**

**Non functional**

- The system must handle at least 1,000 reminders scheduled in one hour, with 99% delivered within 15 minutes and each handed to the provider within 5 minutes of schedule. **(Proposed.** *Why: Criteria 1 and 2 give volumes; they are targets, not evidence of current load.***)**
- The dispatcher must run continuously. If it stops, an alert goes to engineering within 5 minutes. **(Proposed.** *Why: Sending on time depends on the dispatcher running.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient has a 10:00 appointment with a reminder scheduled for 08:00, and 500 other reminders are scheduled for the same hour, when the scheduled time of 08:00 arrives, then the patient's reminder is handed to the SMS provider by 08:05
2. Given A busy morning with 1,000 reminders scheduled for the same hour, when that hour's reminders are sent, then at least 99% of them are delivered within 15 minutes of their scheduled time
3. Given A patient whose appointment is stored as 14:30 local time (UTC stored in the database) and whose profile time zone is Asia/Kolkata, when the reminder text is generated, then the reminder shows 2:30 pm
4. Given An appointment on Wednesday 14 May at 10:00 local time, when the reminder is generated, then the reminder shows the weekday Wednesday and the date 14 May
5. Given A patient whose appointment is in Asia/Kolkata and whose phone is currently in a time zone 5 hours behind, when the reminder is generated, then the reminder shows the appointment time in the clinic's time zone with its zone label
6. Given A reminder that could not be sent before the appointment start time, when the send time passes the appointment start, then no reminder is sent to the patient
7. Given A reminder that is still unsent 30 minutes after its scheduled time, when the 30 minute mark passes, then the reminder is listed as delayed on a front-desk staff report
8. Given A reminder scheduled for 02:00 local time, when the reminder is due, then it is held until 08:00 local time, unless the appointment starts before 10:00

## 5. Evals

- **Reminders sent more than 1 hour after scheduled time.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Less than 1% of reminders go out more than an hour after their scheduled time. **(Proposed.** *Why: Aim for almost none late.***)**
- **Reminders delivered within 15 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% delivered within 15 minutes. **(Proposed.** *Why: Taken from criterion 2.***)**
- **Reminders handed to provider within 5 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% handed over within 5 minutes. **(Proposed.** *Why: Taken from criterion 1.***)**
- **Reminders sent after appointment start.** Baseline: No baseline in the evidence. Target: 0 reminders sent after the appointment start. **(Proposed.** *Why: Criterion 6 forbids it.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'. [M08-T018] Target: Fewer than 5 such escalations in the same period length. **(Proposed.** *Why: Aim for a clear drop; the period of the 18 is not stated.***)**
- **Reminders with wrong time, day or zone in the text.** Baseline: No baseline in the evidence. Target: 0 in a weekly sample check. **(Proposed.** *Why: Text format is deterministic and fully testable.***)**
- **No-show rate.** Baseline: No baseline in the evidence. Target: Lower than the baseline once it is measured. **(Proposed.** *Why: Direction only; baseline must be taken from clinic data first.***)**

## 6. Open items and dependencies

**Open items**

- Open: why some patients get no reminder at all is not known. Find out whether it is a send failure or a delay. **(Proposed.** *Why: Cause of 'no reminder at all' cases is unknown; Priya has no idea why.***)**
- Open: which zone is shown when the patient's profile zone differs from the clinic's zone? **(Proposed.** *Why: Story 2 says the patient's zone; criterion 5 says the clinic's zone.***)**
- Open: when do quiet hours start, and is a reminder due in them for an appointment before 10:00 sent at the due time or at another time? **(Proposed.** *Why: Criterion 8 does not say when quiet hours begin or what happens to an early appointment.***)**
- Open: for an appointment booked with the reminder time already past, do we send straight away or send nothing? **(Proposed.** *Why: Edge case: booked less than an hour before.***)**
- Open: why push notifications arrive the next morning is not known, and whether they share the SMS dispatcher. **(Proposed.** *Why: Push delay cause is not in the evidence.***)**
- Open: is the 15-minute measure taken from the provider's delivery receipt or from hand-off? **(Proposed.** *Why: Criterion 2 says 'delivered' but criterion 1 says 'handed to provider'.***)**

**Dependencies**

- The SMS provider logs must be available to measure send times. [M07-T002]
- Each appointment or its clinic must hold a time zone, and each patient profile a time zone. **(Proposed.** *Why: The conversion needs a zone for each appointment.***)**
- The provider's rate limits and delivery-receipt feature must be confirmed. **(Proposed.** *Why: Pacing depends on the provider's limits.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- The front desk keeps a paper notebook as the waitlist and rings the next name when someone cancels. [M04-T034, M04-T036]
- Patients who can't get a slot check the app by hand, every morning or every day at lunch. [M01-T026, M03-T024, T-011]
- One patient checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]

**Challenges**

- Patients are usually too late when someone cancels. [M03-T024]
- The notebook depends on one person phoning the next name, not on the system. [M04-T036]
- For pediatricians there is never a gap and nobody tells patients when one opens. [M03-T022]
- Support got about 35 chats this month from patients asking to join a list. [M08-T034]

**Opportunity**

- Patients say they would take a cancellation if they were told about it. [T-011, M01-T028]
- If patients can join a waitlist in the app, chats to support asking for a list may fall. **(Proposed.** *Why: Inferred from the story assumption; no item says patients would stop asking once the option exists.***)**
- Front-desk staff get a shared waitlist in the system and no longer depend on one person's notebook. **(Proposed.** *Why: Moves the list from one person's notebook into the system.***)**

## 2. Scope boundary

**In scope**

- In scope: a patient joins and leaves a waitlist for a fully booked doctor, with a date window. **(Proposed.** *Why: Core of the accepted stories.***)**
- In scope: a push notification to waiting patients when a slot opens, sent one patient at a time in join order. **(Proposed.** *Why: Core of stories 2 and criteria 3 to 6.***)**
- In scope: a staff view of each doctor's waitlist showing names in join order with join date and time. **(Proposed.** *Why: Story 3 and criterion 8.***)**
- In scope: showing the 'Join waitlist' button only on doctors with no free slots in the next 30 days. **(Proposed.** *Why: Criterion 1 and 2 show the button only for doctors with no free slot in 30 days.***)**

**Out of scope**

- Out of scope: booking a slot for the patient automatically without their confirmation. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: suggesting other doctors or specialities when the chosen doctor is full. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: adding doctor capacity or opening extra slots. **(Proposed.** *Why: Feature out-of-scope list.***)**
- Out of scope: alerts by SMS, WhatsApp or email. Push only for this version. **(Proposed.** *Why: Feature out-of-scope list; the idea names push only.***)**
- Out of scope: importing the existing paper notebook entries into the system. **(Proposed.** *Why: Feature out-of-scope list.***)**

## 3. Solution overview

- A patient who sees a fully booked doctor can join that doctor's waitlist and pick a date window, such as the next 14 days. **(Proposed.** *Why: Plain summary of the accepted feature.***)**
- When a slot opens inside a waiting patient's window, the system sends a push notification naming the doctor and slot time. It goes to the earliest joiner first. **(Proposed.** *Why: Plain summary of the accepted feature.***)**
- If the notified patient doesn't book in time, the offer moves to the next matching patient. Front-desk staff see the same list in a staff view. **(Proposed.** *Why: Plain summary of the accepted feature.***)**

Flow **(Proposed.** *Why: No item describes this process; designed from the accepted criteria.***)**

```mermaid
flowchart TD
    start(["Slot cancelled with a doctor"])
    findMatches["Find Waiting entries whose window contains the slot"]
    anyMatch{"Any matching entries?"}
    leadTime{"Enough time before slot start?"}
    notifyFirst["Push earliest joiner, start 30-minute timer"]
    booked{"Patient books within 30 minutes?"}
    fulfil["Mark entry Fulfilled, stop alerts"]
    moreNames{"Another matching entry left?"}
    nextName["Return first to Waiting, notify next name"]
    doneBooked(["Slot booked"])
    doneNone(["Slot returns to normal booking"])
    start --> findMatches
    findMatches --> anyMatch
    anyMatch -->|"yes"| leadTime
    anyMatch -->|"no"| doneNone
    leadTime -->|"yes"| notifyFirst
    leadTime -->|"no, too late"| doneNone
    notifyFirst --> booked
    booked -->|"yes"| fulfil
    fulfil --> doneBooked
    booked -->|"no, timer ran out"| moreNames
    moreNames -->|"yes"| nextName
    moreNames -->|"no"| doneNone
    nextName --> booked
```

## 4. Solution details

**Business rules**

- A doctor counts as fully booked when they have no free slot in the next 30 days. Only then is 'Join waitlist' shown. **(Proposed.** *Why: Matches criteria 1 and 2.***)**
- A freed slot is offered only to entries for that doctor whose date window contains the slot date. Entries outside the window get no alert. **(Proposed.** *Why: Matches criteria 3 and 4; edge case on windows.***)**
- Matching entries are ordered by join time, earliest first. Only the first is notified at first. **(Proposed.** *Why: Matches criterion 4; first come, first served.***)**
- If the notified patient hasn't booked the slot after 30 minutes, the next matching entry is notified. This repeats down the list. **(Proposed.** *Why: Matches criterion 5.***)**
- The push notification is sent within 2 minutes of the cancellation. **(Proposed.** *Why: Matches criterion 3.***)**
- If two patients book the same freed slot, the first confirmed booking wins. The other patient is told the slot is gone and stays on the waitlist. **(Proposed.** *Why: Edge case: two patients tap book on the same slot.***)**
- A patient can have only one active entry per doctor. A second join attempt is refused and the existing entry is shown. **(Proposed.** *Why: Edge case: duplicate join.***)**
- When a waiting patient books any regular slot with the same doctor, the entry is closed so it stops sending alerts. **(Proposed.** *Why: Edge case: stale entry after a regular booking.***)**
- A slot that starts in less than a minimum lead time is not offered to the waitlist. The lead time is a setting. **(Proposed.** *Why: Edge case: slot opens minutes before start.***)**

**Data**

- The feature reads and writes waitlist_entry.patient_id. Source: Signed-in patient's account **(Proposed.** *Why: Needed to join and to decide who is offered a slot.***)**
- The feature reads and writes waitlist_entry.doctor_id. Source: Doctor page the patient is viewing **(Proposed.** *Why: Entry belongs to one doctor.***)**
- The feature reads and writes waitlist_entry.window_start / window_end. Source: Date window the patient selects when joining **(Proposed.** *Why: Criterion 1 shows the window on the entry.***)**
- The feature reads and writes waitlist_entry.joined_at. Source: System clock when the patient taps 'Join waitlist' **(Proposed.** *Why: Criteria 4 and 8 need join order, date and time.***)**
- The feature reads and writes waitlist_entry.status. Source: System, set by the state transitions **(Proposed.** *Why: Criteria 1 and 6 show statuses.***)**
- The feature reads and writes waitlist_entry.notified_at. Source: System, when the push is sent **(Proposed.** *Why: Needed for the 30-minute offer timer.***)**
- The feature reads and writes waitlist_entry.offered_slot_id. Source: Slot freed by a cancellation **(Proposed.** *Why: Links an offer to its slot.***)**
- The feature reads doctor.free_slot_count_next_30_days. Source: Appointment booking data **(Proposed.** *Why: Needed to decide whether the join button shows.***)**
- The feature reads slot.cancelled_event (doctor, slot date and time). Source: Appointment booking data **(Proposed.** *Why: Trigger for the alert and for the window check.***)**
- The feature reads patient.push_token and push_enabled. Source: Patient's phone and app settings **(Proposed.** *Why: Needed to send the push.***)**

**States and transitions**

- Waiting: the entry is active and no offer is open. It starts here when the patient joins. **(Proposed.** *Why: Criterion 1 shows 'Waiting'.***)**
- Notified: a slot was offered and the 30 minutes are running. Waiting moves to Notified when the patient is first in line for an opened slot. **(Proposed.** *Why: Needed to hold the 30-minute offer in criterion 5.***)**
- Fulfilled: the patient booked the offered slot within 30 minutes. Notified moves to Fulfilled and alerts stop. **(Proposed.** *Why: Criterion 6.***)**
- Notified moves back to Waiting if 30 minutes pass without a booking. The patient keeps their join-time position for later slots. **(Proposed.** *Why: Needed so a missed offer does not end the entry; criterion 5 passes the slot on.***)**
- Removed: the patient taps 'Leave waitlist', or books a regular slot with the same doctor. The entry leaves the list and sends no more alerts. **(Proposed.** *Why: Criterion 7 removes the entry.***)**
- Expired: the date window ends with no booking. Waiting moves to Expired and alerts stop. **(Proposed.** *Why: A window has an end, so entries need to end.***)**

**Configuration**

- Date window choices an admin can set. Default: 'next 14 days'. **(Proposed.** *Why: Story 1 gives 'next two weeks'; criterion 1 gives 14 days. Other choices are not known.***)**
- Offer hold time before the next patient is notified. Default: 30 minutes. **(Proposed.** *Why: Criterion 5 gives 30 minutes; making it a setting lets the PM tune it.***)**
- Minimum lead time before slot start for a slot to be offered. Default to be set by the PM. **(Proposed.** *Why: Edge case on late openings; no number in the evidence.***)**
- Fully booked horizon in days. Default: 30. **(Proposed.** *Why: Criteria 1 and 2 use 30 days.***)**

**Exceptions**

- A cancelled slot outside the patient's date window sends no alert to that patient. **(Proposed.** *Why: Edge case: slot outside window.***)**
- If push is off on the patient's phone, the alert is not seen. The entry shows the offer on the waitlist screen, and the offer still times out after 30 minutes. **(Proposed.** *Why: Edge case: push turned off.***)**
- If a slot is booked by someone else before a notified patient taps book, the patient sees that the slot is taken and stays Waiting. **(Proposed.** *Why: Edge case: simultaneous booking.***)**
- A slot that opens too close to its start time is not offered, and the waitlist is left unchanged. **(Proposed.** *Why: Edge case: late opening.***)**
- If front desk phones someone from the old notebook and books them outside the waitlist, the slot is no longer free. Pending offers for it are withdrawn. **(Proposed.** *Why: Edge case: old paper notebook.***)**
- When a slot is booked by any route, any open offer for it ends and no further patients are notified for that slot. **(Proposed.** *Why: Edge case: slot is taken while an offer is open.***)**

**Integrations**

- The feature reads slot cancellation events from the product's existing appointment booking data. **(Proposed.** *Why: Cancellations come from the existing booking system.***)**
- The feature sends push notifications through the app's push channel. Each push carries the doctor name and slot time. **(Proposed.** *Why: Push is the only channel in scope; no item names a provider.***)**

**Permissions and audit**

- A signed-in patient can join, view and leave only their own waitlist entries. **(Proposed.** *Why: Patients act only on their own data.***)**
- Front-desk staff can view a doctor's waitlist: names, join date and time. **(Proposed.** *Why: Criterion 8 describes a read view for staff.***)**
- Each join, leave, notification sent, status change and booking from an offer is logged with time, patient and doctor. **(Proposed.** *Why: Lets the team trace who was offered what.***)**

**Reporting**

- Staff can see per doctor: number of Waiting entries, offers sent, and entries Fulfilled, Expired and Removed. **(Proposed.** *Why: Needed to judge the feature and the notebook phase-out.***)**
- The team can see time from cancellation to notification and how many offers led to a booking within 30 minutes. **(Proposed.** *Why: Shows whether alerts are quick and whether they lead to bookings.***)**

**Non functional**

- The notification is sent within 2 minutes of the cancellation. **(Proposed.** *Why: Number comes from criterion 3; no evidence item states it.***)**
- Expected volume of waitlist entries per doctor is unknown. The design must handle a long list for one popular doctor without delaying the 2-minute alert. **(Proposed.** *Why: No volume figure exists in the evidence; needed for sizing.***)**
- If the notification job fails, it is retried and the failure is logged, so no offer is silently lost. **(Proposed.** *Why: Offers are time-limited, so a missed run costs a booking.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A signed-in patient views Dr. Rao, who has no free slots in the next 30 days, when The patient taps 'Join waitlist' and selects the date window 'next 14 days', then The patient's waitlist screen shows an entry for Dr. Rao with status 'Waiting' and the 14-day window.
2. Given A signed-in patient views a doctor who has at least one free slot in the next 30 days, when The doctor's page loads, then No 'Join waitlist' button is shown.
3. Given A patient is 'Waiting' for Dr. Rao with a window of the next 14 days, and no one else is on that waitlist, when Another patient cancels a Dr. Rao slot on day 5 of that window, then The waiting patient receives a push notification naming Dr. Rao and the slot time within 2 minutes.
4. Given Patient A joined Dr. Iyer's waitlist at 09:00 and Patient B at 09:30, both with matching windows, when A slot with Dr. Iyer opens, then Only Patient A is notified first.
5. Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.
6. Given A patient has received a notification for an open slot, when The patient books that slot within the 30 minutes, then The waitlist entry's status changes to 'Fulfilled' and it no longer receives alerts.
7. Given A patient has a 'Waiting' entry for Dr. Rao, when The patient taps 'Leave waitlist', then The entry is removed and no further notifications for Dr. Rao are sent to that patient.
8. Given Three patients are 'Waiting' for Dr. Iyer, when Front-desk staff open Dr. Iyer's waitlist in the staff view, then The screen lists all 3 patient names in join order with the join date and time of each.

## 5. Evals

- **Support chats per month asking for a waitlist.** Baseline: About 35 chats this month from patients asking to join a list. [M08-T034] Target: Fewer than 18 such chats a month within 3 months of launch. **(Proposed.** *Why: A halving is a visible drop; the PM may set another figure.***)**
- **Time from cancellation to push notification.** Baseline: No baseline in the evidence. Target: 95% of notifications sent within 2 minutes. **(Proposed.** *Why: Matches criterion 3.***)**
- **Share of offers that end in a booking within 30 minutes.** Baseline: No baseline in the evidence. Target: At least 30% of offers booked within 30 minutes. **(Proposed.** *Why: Shows the alerts help patients get slots; the figure is a starting guess.***)**
- **Doctors whose front desk still uses the paper notebook.** Baseline: No baseline in the evidence. Target: No front desk uses the notebook 3 months after launch. **(Proposed.** *Why: Story 3 aims to replace the notebook.***)**

## 6. Open items and dependencies

**Open items**

- Open: can Patient A still book the slot after 30 minutes, once Patient B has been notified? **(Proposed.** *Why: Criterion 5 says Patient A has not booked, but not whether A can still book after the 30 minutes.***)**
- Open: what is the minimum lead time before slot start for a slot to be offered? **(Proposed.** *Why: Edge case on late openings has no number.***)**
- Open: when push is off, is the in-app offer enough, or does staff get a prompt to phone the patient? **(Proposed.** *Why: Push-off edge case has no agreed answer.***)**
- Open: how and when does the front desk stop using the paper notebook, given its entries are not imported? **(Proposed.** *Why: Evidence shows a notebook in use but no plan to retire it; import is out of scope.***)**
- Open: can staff add a patient to the waitlist by hand, for example from a phone call? **(Proposed.** *Why: Story 3 only says the list is kept in the system.***)**
- Open: does the waitlist apply to physio and other specialities, or only to doctors? **(Proposed.** *Why: T-053 mentions a physio slot; the criteria name only doctors.***)**
- Open: which date windows can a patient choose besides 'next 14 days', and how long can a window be? **(Proposed.** *Why: Criteria give only the 14-day example; the allowed windows are not decided.***)**

**Dependencies**

- A push notification channel in the patient app is needed, since the idea is to push the patient the moment a slot opens. [I05]
- The booking system must emit or expose slot cancellations quickly enough to meet the 2-minute alert. **(Proposed.** *Why: The alert is triggered by a cancellation.***)**
- A staff view in the front-desk tool must exist or be built to show the waitlist. **(Proposed.** *Why: Criterion 8 needs a staff screen.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- The payment page can sit on a spinner after a patient taps Pay, and the patient has no sign whether the payment went through. [T-022]
- Patients who see a stuck spinner press Pay again. [T-022]
- A patient who is charged twice has to ask their bank or support to reverse one charge. [T-022, T-037]

**Challenges**

- A second tap on Pay, or a second payment for the same copay or appointment, results in two charges. [T-022, T-002, T-037]
- The patient's bank tells them to talk to the merchant, and the patient asks when the refund will arrive. [T-037]
- A patient was charged twice for the second time in two months, wants one charge refunded, and wants to know why it keeps happening. [T-049]

**Opportunity**

- If the feature works, one payment gives one charge, and any duplicate that still slips through is refunded and explained to the patient without the patient contacting anyone. **(Proposed.** *Why: Inferred from the tickets: patients now do the chasing and the product does none of it.***)**
- Support receives fewer double-charge tickets and fewer refund-chasing contacts. **(Proposed.** *Why: Support load is a likely benefit but no item gives volumes.***)**

## 2. Scope boundary

**In scope**

- In scope: disabling Pay after submit, a server-side check that allows one open or paid payment per copay on an appointment, and showing the status of an earlier attempt on the payment page. **(Proposed.** *Why: Follows from the stories and criteria.***)**
- In scope: detecting duplicate charges that already exist, including ones made before this fix ships, and refunding the second charge. **(Proposed.** *Why: Edge case says patients charged before the fix still need a refund.***)**
- In scope: a message to the patient when a duplicate refund is started. **(Proposed.** *Why: Story 3 and criterion 6 require telling the patient.***)**

**Out of scope**

- Out of scope: faster refunds after appointment cancellation, double-booking of slots, changing payment providers or adding payment methods, and disputes or chargebacks filed with the bank. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: fixing why the payment page hangs on a spinner. **(Proposed.** *Why: Taken from the feature's out-of-scope list. This feature guards against the hang but does not fix it.***)**

## 3. Solution overview

- The Pay button locks as soon as a payment is submitted, so a second tap does nothing. **(Proposed.** *Why: Summary of the design.***)**
- The server also refuses a new payment when an earlier attempt for the same copay on the same appointment is pending or paid, so taps from a new page load, a second tab or a second device cannot create a second charge. **(Proposed.** *Why: Summary of the design.***)**
- The payment page shows the status of the earlier attempt before it offers Pay. A declined or failed attempt does not block a new one. **(Proposed.** *Why: Summary of the design.***)**
- If two successful charges still exist for one copay, the system refunds the second one without being asked and messages the patient. **(Proposed.** *Why: Summary of the design.***)**

Flow **(Proposed.** *Why: No item describes the process; this is the proposed design.***)**

```mermaid
flowchart TD
    start(["Patient taps Pay"])
    disableBtn["Disable Pay and send request with payment key"]
    checkAttempt{"Earlier attempt pending or paid for this copay?"}
    showStatus["Refuse new charge, show earlier attempt status"]
    createCharge["Create one charge at provider"]
    outcome{"Provider result"}
    showPaid["Show Paid, hide Pay button"]
    checkDup{"Second successful charge for same copay?"}
    startRefund["Start refund of the later charge"]
    notify["Message patient with amount and appointment"]
    enablePay["Show failure, enable Pay again"]
    done(["Done"])
    start --> disableBtn
    disableBtn --> checkAttempt
    checkAttempt -->|"yes"| showStatus
    checkAttempt -->|"no"| createCharge
    showStatus --> done
    createCharge --> outcome
    outcome -->|"paid"| showPaid
    outcome -->|"declined or failed"| enablePay
    outcome -->|"no response, stays pending"| showStatus
    showPaid --> checkDup
    checkDup -->|"no"| done
    checkDup -->|"yes"| startRefund
    startRefund --> notify
    notify --> done
    enablePay --> done
```

## 4. Solution details

**Business rules**

- A payment is identified by appointment plus copay. Two payments for different appointments are never duplicates, even with the same amount on the same day. **(Proposed.** *Why: Defines what counts as a duplicate; needed so separate payments are not blocked.***)**
- Each payment submission carries a payment key tied to the appointment and copay. The server creates at most one charge per key and refuses a new submission while an earlier attempt is pending or paid. **(Proposed.** *Why: Core guard against double charge across tabs, devices and page loads.***)**
- Only a failed or declined attempt releases the copay for a new attempt. A new attempt after a failure may use a different card. **(Proposed.** *Why: Declined cards must not lock the patient out.***)**
- When the provider does not answer in time, the attempt stays pending and the system asks the provider for its final result. The page shows pending, paid or failed from that answer. **(Proposed.** *Why: A timeout gives no answer from the provider, so the system must look up the real result rather than guess.***)**
- A pending attempt that the provider cannot resolve within a set time is flagged for support review. It is not silently treated as failed. **(Proposed.** *Why: Without a rule, a pending attempt that never resolves would block the patient forever.***)**
- When two successful charges exist for one copay, the later charge is the duplicate and is the one refunded. The earlier charge stands. **(Proposed.** *Why: Chooses which charge to reverse; matches criterion 5.***)**
- The refund equals the full amount of the duplicate charge. One duplicate gets one refund, and a repeat run of the detection must not create a second refund. **(Proposed.** *Why: Refunds must be exact and not repeated.***)**

**Data**

- The feature reads payment.appointment_id. Source: Payment page and appointment record **(Proposed.** *Why: Identifies what is being paid, so the one-payment check works.***)**
- The feature reads payment.copay_amount. Source: Appointment record **(Proposed.** *Why: Needed to tell copays apart and to size the refund.***)**
- The feature reads and writes payment.payment_key. Source: Generated by the system when the patient submits payment; sent to the payment provider **(Proposed.** *Why: Server-side guard against repeat charges.***)**
- The feature reads and writes payment.status. Source: Payment provider result, stored by the system **(Proposed.** *Why: Drives button state and the status shown on the page.***)**
- The feature reads and writes payment.provider_charge_id. Source: Payment provider **(Proposed.** *Why: Links the stored attempt to the provider charge for lookups and refunds.***)**
- The feature reads and writes refund.status and refund.started_at. Source: System and payment provider **(Proposed.** *Why: Tracks the duplicate refund through its states and the 1-business-day target.***)**
- The feature writes refund.amount. Source: Amount of the duplicate charge **(Proposed.** *Why: Needed for the message that states the amount and appointment.***)**
- The feature reads patient.contact_details. Source: Patient profile **(Proposed.** *Why: Needed to send the refund message.***)**

**States and transitions**

- Payment attempt states: Submitted, Pending, Paid, Failed. Submitted becomes Pending when the provider accepts the request. **(Proposed.** *Why: Needed to describe the page and attempt lifecycle.***)**
- Pending becomes Paid when the provider confirms the charge, and Pending becomes Failed when the provider declines or reports failure. Paid and Failed are final. **(Proposed.** *Why: Transitions follow the provider result.***)**
- The Pay button is disabled in Submitted and Pending, hidden in Paid, and enabled again in Failed. **(Proposed.** *Why: Defines what the Pay button does in each state.***)**
- Duplicate refund states: Detected, Refund started, Patient notified, Refund failed. Detected becomes Refund started when the refund is created at the provider, Refund started becomes Patient notified when the message is sent, and a rejected refund moves to Refund failed for support follow-up. **(Proposed.** *Why: Refund lifecycle needed for reporting and the 1-business-day target.***)**

**Configuration**

- Admin settings with defaults: refund start deadline 1 business day, patient message deadline 15 minutes, time before an unresolved pending attempt is flagged for review (default 30 minutes), and message channel (default to be confirmed). **(Proposed.** *Why: Admin settings are a PM decision; no item gives them.***)**

**Exceptions**

- If the patient taps Pay again after a hang and the first charge already succeeded, the server refuses the second payment and the page shows Paid. **(Proposed.** *Why: Edge case: charge already went through at the provider while the page hung.***)**
- If the bank sends the patient back to the merchant page and the payment is already recorded, the page shows Paid with no Pay button. If it is not yet recorded, the page shows Pending and checks the provider. **(Proposed.** *Why: Edge case: return from the bank page.***)**
- If the patient pays in two tabs or on two devices, the check runs on the server, so the first submission wins and the second is refused. The page of the second tab shows the status of the first attempt. **(Proposed.** *Why: Edge case: two tabs or two devices.***)**
- A first attempt that was declined does not block the second attempt. **(Proposed.** *Why: Edge case: legitimate retry after a decline.***)**
- Two appointments with the same copay on the same day produce two separate payments, and neither is flagged as a duplicate. **(Proposed.** *Why: Edge case: same copay amount, same day, different appointments.***)**
- Duplicates that exist before release are found by a one-time sweep of past payments and refunded under the same rules and messages as new ones. **(Proposed.** *Why: Edge case: pre-fix duplicates; T-049 shows a repeat sufferer.***)**
- If the provider rejects the refund, the record moves to Refund failed, support is alerted, and the detection does not retry silently forever. **(Proposed.** *Why: The refund can fail at the provider; support must see it.***)**

**Integrations**

- The payment provider is the one external system. The feature sends charge and refund requests with the payment key and reads charge and refund status back from the provider. **(Proposed.** *Why: The evidence does not name the payment provider, so it cannot be named as a fact.***)**
- A messaging service sends the patient the refund message. Channel to be confirmed. **(Proposed.** *Why: Criterion 6 requires a message but the channel is not given.***)**

**Permissions and audit**

- A patient can see the status of their own payment attempts only. **(Proposed.** *Why: Privacy: patients should see only their own payments.***)**
- The system creates duplicate refunds automatically. Support staff can view refunds and review flagged cases; whether support may also start or cancel a refund is open. **(Proposed.** *Why: Refunds are automatic by requirement, so the system acts without a person.***)**
- Log every payment attempt, refused second submission, detected duplicate, refund request, refund result and patient message, each with time, appointment and payment key. **(Proposed.** *Why: Audit trail for money movement and for answering patients like the one in T-049 who ask why.***)**

**Reporting**

- A report shows daily counts of payment attempts, refused second submissions, duplicates detected, refunds started and refunds not started within the deadline. **(Proposed.** *Why: Team needs to see whether the fix works.***)**
- Support can look up all attempts, charges and refunds for one appointment in one view. **(Proposed.** *Why: Lets support answer repeat-charge questions.***)**

**Non functional**

- The Pay button must lock on the tap itself, before the network call returns. The status check on page load should return in under 2 seconds. **(Proposed.** *Why: No item gives volume or speed; these are targets to confirm.***)**
- Duplicate detection runs automatically at least hourly and on each new successful charge. It must not create a refund twice if it runs twice. **(Proposed.** *Why: Duplicate detection must not depend on a person remembering to run it.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient on the payment page for a $30 copay on appointment A-100, when the patient taps Pay twice within 2 seconds, then exactly one charge of $30 is created for A-100
2. Given A patient who tapped Pay once and the page has shown a spinner for 10 seconds, when the patient looks at the Pay button, then the Pay button is disabled
3. Given A patient whose first payment attempt for appointment A-100 is still pending, when the patient submits a second payment for A-100 from a new page load, then the system rejects the second payment and creates no new charge
4. Given A payment request that timed out after 30 seconds with no response from the payment provider, when the patient reopens the payment page for the same appointment, then the page shows the status of the earlier attempt (pending, paid or failed) before offering Pay
5. Given Two successful charges exist for the same copay on appointment A-100, when the duplicate is detected, then a refund of the second charge is started within 1 business day without the patient asking
6. Given A duplicate charge refund has been started for a patient, when the refund is created, then the patient receives a message within 15 minutes stating the refunded amount and the appointment it relates to
7. Given A patient whose bank returns them to the merchant page after authorising a $30 payment, when the patient lands on the page and the payment is already recorded, then the page shows the payment as paid and offers no Pay button
8. Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

## 5. Evals

- **Duplicate charges created per 1,000 payments.** Baseline: No baseline in the evidence. Target: 0 new duplicate charges per 1,000 payments **(Proposed.** *Why: The feature aims to stop new duplicates.***)**
- **Duplicates with a refund started within 1 business day of detection.** Baseline: No baseline in the evidence. Target: 100% of detected duplicates **(Proposed.** *Why: Matches the acceptance criterion.***)**
- **Refund messages sent within 15 minutes of refund creation.** Baseline: No baseline in the evidence. Target: 100% of refunds **(Proposed.** *Why: Matches the acceptance criterion.***)**
- **Support tickets reporting a double charge.** Baseline: Four tickets in the evidence set report a double charge; no item gives a time period or a full count. [T-022, T-002, T-037, T-049] Target: Near zero new double-charge tickets per month, to be confirmed once a monthly baseline exists **(Proposed.** *Why: Aim is that patients no longer need to write in.***)**

## 6. Open items and dependencies

**Open items**

- Open: what is the current number of duplicate charges and how are they refunded today? No item gives a rate. **(Proposed.** *Why: No item says how duplicates are handled or counted today.***)**
- Open: how far back should the pre-release sweep look, and who approves the refunds it finds? **(Proposed.** *Why: Backfill scope and size are unknown.***)**
- Open: is the refund message sent by SMS, email or in the app, and what does the text say? **(Proposed.** *Why: Criterion 6 needs a channel.***)**
- Open: does a status on the payment page answer the patient who asks why this keeps happening, or is an explanation also needed in the refund message? **(Proposed.** *Why: T-049 asks why this keeps happening, and story 4 assumes a status view answers it.***)**
- Open: how long may an attempt stay pending before support reviews it, and what does the patient see meanwhile? **(Proposed.** *Why: Rule needed to avoid a permanent block.***)**
- Open: if three or more charges exist for one copay, are all but the first refunded? **(Proposed.** *Why: Edge: more than two charges.***)**
- Open: who follows up when a duplicate refund fails at the provider? **(Proposed.** *Why: Money movement must be reconcilable.***)**

**Dependencies**

- The payment provider must support a way to prevent repeat charges for one key, to look up the result of a charge, and to refund a single charge. **(Proposed.** *Why: The guard depends on what the provider supports.***)**
- The product must store every payment attempt with appointment, copay, status and provider charge ID. **(Proposed.** *Why: The server check needs a stored record of every attempt.***)**
- A way to reach the patient (contact details and a sending channel) must exist. **(Proposed.** *Why: Needed for the patient message.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- At each visit, front-desk staff ask for the insurance card and photocopy it. [D10-P009]
- Staff type the policy number and group from the card into the billing screen. [D10-P009]

**Challenges**

- The app cannot save or send insurance details, so the typing is repeated at every visit. [D10-P009]
- Retyping the same two values at every visit may cause typing errors. No cited item measures this. **(Proposed.** *Why: The problem statement names typing errors, but the cited SOP step does not show them; a PM should confirm.***)**

**Opportunity**

- Staff type the policy number and group once per patient, and again only when the details change. **(Proposed.** *Why: Direct consequence of saving once and pre-filling.***)**

## 2. Scope boundary

**In scope**

- In scope: save one policy number and one group on the patient record. **(Proposed.** *Why: Follows from stories 1 and 2.***)**
- In scope: pre-fill the policy number and group fields on the billing screen from the saved details. **(Proposed.** *Why: Follows from story 2 and criteria 2 to 5.***)**
- In scope: edit saved details on the patient record, and overwrite the pre-filled values for a single visit. **(Proposed.** *Why: Follows from criteria 4 and 7.***)**
- In scope: a check that the policy number is not blank when saving. **(Proposed.** *Why: Follows from criterion 6.***)**

**Out of scope**

- Out of scope: scanning or OCR of the card, and storing an image of the card in place of the photocopy. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: checking with the insurer that the policy is active or what it covers. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: patients entering or uploading their own details, and sending details to systems outside the billing screen. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope for this release: a second (secondary) policy per patient. **(Proposed.** *Why: Edge case: primary and secondary policy; the feature has only one set of fields.***)**

## 3. Solution overview

- Front desk saves a patient's policy number and group once on the patient record. **(Proposed.** *Why: Summarises the approved stories.***)**
- When billing opens for that patient, the app pre-fills both fields from the saved details, and staff can overwrite them for the visit. **(Proposed.** *Why: Summarises the approved stories.***)**

Flow **(Proposed.** *Why: No cited item describes the new process; this follows the criteria.***)**

```mermaid
flowchart TD
    startBilling(["Front desk opens billing screen"])
    hasSaved{"Patient has saved insurance?"}
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty editable fields"]
    cardDiffers{"Card differs from pre-filled values?"}
    overwrite["Staff overwrite values for this visit"]
    completeBilling["Complete billing, store values on billing record"]
    saveDetails["Optionally save details on patient record"]
    done(["Billing done"])
    startBilling --> hasSaved
    hasSaved -->|"yes"| prefill
    hasSaved -->|"no"| emptyFields
    prefill --> cardDiffers
    cardDiffers -->|"yes"| overwrite
    cardDiffers -->|"no"| completeBilling
    emptyFields -->|"staff type values"| overwrite
    overwrite --> completeBilling
    completeBilling --> saveDetails
    saveDetails --> done
```

## 4. Solution details

**Business rules**

- Saving requires a policy number. A blank policy number shows an error naming the field and saves nothing. **(Proposed.** *Why: Criterion 6 requires an error on a blank policy number.***)**
- Overwriting a pre-filled value on the billing screen changes that visit's billing record only. It does not change the saved details. **(Proposed.** *Why: Criterion 7 says only the billing record stores the overwrite; no criterion changes the saved details from billing.***)**
- Saved details are changed only by an explicit save on the patient record. The next billing screen uses the latest saved values. **(Proposed.** *Why: Criterion 4: the next billing screen shows the new value.***)**
- With no saved details, the billing fields are empty and editable, and billing can be completed by typing. **(Proposed.** *Why: Criterion 5: empty fields accept typed input; staff must still be able to bill without saved details.***)**
- Policy number and group accept letters, digits, spaces and dashes. The app saves them exactly as typed, with no stripping except leading and trailing spaces. **(Proposed.** *Why: Edge case about letters, spaces and dashes; criterion 1 uses a dash in the group.***)**
- Maximum length is 30 characters per field. **(Proposed.** *Why: Needed so a tester knows the limit.***)**

**Data**

- The feature reads and writes patient.insurance_policy_number. Source: Typed by front desk on the patient record; read by the billing screen **(Proposed.** *Why: Core saved field from criterion 1.***)**
- The feature reads and writes patient.insurance_group. Source: Typed by front desk on the patient record; read by the billing screen **(Proposed.** *Why: Core saved field from criterion 1.***)**
- The feature writes billing_record.policy_number. Source: Billing screen, pre-filled from the patient record or typed by front desk **(Proposed.** *Why: Criterion 7: the visit stores its own value.***)**
- The feature writes billing_record.group. Source: Billing screen, pre-filled from the patient record or overwritten by front desk **(Proposed.** *Why: Criterion 7: the visit stores its own value.***)**
- The feature writes insurance_change_log entry (user, time, old value, new value). Source: Created by the app on each save **(Proposed.** *Why: Supports the audit line.***)**

**States and transitions**

- A patient has one of two states: no saved insurance, or saved insurance. **(Proposed.** *Why: Needed to build the save and pre-fill.***)**
- No saved insurance moves to saved insurance when front desk saves a valid policy number and group. **(Proposed.** *Why: Criterion 1.***)**
- Saved insurance stays saved when front desk edits and saves new values. The new values replace the old. **(Proposed.** *Why: Criterion 4.***)**
- A failed save, such as a blank policy number, leaves the state unchanged. **(Proposed.** *Why: Criterion 6.***)**

**Configuration**

- No admin setting is needed in this release. Pre-fill is always on when saved details exist. **(Proposed.** *Why: No setting is required by the criteria; stating this avoids guessing.***)**

**Exceptions**

- Saved details are out of date when the patient shows a different card. Staff overwrite the billing fields for the visit and update the saved details on the patient record. The app does not detect this. **(Proposed.** *Why: Edge case: insurer changed between visits.***)**
- A patient with a primary and a secondary policy can save only one set. Staff type the other by hand until a decision is made. **(Proposed.** *Why: Edge case: two policies, one set of fields.***)**
- Two patients on one family policy each hold their own copy of the same number and group. Changing one patient's details does not change the other's. **(Proposed.** *Why: Edge case: family policy.***)**
- A patient with no card on the day has nothing saved. Billing opens with empty fields, as in criterion 5. **(Proposed.** *Why: Edge case: no card.***)**
- If saved details change while another user has the billing screen open, that screen keeps the values it loaded. The next billing screen shows the new values. **(Proposed.** *Why: Edge case: concurrent edit.***)**

**Integrations**

- No other system is involved. The feature reads and writes only data the app already holds. **(Proposed.** *Why: Out-of-scope list rules out external systems.***)**

**Permissions and audit**

- Front-desk users may save, edit and view insurance details and use them on the billing screen. **(Proposed.** *Why: Roles are not given in the evidence beyond front desk.***)**
- Each save logs who changed it, when, and the old and new values. **(Proposed.** *Why: Insurance details are personal data; changes need a trail.***)**

**Reporting**

- Report the number of patients with saved insurance, and the share of billing screens opened with pre-filled values. **(Proposed.** *Why: Lets the team see whether the feature is used.***)**
- Report the share of pre-filled billing screens where staff overwrote the policy number or group. **(Proposed.** *Why: Lets the team see how often pre-fill is wrong.***)**

**Non functional**

- The billing screen shows pre-filled values within 1 second of opening. **(Proposed.** *Why: Pre-fill must not slow billing; no figure exists in the evidence.***)**
- Saved insurance details are stored and shown only to signed-in staff, like other patient data. **(Proposed.** *Why: Policy numbers identify patients' insurance.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Share of billing screens opened with pre-filled insurance for patients who have saved details.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed.** *Why: Pre-fill should work for nearly every patient with saved details.***)**
- **Share of returning patients with saved insurance details.** Baseline: No baseline in the evidence. Target: At least 80% within 3 months of release **(Proposed.** *Why: Shows staff are using the save step.***)**
- **Share of pre-filled billing screens where staff overwrite the policy number.** Baseline: No baseline in the evidence. Target: Below 10% **(Proposed.** *Why: A low rate means saved details stay current.***)**

## 6. Open items and dependencies

**Open items**

- Open: is the group required when saving? The criteria require only the policy number. **(Proposed.** *Why: Criterion 6 names only the policy number.***)**
- Open: how should a secondary policy be handled? Options are a second set of fields later, or staff keep typing it. **(Proposed.** *Why: Edge case with no answer in the criteria.***)**
- Open: does staff still photocopy the card after this release? **(Proposed.** *Why: The SOP says staff photocopy the card; no item says whether that continues.***)**
- Open: how many typing errors occur today? No item gives a figure. **(Proposed.** *Why: Story 2 assumes it; the cited SOP does not show errors.***)**

**Dependencies**

- The app needs a patient record and a billing screen with policy number and group fields. **(Proposed.** *Why: Needed to attach the saved details.***)**
