# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T003, M03-T004, D09-P002]
- A parent booking for a child types the child's name into a notes box, and the booking records only the account holder. [M03-T005, M03-T006, D09-P002]
- The front-desk procedure tells staff to check, for a child's booking, that the patient name matches the person present, and to correct the record before the doctor opens the chart. [D10-P010]
- Couples who share a phone also share one login, so each can see the other's appointments and records. [D09-P004]

**Challenges**

- Priya says that when a mother books a child and the record says the mother, she catches it about half the time. [M04-T019, M04-T020]
- When the mismatch is missed, the wrong chart is opened. Two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- Both chart mix-ups that reached the clinic's complaints desk were parent bookings where the patient's name was only in a notes field. **(Proposed, to check.** *Why: M08-T031 says only 'Both were parent bookings'; the 'chart mix-ups reaching complaints desk' topic is in M08-T030, which should be cited.***)**
- Deepa says the wrong-patient problem happens maybe every third visit, that a doctor once started to prescribe for her instead of her son, and that wrong history in front of a doctor worries her. **(Proposed, to check.** *Why: 'Every third visit' answers 'that', defined as records pulled up wrongly in M03-T008; sentence should cite M03-T008. Other parts are supported.***)**
- Deepa cannot use separate accounts because her children have no phone numbers and her mother-in-law does not use a phone. [M03-T013, M03-T014]
- One customer shares a login with her husband because she cannot add a second person, so each sees the other's records, which she calls awkward for a gynae visit. [T-050]

**Opportunity**

- Asked what one thing she would change, Deepa says: let me add my family. [M03-T039, M03-T040]
- If bookings carry the real patient, front-desk staff no longer need to catch name mismatches by hand and the right chart opens. **(Proposed, default.** *Why: Follows from the booking carrying the real patient instead of the account holder.***)**

## 2. Scope boundary

**In scope**

- An account holder picks which person in the family a visit is for, from a list of profiles under one login. *(Accepted feature: story 1.)*
- An account holder adds a family member as a separate profile with a name and date of birth, with no phone number needed. *(Accepted feature: story 2, criterion 2.)*
- Each booking records the actual patient's name, shown to front-desk staff apart from the account holder, and the chart opened is the patient's. *(Accepted feature: story 3, criterion 3, criterion 4.)*
- Each profile under a login shows only its own appointments and records. *(Accepted feature: story 4, criterion 5, criterion 6.)*

**Out of scope**

- Out of scope: automatically migrating or guessing patient names from old notes-box text into profiles. *(Accepted feature: out-of-scope 1.)*
- Out of scope: legal consent or proxy-access rules for adult dependents or for children at a given age. *(Accepted feature: out-of-scope 2.)*
- Out of scope: giving each dependent a separate login or phone number. *(Accepted feature: out-of-scope 3.)*
- Out of scope: changing the clinic's chart system beyond showing the booked patient's name. *(Accepted feature: out-of-scope 4.)*
- Out of scope: billing or insurance changes for family members. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- One login holds several profiles: the account holder's own and one for each family member added. **(Proposed, default.** *Why: Plain summary of the feature for the team.***)**
- Every booking must name the profile it is for, and the booking carries that profile's name and date of birth to the clinic system next to the account holder's name. **(Proposed, default.** *Why: Plain summary of the feature for the team.***)**
- Appointments and records are shown per selected profile, never mixed across profiles. **(Proposed, default.** *Why: Plain summary of the feature for the team.***)**

Flow **(Proposed, default.** *Why: Shows the booking path from choosing the patient to opening the right chart.***)**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    showSelector["Show 'Who is this visit for?' selector"]
    inList{"Is the person already a profile?"}
    addMember["Add family member with name and date of birth"]
    pick["Account holder picks a profile"]
    submit["Submit booking"]
    hasProfile{"Profile selected?"}
    showError["Show 'Select who the visit is for'"]
    save["Save booking with profile and account holder"]
    sendClinic["Clinic system shows patient and account holder names"]
    openChart["Front desk opens the patient's chart"]
    done(["Visit proceeds with the right chart"])
    start --> showSelector
    showSelector --> inList
    inList -->|"yes"| pick
    inList -->|"no"| addMember
    addMember --> pick
    pick --> submit
    submit --> hasProfile
    hasProfile -->|"no"| showError
    showError --> showSelector
    hasProfile -->|"yes"| save
    save --> sendClinic
    sendClinic --> openChart
    openChart --> done
