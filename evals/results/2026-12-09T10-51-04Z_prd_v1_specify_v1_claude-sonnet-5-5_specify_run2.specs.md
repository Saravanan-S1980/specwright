# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T004, D09-P002]
- A parent booking for a child or an elderly relative types that person's name into a notes box. The booking itself records only the account holder. [D09-P002, M03-T006]
- The front-desk procedure for a child's booking is to check that the patient name matches the person present and to correct the record before the doctor opens the chart. [D10-P010]

**Challenges**

- The front desk catches the parent-instead-of-child mismatch about half the time. [M04-T020]
- When the mismatch is missed, the wrong chart is opened. Two near-misses involving allergies have been logged. [M04-T022, D09-P003]
- Both chart mix-ups that reached the clinic's complaints desk were parent bookings where the patient's name was only in a notes field. [M08-T031]
- One parent says the wrong chart is opened maybe every third visit, and once the doctor started to prescribe for her instead of her child. [M03-T010]
- In one case a parent and the receptionist lost 20 minutes sorting out whose records had been pulled up. [T-040]
- Couples who share a phone share one login, so each can see the other's appointments and records. [D09-P004, T-050]
- Separate accounts are not a workaround: the children have no phone numbers and the mother-in-law does not use a phone. [M03-T014]
- The app asks for the account holder's date of birth and gives no way to add children or a parent as separate people. [T-008]

**Opportunity**

- Users want one login with a list of people under it, each with their own profile, records and reminders, and a way to pick who the visit is for. [M03-T016, D09-P005]
- If the booking carries the patient's profile, the front desk no longer has to catch mismatches by hand and wrong-chart openings should fall. **(Proposed.** *Why: Follows from the booking carrying the patient's identity instead of a free-text note.***)**

## 2. Scope boundary

**In scope**

- In scope: add a family member as a separate profile (name and date of birth, no phone number needed) under one login. **(Proposed.** *Why: Core of the accepted stories and criteria.***)**
- In scope: a required 'Who is this visit for?' selector on every new booking. **(Proposed.** *Why: Criteria 1 and 7.***)**
- In scope: the booking carries the patient's profile, and the clinic system shows the patient name and the account holder separately and opens the patient's chart. **(Proposed.** *Why: Criteria 3 and 4.***)**
- In scope: appointments, records and reminders are shown per selected profile, and a dependent's reminder names the dependent. **(Proposed.** *Why: Criteria 5 and 6, and the reminders edge case.***)**
- In scope: existing accounts get one profile for the account holder, and old bookings stay visible under it unchanged. **(Proposed.** *Why: Criterion 8.***)**

**Out of scope**

- Out of scope: automatically migrating or guessing patient names from old notes-box text into profiles. **(Proposed.** *Why: Listed as out of scope in the approved feature; guessing names risks a new wrong-chart error.***)**
- Out of scope: legal consent or proxy-access rules for adult dependents, or for children at a given age. **(Proposed.** *Why: Listed as out of scope in the approved feature.***)**
- Out of scope: a separate login or phone number for each dependent. **(Proposed.** *Why: Listed as out of scope in the approved feature.***)**
- Out of scope: changes to the clinic's chart system beyond showing the booked patient's name. **(Proposed.** *Why: Listed as out of scope in the approved feature.***)**
- Out of scope: billing or insurance changes for family members. **(Proposed.** *Why: Listed as out of scope in the approved feature.***)**

## 3. Solution overview

- An account holder keeps a list of profiles under one login: herself and any family members she adds. **(Proposed.** *Why: Summarises the accepted feature.***)**
- Every booking must name the profile it is for, and the booking stores that profile separately from the account holder. **(Proposed.** *Why: Summarises the accepted feature.***)**
- The clinic system shows the patient's name and the account holder's name as separate fields and opens the patient's chart. **(Proposed.** *Why: Summarises the accepted feature.***)**
- Appointments, records and reminders are shown only for the profile that is selected. **(Proposed.** *Why: Summarises the accepted feature.***)**

Flow **(Proposed.** *Why: No cited item describes the new booking flow; it follows the accepted criteria.***)**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    showSelector["Show 'Who is this visit for?' selector"]
    needNew{"Is the person already a profile?"}
    addMember["Add family member with name and date of birth"]
    selectProfile["Account holder picks a profile"]
    submit["Account holder submits the booking"]
    hasProfile{"Is a profile selected?"}
    showError["Show 'Select who the visit is for'"]
    saveBooking["Save booking with patient profile and account holder"]
    staffOpen["Front desk opens booking: patient and holder shown apart"]
    openChart["Open the patient's chart"]
    finish(["Visit proceeds on the right chart"])
    start --> showSelector
    showSelector --> needNew
    needNew -->|"no"| addMember
    addMember -->|"profile created"| showSelector
    needNew -->|"yes"| selectProfile
    selectProfile --> submit
    submit --> hasProfile
    hasProfile -->|"no"| showError
    showError -->|"blocked"| showSelector
    hasProfile -->|"yes"| saveBooking
    saveBooking --> staffOpen
    staffOpen --> openChart
    openChart --> finish