```

## 4. Solution details

**Business rules**

- Every account has one profile for the account holder, created automatically. It is the only profile until the holder adds others. **(Proposed, default.** *Why: Gives the existing account a profile so old data has a home (criterion 8).***)**
- A new profile needs a name and a date of birth. A phone number is not asked for. **(Proposed, default.** *Why: Criterion 2 names these two fields and no phone number.***)**
- The 'Who is this visit for?' selector is required on every booking and has no default selection, even when the account has only one profile. **(Proposed, decision.** *Why: The selector is required (criterion 1 and 7), but a user with one profile could be slowed down or not.***)**
- A booking stores exactly one patient profile and the account holder as two separate values. **(Proposed, default.** *Why: A booking must tie to exactly one patient so the clinic opens one chart.***)**
- Appointment lists and the records view show only data belonging to the selected profile. **(Proposed, default.** *Why: Criteria 5 and 6 need scoping on both appointments and records.***)**
- A login can hold at most 10 profiles. **(Proposed, decision.** *Why: A cap users would feel; no evidence gives a family size.***)**
- If a new profile has the same name and date of birth as an existing profile under the login, the app warns the user and asks her to confirm before saving. **(Proposed, decision.** *Why: Blocking duplicates trades convenience against clean data; twins with the same birth date are possible.***)**

**Data**

- The feature writes profile.id. Source: Generated by the app when a profile is created **(Proposed, default.** *Why: Each booking must point to one profile.***)**
- The feature reads and writes profile.full_name. Source: Account holder, 'Add family member' screen **(Proposed, default.** *Why: The patient name shown to front-desk staff.***)**
- The feature reads and writes profile.date_of_birth. Source: Account holder, 'Add family member' screen **(Proposed, default.** *Why: Required at creation; tells apart patients with the same name.***)**
- The feature writes profile.account_id. Source: The logged-in account **(Proposed, default.** *Why: Links the profile to the login that manages it.***)**
- The feature reads and writes profile.status. Source: Account holder action (active or archived) **(Proposed, default.** *Why: Hides archived profiles from the selector.***)**
- The feature writes booking.profile_id. Source: 'Who is this visit for?' selector **(Proposed, default.** *Why: Carries the real patient on the booking.***)**
- The feature reads booking.account_holder_name. Source: Account record **(Proposed, default.** *Why: Shown to staff separately from the patient name.***)**
- The feature reads booking.notes. Source: Existing notes box **(Proposed, default.** *Why: Old bookings keep notes unchanged; the notes box is not used to identify patients.***)**
- The feature reads account.phone_number. Source: Account record **(Proposed, decision.** *Why: Reminders for dependents go to the account holder's phone.***)**

**States and transitions**

- A profile is 'active' when created. The account holder can move it to 'archived'; an archived profile is hidden from the selector and cannot be booked for. **(Proposed, default.** *Why: Simple lifecycle needed to hide a profile without losing booking history.***)**
- Archiving a profile keeps its past bookings and records on file, and the account holder can restore it. **(Proposed, decision.** *Why: What happens to prior data when a user removes something is a trade-off.***)**
- A booking stays in 'draft' until a profile is selected. Submitting moves it to 'submitted'; submitting without a profile leaves it in 'draft'. **(Proposed, default.** *Why: Criterion 7 blocks submission without a profile.***)**

**Configuration**

- An admin can change the maximum number of profiles per login. The default is 10. **(Proposed, decision.** *Why: The profile cap is a limit users feel, so an admin should be able to change it.***)**

**Exceptions**

- The clinic system shows the patient's date of birth beside the name, so staff can tell apart two children with the same name. **(Proposed, default.** *Why: Edge case: two children with the same name and birth month.***)**
- An account holder can create a profile for an adult dependent without that person confirming it. The app does not check consent. **(Proposed, decision.** *Why: Edge case: adult dependent with no phone cannot confirm. Consent rules are out of scope, so the app asks for none.***)**
- For an existing account, the holder's own profile is the only profile after release, and old bookings stay visible under it, unchanged. *(Accepted feature: criterion 8.)*
- An old booking with the patient's name only in notes still opens the account holder's chart. Front-desk staff keep the manual name check for those bookings. **(Proposed, decision.** *Why: Old notes-box bookings are not migrated (out-of-scope 1), so the existing risk remains for them.***)**
- If the account holder submits a booking without selecting a profile, the booking is blocked and 'Select who the visit is for' is shown. *(Accepted feature: criterion 7.)*
- A profile cannot be moved to its own login in this release. A grown-up child or a dependent with a phone stays a profile under the holder's login. **(Proposed, decision.** *Why: Edge case: a child turns 18 or a dependent gets a phone. Separate logins are out of scope (out-of-scope 3).***)**
- A reminder for a dependent's visit is sent to the account holder's phone and names the dependent. **(Proposed, decision.** *Why: Edge case: reminders go to the holder's phone; who is told what is a business choice.***)**
- If saving a new profile fails, the app shows an error and keeps what the user typed. **(Proposed, default.** *Why: Criterion 2 allows a user to expect the profile quickly; a failed save should not lose input.***)**

**Integrations**

- Each submitted booking passes the patient's name, the patient's date of birth and the account holder's name to the clinic system. **(Proposed, default.** *Why: The clinic system must receive who the patient is; the content passed is a design choice.***)**
- The clinic's chart system is not changed beyond showing the booked patient's name. *(Accepted feature: out-of-scope 4.)*

**Permissions and audit**

- Only the account holder can add, edit or archive profiles under the login. Front-desk staff see the profile's name and date of birth on a booking but cannot edit the profile. **(Proposed, decision.** *Why: Who may edit or archive profiles affects privacy and data quality.***)**
- The app logs each profile creation, edit and archive with the account, the profile, the action and the time. **(Proposed, decision.** *Why: Profile changes alter which chart a booking opens, so they need a trail.***)**
- Each booking logs the profile selected and the account that made it. **(Proposed, default.** *Why: Wrong-record incidents need tracing to a profile.***)**

**Reporting**

- The team can see the number of bookings made for the account holder's own profile and for dependent profiles, and the number of profiles per login. **(Proposed, default.** *Why: Shows whether family bookings now use profiles.***)**
- The team can see the count of wrong-chart incidents and near-misses logged by the clinic, per month. **(Proposed, default.** *Why: The problem is the wrong-chart incidents, so they must stay visible.***)**

**Non functional**

- A newly added profile appears in the profile list within 5 seconds. *(Accepted feature: criterion 2.)*
- Profile scoping of appointments and records is enforced on the server, not only on the screen. **(Proposed, default.** *Why: Criterion 6 is a privacy promise; a screen-only check could leak records.***)**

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

- **Wrong-chart near-misses logged.** Baseline: Two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003] Target: 0 per month **(Proposed, default.** *Why: Patient safety: any wrong-chart event is a failure of this feature.***)**
- **Front-desk catch rate of patient-name mismatches on child bookings.** Baseline: Priya says she catches it about half the time. [M04-T019, M04-T020] Target: None yet, see the open items.
- **Share of family bookings that use a dependent profile instead of the notes box.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Profile creation time from submit to appearing in the list.** Baseline: No baseline in the evidence. Target: Within 5 seconds for 95% of submissions **(Proposed, default.** *Why: Criterion 2 sets 5 seconds; 95% is a usual way to measure it.***)**

## 6. Open items and dependencies

**Open items**

- Can anyone using a shared login switch to any profile, or does a profile need a PIN or other lock, so a partner cannot open the other's records? **(Proposed, open question.** *Why: Couples share one phone, and criteria 5 and 6 only filter by selected profile.***)**
- How will records already mixed under a couple's shared login be split between the two people, and who does it? **(Proposed, open question.** *Why: Edge case: couples with mixed records; automatic migration is out of scope.***)**
- Does the clinic system find a chart from the patient's name and date of birth, or does it need an ID that the app must send? **(Proposed, open question.** *Why: The chart must open for the right person.***)**
- Which channel carries reminders (SMS, push or both), and what exact wording names the dependent? **(Proposed, open question.** *Why: The reminder channel is not stated anywhere.***)**
- What should happen when a dependent wants to move to their own login, given separate logins are out of scope for now? **(Proposed, open question.** *Why: Edge case: a child turns 18 or a dependent wants their own login.***)**
- Set a target for the metric "Front-desk catch rate of patient-name mismatches on child bookings". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Share of family bookings that use a dependent profile instead of the notes box". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The clinic system must be able to show the booked patient's name and the account holder's name as separate fields. **(Proposed, default.** *Why: Criterion 3 needs the clinic system to show patient and account holder apart, and out-of-scope 4 limits other changes.***)**
- Existing records and appointments must be stored per person so each can attach to a profile. **(Proposed, default.** *Why: Criteria 4, 5 and 6 need records tied to a profile.***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- Reminders are sent in one big batch at the top of the hour. [M07-T003, M07-T004]
- The SMS provider queues the batch, and the tail end can take two hours on busy mornings. [M07-T003, M07-T004]
- Appointment times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]

**Challenges**

- The SMS provider logs show that about one in five reminders goes out more than an hour after its scheduled time. [M07-T002]
- One patient says a reminder arrived two hours after her appointment had started. [M01-T009, M01-T010]
- One parent says a child's vaccination reminder came the evening after the slot, and the next slot was three weeks away. [M03-T019, M03-T020]
- Two tickets report wrong content in a reminder: one shows 3pm where the app shows 2:30, and one names Thursday for a Wednesday appointment. [T-009, T-047]
- One patient who travels for work says reminders arrive about 5 hours off, without any change to a setting. [T-038]
- One ticket reports a reminder arriving at 2 am and waking the whole house. [T-023]
- One ticket reports a push notification arriving the next morning. [T-027]
- Priya says patients report not getting reminders or getting them late, which is a no-show and money lost, and she cannot see why. [M04-T029, M04-T030, M04-T031, M04-T032]
- Support had 18 escalations, about half 'late' and half 'wrong time'. [M08-T018]
- Two interviewees have stopped relying on the app's reminders: one uses her own calendar, the other writes the date in a diary. [M01-T011, M01-T012, M02-T019, M02-T020]

**Opportunity**

- Asked for one wish, one patient says: make the reminder arrive when it says it will. [M01-T037, M01-T038]
- If reminders arrive before the appointment and show the right time, fewer patients miss visits and staff can trust the reminder as a safety net. **(Proposed, default.** *Why: Follows from fixing late and wrong reminders; no item measures it yet.***)**

## 2. Scope boundary

**In scope**

- Each reminder arrives at its scheduled time, before the appointment and not after it. *(Accepted feature: story 1.)*
- The reminder shows the appointment's correct time and day. *(Accepted feature: story 2.)*
- A reminder still unsent 30 minutes after its scheduled time is listed as delayed on a front-desk staff report. *(Accepted feature: criterion 7.)*
- A reminder due at 02:00 local time is held until 08:00 local time, unless the appointment starts before 10:00. *(Accepted feature: criterion 8.)*

**Out of scope**

- Out of scope: changing the SMS provider. *(Accepted feature: out-of-scope 1.)*
- Out of scope: calendar sync or adding appointments to a patient's own calendar. *(Accepted feature: out-of-scope 2.)*
- Out of scope: reducing the no-show rate in other ways, such as waitlists or overbooking. *(Accepted feature: out-of-scope 3.)*
- Out of scope: letting patients choose reminder channels or times. *(Accepted feature: out-of-scope 4.)*
- Out of scope: automatic rebooking of missed appointments. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The feature sends each reminder at its own scheduled time instead of in one batch at the top of the hour, and writes the time and date in the right time zone. **(Proposed, default.** *Why: Names the two fixes the feature needs.***)**
- A reminder that cannot go out before the appointment starts is not sent, and staff can see which reminders were late. **(Proposed, default.** *Why: Covers the late and the no-send cases in the criteria.***)**

Flow **(Proposed, decision.** *Why: Shows the cutoff check, the quiet-hour hold, the time-zone formatting and the delay flag on one path.***)**

```mermaid
flowchart TD
    start(["Reminder's scheduled time arrives"])
    checkStart{"Appointment already started?"}
    expired(["Mark expired, send nothing"])
    checkQuiet{"In quiet window, appointment not before 10:00?"}
    hold["Hold until 08:00 local time"]
    format["Write time, weekday, date in clinic zone with label"]
    handoff["Hand reminder to SMS provider"]
    checkHandoff{"Provider accepted it?"}
    sent(["Mark handed to provider"])
    checkDelay{"30 minutes past scheduled time?"}
    flag["List as delayed on staff report"]
    retry["Retry every 2 minutes, up to 3 times"]
    failed(["Mark failed after last retry"])
    start --> checkStart
    checkStart -->|"yes"| expired
    checkStart -->|"no"| checkQuiet
    checkQuiet -->|"yes"| hold
    hold --> checkStart
    checkQuiet -->|"no"| format
    format --> handoff
    handoff --> checkHandoff
    checkHandoff -->|"yes"| sent
    checkHandoff -->|"no"| checkDelay
    checkDelay -->|"yes"| flag
    checkDelay -->|"no"| retry
    flag --> retry
    retry -->|"retries left"| checkStart
    retry -->|"no retries left"| failed