```

## 4. Solution details

**Business rules**

- A booking cannot be submitted without a selected profile. The error text is 'Select who the visit is for'. There is no default profile. **(Proposed.** *Why: Removes the free-text path that caused the mix-ups; matches criteria 1 and 7.***)**
- Each booking stores two separate values: the patient profile and the account holder. **(Proposed.** *Why: Needed so staff can show patient and account holder separately (criterion 3).***)**
- A dependent profile needs only a name and a date of birth. A phone number is not asked for. **(Proposed.** *Why: Dependents have no phone (story 2 assumption).***)**
- Appointment lists and records views filter strictly by the selected profile. Another profile's data is never shown in them. **(Proposed.** *Why: Criteria 5 and 6 and story 4.***)**
- The staff screen shows the patient's date of birth next to the name, so two profiles with the same name can be told apart. **(Proposed.** *Why: Edge case: two children with the same name and birth month.***)**
- A reminder for a dependent's visit goes to the account holder's phone and names the dependent. **(Proposed.** *Why: Edge case on reminders.***)**
- Old bookings are not reassigned to new profiles. They stay under the account holder's own profile. **(Proposed.** *Why: Criterion 8 and the out-of-scope rule on guessing names.***)**

**Data**

- The feature reads and writes profile.full_name. Source: Entered by the account holder on 'Add family member'; the account holder's own name comes from the existing account [T-008, D09-P005]
- The feature reads and writes profile.date_of_birth. Source: Entered by the account holder on 'Add family member'; the account holder's own date of birth comes from the existing account [T-008, M03-T006]
- The feature reads profile.phone_number. Source: Not collected for dependents; only the account holder's login phone number exists [M03-T014]
- The feature reads and writes profile.type and profile.status. Source: Set by the system: own or dependent, and Active or Archived **(Proposed.** *Why: Needed to split profiles and tell the account holder's own profile from dependents.***)**
- The feature writes booking.patient_profile_id. Source: 'Who is this visit for?' selector on the booking screen **(Proposed.** *Why: Booking must carry the patient separately from the account holder.***)**
- The feature reads booking.account_holder_id. Source: The logged-in account **(Proposed.** *Why: Staff screen shows the account holder separately.***)**
- The feature reads booking.notes. Source: Free-text notes box; old bookings hold the patient's name here and it is not migrated [D09-P002, M08-T031]
- The feature reads patient chart reference. Source: Clinic system, found from the booking's patient name and date of birth **(Proposed.** *Why: Chart linking is needed for criterion 4.***)**

**States and transitions**

- A profile is 'Active' once created. The account holder's own profile exists from the first login and cannot be removed. **(Proposed.** *Why: Simple state model so the team can build and test it.***)**
- A dependent profile moves from Active to Archived when the account holder removes it. An Archived profile is hidden from the selector but its past bookings stay on record. **(Proposed.** *Why: Avoids deleting profiles that bookings and charts point to.***)**
- An Archived profile moves back to Active if the account holder restores it. **(Proposed.** *Why: Lets a mistaken removal be undone.***)**
- A booking is created only when a profile is selected, and it keeps that profile for its life. Changing the patient means cancelling and rebooking. **(Proposed.** *Why: Booking only exists once a patient is chosen.***)**

**Configuration**

- Maximum profiles per login is a setting. Default is 10. **(Proposed.** *Why: A cap is needed for the selector and testing; the number is a guess for the PM to set.***)**
- Whether the staff screen shows the patient's date of birth next to the name is a setting. Default is on. **(Proposed.** *Why: Lets the clinic adjust staff-screen disambiguation.***)**

**Exceptions**

- Two profiles under one login with the same name: the app allows it, and the selector and staff screen show the date of birth to separate them. If the date of birth is also the same, the app asks the account holder to confirm before saving. **(Proposed.** *Why: Edge case: two children with same name and birth month.***)**
- An adult dependent with no phone cannot confirm her own profile. The account holder creates and manages it, and no confirmation step is required. **(Proposed.** *Why: Edge case: adult dependent with no phone.***)**
- An old booking with the patient's name only in the notes box still opens the account holder's chart. Front desk keeps the existing check against the person present for these bookings. **(Proposed.** *Why: Edge case: old bookings with name only in notes.***)**
- A couple on one shared login keeps one profile and its mixed records after release. No automatic splitting is done. **(Proposed.** *Why: Edge case: couples with mixed records on one login; criterion 8 says no change on release.***)**
- A dependent who turns 18 or gets a phone stays a profile under the account holder in this release. Moving to their own login is not supported. **(Proposed.** *Why: Edge case: child turns 18 or dependent wants own login; separate logins are out of scope.***)**
- If creating a profile fails, the app shows an error and keeps the entered name and date of birth so the user can retry. **(Proposed.** *Why: Add-profile failure must not lose what the user typed.***)**

**Integrations**

- The app sends the clinic system the patient's name and date of birth and the account holder's name for each booking. The clinic system shows them as separate fields and opens the patient's chart. **(Proposed.** *Why: Criteria 3 and 4 need the clinic system to receive the patient.***)**
- The reminder service gets the patient's name along with the account holder's phone number. **(Proposed.** *Why: Reminders must name the dependent.***)**

**Permissions and audit**

- Only the logged-in account holder can add, edit, archive or restore profiles under her login. **(Proposed.** *Why: Privacy of each person's data; couples case.***)**
- Front-desk staff can see the booked patient's name, date of birth and the account holder's name. They cannot change profiles. **(Proposed.** *Why: Front desk needs the patient and holder but not to edit profiles.***)**
- The system logs each profile created, edited, archived or restored, and each booking with its patient profile, account holder, user and time. **(Proposed.** *Why: Gives a trail when a chart mix-up is investigated.***)**

**Reporting**

- A report shows bookings per week split by 'for account holder' and 'for a dependent'. **(Proposed.** *Why: Lets the team see whether the problem is shrinking.***)**
- The front desk's near-miss log records wrong-chart cases with a flag for whether the booking carried a profile. **(Proposed.** *Why: Tracks the harm the feature is meant to stop.***)**
- A report counts new bookings that still have text in the notes box naming a different person from the profile. **(Proposed.** *Why: Shows how many old-style bookings remain.***)**

**Non functional**

- A newly added profile appears in the list within 5 seconds. **(Proposed.** *Why: Matches the accepted criterion 2.***)**
- The profile selector loads with the booking screen and adds no extra screen step beyond the selection itself. **(Proposed.** *Why: Profile selection is on the booking path; no volume is given in the evidence.***)**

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

- **Wrong-chart near-misses involving allergies.** Baseline: Two near-misses involving allergies have been logged. [M04-T022, D09-P003] Target: Zero wrong-chart near-misses caused by a family booking in the first quarter after release. **(Proposed.** *Why: The harm the feature exists to remove.***)**
- **Family-member visits where the wrong chart is opened.** Baseline: One parent says it happens maybe every third visit (a single user's estimate, not a measured rate). [M03-T010] Target: Under 1% of bookings made for a dependent profile open the wrong chart. **(Proposed.** *Why: A measurable rate once bookings carry a profile.***)**
- **Share of new family bookings that carry a dependent profile instead of a name in the notes box.** Baseline: No baseline in the evidence. Target: At least 90% of bookings for another person use a dependent profile within 3 months of release. **(Proposed.** *Why: Shows adoption of the profile path.***)**
- **Time for a new profile to appear in the list.** Baseline: No baseline in the evidence. Target: 95% of new profiles appear within 5 seconds. **(Proposed.** *Why: Matches the accepted criterion 2.***)**

## 6. Open items and dependencies

**Open items**

- Open: how a couple sharing one phone keeps their profiles private from each other. Criteria 5 and 6 only filter by the selected profile, so either partner can switch to the other's profile. Is a PIN or lock per profile needed? **(Proposed.** *Why: Story 4 says partners should not see each other's data, but one shared login cannot stop that by profile filtering alone.***)**
- Open: who splits the records of couples who already share a login, and how? Support, the clinic or the users themselves? **(Proposed.** *Why: Edge case with no stated process.***)**
- Open: when a dependent turns 18 or gets a phone, what is the path to their own login, and in which release? **(Proposed.** *Why: Edge case; separate logins are out of scope.***)**
- Open: when a new profile is created, does the clinic system create a new chart or match an existing one? Who decides a match? **(Proposed.** *Why: The clinic system may need a new chart or a match to an existing one.***)**
- Open: does legal need to review proxy access for adult dependents before release, even though the rules are out of this scope? **(Proposed.** *Why: Legal rules are out of scope but may block launch.***)**
- Open: confirm the profile cap per login (draft default is 10) and whether the cap differs by clinic. **(Proposed.** *Why: Number is a guess; no evidence gives a limit.***)**
- Open: should front desk see a warning on old bookings whose notes box names another person, since they still open the account holder's chart? **(Proposed.** *Why: Old bookings stay on the account holder's chart.***)**

**Dependencies**

- The clinic system can receive a patient name, a date of birth and an account holder as separate booking fields and open the chart for the patient. **(Proposed.** *Why: Criteria 3 and 4 require the clinic system to display and use the patient fields.***)**
- The reminder service can include a profile name in the message text. **(Proposed.** *Why: Needed for the reminders edge case.***)**
- The front-desk procedure is updated to say when the patient-name check is still needed (old bookings only). **(Proposed.** *Why: Front desk work changes once bookings carry a profile.***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- Reminders are sent in one big batch at the top of the hour, and the SMS provider queues them. [M07-T004]
- Appointment times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]
- Patients get reminders by SMS, and some also get a push notification. [M01-T010, T-027]

**Challenges**

- About one in five reminders goes out more than an hour after its scheduled time, based on the SMS provider logs. [M07-T002]
- On busy mornings the tail of the batch queue can take two hours, so a 10am appointment might get its reminder at 11:40. [M07-T004, M07-T005]
- Patients have received reminders after the appointment started or the next day, and some missed the appointment, including a vaccination slot with a three-week wait for the next one. [M01-T010, M02-T018, M03-T020, T-015]
- Some reminders show the wrong time or the wrong day, for example a reminder that said Thursday for a Wednesday appointment. [T-009, T-047, M07-T006]
- A patient who travels for work gets reminders about 5 hours off, with no setting changed. [T-038]
- A reminder arrived at 2 am and woke a household. [T-023]
- Front-desk staff hear that patients got reminders late or not at all, count the no-shows as lost money, and cannot see why. [M04-T030, M04-T032]
- Patients have stopped trusting the reminders and use their own calendar or diary instead. [M01-T012, M02-T020]
- Support logged 18 escalations, about half about late reminders and half about wrong times. [M08-T018]

**Opportunity**

- If reminders arrive before the appointment with the right time and day, fewer patients miss appointments and fewer tickets reach support. **(Proposed.** *Why: Inferred: on-time, correct reminders are the point of the feature.***)**
- Front-desk staff get a view of delayed reminders instead of only seeing the empty chair. **(Proposed.** *Why: Gives staff the missing view into why patients say they were not reminded.***)**

## 2. Scope boundary

**In scope**

- In scope: replacing the single hourly batch with sending that meets the 5-minute and 15-minute targets. **(Proposed.** *Why: Follows from stories 1 and 4 and criteria 1 and 2.***)**
- In scope: generating the reminder's time, weekday and date from the stored UTC time in the correct time zone. **(Proposed.** *Why: Follows from story 2 and criteria 3 to 5.***)**
- In scope: suppressing reminders that would arrive after the start time, holding early-hour reminders, and listing delayed reminders for staff. **(Proposed.** *Why: Follows from criteria 6 to 8.***)**
- In scope: applying the same send-or-suppress rule and the same text to push notifications as to SMS. **(Proposed.** *Why: The edge case lists the push and SMS conflict, so the push channel needs a rule, not a redesign.***)**

**Out of scope**

- Out of scope: changing the SMS provider. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: calendar sync or adding appointments to a patient's own calendar. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: other ways to reduce no-shows, such as waitlists or overbooking. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: letting patients choose reminder channels or times. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: automatic rebooking of missed appointments. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**

## 3. Solution overview

- The feature sends each reminder at its scheduled time instead of in an hourly batch, and hands it to the SMS provider within 5 minutes. **(Proposed.** *Why: Summary of the feature for the team.***)**
- The reminder text converts the stored UTC time to a named time zone, and shows the time, weekday and date from that conversion. **(Proposed.** *Why: Summary of the feature for the team.***)**
- A reminder that cannot go out before the appointment starts is not sent. One still unsent 30 minutes after its scheduled time appears on a staff report. **(Proposed.** *Why: Summary of the feature for the team.***)**

Flow **(Proposed.** *Why: No cited item describes the target process; this is the logic derived from the acceptance criteria.***)**

```mermaid
flowchart TD
    start(["Reminder reaches its scheduled time"])
    checkStarted{"Has appointment already started?"}
    checkHold{"Due in early-hour window, appointment 10:00 or later?"}
    hold["Hold until 08:00 local time"]
    convert["Convert UTC to zone, build time, weekday, date"]
    send["Hand to SMS provider (and push)"]
    checkDelay{"Unsent 30 minutes after scheduled time?"}
    flag["Flag as delayed on staff report"]
    notSent["Mark Not sent, send nothing"]
    done(["Reminder sent"])
    stop(["No reminder sent"])
    start --> checkStarted
    checkStarted -->|"yes"| notSent
    checkStarted -->|"no"| checkHold
    checkHold -->|"yes"| hold
    checkHold -->|"no"| convert
    hold -->|"08:00 reached"| convert
    convert --> checkDelay
    checkDelay -->|"yes"| flag
    checkDelay -->|"no"| send
    flag -->|"retry"| checkStarted
    send --> done
    notSent --> stop
```

## 4. Solution details

**Business rules**

- Each reminder is queued for its own scheduled time. Reminders that share a scheduled hour are released at that time and not held for a batch. **(Proposed.** *Why: Makes criteria 1 and 2 buildable: no single hourly batch.***)**
- Handoff time is when the SMS provider accepts the message. Delivery time is when the provider reports delivery. **(Proposed.** *Why: Restates how criteria 1 and 2 are measured, so testers use the same points.***)**
- The time, weekday and date are all taken from the converted local time, never from the UTC date. **(Proposed.** *Why: Needed to apply criteria 3 and 4 and avoid wrong-day text when UTC and local dates differ.***)**
- The reminder shows the appointment time in the clinic's time zone with its zone label, regardless of where the phone is. **(Proposed.** *Why: Criteria 3 and 5 name two different zones; the rule below follows criterion 5 for travellers and is flagged as an open item.***)**
- Before every send, the system checks that the current time is before the appointment start. If not, the reminder is marked not sent and nothing goes out. **(Proposed.** *Why: Follows criterion 6.***)**
- A reminder due in the early-hour window is held until 08:00 local time, unless the appointment starts before 10:00. **(Proposed.** *Why: Follows criterion 8 and the 2 am complaint.***)**
- A reminder still unsent 30 minutes after its scheduled time is flagged as delayed. It is still sent if the appointment has not started. **(Proposed.** *Why: Follows criterion 7.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointment record; stored in UTC [M07-T006]
- The feature reads patient.time_zone. Source: Patient profile **(Proposed.** *Why: Criterion 3 converts using the profile time zone.***)**
- The feature reads clinic.time_zone. Source: Clinic settings **(Proposed.** *Why: Criterion 5 shows the clinic's zone with its label.***)**
- The feature reads and writes reminder.scheduled_at. Source: Reminder scheduler, derived from the appointment **(Proposed.** *Why: Needed to time handoff against criterion 1.***)**
- The feature writes reminder.handed_off_at. Source: SMS provider acceptance **(Proposed.** *Why: Needed to measure the 5-minute handoff target.***)**
- The feature writes reminder.delivered_at. Source: SMS provider delivery report **(Proposed.** *Why: Needed to measure the 15-minute delivery target.***)**
- The feature reads and writes reminder.state. Source: Reminder service **(Proposed.** *Why: Drives the state flow and the staff report.***)**
- The feature writes reminder.hold_reason. Source: Reminder service **(Proposed.** *Why: Explains why a reminder was held, for audit.***)**
- The feature reads reminder.settings (hold window, hold-until time, delayed threshold). Source: Admin configuration **(Proposed.** *Why: Needed for criterion 8 and the delayed threshold.***)**

**States and transitions**

- States: Scheduled, Held, Sent to provider, Delivered, Delayed, Not sent. **(Proposed.** *Why: Needed so each state is testable and the report can filter on it.***)**
- Scheduled moves to Held when the early-hour rule applies. Scheduled or Held moves to Sent to provider when the send time arrives and the appointment has not started. **(Proposed.** *Why: Transitions implied by criteria 1, 6 and 8.***)**
- Scheduled or Held moves to Delayed when it is unsent 30 minutes after its scheduled time. Any unsent state moves to Not sent when the appointment start passes. **(Proposed.** *Why: Transitions implied by criteria 6 and 7.***)**
- Sent to provider moves to Delivered when the provider reports delivery. **(Proposed.** *Why: Delivery confirmation is needed to measure criterion 2.***)**

**Configuration**

- An admin can set the handoff target (default 5 minutes), the delayed threshold (default 30 minutes) and the hold-until time (default 08:00 local). **(Proposed.** *Why: The criteria fix these numbers; admins may need to tune them.***)**
- An admin can set the start and end of the early-hour hold window and the appointment start time before which the hold is skipped (default 10:00). **(Proposed.** *Why: Criterion 8 gives 08:00 and 10:00 but no start of the window; the default is a PM decision.***)**

**Exceptions**

- Patient whose phone is in another time zone: the phone zone is ignored and the reminder shows the clinic's zone with its label. **(Proposed.** *Why: Edge case: patient travels.***)**
- Appointment booked less than an hour before start: the reminder is sent at once if the appointment has not started, and is not sent if it has. **(Proposed.** *Why: Edge case: appointment booked less than an hour ahead.***)**
- Daylight saving change day: conversion uses the named time zone's rules for that date, not a fixed offset, and the scheduled time is computed the same way. **(Proposed.** *Why: Edge case: daylight saving change day.***)**
- Reminder still queued after the appointment start, for example the end of a queue: it is dropped and marked Not sent, and the delayed flag stays on the record. **(Proposed.** *Why: Edge case: 10:00 appointment reminded at 11:40, and criterion 6.***)**
- Push and SMS for one appointment: both follow the same send-or-suppress rule, so neither goes out after the start time. **(Proposed.** *Why: Edge case: conflicting push and SMS signals.***)**
- Late evening or early morning appointment where UTC and local dates differ: weekday and date come from the local time, as in criterion 4. **(Proposed.** *Why: Edge case: UTC date differs from local date.***)**

**Integrations**

- SMS provider: the system sends the message text and phone number and reads back the accepted and delivered status. The provider is not changed. **(Proposed.** *Why: Scope boundary for the integration; provider stays the same.***)**
- Push notification channel: receives the same text and the same send-or-suppress decision as SMS. **(Proposed.** *Why: The edge case names push notifications, so the feature touches that channel.***)**

**Permissions and audit**

- Front-desk staff can view the delayed-reminder report but cannot edit reminders or settings. **(Proposed.** *Why: Criterion 7 needs a staff report; roles are not in the evidence.***)**
- Each reminder logs scheduled time, hold reason, handoff time, delivery time, final state and the time zone used. **(Proposed.** *Why: Without logs, no one can answer why a patient says they got no reminder.***)**
- Changes to the configuration are logged with who made them and when. **(Proposed.** *Why: Admin changes alter send behaviour, so they should be traceable.***)**

**Reporting**

- A front-desk staff report lists reminders that were unsent 30 minutes after their scheduled time, with patient, appointment time, scheduled time and current state. **(Proposed.** *Why: Criterion 7.***)**
- The team can see daily counts of reminders by final state, and the share handed over within 5 minutes and delivered within 15 minutes. **(Proposed.** *Why: Lets the team track criteria 1, 2 and 6 over time.***)**

**Non functional**

- The current batch can take two hours to clear on busy mornings, so the new sending must handle a busy-morning load without that tail. [M07-T004]
- The system must handle at least 1,000 reminders scheduled in the same hour and still meet the handoff and delivery targets. **(Proposed.** *Why: Criterion 2 uses 1,000 reminders in one hour; this sets it as the load to test.***)**
- Scheduled reminders must survive a restart of the sending service and be sent when it recovers, unless the appointment has started. **(Proposed.** *Why: A reminder lost in a restart is the same failure patients report.***)**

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

- **Share of reminders sent more than 1 hour after scheduled time.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Under 1% of reminders go out more than 1 hour after their scheduled time. **(Proposed.** *Why: Criterion 2 allows at most 1% beyond 15 minutes, so this should be near zero.***)**
- **Share of reminders delivered within 15 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% delivered within 15 minutes. **(Proposed.** *Why: Taken from criterion 2.***)**
- **Share of reminders handed to the SMS provider within 5 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% handed over within 5 minutes. **(Proposed.** *Why: Criterion 1 sets 5 minutes for one reminder; extending it to all reminders is a PM choice.***)**
- **Reminders sent after the appointment start time.** Baseline: No baseline in the evidence. Target: Zero. **(Proposed.** *Why: Criterion 6 says none are sent.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'. [M08-T018] Target: Fewer than 5 escalations in the same period length. **(Proposed.** *Why: A clear drop shows trust returning; the period for the baseline is not stated.***)**
- **No-show rate.** Baseline: No baseline in the evidence. Target: Set after a baseline is measured. **(Proposed.** *Why: No baseline exists; capture one before launch, then set a target.***)**

## 6. Open items and dependencies

**Open items**

- Open: which zone is the default shown, the profile zone (criterion 3) or the clinic zone (criterion 5)? Is the clinic zone shown only when it differs from the phone zone? **(Proposed.** *Why: Criteria 3 and 5 use different zones: story 2 says the patient's zone and criterion 5 says the clinic's zone.***)**
- Open: when an appointment starts before 10:00 and its reminder is due in the early-hour window, is the reminder sent at its scheduled time or at another time? **(Proposed.** *Why: Criterion 8 does not say what happens to early-hour reminders for appointments before 10:00.***)**
- Open: what are the exact start and end times of the early-hour hold window? **(Proposed.** *Why: Criterion 8 names a 02:00 example only.***)**
- Open: how far before the appointment is a reminder scheduled, and is push sent from the same schedule as SMS? **(Proposed.** *Why: Nobody in the evidence says how far ahead the reminder is scheduled or how push is triggered.***)**
- Open: the evidence explains late reminders and wrong times, but not reminders that never arrive or a wrong weekday. Confirm the cause before sign-off. **(Proposed.** *Why: Priya does not know why reminders fail, and the evidence blames the batch and the server zone only.***)**

**Dependencies**

- Each patient profile must hold a valid time zone, and the clinic must have a time zone set. Missing values need a rule before build. **(Proposed.** *Why: Criterion 3 needs a profile time zone.***)**
- The SMS provider must accept sends spread across the hour and report accepted and delivered status. **(Proposed.** *Why: Criteria 1 and 2 depend on the provider accepting the traffic quickly.***)**
- A front-desk staff view must exist or be built to show the delayed-reminder report. **(Proposed.** *Why: Criterion 7 needs a screen to show the report.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- The front desk keeps a paper notebook of waiting patients and rings the next name when someone cancels. [M04-T034, M04-T036]
- Patients who cannot get a slot check the app by hand, every morning or every day at lunch. [M01-T026, M03-T024, T-011]
- One patient checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]

**Challenges**

- When someone cancels, patients checking by hand are usually too late. [M03-T024]
- The notebook depends on one person, not on the system. [M04-T036]
- Pediatricians are always full and nobody tells patients when a gap opens. [M03-T022]
- Support got about 35 chats this month from patients asking to join a list. [M08-T034]

**Opportunity**

- Patients want to be told the moment a slot opens with their doctor, instead of checking. [M01-T026, I05]
- If patients can join a waitlist in the app, support chats asking for a list may fall. **(Proposed.** *Why: Inferred from the story assumption; no item says patients would stop asking once the option exists.***)**

## 2. Scope boundary

**In scope**

- In scope: a 'Join waitlist' option on a doctor's page when the doctor has no free slots in the next 30 days. **(Proposed.** *Why: Follows from stories 1 and 4 and criteria 1 and 2.***)**
- In scope: the patient picks a date window when joining, such as the next 14 days. **(Proposed.** *Why: Follows from story 1 and criterion 1.***)**
- In scope: a push notification to waiting patients when a matching slot opens, sent in join order. **(Proposed.** *Why: Follows from story 2 and criteria 3 to 5.***)**
- In scope: a patient waitlist screen where the patient sees entries and can leave a waitlist. **(Proposed.** *Why: Follows from criteria 1, 6 and 7.***)**
- In scope: a staff view that lists each doctor's waitlist in join order with join date and time. **(Proposed.** *Why: Follows from story 3 and criterion 8.***)**

**Out of scope**

- Out of scope: automatically booking a slot for the patient without their confirmation. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: suggesting other doctors or specialities when the chosen doctor is full. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: increasing doctor capacity or opening extra slots. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: alerts by SMS, WhatsApp or email. Push only in this version. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**
- Out of scope: importing the existing paper notebook entries. **(Proposed.** *Why: Copied from the feature's out-of-scope list.***)**

## 3. Solution overview

- A patient joins the waitlist of a fully booked doctor for a date window. The system keeps the list in join order. **(Proposed.** *Why: Plain summary of the approved stories.***)**
- When a slot opens inside a patient's window, the first waiting patient gets a push notification and 30 minutes to book it. If they do not, the next patient is notified. **(Proposed.** *Why: Plain summary of criteria 3 to 6.***)**
- Front-desk staff see the same list in the system, so they no longer ring names from a notebook. **(Proposed.** *Why: Plain summary of story 3 and criterion 8.***)**

Flow **(Proposed.** *Why: Built from the acceptance criteria; no item describes this process.***)**

```mermaid
flowchart TD
    start(["Patient views a fully booked doctor"])
    join["Patient joins waitlist and picks window"]
    dup{"Already on this doctor's waitlist?"}
    showExisting["Show existing entry"]
    waiting["Entry set to Waiting"]
    slotOpens["A slot with the doctor opens"]
    inWindow{"Slot inside first patient's window?"}
    offer["Push first matching patient, start 30 minutes"]
    booked{"Patient books within 30 minutes?"}
    fulfilled["Entry set to Fulfilled, alerts stop"]
    next["Offer passes to next matching patient"]
    done(["Flow ends"])
    start --> join
    join --> dup
    dup -->|"yes"| showExisting
    dup -->|"no"| waiting
    showExisting --> done
    waiting --> slotOpens
    slotOpens --> inWindow
    inWindow -->|"yes"| offer
    inWindow -->|"no match, no alert"| done
    offer --> booked
    booked -->|"yes"| fulfilled
    booked -->|"no"| next
    next -->|"new offer"| booked
    fulfilled --> done