```

## 4. Solution details

**Business rules**

- A dispatcher runs every minute, takes the reminders due at that minute and hands them to the SMS provider in small slices, replacing the top-of-hour batch. **(Proposed, decision.** *Why: The batch is the cause of the delay in the evidence; spreading the load is the direct fix.***)**
- The reminder shows the appointment time in the clinic's time zone with a zone label, and never uses the server's zone or the phone's current zone. **(Proposed, decision.** *Why: The criteria require the clinic's zone with a label; the phone's zone caused the 5-hour error reported.***)**
- The weekday and the date are worked out after converting the stored UTC time to the local zone, never from the UTC date. **(Proposed, default.** *Why: Weekday and date must come from local time, as criterion 4 expects.***)**
- Conversions use the IANA time zone rules for the appointment's date, so the offset is right on daylight saving change days. **(Proposed, default.** *Why: Standard way to handle daylight saving changes.***)**
- If a reminder could not be sent before the appointment start time, no reminder is sent once the start time passes. *(Accepted feature: criterion 6.)*
- The same cutoff and timing rules apply to every reminder channel, so SMS and push never disagree about whether a reminder was due. **(Proposed, decision.** *Why: A reminder after the start only confuses the patient; the same cutoff avoids conflicting signals across channels.***)**
- If an appointment is booked after its scheduled reminder time but before it starts, the reminder is sent at once, unless the hold rule applies. **(Proposed, decision.** *Why: Booking close to the start is an edge case in the feature; a late reminder is still useful if the visit has not started.***)**
- When an appointment is cancelled, its unsent reminder is cancelled. When it is rescheduled, the unsent reminder is rescheduled to the new time and the old one is cancelled. **(Proposed, decision.** *Why: A staff change to the appointment must not leave a stale reminder.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointment record, stored in UTC **(Proposed, default.** *Why: Base for the cutoff check and the time shown in the reminder.***)**
- The feature reads appointment.clinic_time_zone. Source: Clinic settings **(Proposed, default.** *Why: The zone in which the time, weekday and date are shown.***)**
- The feature reads patient.profile_time_zone. Source: Patient profile **(Proposed, decision.** *Why: Needed for criterion 3; its use against the clinic zone is an open question.***)**
- The feature reads and writes reminder.scheduled_at_utc. Source: Set when the appointment is booked or changed **(Proposed, default.** *Why: The time the dispatcher uses to pick the reminder up.***)**
- The feature reads and writes reminder.status. Source: Dispatcher and SMS provider status **(Proposed, default.** *Why: Holds the state of the reminder.***)**
- The feature writes reminder.handed_over_at_utc. Source: Dispatcher, when the provider accepts the message **(Proposed, default.** *Why: Measures the 5-minute handoff rule and the delayed flag.***)**
- The feature writes reminder.delivered_at_utc. Source: SMS provider delivery report **(Proposed, default.** *Why: Measures the 15-minute delivery rule.***)**
- The feature reads and writes reminder.retry_count. Source: Dispatcher **(Proposed, default.** *Why: Limits retries after a rejected handoff.***)**
- The feature writes reminder.delayed_flag. Source: Dispatcher, 30 minutes after the scheduled time **(Proposed, default.** *Why: Feeds the front-desk delayed report.***)**
- The feature reads and writes settings.quiet_window_and_threshold. Source: Admin settings screen **(Proposed, decision.** *Why: Holds the quiet window, the 10:00 exception and the delayed threshold.***)**

**States and transitions**

- Reminder states: scheduled, held, handed to provider, delivered, expired and failed. **(Proposed, default.** *Why: Needed so a tester can follow one reminder from creation to its end.***)**
- Scheduled moves to held when the due time falls in the quiet window and the appointment starts at or after 10:00. Held moves back to scheduled at 08:00 local time. **(Proposed, default.** *Why: Follows from criterion 8.***)**
- Scheduled moves to handed to provider when the provider accepts it. Scheduled or held moves to expired if the appointment start passes first. **(Proposed, default.** *Why: Follows from criteria 1 and 6.***)**
- Handed to provider moves to delivered when the provider reports delivery, or to failed when the provider reports it cannot deliver. **(Proposed, default.** *Why: Needs a provider delivery signal, which is an open question.***)**
- A delayed flag is set on any reminder not handed to the provider 30 minutes after its scheduled time. It does not change the state. **(Proposed, default.** *Why: Criterion 7 is a report condition, not a state; a flag avoids a state that overlaps others.***)**

**Configuration**

- An admin can set the quiet window and the earliest-appointment exception. Defaults: the window ends at 08:00 local time and the exception applies to appointments starting before 10:00. **(Proposed, decision.** *Why: Quiet-hour limits change what patients feel; criterion 8 gives only the 08:00 end and the 10:00 exception.***)**
- An admin can change the delayed-report threshold. Default: 30 minutes. **(Proposed, default.** *Why: Criterion 7 gives 30 minutes; a setting lets clinics tune it.***)**

**Exceptions**

- A patient whose phone is in another time zone gets the appointment time in the clinic's zone with its label, not a time shifted to the phone's zone. **(Proposed, default.** *Why: Edge case: patient who travels; the reminder follows criterion 5.***)**
- A reminder still unsent when the appointment starts, such as a 10:00 appointment at 11:40, is marked expired and not sent. **(Proposed, default.** *Why: Edge case: late end of the batch queue; follows criterion 6.***)**
- For an appointment near midnight where the UTC date and local date differ, the reminder shows the local weekday and date. **(Proposed, default.** *Why: Edge case: late evening or early morning appointment where the UTC and local dates differ.***)**
- If the provider rejects a handoff, retry every 2 minutes up to 3 times, only before the appointment starts. After the last retry the reminder is marked failed and listed on the staff report. **(Proposed, decision.** *Why: A retry rule is a business trade-off: more retries raise delivery but risk a late send.***)**
- A push notification that would arrive after the SMS for the same reminder, or after the appointment start, is not sent. **(Proposed, decision.** *Why: Edge case: push arrives the next morning while SMS arrives on time.***)**

**Integrations**

- The product hands reminders to an SMS provider, which queues them before delivery. [M07-T003, M07-T004]
- The product reads delivery status and times back from the SMS provider for each reminder, if the provider supplies them. **(Proposed, default.** *Why: Criterion 2 needs a delivery time, which only the provider can give.***)**

**Permissions and audit**

- Front-desk staff can view the delayed-reminder report for their clinic. They cannot edit reminders from it. **(Proposed, decision.** *Why: Staff need to see delays, but should not edit them.***)**
- Each state change of a reminder is logged with the reminder ID, the old and new state, and the UTC time. **(Proposed, default.** *Why: Staff cannot tell today why a reminder was late; a log answers that.***)**
- Reminder logs are kept for 90 days and then deleted. **(Proposed, decision.** *Why: Retention is a business choice; the logs contain appointment details.***)**

**Reporting**

- A front-desk report lists reminders that are delayed 30 minutes after their scheduled time. *(Accepted feature: criterion 7.)*
- A daily summary shows reminders scheduled, handed over within 5 minutes, delivered within 15 minutes, expired and failed. **(Proposed, default.** *Why: Gives the team the numbers behind the metrics and answers staff who cannot see why reminders fail.***)**

**Non functional**

- With 500 other reminders in the same hour, a reminder scheduled for 08:00 is handed to the SMS provider by 08:05. *(Accepted feature: criterion 1.)*
- With 1,000 reminders in one hour, at least 99% are delivered within 15 minutes of their scheduled time. *(Accepted feature: criterion 2.)*
- If the dispatcher stops, an alert is raised within 5 minutes and due reminders are picked up when it restarts, subject to the appointment cutoff. **(Proposed, default.** *Why: One dispatcher fault must not repeat the old failure of reminders stuck for hours.***)**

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

- **Share of reminders sent more than 1 hour after their scheduled time.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Under 1% **(Proposed, default.** *Why: Criterion 2 allows at most 1% beyond 15 minutes, so an hour late should be rarer still.***)**
- **Share of reminders delivered within 15 minutes of their scheduled time.** Baseline: No baseline in the evidence. Target: 99% or more **(Proposed, default.** *Why: Matches the accepted criterion 2.***)**
- **Reminders sent after the appointment start.** Baseline: No baseline in the evidence. Target: 0 **(Proposed, default.** *Why: Criterion 6 says none is sent after the start.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'. [M08-T018] Target: None yet, see the open items.
- **No-shows at appointments that had a reminder.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- When the clinic's time zone and the patient's profile time zone differ, which one is shown in the reminder? Criteria 3 and 5 name both. **(Proposed, open question.** *Why: Open fact that changes the build.***)**
- When does the quiet window start, and what time is an early-morning reminder sent when the appointment starts before 10:00: at its scheduled time, even at night? **(Proposed, open question.** *Why: Criterion 8 gives only the end of the hold.***)**
- Does the SMS provider return delivery receipts with times, or only a handoff acknowledgement? **(Proposed, open question.** *Why: Criterion 2 needs a delivery time.***)**
- Does the SMS provider limit how many messages we may send per minute? **(Proposed, open question.** *Why: A rate cap would limit how fast the dispatcher can hand over reminders.***)**
- Is the push notification part of this feature, or only SMS? **(Proposed, open question.** *Why: Push is reported late in a ticket but the criteria speak only of SMS.***)**
- How long before the appointment is a reminder scheduled, and is that the same for every appointment type? **(Proposed, open question.** *Why: The criteria show one example (08:00 for a 10:00 appointment) but no rule.***)**
- Set a target for the metric "Support escalations about late or wrong-time reminders". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "No-shows at appointments that had a reminder". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- Engineering can read the SMS provider logs, which show when each reminder went out. [M07-T002]
- Every appointment has a clinic time zone, and every patient profile has a time zone, both as IANA names such as Asia/Kolkata. **(Proposed, default.** *Why: Criteria 3 and 5 need a zone to format with.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- The front desk keeps a notebook and rings the next name when someone cancels. **(Proposed, to check.** *Why: Priya keeps a notebook and rings the next name, but no cited item says she is front desk staff.***)**
- One interviewee checks the app every morning when no slot is available. [M01-T025, M01-T026]
- One interviewee checks the app during lunch every day. [M03-T023, M03-T024]
- Front-desk staff keep a paper list because there is nothing in the app. [M04-T033, M04-T034]

**Challenges**

- One interviewee says they are usually too late when someone cancels. [M03-T023, M03-T024]
- One ticket says the writer checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]
- One ticket says the writer has been waiting for a physio slot since February. [T-053]
- One interviewee says pediatricians are always full and nobody tells you when a gap opens. [M03-T022]
- The notebook works but depends on one person, not on the system. [M04-T035, M04-T036]
- Support had about 35 chats this month asking about joining a list. [M08-T033, M08-T034]

**Opportunity**

- One interviewee wishes the app would tell them when something opens up with their doctor. [M01-T025, M01-T026]
- Cancellations are offered to waiting patients by the system, so no single staff member holds the list. **(Proposed, default.** *Why: Staff no longer need to phone names from a notebook, and the list survives staff changes.***)**

## 2. Scope boundary

**In scope**

- A patient can join the waitlist of a fully booked doctor for a chosen date window, such as the next 14 days. *(Accepted feature: story 1, criterion 1.)*
- A waiting patient gets a push notification naming the doctor and slot time when a matching slot opens. *(Accepted feature: story 2, criterion 3.)*
- Patients are notified in join order, one at a time, with a 30-minute turn each. *(Accepted feature: criterion 4, criterion 5.)*
- A patient can leave the waitlist. *(Accepted feature: criterion 7.)*
- Front-desk staff can see a doctor's waitlist in the staff view, in join order. *(Accepted feature: story 3, criterion 8.)*

**Out of scope**

- Not in scope: automatically booking a slot for the patient without their confirmation. *(Accepted feature: out-of-scope 1.)*
- Not in scope: suggesting other doctors or specialities when the chosen doctor is full. *(Accepted feature: out-of-scope 2.)*
- Not in scope: increasing doctor capacity or opening extra slots. *(Accepted feature: out-of-scope 3.)*
- Not in scope: alerts by SMS, WhatsApp or email. Push only in this version. *(Accepted feature: out-of-scope 4.)*
- Not in scope: importing the paper notebook entries into the system. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- When a doctor has no free slot in the next 30 days, the doctor's page offers 'Join waitlist'. When a free slot exists, the button is not shown. *(Accepted feature: story 1, story 4, criterion 2.)*
- When a slot opens, the earliest matching waiting patient gets a push and can book it. The entry then becomes Fulfilled. *(Accepted feature: story 2, criterion 4, criterion 6.)*
- The waitlist is kept in the system, and front-desk staff can view it instead of using a paper notebook. *(Accepted feature: story 3.)*

Flow **(Proposed, default.** *Why: Shows the join step and the one-at-a-time alert loop from the criteria.***)**

```mermaid
flowchart TD
    start(["Patient opens a doctor's page"])
    checkFree{"Free slot in next 30 days?"}
    noButton(["No waitlist button shown"])
    join["Patient joins with a date window, status Waiting"]
    slotOpens["A slot with that doctor opens"]
    findMatch{"Waiting patient whose window matches?"}
    release(["Slot goes to normal booking"])
    notify["Push to earliest matching patient"]
    booked{"Booked within 30 minutes?"}
    fulfilled(["Entry becomes Fulfilled"])
    nextName{"Another matching patient waiting?"}
    start --> checkFree
    checkFree -->|"yes, a free slot exists"| noButton
    checkFree -->|"no, fully booked"| join
    join --> slotOpens
    slotOpens --> findMatch
    findMatch -->|"no"| release
    findMatch -->|"yes"| notify
    notify --> booked
    booked -->|"yes"| fulfilled
    booked -->|"no, 30 minutes passed"| nextName
    nextName -->|"yes"| notify
    nextName -->|"no"| release
```

## 4. Solution details

**Business rules**

- Waiting patients are ordered by the time they joined. The earliest matching entry is notified first. *(Accepted feature: criterion 4.)*
- If the notified patient has not booked after 30 minutes, the next matching patient is notified for the same slot. *(Accepted feature: criterion 5.)*
- A slot matches an entry only if its date falls inside the entry's date window, counted from the day the patient joined. **(Proposed, default.** *Why: Alerts for slots outside the window would be noise, and the patient chose the window.***)**
- While a patient's 30-minute turn runs, the slot is held for that patient and cannot be booked by anyone else. **(Proposed, decision.** *Why: Without a hold, the notified patient can lose the slot to anyone browsing the app, so the 30-minute turn means little. A hold costs the doctor's slot staying empty longer.***)**
- A patient chooses a window of 7, 14 or 30 days when joining. **(Proposed, decision.** *Why: Patients need a limited choice so windows stay simple to match and explain.***)**
- A patient may have at most 3 active entries (Waiting or Notified) at one time. **(Proposed, decision.** *Why: Without a limit, patients could hold many places and block others. A cap changes what patients can do.***)**
- When no matching waiting patient is left, or none books, the slot is released to normal booking. **(Proposed, default.** *Why: A slot that nobody takes should return to normal booking rather than stay held.***)**

**Data**

- The feature writes waitlist_entry.id. Source: Created by the system when a patient joins **(Proposed, default.** *Why: Identifies each entry in logs and reports***)**
- The feature writes waitlist_entry.patient_id. Source: Signed-in patient **(Proposed, default.** *Why: Needed to notify the right patient and show their screen***)**
- The feature writes waitlist_entry.doctor_id. Source: Doctor's page the patient joined from **(Proposed, default.** *Why: Needed to match slots to entries***)**
- The feature writes waitlist_entry.window_start / window_end. Source: Join date and the window the patient chose **(Proposed, default.** *Why: Decides which opened slots match***)**
- The feature reads and writes waitlist_entry.status. Source: System, moved by the state rules **(Proposed, default.** *Why: Shown to patient and staff; drives alerts***)**
- The feature writes waitlist_entry.joined_at. Source: System clock at join **(Proposed, default.** *Why: Sets the order of notification and the staff view***)**
- The feature reads and writes waitlist_entry.notified_slot_id and notified_at. Source: System when a push is sent **(Proposed, default.** *Why: Runs the 30-minute turn and logs the alert***)**
- The feature reads and writes waitlist_entry.turn_expires_at. Source: notified_at plus the configured turn length **(Proposed, default.** *Why: Tells the system when to pass the slot to the next name***)**
- The feature reads and writes slot.start_time and slot.status. Source: Booking system **(Proposed, default.** *Why: Needed to match windows, apply the late-slot cut-off, and hold or release the slot***)**
- The feature reads doctor.free_slot_count_30_days. Source: Booking system **(Proposed, default.** *Why: Decides whether 'Join waitlist' is shown***)**
- The feature reads patient.push_enabled and device token. Source: Patient's phone via the app **(Proposed, default.** *Why: Needed to send the alert and warn if push is off***)**

**States and transitions**

- States of an entry: Waiting, Notified, Fulfilled, Expired. 'Leave waitlist' removes the entry. **(Proposed, default.** *Why: A new entry starts in Waiting (criterion 1).***)**
- Waiting becomes Notified when a matching slot opens and this patient is first in line. The push is sent at that moment. **(Proposed, default.** *Why: Follows criterion 3 and 4; Notified is needed to run the 30-minute turn.***)**
- Notified becomes Fulfilled when the patient books the offered slot within the 30 minutes. **(Proposed, default.** *Why: Follows criterion 6.***)**
- Notified returns to Waiting, with the original join time, when 30 minutes pass without a booking. **(Proposed, decision.** *Why: Whether a patient who misses one slot keeps their place changes how fair the queue feels. Keeping the place is the gentler choice.***)**
- Waiting becomes Expired when the date window ends. Expired entries get no alerts. **(Proposed, default.** *Why: Entries must not live forever.***)**

**Configuration**

- An admin can change the turn length. The default is 30 minutes. **(Proposed, default.** *Why: The turn length is already set by the feature, but a business owner may want to tune it.***)**
- An admin can change the date window choices (default 7, 14, 30 days) and the cap on active entries per patient (default 3). **(Proposed, default.** *Why: Makes the cap and windows changeable without a release.***)**
- No alert is sent when the slot starts in under 60 minutes. The slot goes to normal booking. **(Proposed, decision.** *Why: A slot opening minutes before start gives no time to book. The cut-off changes how many alerts patients get.***)**

**Exceptions**

- A cancelled slot outside a patient's date window sends that patient no alert and does not change their entry. **(Proposed, default.** *Why: Edge case: slot outside the window.***)**
- If two patients try to book the same freed slot, the first confirmed booking wins. The other sees 'Slot no longer available' and keeps their waitlist entry. **(Proposed, default.** *Why: Edge case: two patients book the same slot. One booking must win.***)**
- If the patient's push is off, the app warns them when they join. The turn still runs for 30 minutes and then passes to the next name. There is no other channel. **(Proposed, decision.** *Why: Edge case: push turned off. Push is the only channel (out-of-scope 4), so the system can only warn.***)**
- A patient already Waiting or Notified for a doctor who taps 'Join waitlist' sees the existing entry. No second entry is created. **(Proposed, default.** *Why: Edge case: duplicate join.***)**
- When a patient books any regular slot with the same doctor, their entry for that doctor is closed as Fulfilled and sends no more alerts. **(Proposed, decision.** *Why: Edge cases: stale entry, and a booking made outside the waitlist. A patient who has a slot may no longer want alerts, but they might still want an earlier one.***)**
- If staff book a freed slot for someone by phone, the slot is no longer open, and any waiting patient with a pending alert sees 'Slot no longer available'. **(Proposed, default.** *Why: Edge case: front desk phones a name from the old notebook. Staff book through the normal system, so the slot is not open any more.***)**

**Integrations**

- The booking system tells the waitlist when a slot opens, with doctor, slot time and slot ID. The waitlist tells the booking system to hold or release a slot. **(Proposed, default.** *Why: The feature needs the booking system's cancellations to start an alert.***)**
- The app's push notification service sends each alert with doctor name, slot time and a link to book. **(Proposed, default.** *Why: Push is the only alert channel (out-of-scope 4).***)**

**Permissions and audit**

- A patient sees and changes only their own entries. **(Proposed, decision.** *Why: Patients' entries are personal health-related data.***)**
- Front-desk staff can open a doctor's waitlist in the staff view and see patient names in join order with join date and time. *(Accepted feature: criterion 8.)*
- Staff have read-only access to the waitlist. They cannot add or remove entries. **(Proposed, decision.** *Why: Who can edit the list matters if staff handle phone callers. The feature only requires viewing.***)**
- Every join, leave, notification, booking, expiry and slot hold is logged with entry ID, patient ID, doctor ID, slot ID and time. **(Proposed, default.** *Why: Needed to settle disputes about who was notified first.***)**

**Reporting**

- Report, by doctor and week: entries joined, entries by final status, alerts sent, and slots booked from an alert. **(Proposed, default.** *Why: The team needs to see if the waitlist is used and works.***)**
- Report the number of Waiting entries per doctor, so the business can see which doctors have the longest demand. **(Proposed, default.** *Why: Shows whether doctors with long waits need more capacity, which is out of scope here but a business signal.***)**

**Non functional**

- A push for an opened slot reaches the first waiting patient within 2 minutes of the cancellation. *(Accepted feature: criterion 3.)*
- Booking a slot and holding it must be one atomic step, so a slot can never be booked twice. **(Proposed, default.** *Why: Two people must never both get the same slot (edge case).***)**
- All times are stored in UTC and shown in the patient's local time. **(Proposed, default.** *Why: Store in UTC to avoid time zone errors in 30-minute turns and window ends.***)**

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

- **Support chats asking for a waitlist per month.** Baseline: About 35 chats this month [M08-T033, M08-T034] Target: 18 or fewer a month **(Proposed, decision.** *Why: Halving the chats would show the in-app option works, but no item says patients stop asking once it exists.***)**
- **Share of alerts delivered within 2 minutes of the cancellation.** Baseline: No baseline in the evidence. Target: 95% of alerts **(Proposed, default.** *Why: Criterion 3 sets 2 minutes. 95% allows for push delays outside our control.***)**
- **Share of alerts where the slot is booked within the 30-minute turn.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Entries that end Fulfilled out of all entries that end.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- Is the slot held for the notified patient during their 30 minutes, or can anyone book it? **(Proposed, open question.** *Why: The turn rule needs a clear answer on holds.***)**
- Which date windows can a patient choose: 7, 14 and 30 days, or something else? **(Proposed, open question.** *Why: The window choices are only illustrated in the feature.***)**
- Should staff be able to add a patient who phones in to the waitlist, or only view it? **(Proposed, open question.** *Why: The feature does not say what to do with the phone callers.***)**
- How long are Fulfilled, Expired and removed entries and their logs kept? **(Proposed, open question.** *Why: Retention of patient data must be settled before build.***)**
- What is the shortest time before a slot starts at which an alert still makes sense? **(Proposed, open question.** *Why: Cut-off for late slots is a business choice.***)**
- How many waitlist entries and cancellations per day do we expect? **(Proposed, open question.** *Why: Sizing needs volumes nobody has given.***)**
- Set a target for the metric "Share of alerts where the slot is booked within the 30-minute turn". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Entries that end Fulfilled out of all entries that end". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The app can already send push notifications and knows whether each patient has them turned on. **(Proposed, default.** *Why: The feature depends on push working.***)**
- The booking system reports a cancelled slot as soon as it happens and supports holding a slot. **(Proposed, default.** *Why: Alerts start from cancellations.***)**
- A staff view of doctors exists where the waitlist screen can be added. **(Proposed, default.** *Why: Criterion 8 needs the staff view to exist.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- One patient found the payment page stuck on a spinner, pressed Pay again, and saw two pending charges on their statement. [T-022]
- A patient who is charged twice has to go to their bank or to support: one asks whether they must call their bank, and another says the bank told them to talk to the merchant. [T-022, T-037]

**Challenges**

- Four tickets report a patient charged twice for the same copay or appointment. [T-022, T-002, T-037, T-049]
- One patient says this is the second double charge in two months and asks why it keeps happening. [T-049]
- One patient asks when the refund will arrive, and says the bank tells them to talk to the merchant. [T-037]

**Opportunity**

- If the feature works, patients stop paying twice, and the rare duplicate that still happens is refunded without the patient contacting their bank or support. **(Proposed, default.** *Why: Follows from the feature goal; no item measures the effect.***)**

## 2. Scope boundary

**In scope**

- The Pay button stops accepting taps once a payment is submitted. *(Accepted feature: story 1.)*
- Only one charge is created for one copay or appointment, including when a second payment comes from a new page load. *(Accepted feature: story 2, criterion 3.)*
- A duplicate charge is refunded automatically and the patient is told. *(Accepted feature: story 3, criterion 5, criterion 6.)*
- The payment page shows the status of an earlier attempt before offering Pay. *(Accepted feature: story 4, criterion 4, criterion 7.)*
- Duplicates that happened before this feature ships are found and refunded by a one-time sweep. **(Proposed, decision.** *Why: Edge case lists a patient charged twice before the fix ships; it changes build effort and refund cost.***)**

**Out of scope**

- Speeding up refunds after appointment cancellation is out of scope. *(Accepted feature: out-of-scope 1.)*
- Double-booking of appointment slots is out of scope. *(Accepted feature: out-of-scope 2.)*
- Changing payment providers or adding payment methods is out of scope. *(Accepted feature: out-of-scope 3.)*
- Fixing the root cause of the payment page hanging on a spinner is out of scope. *(Accepted feature: out-of-scope 4.)*
- Handling disputes or chargebacks filed with the patient's bank is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The payment page disables Pay after one tap, and the system allows only one charge for one copay on one appointment. *(Accepted feature: story 1, story 2.)*
- If a duplicate charge still happens, the system refunds it, tells the patient, and shows the payment status on screen. *(Accepted feature: story 3, story 4.)*

Flow **(Proposed, default.** *Why: Shows the check before a charge, the three provider outcomes, and the refund path when a duplicate still gets through.***)**

```mermaid
flowchart TD
    start(["Patient opens payment page"])
    checkStatus{"Earlier attempt for this appointment's copay?"}
    endPaid(["Show paid, no Pay button"])
    endPending(["Show pending status, Pay disabled"])
    tapPay["Patient taps Pay, button disables, one charge sent"]
    providerReply{"Provider reply within 30 seconds?"}
    endDeclined(["Show failed, patient may pay again"])
    endTimeout(["Keep pending, show status on reopen"])
    recordPaid["Record payment as paid"]
    detectDup{"Second successful charge for same copay?"}
    endOk(["Done, one charge"])
    startRefund["Start refund of second charge within 1 business day"]
    notify["Message patient within 15 minutes"]
    endRefunded(["Duplicate refunded and patient told"])
    start --> checkStatus
    checkStatus -->|"paid"| endPaid
    checkStatus -->|"pending"| endPending
    checkStatus -->|"none or failed"| tapPay
    tapPay --> providerReply
    providerReply -->|"approved"| recordPaid
    providerReply -->|"declined"| endDeclined
    providerReply -->|"no reply"| endTimeout
    recordPaid --> detectDup
    detectDup -->|"no"| endOk
    detectDup -->|"yes"| startRefund
    startRefund --> notify
    notify --> endRefunded