```

## 4. Solution details

**Business rules**

- The 'Join waitlist' button shows only when the doctor has no free slot in the next 30 days. **(Proposed.** *Why: Matches criteria 1 and 2.***)**
- Waiting patients are ordered by join time, oldest first. A patient is only considered if the open slot falls inside their window. **(Proposed.** *Why: Matches criterion 4; ties need a rule.***)**
- A notification names the doctor and the slot time and is sent within 2 minutes of the slot opening. **(Proposed.** *Why: Matches criteria 3 and 5.***)**
- Only one patient holds an open slot offer at a time. The offer lasts 30 minutes, then passes to the next matching patient. **(Proposed.** *Why: Matches criterion 5; one patient at a time avoids a race.***)**
- If two patients try to book the same slot, the first confirmed booking wins and the second sees that the slot is taken. **(Proposed.** *Why: Edge case: two patients book the same freed slot.***)**
- A patient can hold only one active entry per doctor. A second join attempt is refused and shows the existing entry. **(Proposed.** *Why: Edge case: duplicate join.***)**
- Booking the offered slot within 30 minutes sets the entry to 'Fulfilled' and stops further alerts. **(Proposed.** *Why: Matches criterion 6.***)**

**Data**

- The feature reads and writes waitlist_entry.patient_id. Source: Signed-in patient account **(Proposed.** *Why: Needed to attach an entry to a person.***)**
- The feature reads and writes waitlist_entry.doctor_id. Source: Doctor page the patient is viewing **(Proposed.** *Why: Entry is per doctor (criterion 1).***)**
- The feature reads and writes waitlist_entry.window (start and end date). Source: Date window the patient selects when joining [M01-T028, T-011]
- The feature reads and writes waitlist_entry.status. Source: Set by the system on join, offer, booking, leave or expiry **(Proposed.** *Why: Criteria 1, 6 and 7 name statuses.***)**
- The feature reads and writes waitlist_entry.joined_at. Source: System clock at join **(Proposed.** *Why: Join order and staff view need a timestamp (criteria 4, 8).***)**
- The feature reads and writes waitlist_entry.offer_sent_at. Source: System clock when the push is sent **(Proposed.** *Why: Needed to time the 30-minute offer.***)**
- The feature reads slot.doctor_id and slot.start_time. Source: Booking system, from the cancellation event **(Proposed.** *Why: Needed for the notification text and window match.***)**
- The feature reads doctor.free_slots_next_30_days. Source: Booking system availability **(Proposed.** *Why: Decides whether 'Join waitlist' shows (criteria 1, 2).***)**
- The feature reads patient.push_token and push_enabled. Source: Patient app and device settings **(Proposed.** *Why: Needed to send push and warn when it is off.***)**

**States and transitions**

- States: Waiting, Offered, Fulfilled, Expired, Left. **(Proposed.** *Why: Needed to describe the lifecycle; criteria name only 'Waiting' and 'Fulfilled'.***)**
- A patient joining a waitlist creates an entry in 'Waiting'. **(Proposed.** *Why: Matches criterion 1.***)**
- Waiting to Offered: a matching slot opens and this patient is first in order. **(Proposed.** *Why: Matches criteria 3 and 5.***)**
- Offered to Fulfilled: the patient books the offered slot within 30 minutes. **(Proposed.** *Why: Matches criterion 6.***)**
- Offered to Waiting: 30 minutes pass with no booking, and the entry keeps its original join time. **(Proposed.** *Why: Criterion 5 says the offer passes on; what happens to the entry is a decision.***)**
- Waiting or Offered to Left: the patient taps 'Leave waitlist' and the entry is removed from alerts. **(Proposed.** *Why: Matches criterion 7.***)**
- Waiting to Expired: the end of the date window passes with no booking. **(Proposed.** *Why: A window that has passed makes the entry useless.***)**
- Waiting to Fulfilled: the patient books any regular slot with the same doctor inside the window. **(Proposed.** *Why: Edge case: stale entry after a regular booking.***)**

**Configuration**

- Admin settings: offer duration, default 30 minutes; date window choices, default list includes 'next 14 days'. **(Proposed.** *Why: Criteria fix 30 minutes and 14 days; admin control is a decision.***)**
- Admin setting: the 'fully booked' look-ahead, default 30 days. **(Proposed.** *Why: Criterion 2 uses 30 days; making it a setting is a decision.***)**

**Exceptions**

- A cancelled slot outside a patient's window sends no alert to that patient. **(Proposed.** *Why: Edge case 1.***)**
- Two patients booking the same freed slot: the second gets a 'slot taken' message and stays on the waitlist. **(Proposed.** *Why: Edge case 2.***)**
- Push turned off on the phone: the alert is not seen. The waitlist screen shows an open offer, and joining warns the patient that push is off. **(Proposed.** *Why: Edge case 3; push is the only channel.***)**
- Joining twice for the same doctor is refused and the patient sees the existing entry. **(Proposed.** *Why: Edge case 4.***)**
- A regular booking with the same doctor inside the window closes the entry as 'Fulfilled' so no stale alerts go out. **(Proposed.** *Why: Edge case 5.***)**
- A slot that opens too close to its start time to be bookable is not offered. The cutoff is an open item. **(Proposed.** *Why: Edge case 6.***)**
- If staff book someone from the old notebook outside the waitlist, that does not change waitlist entries. Staff must use the system list from go-live. **(Proposed.** *Why: Edge case 7; notebook import is out of scope.***)**

**Integrations**

- The booking system sends a slot-cancelled event with doctor, slot time and date. The waitlist reads it to start an offer. **(Proposed.** *Why: The feature needs to know when a slot is cancelled.***)**
- The push notification service delivers the alert to the patient's phone. The provider is not named in the evidence. **(Proposed.** *Why: Push is the only channel in scope; no item names the push provider.***)**

**Permissions and audit**

- Patients may join, view and leave only their own entries. Front-desk staff may view each doctor's waitlist. **(Proposed.** *Why: Criteria say signed-in patients and staff view.***)**
- Log every join, leave, offer, offer timeout, fulfilment and expiry with entry, doctor, slot and timestamp. **(Proposed.** *Why: Disputes about who was offered a slot need a record.***)**

**Reporting**

- Report per doctor: active entries, offers sent, offers booked, offers timed out, entries expired. **(Proposed.** *Why: Needed to track the support-chat problem and use of the feature.***)**
- Report monthly count of support chats asking for a waitlist. **(Proposed.** *Why: Support chats are the problem's measured symptom.***)**

**Non functional**

- A push is sent within 2 minutes of the slot opening. **(Proposed.** *Why: Criterion 3 sets 2 minutes for alerts.***)**
- Design for the largest waitlist on any one doctor. The expected size is not known and needs a number. **(Proposed.** *Why: No volume figure in the evidence; a limit is needed for build.***)**
- Offering and booking a slot must be atomic so a slot is never double-booked. **(Proposed.** *Why: Avoids two patients racing for one slot.***)**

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

- **Support chats asking for a waitlist per month.** Baseline: About 35 chats this month asked to join a list. [M08-T034] Target: Fewer than 10 chats a month within 3 months of launch. **(Proposed.** *Why: Aim for a clear fall once the in-app option exists.***)**
- **Time from slot opening to push sent.** Baseline: No baseline in the evidence. Target: 95% of pushes sent within 2 minutes. **(Proposed.** *Why: Matches criterion 3.***)**
- **Share of freed slots in fully booked doctors that are rebooked.** Baseline: No baseline in the evidence. Target: At least 60% of freed slots with a waitlist are rebooked. **(Proposed.** *Why: Shows whether patients stop being too late for cancellations.***)**
- **Share of offers booked within 30 minutes.** Baseline: No baseline in the evidence. Target: At least 40% of offers are booked. **(Proposed.** *Why: Shows whether alerts are seen and acted on.***)**

## 6. Open items and dependencies

**Open items**

- What should happen when the patient has push turned off: only warn them, or block joining? **(Proposed.** *Why: Edge case 3 is unresolved.***)**
- How many minutes before start is a slot too late to offer? **(Proposed.** *Why: Edge case 6 needs a number.***)**
- After an offer times out, does the first patient stay on the waitlist for later slots? **(Proposed.** *Why: Criterion 5 does not say what happens to the first patient after timeout.***)**
- Which other date windows are offered besides 'next 14 days'? **(Proposed.** *Why: Only 'next 14 days' appears in the criteria; the evidence mentions two weeks.***)**
- Can front-desk staff add or remove entries, for example for a patient who phones in? **(Proposed.** *Why: Story 3 asks for staff view; criterion 8 only reads.***)**
- Does the waitlist cover physiotherapy and other services, or doctors only? **(Proposed.** *Why: One ticket asks for a physio slot; the feature says doctors.***)**
- Is there a limit on active entries per patient across doctors? **(Proposed.** *Why: Needed to bound the list.***)**

**Dependencies**

- The booking system must publish a cancellation event in near real time. **(Proposed.** *Why: Alerts depend on knowing when a slot is cancelled.***)**
- Push notifications must already work in the patient app, with a stored device token per patient. **(Proposed.** *Why: Push is the only channel in this version.***)**
- A staff view of doctor schedules must exist to hold the waitlist screen. **(Proposed.** *Why: Story 3 needs a staff view to show the list.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- When the payment page sticks on a spinner, a patient presses Pay again, and each press can create its own charge. [T-022]
- Both charges show up on the patient's bank statement as pending charges. [T-022]
- Patients who are billed twice ask whether they must call their bank or whether the merchant can reverse a charge. [T-022, T-037]

**Challenges**

- Patients are charged twice for the same copay or the same appointment. [T-002, T-037, T-022]
- A patient's bank tells them to talk to the merchant, so the patient has no clear place to get a refund. [T-037]
- At least one patient has been charged twice a second time in two months and wants to know why it keeps happening. [T-049]
- Patients ask when the refund will arrive and get no answer. [T-037]

**Opportunity**

- A patient who is charged twice wants one charge refunded and wants an explanation. [T-049]
- If the feature works, fewer patients are charged twice and fewer tickets about double charges reach support. **(Proposed.** *Why: Inferred: fewer duplicates and automatic refunds remove the reason patients write in.***)**
- Patients can see the state of their payment on the payment page, so they know whether to try again. **(Proposed.** *Why: Follows from story 4 and its assumption; a PM should confirm that a status message is enough.***)**

## 2. Scope boundary

**In scope**

- In scope: a disabled Pay button after submit and a server-side guard that allows one open or paid payment per copay on an appointment. **(Proposed.** *Why: Covers stories 1 and 2.***)**
- In scope: payment status on the payment page, automatic refund of a detected duplicate charge, and a message to the patient about the refund. **(Proposed.** *Why: Covers stories 3 and 4.***)**
- In scope: finding and refunding duplicate charges that were made before this feature ships. **(Proposed.** *Why: Edge case in the feature: charged twice before the fix ships.***)**

**Out of scope**

- Out of scope: faster refunds after appointment cancellation, double-booking of slots, changing payment providers or adding payment methods. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: fixing why the payment page hangs on a spinner, and handling disputes or chargebacks filed with the bank. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**

## 3. Solution overview

- The Pay button locks as soon as a payment is submitted, and the server accepts only one open or paid payment per copay on an appointment. **(Proposed.** *Why: Plain summary of the design.***)**
- When a patient returns to the page, it shows the status of the earlier attempt before it offers Pay. **(Proposed.** *Why: Plain summary of the design.***)**
- If two successful charges still exist for one copay, the system refunds the second one and tells the patient. **(Proposed.** *Why: Plain summary of the design.***)**

Flow **(Proposed.** *Why: No item describes the process; this follows the criteria.***)**

```mermaid
flowchart TD
    start(["Patient taps Pay"])
    disable["Disable Pay button"]
    checkOpen{"Pending or paid payment exists for this copay?"}
    reject["Reject, create no charge, show status"]
    charge["Send one charge to provider"]
    outcome{"Provider result?"}
    paid["Show paid, hide Pay button"]
    failed["Show failed, enable Pay button"]
    timeout["Keep pending, show status on reopen"]
    dupCheck{"Two paid charges for one copay?"}
    refund["Refund the later charge"]
    notify["Message patient with amount and appointment"]
    endStop(["Patient sees current status"])
    endOk(["One charge stands"])
    start --> disable
    disable --> checkOpen
    checkOpen -->|"yes"| reject
    checkOpen -->|"no"| charge
    reject --> endStop
    charge --> outcome
    outcome -->|"paid"| paid
    outcome -->|"declined"| failed
    outcome -->|"no response in 30 seconds"| timeout
    failed --> endStop
    timeout --> endStop
    paid --> dupCheck
    dupCheck -->|"no"| endOk
    dupCheck -->|"yes"| refund
    refund --> notify
    notify --> endOk