```

## 4. Solution details

**Business rules**

- The server, not the page, enforces one charge per copay: it checks for an earlier pending or paid attempt before it creates a charge. **(Proposed, default.** *Why: Disabling the button alone cannot stop a second page load, tab or device, so the check must sit on the server.***)**
- Each charge request carries a unique key built from the appointment ID and the copay, and the system creates at most one non-failed charge per key. **(Proposed, default.** *Why: Two taps or two tabs can arrive at the same moment, so a check-then-write is not safe.***)**
- After a 30-second timeout the Pay button stays disabled and the page shows the attempt as pending until the provider's answer is known. **(Proposed, decision.** *Why: The page can only tell the patient what it knows; guessing 'failed' risks a second charge.***)**
- A failed attempt, such as a declined card, does not block a new attempt: one new charge is created when the patient pays again. *(Accepted feature: criterion 8.)*
- Two appointments with the same copay on the same day are separate payments and are never treated as duplicates of each other. **(Proposed, default.** *Why: Same-day copays on different appointments are separate payments per the edge cases; the key must include the appointment.***)**
- A duplicate is two successful charges for the same copay on the same appointment. Detection runs after each successful charge and in a daily sweep. **(Proposed, decision.** *Why: Catches duplicates that get past the check, and the pre-fix ones; timing is a cost and speed trade-off.***)**
- The refund covers the full amount of the later of the two charges, and the earlier charge stands. **(Proposed, default.** *Why: A partial refund would leave the patient out of pocket.***)**
- The refund of the second charge starts within 1 business day without the patient asking. *(Accepted feature: criterion 5.)*

**Data**

- The feature reads payment.appointment_id. Source: Payment page and appointment record **(Proposed, default.** *Why: Ties each charge to one appointment so duplicates are told apart from separate payments.***)**
- The feature writes payment.request_key. Source: Built by the system from the appointment ID and the copay **(Proposed, default.** *Why: Lets the server and the provider accept only one charge per copay.***)**
- The feature reads and writes payment.status. Source: Provider response and the system **(Proposed, default.** *Why: Drives the Pay button and the status shown on the page.***)**
- The feature reads and writes payment.amount. Source: Appointment copay **(Proposed, default.** *Why: Needed for the charge and for the refund message.***)**
- The feature reads and writes payment.provider_charge_id. Source: Payment provider **(Proposed, default.** *Why: Needed to look up status and to refund the second charge.***)**
- The feature writes payment.submitted_at. Source: System clock, stored in UTC **(Proposed, default.** *Why: Decides which of two charges is the second, and when the timeout passes.***)**
- The feature writes refund.charge_id. Source: Duplicate detection **(Proposed, default.** *Why: Records which charge is being refunded.***)**
- The feature reads and writes refund.status. Source: Payment provider **(Proposed, default.** *Why: Tracks refund started, refunded or failed, for retries and the report.***)**
- The feature writes refund.created_at. Source: System clock, stored in UTC **(Proposed, default.** *Why: Measures the 1-business-day refund target and starts the 15-minute message clock.***)**
- The feature writes refund.notified_at. Source: Patient messaging service **(Proposed, default.** *Why: Shows the patient was told within 15 minutes.***)**
- The feature reads patient.contact. Source: Patient profile **(Proposed, default.** *Why: Needed to send the refund message.***)**

**States and transitions**

- A payment attempt is in one of these states: pending, paid, failed, refund started or refunded. **(Proposed, default.** *Why: Names the attempt states the rules above rely on.***)**
- Pending moves to paid when the provider confirms the charge, and to failed when the provider declines it. A timeout leaves it pending. **(Proposed, default.** *Why: Defines how an attempt leaves pending.***)**
- Paid moves to refund started when the charge is found to be the second successful charge for the same copay. Refund started moves to refunded when the provider confirms the refund. **(Proposed, default.** *Why: Defines how a duplicate is closed out.***)**
- Only failed or no attempt allows a new Pay. Pending and paid show no Pay button. **(Proposed, default.** *Why: Failed attempts must be retryable (criterion 8); paid and pending ones must not be.***)**

**Configuration**

- An admin can switch automatic refunds off. The default is on. While it is off, detected duplicates go to a support queue. **(Proposed, decision.** *Why: A switch limits harm if the detector wrongly flags a charge.***)**
- The request timeout is a setting. The default is 30 seconds. **(Proposed, default.** *Why: Value comes from criterion 4; keeping it a setting lets the team tune it.***)**

**Exceptions**

- If the page hangs and the first charge has already gone through, a second tap or reload finds the earlier attempt, creates no charge, and shows its status. **(Proposed, default.** *Why: First edge case: spinner hangs but the charge went through.***)**
- If the bank returns the patient to the page and the payment is already recorded, the page shows paid with no Pay button. *(Accepted feature: criterion 7.)*
- If the bank returns the patient before the payment is recorded, the page shows pending and no Pay button until the provider confirms or declines. **(Proposed, decision.** *Why: The return page can load before the provider's confirmation arrives; offering Pay then recreates the duplicate.***)**
- If the patient opens the page in a second tab or on a second device and pays while the first attempt is pending, the second payment is rejected and no charge is created. *(Accepted feature: criterion 3.)*
- If two requests for the same copay arrive at the same moment, one is accepted and the other is rejected as a duplicate. **(Proposed, default.** *Why: Two near-simultaneous requests must still give one charge.***)**
- If the provider fails to create a refund, the system retries once a day for 3 days, then sends the case to support. **(Proposed, decision.** *Why: A refund retry rule is a business trade-off between patient wait and support load.***)**
- If the duplicate check cannot run because a system is down, the payment is refused with a try-again-later message instead of being created unchecked. **(Proposed, decision.** *Why: If the duplicate check cannot run, creating a charge anyway reopens the problem.***)**

**Integrations**

- The payment provider receives the charge request with its unique key, and is asked for charge status and for refunds. It returns the charge ID and result. **(Proposed, default.** *Why: The feature depends on the provider for charge, status and refund calls; the evidence does not describe its abilities.***)**
- A patient messaging service sends the refund message with the amount and the appointment. **(Proposed, default.** *Why: Criterion 6 requires a message but names no channel.***)**

**Permissions and audit**

- A patient sees only the payment status of their own appointments. **(Proposed, default.** *Why: Payment data is private health-adjacent data.***)**
- Support staff can view duplicate and refund records but cannot start or cancel a refund by hand. **(Proposed, decision.** *Why: Who can see and act on money movements is a business risk choice.***)**
- The system logs each rejected duplicate, each detection, each refund start and each message sent, with the appointment ID, charge IDs, amount and time. **(Proposed, default.** *Why: Support needs a record to answer 'why did this happen'.***)**

**Reporting**

- A weekly report shows duplicate payments rejected, duplicate charges detected, refunds started, time from detection to refund, and patients with more than one duplicate. **(Proposed, default.** *Why: Shows whether the fix works and whether the same patients are hit again, as one ticket reports.***)**

**Non functional**

- A refund starts within 1 business day of detection. *(Accepted feature: criterion 5.)*
- The refund message reaches the patient within 15 minutes of the refund being created. *(Accepted feature: criterion 6.)*
- No volume figure is given, so the build needs no special capacity beyond the current payment load. **(Proposed, default.** *Why: No item gives payment volume, so no throughput number is set.***)**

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

- **New duplicate charges for one copay per week.** Baseline: No baseline in the evidence. Target: 0 duplicate charges created after launch **(Proposed, default.** *Why: The feature exists to stop them; any that remain show a gap.***)**
- **Duplicate charges refunded within 1 business day of detection.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 5 sets 1 business day with no exceptions.***)**
- **Refund messages sent within 15 minutes of the refund being created.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 6 sets 15 minutes with no exceptions.***)**
- **Support tickets about being charged twice.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Patients with more than one duplicate charge.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- Which channel should carry the refund message: SMS, email or in-app? **(Proposed, open question.** *Why: Decides whether the refund message is sent by SMS, email, push or another channel.***)**
- How long may an attempt stay pending before the system asks the provider for its final result or treats it as failed? **(Proposed, open question.** *Why: Decides whether pending can stay open and how long the patient waits.***)**
- How far back should the one-time sweep look for duplicates made before this fix? **(Proposed, open question.** *Why: Sets the size of the one-time refund sweep.***)**
- Does the provider keep any fee when a charge is refunded, and who bears it? **(Proposed, open question.** *Why: A cost the business pays on every refund.***)**
- Is the on-screen status enough for patients, or do they also need an explanation of why a duplicate happened? **(Proposed, open question.** *Why: Story 4 assumes status answers 'why does this keep happening'; no item asks for a status screen.***)**
- Set a target for the metric "Support tickets about being charged twice". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Patients with more than one duplicate charge". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The payment provider must accept a unique request key and allow lookup of charge status and creation of refunds. **(Proposed, default.** *Why: The one-charge-per-key rule depends on provider support.***)**
- A working contact method for each patient must exist for the refund message. **(Proposed, default.** *Why: The refund message needs a way to reach the patient.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- At each visit, staff ask for the insurance card and photocopy it. [D10-P009]
- Staff type the policy number and group from the card into the billing screen. [D10-P009]

**Challenges**

- The app cannot save or send insurance details. [D10-P009]
- Because nothing is saved, the typing is repeated at every visit. [D10-P009]

**Opportunity**

- Once details are saved, staff type them once and then only check them against the card at later visits. **(Proposed, default.** *Why: Typing errors are named in the problem but no evidence item shows them, so this is an expected gain, not a finding.***)**

## 2. Scope boundary

**In scope**

- Front-desk staff can save a patient's insurance policy number and group once on the patient record. *(Accepted feature: story 1.)*
- The billing screen shows the saved policy number and group automatically. *(Accepted feature: story 2, criterion 2, criterion 3.)*
- Front desk can change saved details, and the next billing screen shows the new values. *(Accepted feature: criterion 4.)*
- Front desk can overwrite the pre-filled values for one visit, and that visit's billing record keeps the overwritten values. *(Accepted feature: criterion 7.)*

**Out of scope**

- Out of scope: scanning the card or reading it with OCR to fill the fields. *(Accepted feature: out-of-scope 1.)*
- Out of scope: checking with the insurer that the policy is active or what it covers. *(Accepted feature: out-of-scope 2.)*
- Out of scope: patients entering or uploading their own insurance details. *(Accepted feature: out-of-scope 3.)*
- Out of scope: storing a photo or image of the card in place of the photocopy. *(Accepted feature: out-of-scope 4.)*
- Out of scope: sending insurance details to external systems outside the billing screen. *(Accepted feature: out-of-scope 5.)*
- Out of scope for this release: a second (secondary) policy. Only one set of policy number and group is stored per patient. **(Proposed, decision.** *Why: Secondary policies are raised as an edge case but not in the stories; keeping one set limits the build.***)**

## 3. Solution overview

- The patient record has an insurance form where front desk enters a policy number and group and saves them as the patient's insurance details. *(Accepted feature: story 1, criterion 1.)*
- When the billing screen opens, it fills the policy number and group from the saved details. If nothing is saved, both fields are empty and accept typing. *(Accepted feature: story 2, criterion 5.)*
- Pre-filled values stay editable. Staff compare them with the card and correct them if needed before completing billing. **(Proposed, default.** *Why: Keeps the billing screen the place where the card is checked against the screen on the day.***)**

Flow **(Proposed, default.** *Why: Shows the save path, then the billing path with pre-fill, empty fields and per-visit overwrite.***)**

```mermaid
flowchart TD
    start(["Front desk opens patient record"])
    enterDetails["Enter policy number and group, tap Save"]
    policyBlank{"Policy number blank?"}
    showError["Show error naming policy number field"]
    saveDetails["Save details on patient record"]
    openBilling["Open billing screen for a visit"]
    hasSaved{"Saved insurance on record?"}
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty fields for typing"]
    cardMatches{"Does card match shown values?"}
    overwrite["Staff overwrite values for this visit"]
    completeBilling["Complete billing, store values on visit record"]
    done(["Billing recorded"])
    start --> enterDetails
    enterDetails --> policyBlank
    policyBlank -->|"yes"| showError
    showError --> enterDetails
    policyBlank -->|"no"| saveDetails
    saveDetails -->|"at a later visit"| openBilling
    openBilling --> hasSaved
    hasSaved -->|"yes"| prefill
    hasSaved -->|"no"| emptyFields
    prefill --> cardMatches
    cardMatches -->|"yes"| completeBilling
    cardMatches -->|"no"| overwrite
    overwrite --> completeBilling
    emptyFields -->|"staff type values"| completeBilling
    completeBilling --> done