```

## 4. Solution details

**Business rules**

- A payment is identified by appointment and copay. Only one payment per appointment and copay may be pending or paid at a time. **(Proposed.** *Why: Core rule that makes duplicates impossible across pages, tabs and devices.***)**
- The server enforces the one-payment rule. The disabled button is a convenience and is not the control. **(Proposed.** *Why: The guard must hold even if the button is bypassed or the request comes from a second tab or device.***)**
- A failed or declined attempt does not count as open. The patient may pay again, with the same card or a different one. **(Proposed.** *Why: A decline must not lock the patient out, per the edge case.***)**
- Two appointments are never treated as duplicates of each other, even with the same patient, copay amount and date. **(Proposed.** *Why: Edge case: two appointments on one day are separate payments.***)**
- Each payment submission carries a unique key tied to the appointment and copay, and it is sent to the payment provider with the charge. **(Proposed.** *Why: Each submission needs a stable identity so a retry cannot create a second charge at the provider.***)**
- When two successful charges exist for one copay, the later charge by provider time is the duplicate and is the one refunded. The earlier charge is kept. **(Proposed.** *Why: Needed to pick which charge to refund when two exist.***)**
- Only one refund may exist per duplicate charge. Running detection again does not create a second refund. **(Proposed.** *Why: A refund must never be created twice for one duplicate.***)**
- For a timed-out request, the system asks the provider for the real result and records it as pending, paid or failed. **(Proposed.** *Why: Needed for a timed-out request where the provider never answered.***)**
- The payment page reads the payment status on every load. If the status is pending, it shows 'pending' and no Pay button. If paid, it shows 'paid' and no Pay button. If failed or none, it offers Pay. **(Proposed.** *Why: Covers the return-from-bank case and the status requirement.***)**
- See the data list for the fields the feature reads and writes. **(Proposed.** *Why: Lets a PM see which fields the build needs.***)**

**Data**

- The feature reads payment.appointment_id. Source: Appointment record linked to the payment page **(Proposed.** *Why: Key to grouping payments for the guard.***)**
- The feature reads and writes payment.amount. Source: Copay amount on the appointment; stored with the payment **(Proposed.** *Why: Needed to tell copays apart and to show the refunded amount.***)**
- The feature reads and writes payment.status. Source: Payment provider result, stored by the system **(Proposed.** *Why: Drives the page and the guard.***)**
- The feature writes payment.idempotency_key. Source: Generated by the system per appointment and copay **(Proposed.** *Why: Stops a retry from creating a second charge.***)**
- The feature reads and writes payment.provider_charge_id. Source: Payment provider **(Proposed.** *Why: Needed to find the second charge and refund it.***)**
- The feature reads payment.created_at. Source: System clock and provider time **(Proposed.** *Why: Needed for ordering charges to pick the duplicate.***)**
- The feature reads and writes refund.status. Source: Payment provider refund result **(Proposed.** *Why: Tracks refund and avoids double refunds.***)**
- The feature reads and writes refund.amount. Source: Amount of the duplicate charge **(Proposed.** *Why: Needed for the message and the report.***)**
- The feature writes refund.notified_at. Source: Patient messaging service **(Proposed.** *Why: Needed to check the 15-minute message deadline.***)**

**States and transitions**

- Payment states: none, pending, paid, failed, duplicate refund started, duplicate refunded. **(Proposed.** *Why: States are needed to build the guard and the page.***)**
- none or failed becomes pending when a payment is accepted. Pending becomes paid when the provider confirms the charge. Pending becomes failed when the provider declines or reports failure. **(Proposed.** *Why: Transitions from submit to provider result.***)**
- A payment stays pending after a timeout until the provider's real result is known. The timeout does not change the state. **(Proposed.** *Why: A timeout is not a final result.***)**
- A second paid charge becomes 'duplicate refund started' when the refund is created, and 'duplicate refunded' when the provider confirms the refund. **(Proposed.** *Why: Refund states.***)**

**Configuration**

- Admin settings: the refund start deadline (default 1 business day), the patient message deadline (default 15 minutes), and the provider request timeout (default 30 seconds). **(Proposed.** *Why: Values come from the criteria. Admins need to tune them without a release.***)**
- Admin setting: the wording of the refund message, which must include the refunded amount and the appointment. **(Proposed.** *Why: The text of the message will change with legal and support review.***)**

**Exceptions**

- If the page hangs and the first charge has already gone through, a second tap is rejected or the page shows 'paid'. No second charge is created. **(Proposed.** *Why: Edge case in the feature: first charge went through at the provider while the page hung.***)**
- If the bank returns the patient to the merchant page after authorising, the page reads the stored status. If the payment is recorded, it shows 'paid' with no Pay button. **(Proposed.** *Why: Edge case in the feature: return from bank page.***)**
- If the patient pays from two tabs or two devices, the server accepts the first request and rejects the second. The second page shows the status of the first. **(Proposed.** *Why: Edge case in the feature: two tabs or devices.***)**
- If the first attempt was declined, the second attempt is allowed and creates one new charge. **(Proposed.** *Why: Edge case in the feature: a decline is not a duplicate.***)**
- For duplicates made before the fix, a one-time scan finds appointments with two successful charges for one copay and starts the refund for the later one. **(Proposed.** *Why: Edge case in the feature: charged twice before the fix.***)**
- If the refund request to the provider fails, the system retries it and raises an alert to support after repeated failures. The patient is not told a refund happened until it is created. **(Proposed.** *Why: Needed so a failed refund does not go unnoticed.***)**

**Integrations**

- The feature talks to the payment provider to send charges with a unique key, to look up the status of a charge, and to create refunds. **(Proposed.** *Why: The feature depends on the provider, but only T-items about charges exist; no item names the provider.***)**
- The feature sends the refund message through the product's existing patient messaging. The channel is an open item. **(Proposed.** *Why: Story 3 needs a message, but no item names a channel.***)**

**Permissions and audit**

- Only the system creates duplicate refunds. A patient can pay only for their own appointments and sees only their own payment status. **(Proposed.** *Why: Refunds move money and must be controlled.***)**
- Support staff can view payment attempts, rejections, duplicate detections and refunds for a patient, read-only. **(Proposed.** *Why: Support must be able to answer 'why does this keep happening'.***)**
- The system logs each payment attempt, each rejected second payment, each status change, each duplicate detection, each refund and each message sent, with time and appointment. **(Proposed.** *Why: Audit trail for money movements.***)**

**Reporting**

- A report shows, per week, the number of rejected second payments, duplicate charges detected, refunds started, and time from detection to refund. **(Proposed.** *Why: Lets the team see if the fix works.***)**
- The report lists any duplicate whose refund or message missed its deadline. **(Proposed.** *Why: Lets the team see missed deadlines.***)**

**Non functional**

- The guard must hold when two requests for one appointment arrive at the same moment, including two taps within 2 seconds. **(Proposed.** *Why: Concurrency is the heart of the feature. The 2-second window comes from criterion 1.***)**
- The payment page shows the stored status within 2 seconds of loading, without waiting on the provider. **(Proposed.** *Why: A slow status check would recreate the spinner problem. The number is a guess for the PM to confirm.***)**
- If the provider is down, the system does not create a charge and shows the patient the last known status. **(Proposed.** *Why: Guard must work when the provider is slow.***)**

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

- **Duplicate charges detected per week.** Baseline: No baseline in the evidence. Target: Zero new duplicate charges from patient taps or page reloads. **(Proposed.** *Why: Aim for no new duplicates after the guard ships.***)**
- **Share of duplicate charges with a refund started within 1 business day.** Baseline: No baseline in the evidence. Target: 100 percent. **(Proposed.** *Why: Matches the acceptance criterion with no misses.***)**
- **Share of refunds with a patient message within 15 minutes.** Baseline: No baseline in the evidence. Target: 100 percent. **(Proposed.** *Why: Matches the acceptance criterion with no misses.***)**
- **Support tickets about double charges per month.** Baseline: No baseline in the evidence. Target: Fewer than half of the count in the month before launch. **(Proposed.** *Why: Aim for a large drop; no baseline count exists yet.***)**

## 6. Open items and dependencies

**Open items**

- How long may a payment stay pending before the system treats it as failed and lets the patient try again? **(Proposed.** *Why: Unknown rule that changes the build.***)**
- Does the payment provider support a unique key on charge requests, and can the system look up a charge by that key? **(Proposed.** *Why: Unknown that changes the build.***)**
- Which channel carries the refund message: SMS, email, in-app or push? **(Proposed.** *Why: No item gives a channel.***)**
- How far back should the one-time scan for earlier duplicates look, and who approves those refunds? **(Proposed.** *Why: Scope of backfill is unknown.***)**
- Is a status message on the payment page enough, or do patients also need a payment history screen? **(Proposed.** *Why: T-049 asks why it keeps happening; story 4 is an assumption.***)**
- Which languages must the refund message and status text support? **(Proposed.** *Why: Some patients write in other languages; T-037 is in a non-English language.***)**

**Dependencies**

- Payment records must link to an appointment ID and copay so the system can tell which payments belong together. **(Proposed.** *Why: Guard needs a link between payment and appointment.***)**
- The payment provider must offer a status lookup, a refund call and, ideally, unique keys on charges. **(Proposed.** *Why: Needed for criteria on timeouts and refunds.***)**
- A patient messaging service must exist and be able to send a message within 15 minutes. **(Proposed.** *Why: Needed for criterion on the refund message.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- At each visit, front-desk staff ask for the insurance card, photocopy it, and type the policy number and group into the billing screen. [D10-P009]

**Challenges**

- The app cannot save or send insurance details, so the photocopy and retyping are repeated at every visit. [D10-P009]
- Front-desk staff retype the same policy number and group at each visit, which may cause typing errors. **(Proposed.** *Why: The problem statement names typing errors as a risk, but the cited SOP step does not show them. A PM should confirm.***)**

**Opportunity**

- If the feature works, staff type the policy number and group once per patient and only check or correct them at later visits. **(Proposed.** *Why: Direct inference from the feature's stories.***)**

## 2. Scope boundary

**In scope**

- In scope: save one policy number and one group on the patient record, and pre-fill both on the billing screen for later visits. **(Proposed.** *Why: Stories 1 and 2 and criteria 1 to 5.***)**
- In scope: edit the saved details, and overwrite the pre-filled values on the billing screen for a single visit. **(Proposed.** *Why: Criteria 4 and 7 require editing saved details and overwriting at billing.***)**
- In scope: an error on the insurance form when the policy number is blank. **(Proposed.** *Why: Criterion 6 requires a validation error on a blank policy number.***)**

**Out of scope**

- Out of scope: scanning or OCR of the card, and storing a photo or image of the card in place of the photocopy. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: checking with the insurer that a policy is active or what it covers. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: patients entering or uploading their own insurance details. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope: sending insurance details to any system outside the billing screen. **(Proposed.** *Why: Taken from the feature's out-of-scope list.***)**
- Out of scope for this release: a second (secondary) policy per patient. **(Proposed.** *Why: Edge case about two policies; the feature has only one set of fields.***)**

## 3. Solution overview

- Front desk saves a patient's policy number and group on the patient record once. **(Proposed.** *Why: Plain summary of the approved stories.***)**
- When front desk opens the billing screen for that patient, the policy number and group fields are filled in from the saved details. **(Proposed.** *Why: Plain summary of the approved stories.***)**
- Staff can change either field for one visit without changing the saved details, or update the saved details from the patient record. **(Proposed.** *Why: Plain summary of the approved stories.***)**

Flow **(Proposed.** *Why: Designed from the criteria; no item describes this flow.***)**

```mermaid
flowchart TD
    startBilling(["Front desk opens billing screen"])
    hasSaved{"Saved insurance on patient record?"}
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty editable fields"]
    checkCard["Staff compare fields with card"]
    matches{"Fields correct for this visit?"}
    overwrite["Staff type the correct values"]
    complete["Complete billing, record stores shown values"]
    done(["Billing saved"])
    startBilling --> hasSaved
    hasSaved -->|"yes"| prefill
    hasSaved -->|"no"| emptyFields
    prefill --> checkCard
    emptyFields --> checkCard
    checkCard --> matches
    matches -->|"yes"| complete
    matches -->|"no"| overwrite
    overwrite --> complete
    complete --> done
```

## 4. Solution details

**Business rules**

- The policy number is required to save insurance details. **(Proposed.** *Why: Criterion 6 requires the policy number; group is not covered.***)**
- The group is optional when saving, because some policies have no group. A PM must confirm this. **(Proposed.** *Why: Criteria do not say whether group may be blank; the choice is left open but a default is needed to build.***)**
- The policy number and group accept letters, digits, spaces and dashes, and are saved exactly as typed apart from trimming leading and trailing spaces. **(Proposed.** *Why: Edge case: letters, spaces, dashes. Criterion 1 uses a dash in the group.***)**
- Overwriting a pre-filled field on the billing screen changes only the billing record for that visit and leaves the saved details unchanged. **(Proposed.** *Why: Criterion 7 says the billing record stores the overwritten value; it is silent on the saved details.***)**
- The billing screen pre-fills from the saved details as they are when the screen opens, with no expiry by date. **(Proposed.** *Why: Criteria 2, 3 and 4: pre-fill uses the current saved value, whatever the visit date.***)**
- When a patient has no saved insurance, both fields are empty and editable, and billing can continue without them. **(Proposed.** *Why: Criterion 5: empty fields that accept input.***)**
- Each patient keeps their own saved details. Patients on one family policy each hold a copy, with no link between records. **(Proposed.** *Why: Family policy edge case; simplest rule that avoids linking patients.***)**

**Data**

- The feature reads and writes patient.insurance.policy_number. Source: Typed by front desk on the patient record insurance form; read by the billing screen **(Proposed.** *Why: Core saved value from criterion 1.***)**
- The feature reads and writes patient.insurance.group. Source: Typed by front desk on the patient record insurance form; read by the billing screen **(Proposed.** *Why: Core saved value from criterion 1.***)**
- The feature writes billing_record.policy_number. Source: Billing screen, pre-filled from saved details or typed by front desk **(Proposed.** *Why: Criterion 7: the visit stores its own value.***)**
- The feature writes billing_record.group. Source: Billing screen, pre-filled from saved details or overwritten by front desk **(Proposed.** *Why: Criterion 7: the visit stores the overwritten group.***)**
- The feature writes insurance_audit.entry. Source: System, on each save or edit: user, time, patient, old and new values **(Proposed.** *Why: Needed for the audit line.***)**

**States and transitions**

- A patient's insurance record is in state None until a first successful save. **(Proposed.** *Why: Needed so testers know the lifecycle of the record.***)**
- State None moves to Saved when front desk saves a non-blank policy number. **(Proposed.** *Why: Criterion 1.***)**
- State Saved stays Saved when front desk edits and saves new values, and the new values replace the old ones. **(Proposed.** *Why: Criterion 4.***)**
- A save with a blank policy number leaves the state and stored values unchanged. **(Proposed.** *Why: Criterion 6: failed save changes nothing.***)**

**Configuration**

- No admin settings in this release: the policy number is always required and pre-fill is always on. **(Proposed.** *Why: No admin settings are implied by the criteria.***)**

**Exceptions**

- If the card shows a different policy number than the pre-filled one, front desk overwrites it for the visit, or edits the saved details so later visits pre-fill the new one. **(Proposed.** *Why: Edge case: insurer changed between visits.***)**
- If a patient has two policies, only one set of fields exists, so staff enter the primary policy and handle the secondary outside the app as they do today. **(Proposed.** *Why: Edge case: primary and secondary policies.***)**
- If a policy number contains spaces or dashes, the form keeps them and does not reject or strip them. **(Proposed.** *Why: Edge case: special characters.***)**
- If the patient has no card and nothing is saved, the fields stay empty and billing can continue. Nothing is saved. **(Proposed.** *Why: Edge case: no card on the day.***)**
- If saved details are edited while another user has the billing screen open, that screen keeps the values it loaded, and the later save of the saved details wins. **(Proposed.** *Why: Edge case: concurrent edit.***)**

**Integrations**

- No other system is involved: the feature reads and writes only data the product already holds, and sends nothing outside the billing screen. **(Proposed.** *Why: Out-of-scope list rules out external systems.***)**

**Permissions and audit**

- Front-desk users may view, save and edit insurance details and use them on the billing screen. **(Proposed.** *Why: The stories name front-desk staff as the only actor.***)**
- Each save or edit of insurance details logs the user, the time, the patient, and the old and new values. **(Proposed.** *Why: Insurance data is personal; changes need a trail.***)**

**Reporting**

- A report shows, per period, the count of billing screens opened with pre-filled insurance and the count where front desk overwrote a pre-filled field. **(Proposed.** *Why: Needed to know whether pre-fill is used and trusted.***)**

**Non functional**

- The pre-filled values appear when the billing screen opens, with no extra step and no noticeable delay. **(Proposed.** *Why: No volume or speed figure appears in the evidence; a target is needed.***)**
- Saved insurance details are stored and shown with the same access protection as the rest of the patient record. **(Proposed.** *Why: Insurance details are personal data.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Share of billing screens opened with insurance pre-filled, among patients with saved details.** Baseline: No baseline in the evidence. Target: At least 95% **(Proposed.** *Why: Shows saved details are used.***)**
- **Share of pre-filled billing screens where front desk overwrote policy number or group.** Baseline: No baseline in the evidence. Target: Below 10% **(Proposed.** *Why: A high share would mean saved details go stale.***)**
- **Insurance fields typed by hand per returning-patient visit.** Baseline: No baseline in the evidence. Target: Zero for patients whose saved details are still current **(Proposed.** *Why: Measures the repeated work the feature removes.***)**

## 6. Open items and dependencies

**Open items**

- Is the typing error rate today known? The cited SOP step mentions repeated work but gives no error figure. **(Proposed.** *Why: Story 2 assumes pre-filling removes typing errors; no item shows the error rate.***)**
- Is the group required or optional on save? **(Proposed.** *Why: Criteria are silent on group when blank.***)**
- When staff overwrite a pre-filled field at billing, should the app offer to update the saved details? **(Proposed.** *Why: Criterion 7 stores the overwrite on the billing record only.***)**
- Will secondary insurance be needed soon, so the data model should allow more than one policy? **(Proposed.** *Why: Edge case about two policies.***)**
- Does staff still photocopy the card after this feature ships? The photocopy step is not removed by the criteria. **(Proposed.** *Why: The SOP still has staff photocopy the card.***)**

**Dependencies**

- Needs an existing patient record and a billing screen in the app where the fields can be added. **(Proposed.** *Why: The feature writes to the patient record and reads on the billing screen.***)**