```

## 4. Solution details

**Business rules**

- Policy number is required to save. Group is optional and may be saved blank. **(Proposed, decision.** *Why: Criterion 6 only names the policy number; it is unclear whether group may be blank.***)**
- Policy number and group accept letters, digits, spaces and dashes. They are saved exactly as typed, except that leading and trailing spaces are trimmed. **(Proposed, default.** *Why: Edge case on letters, spaces and dashes: stripping would make saved values differ from the card.***)**
- Overwriting a pre-filled value on the billing screen changes only that visit's billing record. Saved details change only when staff save the insurance form on the patient record. **(Proposed, decision.** *Why: Criterion 7 stores the overwrite on the visit; whether it also changes the saved details is a trade-off between speed and silent changes.***)**
- Each patient has their own saved insurance details. Two patients on one family policy are entered separately, and editing one does not change the other. **(Proposed, decision.** *Why: Family members share a policy; separate copies avoid one patient's edit changing another's record without notice.***)**

**Data**

- The feature reads patient.id. Source: The patient record that is open **(Proposed, default.** *Why: Links saved insurance and the billing screen to one patient.***)**
- The feature reads and writes insurance.policy_number. Source: Typed by front desk on the patient record insurance form **(Proposed, default.** *Why: The value saved once and pre-filled at later visits.***)**
- The feature reads and writes insurance.group. Source: Typed by front desk on the patient record insurance form **(Proposed, default.** *Why: The second saved value to pre-fill.***)**
- The feature writes insurance.updated_at. Source: System time at save **(Proposed, default.** *Why: Shows how old the saved details are and supports the log.***)**
- The feature writes insurance.updated_by. Source: The signed-in front-desk user **(Proposed, default.** *Why: Needed for the change log.***)**
- The feature reads and writes billing.policy_number. Source: Pre-filled from insurance.policy_number; staff may overwrite for the visit **(Proposed, default.** *Why: Stores the value used for that visit (criterion 7).***)**
- The feature reads and writes billing.group. Source: Pre-filled from insurance.group; staff may overwrite for the visit **(Proposed, default.** *Why: Stores the group used for that visit (criterion 7).***)**

**States and transitions**

- State "No saved insurance": the patient has no saved policy number. The billing screen fields are empty. **(Proposed, default.** *Why: Names the two states the pre-fill depends on.***)**
- State "Saved insurance": the patient has a saved policy number and group. The billing screen pre-fills them. **(Proposed, default.** *Why: Names the second state.***)**
- Transition: "No saved insurance" moves to "Saved insurance" when front desk saves a valid insurance form. A failed save leaves the state unchanged. **(Proposed, default.** *Why: Transition from criterion 1 and 6.***)**
- Transition: "Saved insurance" stays in the same state with new values when front desk edits and saves the form. **(Proposed, default.** *Why: Transition from criterion 4.***)**

**Configuration**

- No admin settings in this release. Pre-fill is always on and the required field is fixed. **(Proposed, default.** *Why: No admin choice is needed to build the feature; fewer settings means less to maintain.***)**

**Exceptions**

- If the card shows a different policy number than the pre-filled one, staff overwrite it on the billing screen. The saved details stay unchanged until staff update them on the patient record. **(Proposed, default.** *Why: Edge case: insurer changed and card differs from saved value.***)**
- If the patient has no card and nothing is saved, the fields stay empty and billing can be completed without insurance details. **(Proposed, default.** *Why: Edge case: no card and nothing saved. Billing must not be blocked.***)**
- A billing screen already open keeps the values it loaded. New saved details appear the next time a billing screen opens for that patient. **(Proposed, decision.** *Why: Edge case: edit while another user has billing open. Which value the open screen holds affects what is billed.***)**
- If Save fails because the policy number is blank, the error names the policy number field and keeps what the user already typed in the other field. **(Proposed, default.** *Why: Criterion 6 gives the error; this adds that typed input is not lost.***)**
- If two staff save the insurance form for the same patient at nearly the same time, the later save wins and both saves are logged. **(Proposed, decision.** *Why: Two staff saving at once could lose an edit.***)**

**Integrations**

- No other system is involved. Insurance details stay inside the app and are shown only on the billing screen. *(Accepted feature: out-of-scope 5.)*

**Permissions and audit**

- Front-desk users can view and edit saved insurance details. Other roles can see them only where they already see billing screens. **(Proposed, decision.** *Why: Policy numbers are personal data; access should match who needs them.***)**
- Each save is logged with the patient, the user, the time, and the old and new values. **(Proposed, decision.** *Why: A change history helps settle billing disputes.***)**

**Reporting**

- Report the number of patients with saved insurance, and the number of billing records where staff overwrote a pre-filled policy number or group. **(Proposed, default.** *Why: Shows whether staff use the saved values or still retype them.***)**

**Non functional**

- Pre-filled values appear within 1 second of the billing screen opening. **(Proposed, default.** *Why: Pre-fill should not slow billing; one second is a common limit for a lookup.***)**
- Saved policy numbers are stored encrypted, like other patient data in the app. **(Proposed, default.** *Why: Insurance numbers are sensitive.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Share of billing screens for patients with saved insurance that open pre-filled.** Baseline: No baseline in the evidence. Target: At least 95% **(Proposed, default.** *Why: Pre-fill should work nearly every time saved details exist; a miss means a fault.***)**
- **Share of billing records where staff overwrote the pre-filled policy number or group.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Time front desk spends entering insurance details per visit.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- Is group required to save, or only the policy number? **(Proposed, open question.** *Why: Blocks the group rule.***)**
- Do patients often have both a primary and a secondary policy, and is one set of fields enough for now? **(Proposed, open question.** *Why: Edge case on two policies; changes the data model.***)**
- How long are saved insurance details kept, and are they deleted when a patient record is closed? **(Proposed, open question.** *Why: Retention affects privacy and storage.***)**
- Do staff still photocopy the card after this release, or does the SOP step change? **(Proposed, open question.** *Why: Photocopy step is in the SOP but the feature does not say whether it stays.***)**
- Set a target for the metric "Share of billing records where staff overwrote the pre-filled policy number or group". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Time front desk spends entering insurance details per visit". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- A billing screen where staff type the policy number and group already exists. [D10-P009]
- The patient record must have room for an insurance form and for the saved policy number and group. **(Proposed, default.** *Why: The saved details need a place to live and be edited.***)**
