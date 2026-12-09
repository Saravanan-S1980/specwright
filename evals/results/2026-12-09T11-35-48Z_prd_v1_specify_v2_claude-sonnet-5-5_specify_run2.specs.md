# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today one phone number is one account, and the account is treated as one person. [M03-T003, M03-T004, D09-P002]
- A parent or carer booking for someone else types that person's name into a notes box, and the booking itself records only the account holder. [M03-T005, M03-T006, D09-P002]
- The front-desk procedure tells staff to check that the patient name on a child's booking matches the person present, and to correct the record before the doctor opens the chart. [D10-P010]
- Couples who share a phone also share one login. [D09-P004]

**Challenges**

- The front desk sometimes opens the wrong chart, and two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- One interviewee, Priya, says that when a mother books for a child and the record says the mother, she catches it about half the time. [M04-T019, M04-T020]
- One parent says the wrong record comes up maybe every third visit, and once the doctor started to prescribe for her, not for her child. **(Proposed, decision.** *Why: The question 'How often does that happen?' points to the uncited M03-T008, where the wrong records are pulled up; the sentence should cite M03-T008 too.***)**
- Two chart mix-ups reached the clinic's complaints desk, and both were bookings made by a parent where the patient's name was only in a notes field. [M08-T030, M08-T031]
- One customer says that when she booked for her daughter, the clinic called her own name and pulled up her own records, and they lost 20 minutes. [T-040]
- One parent says separate accounts do not work for her because her children have no phone numbers and her mother-in-law does not use a phone. [M03-T013, M03-T014]
- Couples sharing one login can see each other's appointments and records, which one customer calls very awkward for a gynae visit. [T-050, D09-P004]

**Opportunity**

- One parent says that if she could change one thing, it would be adding her family, and she can live with everything else. [M03-T039, M03-T040]
- If the feature works, the booking names the actual patient and the front desk no longer has to catch mismatches by hand. **(Proposed, default.** *Why: A booking that names the patient lets the clinic stop relying on a manual name check.***)**

## 2. Scope boundary

**In scope**

- An account holder picks which person in her family a visit is for from a list of profiles under her login. *(Accepted feature: story 1.)*
- An account holder adds each family member as a separate profile, including people with no phone number. *(Accepted feature: story 2.)*
- Each booking records the actual patient's name for front-desk staff. *(Accepted feature: story 3.)*
- A person sharing a phone with a partner has her own profile, separate from her partner's. *(Accepted feature: story 4.)*
- Existing accounts get the account holder's own profile, and old bookings stay visible under it unchanged. *(Accepted feature: criterion 8.)*

**Out of scope**

- Not in scope: automatically migrating or guessing patient names from old notes-box text into profiles. *(Accepted feature: out-of-scope 1.)*
- Not in scope: legal consent or proxy-access rules for adult dependents or for children at a given age. *(Accepted feature: out-of-scope 2.)*
- Not in scope: giving each dependent a separate login or phone number. *(Accepted feature: out-of-scope 3.)*
- Not in scope: changing the clinic's chart system beyond showing the booked patient's name. *(Accepted feature: out-of-scope 4.)*
- Not in scope: billing or insurance changes for family members. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- One login holds a list of profiles, one per person. When she starts a booking, the account holder must say which profile the visit is for. *(Accepted feature: criterion 1.)*
- The booking carries the chosen profile. Front-desk staff see the patient's name and the account holder separately, and the chart opened from the booking is the patient's. *(Accepted feature: criterion 3, criterion 4.)*
- Appointments and records are shown for the selected profile only. *(Accepted feature: criterion 5, criterion 6.)*

Flow **(Proposed, default.** *Why: Shows the path from starting a booking to the right chart opening, with the add-profile and blocked-booking branches.***)**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    showSelector["Show required 'Who is this visit for?' selector"]
    inList{"Is the patient in the list?"}
    addMember["Account holder adds family member: name, date of birth"]
    saveProfile["Save profile and add it to the list"]
    picked{"Has a profile been selected?"}
    blockError["Block booking, show 'Select who the visit is for'"]
    submit["Submit booking with the profile ID"]
    clinicShows["Clinic system shows patient and account holder separately"]
    openChart["Staff open the patient's chart from the booking"]
    done(["Visit proceeds with the right chart"])
    start --> showSelector
    showSelector --> inList
    inList -->|"no"| addMember
    addMember --> saveProfile
    saveProfile --> showSelector
    inList -->|"yes"| picked
    picked -->|"no, nothing selected"| blockError
    blockError --> showSelector
    picked -->|"yes"| submit
    submit --> clinicShows
    clinicShows --> openChart
    openChart --> done
```

## 4. Solution details

**Business rules**

- No profile is preselected in the 'Who is this visit for?' selector, not even the account holder's own. **(Proposed, decision.** *Why: Without a preselected profile, the account holder must choose every time, which is the point of the feature.***)**
- Adding a family member needs a name and a date of birth. A phone number is not asked for. **(Proposed, default.** *Why: Dependents often have no phone, so the form cannot ask for one.***)**
- A booking cannot be submitted without a selected profile. The error 'Select who the visit is for' is shown. *(Accepted feature: criterion 7.)*
- Wherever a profile is listed or shown to staff, the date of birth appears next to the name. **(Proposed, default.** *Why: Name alone cannot tell apart two children with the same name and birth month.***)**
- Two profiles under one login may share a name. If name and full date of birth are both identical, the app warns the account holder before saving. **(Proposed, decision.** *Why: Siblings can share a name and birth month, so a same-name profile must be allowed, but an identical name and date of birth is most likely a mistake.***)**
- The profile on a booking is stored by profile ID. The notes field is no longer used to say who the patient is. **(Proposed, default.** *Why: Each booking needs a clear patient link that does not depend on free text.***)**

**Data**

- The feature writes profile.id. Source: Created by the app when a profile is saved **(Proposed, default.** *Why: Gives each person a unique key so bookings link to the right profile.***)**
- The feature writes profile.account_id. Source: The logged-in account that adds the profile **(Proposed, default.** *Why: Ties the profile to its login.***)**
- The feature reads and writes profile.full_name. Source: 'Add family member' form; account holder's existing name for the own profile **(Proposed, default.** *Why: The patient's name shown on the booking and to front-desk staff.***)**
- The feature reads and writes profile.date_of_birth. Source: 'Add family member' form; account holder's existing date of birth for the own profile **(Proposed, default.** *Why: Tells same-name profiles apart and identifies the patient.***)**
- The feature reads and writes profile.status. Source: Set to active on creation, archived by the account holder **(Proposed, default.** *Why: Controls whether the profile is offered in the selector.***)**
- The feature writes booking.profile_id. Source: 'Who is this visit for?' selector on the booking screen **(Proposed, decision.** *Why: Links each booking to the actual patient, so the right chart opens.***)**
- The feature reads booking.account_holder_name. Source: The logged-in account **(Proposed, default.** *Why: Shown separately from the patient name on the staff screen.***)**
- The feature reads booking.notes. Source: Existing notes field **(Proposed, default.** *Why: Old bookings keep their notes unchanged. The field is no longer used for the patient name.***)**
- The feature reads appointment and record lists. Source: Existing booking and record data, filtered by the selected profile ID **(Proposed, default.** *Why: Shows only the selected profile's appointments and records.***)**

**States and transitions**

- A profile has two states: active and archived. An account holder creating a profile makes it active. **(Proposed, default.** *Why: Needed so the selector and booking can tell valid from invalid choices.***)**
- An account holder can archive a profile. An archived profile is not offered in the selector. Its past bookings and records stay as they are. **(Proposed, decision.** *Why: Removing a profile must not delete bookings the clinic may still need.***)**
- A booking being made is blocked until a profile is selected. Once one is selected and the booking is submitted, the booking is tied to that profile. **(Proposed, default.** *Why: Follows the criterion that blocks a booking with no profile.***)**
- On release, each existing account gets one active profile for the account holder. Old bookings sit under it unchanged. *(Accepted feature: criterion 8.)*

**Configuration**

- An admin setting sets the maximum number of active profiles per login. The default is 10. **(Proposed, decision.** *Why: A cap stops runaway lists and keeps the selector usable. The number is a guess for the PM to set.***)**
- An admin setting turns the duplicate-profile warning on or off. The default is on. **(Proposed, default.** *Why: Gives the PM a way to tune the duplicate warning without a release.***)**

**Exceptions**

- Two children with the same name and birth month under one login are told apart by the full date of birth on the selector and on the staff screen. **(Proposed, default.** *Why: Edge case: two children with the same name and birth month.***)**
- An adult dependent with no phone is added by the account holder alone, with no confirmation from the dependent. **(Proposed, decision.** *Why: Edge case: an adult dependent with no phone cannot confirm. Consent rules are out of scope, so no confirmation step is added.***)**
- For a couple already sharing one login, existing bookings and records stay under the single account holder profile. They are not split automatically. **(Proposed, decision.** *Why: Edge case: records of a couple already mixed under one login. Splitting them is not in the accepted criteria.***)**
- An old booking with the patient's name only in the notes box still opens the account holder's chart. The front-desk name check stays for these bookings. **(Proposed, default.** *Why: Edge case: old bookings with the name only in notes. Guessing from notes is out of scope.***)**
- A dependent who turns 18 or gets a phone number stays a profile under the account holder's login. Moving to their own login is not supported in this release. **(Proposed, decision.** *Why: Edge case: a child turns 18 or a dependent gets a phone. A separate login is out of scope, so the profile stays put.***)**
- A reminder for a dependent's visit is sent to the account holder's phone and names the dependent. **(Proposed, default.** *Why: Edge case: reminders for a dependent go to the account holder's phone.***)**
- If saving a new profile fails, the app shows an error, keeps the form entries and creates no profile. **(Proposed, default.** *Why: A failed save should not leave a half-made profile.***)**

**Integrations**

- Each booking passes the profile's name and date of birth, and the account holder's name, to the clinic system as separate fields. **(Proposed, default.** *Why: The clinic system must receive the patient and the account holder as separate values for the staff screen to show both.***)**
- The clinic's chart system changes only to show the booked patient's name. Nothing else about it changes. *(Accepted feature: out-of-scope 4.)*

**Permissions and audit**

- With one profile selected, the app shows only that profile's appointments and records, and none from the other profiles on the login. *(Accepted feature: criterion 5, criterion 6.)*
- The app logs who created, changed or archived a profile and when. It also logs the profile ID on each booking. **(Proposed, default.** *Why: Gives support and the clinic a trail when a chart mix-up is investigated.***)**
- Front-desk staff see the profile name, date of birth and account holder on a booking. They cannot edit profiles. **(Proposed, default.** *Why: Staff need to see who booked and for whom, without extra access.***)**

**Reporting**

- The team can see the number of profiles per login and the share of bookings made for a profile other than the account holder's own. **(Proposed, default.** *Why: Shows the PM whether the feature is used and whether it cuts mismatches.***)**
- The team can see the count of chart mix-ups and near-misses logged by the clinic after release. **(Proposed, default.** *Why: The near-misses are the reason for the feature, so they are tracked afterwards.***)**
- The team can see the count of bookings where front-desk staff changed the patient name. **(Proposed, default.** *Why: Gives the team a way to count the manual corrections the SOP asks for today.***)**

**Non functional**

- A newly added profile appears in the profile list within 5 seconds. *(Accepted feature: criterion 2.)*
- When the selected profile changes, the app clears any cached appointments and records of the previous profile. **(Proposed, default.** *Why: Switching profiles on a shared phone must not show the previous profile's records from cache.***)**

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

- **Bookings that carry a patient profile.** Baseline: No baseline in the evidence. Target: 100% of new bookings carry a profile ID **(Proposed, default.** *Why: The selector is required, so every new booking should have one.***)**
- **Wrong-chart near-misses from family bookings.** Baseline: Two near-misses involving allergies have been logged. No period is given. [M04-T021, M04-T022, D09-P003] Target: 0 logged after release **(Proposed, decision.** *Why: The near-misses are the reason for the feature. The PM should confirm that zero is the goal.***)**
- **Bookings where front-desk staff change the patient name.** Baseline: No baseline in the evidence. Target: Under 5% of bookings made for a non-owner profile **(Proposed, decision.** *Why: A number picked to show the booking now holds the right name. The baseline must be measured first.***)**
- **Time for a new profile to appear after submit.** Baseline: No baseline in the evidence. Target: 95% of profiles appear within 5 seconds **(Proposed, default.** *Why: Criterion 2 sets 5 seconds. The 95% share is a proposal.***)**
- **Logins with more than one profile.** Baseline: No baseline in the evidence. Target: To be set once the baseline and rollout size are known **(Proposed, decision.** *Why: Shows whether families use the feature. No item gives a number to aim at.***)**

## 6. Open items and dependencies

**Open items**

- Open: a couple sharing one phone and one login can switch to each other's profile. Should a profile be lockable with a PIN, or should the partner use a separate login? **(Proposed, decision.** *Why: Criteria 5 and 6 hide a profile's records only on selection. Two partners on one login can still select each other's profile. Story 4 aims to stop this.***)**
- Open: how are records already mixed under a couple's shared login split? Who decides which records belong to whom? **(Proposed, decision.** *Why: Needs a PM choice because it touches data that is already mixed.***)**
- Open: can an account holder edit a profile's name or date of birth after a booking exists, and does an existing booking keep the old name? **(Proposed, decision.** *Why: The accepted feature does not say what happens to bookings and records when a profile changes.***)**
- Open: when a child turns 18 or a dependent gets a phone, how do they take their profile and history to their own login? **(Proposed, decision.** *Why: Edge case with no rule yet. Separate logins are out of scope here.***)**
- Open: does the clinic need any consent or proxy rule before staff accept bookings for an adult dependent? **(Proposed, decision.** *Why: Consent rules are out of scope but a clinic-side decision may still be needed.***)**

**Dependencies**

- The clinic system must accept a patient name, date of birth and account holder as separate booking fields. **(Proposed, default.** *Why: Criterion 3 needs the clinic system to show the patient and the account holder separately.***)**
- Existing account data must be able to create an account holder profile for every current account on release. **(Proposed, default.** *Why: Criterion 8 needs an own profile for every existing account on release.***)**
- The front-desk procedure must be updated before release, so that staff know the patient name is now set by the booking. **(Proposed, default.** *Why: The old procedure assumes the app records only the account holder.***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- The developer says reminders are sent in one big batch at the top of the hour, and the SMS provider queues them. The tail end can take two hours on busy mornings. **(Proposed, decision.** *Why: M07-T004 says 'them' and 'the provider'; the cited items never mention 'reminders' or 'SMS'. Cite the earlier turn naming the topic, likely M07-T002.***)**
- The developer says appointment times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]
- Two interviewees work around the reminders: one puts everything in her own calendar and ignores the app's reminders, the other writes the date in his diary. [M01-T011, M01-T012, M02-T019, M02-T020]

**Challenges**

- The developer pulled the SMS provider logs: about one in five reminders goes out more than an hour after its scheduled time. [M07-T002]
- Two interviewees say a reminder came after their appointment had started: one two hours after, the other once, after the appointment. [M01-T009, M01-T010, M02-T018]
- One parent says a child's vaccination reminder came the evening after the slot. The family had missed it and the next slot was in three weeks. [M03-T019, M03-T020]
- Priya says patients tell her they did not get reminders or got them late, and that a no-show is money lost to the clinic. She has no idea why: she only sees the empty chair. [M04-T029, M04-T030, M04-T031, M04-T032]
- Tickets show reminders with the wrong content: one says 3pm while the app says 2:30, and one says Thursday for a Wednesday appointment. [T-009, T-047]
- One patient who travels for work reports reminders about 5 hours off. On landing, the reminder said the appointment was in 1 hour, but it had been that morning. [T-038]
- One ticket says a reminder came at 2 am and woke the whole house. [T-023]
- One ticket says a push notification for an appointment came the next morning. [T-027]
- Support reports 18 escalations, about half 'late' and half 'wrong time'. [M08-T018]
- One patient says she stopped trusting the reminders after a late one. **(Proposed, decision.** *Why: M01-T012 shows she stopped trusting reminders, but neither cited item says a late reminder came first; the earlier turn describing it isn't cited.***)**

**Opportunity**

- Asked for one more thing, one patient said: make the reminder arrive when it says it will. [M01-T037, M01-T038]
- If reminders arrive on time with the right time and day, patients may rely on them and front-desk staff may see fewer no-shows. **(Proposed, default.** *Why: Follows from the feature's story 5 assumption, which no item confirms.***)**

## 2. Scope boundary

**In scope**

- Each reminder arrives at its scheduled time, so the patient is told before the appointment and not after it. *(Accepted feature: story 1.)*
- The reminder text shows the appointment's correct time, weekday and date, in the right time zone. *(Accepted feature: story 2, criterion 3, criterion 4, criterion 5.)*
- Late reminders are not sent after the appointment starts, and reminders due overnight are held. *(Accepted feature: criterion 6, criterion 8.)*
- A front-desk staff report lists reminders that are delayed. *(Accepted feature: criterion 7.)*
- The push notification follows the same send-time, cutoff and quiet-hours rules as the SMS. **(Proposed, decision.** *Why: The edge cases include a push notification that arrives late, so the push channel needs a rule too.***)**

**Out of scope**

- Changing the SMS provider is out of scope. *(Accepted feature: out-of-scope 1.)*
- Calendar sync, or adding appointments to a patient's own calendar, is out of scope. *(Accepted feature: out-of-scope 2.)*
- Reducing the no-show rate in other ways, such as waitlists or overbooking, is out of scope. *(Accepted feature: out-of-scope 3.)*
- Letting patients choose reminder channels or times is out of scope. *(Accepted feature: out-of-scope 4.)*
- Automatic rebooking of missed appointments is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- Reminders go out continuously, each one close to its own scheduled time, instead of in one batch at the top of the hour. **(Proposed, default.** *Why: Plain summary of the change the team builds.***)**
- The reminder text converts the stored UTC time into the appointment's time zone and shows the time with a zone label, the weekday and the date. **(Proposed, default.** *Why: Names the formatting fault the developer found.***)**
- Reminders that cannot go out in time are dropped or flagged, and front-desk staff can see which ones in a report. **(Proposed, default.** *Why: Gives staff a view where today they see only an empty chair.***)**

Flow **(Proposed, default.** *Why: Shows the cutoff, hold and delayed rules from criteria 6, 7 and 8 in the order the team builds them.***)**

```mermaid
flowchart TD
    start(["Reminder's scheduled time arrives"])
    checkStarted{"Has the appointment already started?"}
    skip(["Cancel reminder, log as not sent"])
    checkQuiet{"Quiet hours and appointment not before 10:00?"}
    hold["Hold until 08:00 local time"]
    render["Render time, weekday, date, zone label"]
    send["Hand reminder to SMS provider"]
    checkSent{"Handed over within 30 minutes?"}
    flagDelayed["List as delayed on front-desk report"]
    sent(["Log hand-off time"])
    start --> checkStarted
    checkStarted -->|"yes"| skip
    checkStarted -->|"no"| checkQuiet
    checkQuiet -->|"yes"| hold
    hold -->|"08:00 reached"| checkStarted
    checkQuiet -->|"no"| render
    render --> send
    send --> checkSent
    checkSent -->|"yes"| sent
    checkSent -->|"no"| flagDelayed
    flagDelayed -->|"retry"| checkStarted
```

## 4. Solution details

**Business rules**

- A reminder is released for sending at its own scheduled minute, not held for the top of the hour, and is handed to the SMS provider within 5 minutes of that time. **(Proposed, decision.** *Why: Removes the top-of-hour batch that the developer names as the cause, and meets criterion 1.***)**
- Sends are released at a steady rate, so a busy hour does not create one large burst for the provider. **(Proposed, default.** *Why: Spreading the release avoids rebuilding the provider queue the developer describes.***)**
- The reminder shows the appointment time in the appointment's own time zone, never the server's zone or the phone's current zone, with the zone label. **(Proposed, decision.** *Why: Criteria 3 and 5 both show the zone label from the appointment's zone, never the phone or the server. The conflict with the patient profile zone is an open item.***)**
- Weekday and date are computed after converting to local time, never from the UTC date. **(Proposed, default.** *Why: Prevents wrong-day text when the UTC date and local date differ (criterion 4).***)**
- The conversion uses the time zone rules in force on the appointment's date, not a fixed offset. **(Proposed, default.** *Why: Daylight saving days are an edge case; a fixed offset would be wrong.***)**
- If a reminder could not be sent before the appointment start time, no reminder is sent once that time passes. *(Accepted feature: criterion 6.)*
- A reminder due at 02:00 local time is held until 08:00 local time, unless the appointment starts before 10:00. *(Accepted feature: criterion 8.)*
- A reminder still unsent 30 minutes after its scheduled time is marked delayed and listed on the front-desk report. *(Accepted feature: criterion 7.)*
- The appointment-start check runs again when a held reminder is released, and just before each send. **(Proposed, default.** *Why: Held reminders must not slip past the cutoff; a late hold-release would repeat the 11:40 problem.***)**
- If an appointment is rescheduled or cancelled, its unsent reminder is cancelled and a new one is scheduled for a rescheduled appointment. **(Proposed, default.** *Why: A scheduled reminder for a changed appointment would show the wrong time.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointment record in the database (stored in UTC) **(Proposed, default.** *Why: Starting point for the time conversion and for the cutoff check.***)**
- The feature reads appointment.time_zone. Source: Clinic record for the appointment's clinic **(Proposed, decision.** *Why: Zone used to show the time and label (criterion 5).***)**
- The feature reads patient.profile_time_zone. Source: Patient profile **(Proposed, decision.** *Why: Zone named in criterion 3; rule against the clinic zone is an open item.***)**
- The feature reads and writes reminder.scheduled_at. Source: Set when the appointment is booked or changed **(Proposed, default.** *Why: Time each reminder is due.***)**
- The feature writes reminder.handed_to_provider_at. Source: SMS provider hand-off **(Proposed, default.** *Why: Measures the 5-minute hand-off and the 30-minute delayed rule.***)**
- The feature writes reminder.delivered_at. Source: SMS provider delivery report, if available **(Proposed, default.** *Why: Measures the 15-minute delivery criterion.***)**
- The feature reads and writes reminder.state. Source: Reminder service **(Proposed, default.** *Why: Holds Scheduled, Held, Sent to provider, Delayed, Not sent or Cancelled.***)**
- The feature writes reminder.not_sent_reason. Source: Reminder service **(Proposed, default.** *Why: Lets staff see why a reminder did not go out.***)**
- The feature reads reminder.channel. Source: Reminder service (SMS or push) **(Proposed, default.** *Why: The same rules apply per channel.***)**
- The feature reads settings.quiet_hours_start / end, settings.early_appointment_time, settings.delayed_threshold. Source: Admin settings screen **(Proposed, default.** *Why: Values for the hold and delayed rules.***)**

**States and transitions**

- A reminder has these states: Scheduled, Held, Sent to provider, Delayed, Not sent (expired), Cancelled. **(Proposed, default.** *Why: Each state is needed to test the cutoff, hold and delay rules.***)**
- Scheduled moves to Sent to provider when it is handed to the SMS provider. It moves to Held when it falls in the quiet hours. **(Proposed, default.** *Why: Covers the normal path and the hold rule.***)**
- Held moves back to Scheduled at 08:00 local time. Scheduled or Delayed moves to Not sent when the appointment start passes. Scheduled moves to Delayed when still unsent 30 minutes after its time. **(Proposed, default.** *Why: Implements criteria 6, 7 and 8.***)**
- A Delayed reminder is still sent if the appointment has not started, and then moves to Sent to provider. **(Proposed, default.** *Why: A delayed reminder should still go out if the appointment has not started.***)**

**Configuration**

- Quiet hours start (default 22:00 local) and end (default 08:00 local) are admin settings. **(Proposed, decision.** *Why: Criterion 8 gives 08:00 and 10:00 but no quiet-hours start. Clinics may differ.***)**
- The 'early appointment' time that skips the hold is an admin setting, default 10:00 local. **(Proposed, default.** *Why: Criterion 8 fixes 10:00; a setting avoids hard-coding it.***)**
- The delayed threshold is an admin setting, default 30 minutes. **(Proposed, default.** *Why: Criterion 7 fixes 30 minutes; a setting avoids hard-coding it.***)**

**Exceptions**

- One patient who travels says reminders arrive about 5 hours off from where they land. [T-038]
- A patient whose phone is in another time zone gets the appointment time in the clinic's time zone with its label, and the reminder never says 'in 1 hour' from the phone's clock. **(Proposed, default.** *Why: Criterion 5 sets this behaviour for a traveller.***)**
- If an appointment is booked after its reminder time has already passed but before it starts, the reminder is sent at once, subject to the quiet-hours rule. If it is booked after the start, none is sent. **(Proposed, decision.** *Why: The edge case is not covered by a criterion, so the PM must choose between sending late and not sending.***)**
- A 10am appointment might get its reminder at 11:40. [M07-T005]
- A reminder still queued at the appointment start is cancelled and logged as Not sent, with the reason. **(Proposed, default.** *Why: Applies criterion 6 and keeps a record of why.***)**
- A push notification is not sent if the SMS for the same reminder was already sent. A push past the appointment start is never sent. **(Proposed, decision.** *Why: Avoids the two conflicting signals in the edge case.***)**
- If a patient has no time zone in their profile, the clinic's time zone is used. **(Proposed, default.** *Why: A missing zone would otherwise block the reminder or fall back to the server's zone, which is the known fault.***)**
- If the SMS provider rejects or fails a send, the send is retried until the appointment start, then marked Not sent. **(Proposed, default.** *Why: A provider failure must not silently lose a reminder.***)**
- Daylight saving change days and appointments near midnight are tested explicitly, because UTC and local dates can differ. **(Proposed, default.** *Why: Covers the daylight saving and late-evening edge cases for testing.***)**

**Integrations**

- The SMS provider's logs show when reminders were sent, and the developer used them to find the delays. [M07-T002]
- To the SMS provider we pass the reminder text and phone number. From it we record the hand-off time and, if available, the delivery time. **(Proposed, default.** *Why: Needed to measure the 5-minute hand-off and 15-minute delivery criteria.***)**
- The push notification channel gets the same reminder content and the same cutoff rules as SMS. **(Proposed, default.** *Why: The push channel is named in the edge cases and a ticket, but no item says how it works.***)**

**Permissions and audit**

- Front-desk staff can view the delayed-reminders report but cannot edit reminders or settings. **(Proposed, default.** *Why: Criterion 7 puts the delayed list on a front-desk report.***)**
- Each reminder logs its scheduled time, the time it was handed to the provider, its state changes, the time zone used and the reason when it is not sent. **(Proposed, default.** *Why: Support and engineers cannot say why reminders fail today (Priya: 'No idea').***)**
- Only an admin can change the quiet-hours and threshold settings, and each change is logged with who changed it and when. **(Proposed, default.** *Why: Settings change who gets reminders and when, so changes need a record.***)**

**Reporting**

- Front-desk staff see a report of reminders still unsent 30 minutes after their scheduled time. *(Accepted feature: criterion 7.)*
- The report shows the patient, the appointment time, the scheduled reminder time, the current state and the reason when it is Not sent. **(Proposed, default.** *Why: Lets staff answer a patient who says they got no reminder.***)**
- The team can see, per day and per hour, how many reminders were handed over within 5 minutes, delivered within 15 minutes, delayed and not sent. **(Proposed, default.** *Why: Lets the team track the 5-minute and 15-minute criteria after launch.***)**

**Non functional**

- With 1,000 reminders scheduled in the same hour, at least 99% are delivered within 15 minutes of their scheduled time. *(Accepted feature: criterion 2.)*
- Today the tail of a busy morning's batch can take two hours. [M07-T003, M07-T004]
- The send path must be load-tested at the real peak volume, not only the 1,000-per-hour figure in criterion 2. **(Proposed, decision.** *Why: The criteria test 1,000 per hour, but the real peak is not in the evidence.***)**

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

- **Reminders sent more than 1 hour after their scheduled time.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Under 1% **(Proposed, default.** *Why: Criteria 1 and 2 expect hand-off in 5 minutes and delivery in 15 minutes, so over an hour late should be rare.***)**
- **Reminders delivered within 15 minutes of scheduled time in a busy hour.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, default.** *Why: Taken from criterion 2.***)**
- **Reminders handed to the SMS provider within 5 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, decision.** *Why: Criterion 1 sets 5 minutes for one reminder; the 99% share is proposed to match criterion 2.***)**
- **Reminders sent after the appointment start.** Baseline: No baseline in the evidence. Target: 0 **(Proposed, default.** *Why: Criterion 6 forbids them.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'. [M08-T018] Target: No wrong-time escalations after release, and late ones sharply down **(Proposed, decision.** *Why: The developer says the wrong-time cause is known, so it should go to zero; the late share is proposed to fall as sends become timely.***)**
- **No-show rate.** Baseline: No baseline in the evidence. Target: To be set once a baseline is measured **(Proposed, decision.** *Why: Story 4 aims to cut no-shows but no item gives the current rate.***)**

## 6. Open items and dependencies

**Open items**

- Open: when the patient's profile time zone and the clinic's time zone differ, which one does the reminder show? **(Proposed, decision.** *Why: Criteria 3 and 5 name different zones: the patient profile zone and the clinic zone. A patient's profile zone could differ from the clinic's.***)**
- Open: what happens to a 02:00 reminder for an appointment before 10:00? Is it sent at 02:00, or at some other time? **(Proposed, decision.** *Why: Criterion 8 says held until 08:00 unless the appointment starts before 10:00. Reading it, such a reminder goes out at 02:00, which T-023 complains about.***)**
- Open: how long before the appointment is a reminder scheduled, and is it the same for all appointments? **(Proposed, decision.** *Why: The edge case on short-notice bookings depends on it, and no item says it.***)**
- Open: why do some patients get no reminder at all, and why did a push arrive the next morning? The developer's findings explain only late SMS and wrong time. **(Proposed, decision.** *Why: Support says the cause of late and wrong-time is known, but the missing reminders and the late push have no cause in the evidence.***)**
- Open: does the SMS provider report delivery time per message, so the 15-minute criterion can be measured? **(Proposed, decision.** *Why: Criterion 2 is about delivery, not hand-off, so we need the provider's delivery data.***)**
- Open: the current no-show rate is not known, so the effect on no-shows cannot yet be measured against a baseline. **(Proposed, default.** *Why: Story 4 cites no-shows but no item gives the current rate.***)**

**Dependencies**

- Appointment times are already stored in UTC, so the feature builds on that. **(Proposed, decision.** *Why: M07-T006 confirms UTC storage but blames it for wrong-time reminders; it never says the feature builds on it.***)**
- Each clinic has a time zone stored, and each patient profile has a time zone or falls back to the clinic's. **(Proposed, default.** *Why: Criteria 3 and 5 need a zone for the patient or the clinic to exist.***)**
- The SMS provider must accept sends at the rate needed for the peak hour without a long queue. **(Proposed, default.** *Why: Without this, the 5-minute hand-off cannot be met.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- When she can't get a slot, one interviewee (Ananya) checks back at the app every morning. [M01-T025, M01-T026]
- Another interviewee (Deepa) checks the app every day at lunch to see whether someone has cancelled. [M03-T023, M03-T024]
- Front desk staff keep a paper notebook of people waiting. When someone cancels, the desk rings the next name. [M04-T033, M04-T034, M04-T035, M04-T036, M08-T033, M08-T034]
- Support got about 35 chats in one month from people asking to join a list. [M08-T033, M08-T034]

**Challenges**

- One interviewee says that when someone cancels she is usually too late. [M03-T023, M03-T024]
- One ticket says the writer checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]
- Two tickets say doctors are booked out until next month. [T-011, T-045]
- One ticket says the writer has been waiting for a physio slot since February. [T-053]
- One interviewee says pediatricians are always full and nobody tells you when a gap opens. [M03-T022]
- Priya says the notebook works but depends on her, not on the system. [M04-T035, M04-T036]

**Opportunity**

- One interviewee says she would put her name down for any cancellation in the next two weeks. [M01-T027, M01-T028]
- One interviewee wishes the app would tell her when something opens up with Dr. Rao. [M01-T025, M01-T026]
- If the waitlist works, patients who find a doctor full have an in-app option, and chats to support asking for a list should fall. **(Proposed, default.** *Why: Story 4 assumes this; no item shows patients would stop asking, so the PM should treat it as a hypothesis.***)**

## 2. Scope boundary

**In scope**

- A patient can join a waitlist for a fully booked doctor for a date window such as the next two weeks. *(Accepted feature: story 1.)*
- A patient on the waitlist gets a push notification when a slot opens with their doctor. *(Accepted feature: story 2.)*
- The waitlist is kept in the system, and front desk staff can see it for each doctor in a staff view. *(Accepted feature: story 3, criterion 8.)*
- A 'Join waitlist' option is shown on a fully booked doctor. *(Accepted feature: story 4, criterion 2.)*

**Out of scope**

- Out of scope: automatically booking a slot for the patient without their confirmation. *(Accepted feature: out-of-scope 1.)*
- Out of scope: suggesting other doctors or other specialities when the chosen doctor is full. *(Accepted feature: out-of-scope 2.)*
- Out of scope: increasing doctor capacity or opening extra appointment slots. *(Accepted feature: out-of-scope 3.)*
- Out of scope: alerts by SMS, WhatsApp or email. Push notification only for this version. *(Accepted feature: out-of-scope 4.)*
- Out of scope: importing the existing paper notebook entries into the system. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- When a doctor has no free slots in the next 30 days, a patient can tap 'Join waitlist', pick a date window and see the entry as 'Waiting'. *(Accepted feature: story 1, criterion 1.)*
- When a slot opens, the earliest-joined matching patient is notified first. If they have not booked after 30 minutes, the next matching name is notified. *(Accepted feature: criterion 3, criterion 4, criterion 5.)*
- A patient who books the offered slot in time is marked 'Fulfilled'. A patient can leave the waitlist at any time. *(Accepted feature: criterion 6, criterion 7.)*

Flow **(Proposed, default.** *Why: Follows criteria 3 to 6 plus the edge cases for lead time and an empty list.***)**

```mermaid
flowchart TD
    slotOpens(["A slot with a doctor opens"])
    leadTime{"Enough time before slot start?"}
    findMatch{"Waiting patient with matching window?"}
    notifyNext["Notify earliest-joined matching patient"]
    booked{"Booked within 30 minutes?"}
    markFulfilled["Mark entry Fulfilled, stop alerts"]
    moreNames{"More matching names not yet offered?"}
    openToAll["Slot is bookable by everyone"]
    doneFulfilled(["Slot filled from waitlist"])
    doneOpen(["Slot stays open for all patients"])
    slotOpens --> leadTime
    leadTime -->|"no"| openToAll
    leadTime -->|"yes"| findMatch
    findMatch -->|"no"| openToAll
    findMatch -->|"yes"| notifyNext
    notifyNext --> booked
    booked -->|"yes"| markFulfilled
    markFulfilled --> doneFulfilled
    booked -->|"no, 30 minutes passed"| moreNames
    moreNames -->|"yes"| notifyNext
    moreNames -->|"no"| openToAll
    openToAll --> doneOpen
```

## 4. Solution details

**Business rules**

- The 'Join waitlist' button is shown only when the doctor has zero bookable slots in the next 30 days, checked each time the doctor's page loads. **(Proposed, default.** *Why: The criteria fix the 30-day check but not how it is measured; this makes it testable.***)**
- Waitlist order is the join time of the entry. If two entries have the same join time, the lower entry ID goes first. **(Proposed, default.** *Why: Criterion 4 gives the order; this adds the exact sort key so ties cannot happen.***)**
- A slot is offered only to 'Waiting' patients whose window contains the slot's date. Others are skipped. **(Proposed, default.** *Why: Edge case 1: a cancelled slot outside the patient's window must not alert them.***)**
- The patient chooses a window from a fixed list: next 7 days, next 14 days, next 30 days. The window starts on the join date and its end date is fixed at join time. **(Proposed, decision.** *Why: The story only says 'such as the next two weeks'. The options change how many alerts patients get, so the PM picks.***)**
- While an offer is open, the slot is held for the notified patient for 30 minutes and other patients cannot book it. **(Proposed, decision.** *Why: Criterion 5 moves the alert to the next name after 30 minutes but does not say whether the first patient is protected meanwhile. Either choice changes who gets slots.***)**
- If two patients try to book the same slot, the first confirmed booking wins. The second sees 'This slot is no longer available' and stays on the waitlist. **(Proposed, default.** *Why: Edge case 2: two patients tapping 'book' on one freed slot within seconds.***)**
- No alert is sent for a slot that starts in less than 60 minutes. The slot stays open to all patients. **(Proposed, decision.** *Why: Edge case 6: a slot that opens minutes before it starts cannot be booked in time.***)**
- A patient can have only one active entry per doctor. A second join attempt is refused and shows the existing entry. **(Proposed, default.** *Why: Edge case 4: a patient joining the same doctor's waitlist twice.***)**
- When every matching patient has been offered the slot and none booked it, the slot becomes bookable by everyone. **(Proposed, default.** *Why: Otherwise a slot with no taker would stay held forever.***)**

**Data**

- The feature writes waitlist_entry.id. Source: Created by the system when a patient joins **(Proposed, default.** *Why: Identifies the entry and breaks join-time ties.***)**
- The feature writes waitlist_entry.patient_id. Source: The signed-in patient **(Proposed, default.** *Why: Links the entry to the patient to notify.***)**
- The feature writes waitlist_entry.doctor_id. Source: The doctor's page the patient joined from **(Proposed, default.** *Why: Says which doctor's cancellations to watch.***)**
- The feature writes waitlist_entry.window_start / window_end. Source: Join date and the window option the patient picked **(Proposed, default.** *Why: Decides which opened slots match the entry.***)**
- The feature reads and writes waitlist_entry.status. Source: System, on join, booking, leave, expiry or staff removal **(Proposed, default.** *Why: Holds Waiting, Fulfilled, Expired, Closed or removed.***)**
- The feature writes waitlist_entry.joined_at. Source: System clock at join **(Proposed, default.** *Why: Sets the order and is shown in the staff view.***)**
- The feature reads and writes waitlist_entry.offer_slot_id / offer_expires_at. Source: System, when a notification is sent **(Proposed, default.** *Why: Tracks the open offer and when it passes to the next name.***)**
- The feature reads slot.start_time / slot.status. Source: Booking system **(Proposed, default.** *Why: Needed for the window match, lead time and the notification text.***)**
- The feature reads doctor.free_slots_next_30_days. Source: Booking system **(Proposed, default.** *Why: Decides whether 'Join waitlist' is shown.***)**
- The feature reads patient.push_token / push_enabled. Source: The patient's device registration **(Proposed, default.** *Why: Needed to send the alert and to warn when push is off.***)**
- The feature writes waitlist_audit_log. Source: System, on every entry event **(Proposed, default.** *Why: Records joins, offers, bookings and removals.***)**

**States and transitions**

- A new entry starts in the state 'Waiting' with the chosen window. *(Accepted feature: criterion 1.)*
- Waiting to Fulfilled: the patient books the offered slot within 30 minutes of the notification. A Fulfilled entry receives no more alerts. *(Accepted feature: criterion 6.)*
- Waiting to removed: the patient taps 'Leave waitlist'. No further notifications are sent. *(Accepted feature: criterion 7.)*
- A notified patient stays 'Waiting'. The entry records the open offer and its expiry. If the 30 minutes pass without a booking, the entry stays 'Waiting' for later slots. **(Proposed, decision.** *Why: The criteria do not say what the status shows during an offer or after a missed one. This keeps the patient waiting for later slots.***)**
- Waiting to Expired: the end of the patient's date window passes. An Expired entry receives no alerts and is shown as expired on the patient's waitlist screen. **(Proposed, default.** *Why: Entries need an end so they do not alert patients after their window.***)**
- Waiting to Closed: the patient books any other slot with the same doctor. The entry closes and the patient is told. Whether to close it or ask the patient first is for the PM. **(Proposed, decision.** *Why: Edge case 5: a stale entry after the patient books a regular slot with the same doctor.***)**

**Configuration**

- Admin setting: offer time before the slot passes to the next name. Default 30 minutes. **(Proposed, default.** *Why: Criterion 5 and criterion 6 hard-code 30 minutes; a setting lets ops tune it without a release.***)**
- Admin setting: minimum minutes before slot start to send an alert. Default 60. **(Proposed, default.** *Why: Supports the lead-time rule without a code change.***)**
- Admin setting: the list of date window options. Default 7, 14 and 30 days. **(Proposed, default.** *Why: Lets the PM change window options after launch.***)**

**Exceptions**

- A cancelled slot outside a patient's date window: no alert is sent to that patient, and the next matching entry is considered. **(Proposed, default.** *Why: Edge case 1.***)**
- If push notifications are off on the patient's phone, the join screen warns that alerts will not be seen. The offer still passes to the next name after 30 minutes. **(Proposed, default.** *Why: Edge case 3. SMS and email are out of scope, so the fix is to warn early.***)**
- If the front desk books someone by phone from the old notebook, the system treats it as a normal booking. If that person is also on the waitlist, the stale-entry rule applies. **(Proposed, default.** *Why: Edge case 7. Notebook import is out of scope, so the system cannot see these bookings.***)**
- Front desk staff can remove an entry from the staff view, for example when the patient has been booked by phone. The patient is told. **(Proposed, decision.** *Why: Gives staff a way to clean up entries the system cannot match.***)**
- If several slots open at once, each slot is offered separately in join order. A patient can hold several open offers at the same time. **(Proposed, default.** *Why: Cancellation could arrive while a patient is being offered a different slot; keeps behaviour defined.***)**

**Integrations**

- The feature reads slot cancellations and free-slot counts from the existing booking system, and creates bookings through the same path as a normal booking. **(Proposed, default.** *Why: The feature needs to know when a slot is freed; the evidence names no system.***)**
- Alerts go through the app's push notification service. The message holds the doctor's name and the slot time. No other channel is used. **(Proposed, default.** *Why: Out-of-scope 4 limits alerts to push; the existing app push channel is assumed.***)**

**Permissions and audit**

- A patient sees and changes only their own waitlist entries. **(Proposed, default.** *Why: Standard privacy limit.***)**
- Front desk staff can open a doctor's waitlist and see all patient names in join order with the join date and time. *(Accepted feature: criterion 8.)*
- Only signed-in staff with the front-desk role can open the staff view. Other staff roles and all patients cannot. **(Proposed, decision.** *Why: Staff see patient names, so access should be limited to the desk role.***)**
- Each of these is logged with time and actor: join, leave, notification sent, offer expired, booking from an offer, staff removal, auto-close, expiry. **(Proposed, default.** *Why: Needed to settle disputes about who was offered what.***)**

**Reporting**

- Report per doctor and per week: active entries, notifications sent, offers booked, offers that timed out, and entries that expired. **(Proposed, default.** *Why: Lets the team see whether the feature does its job.***)**
- Support can compare monthly chats asking for a waitlist before and after launch. **(Proposed, default.** *Why: Story 4's assumption needs a check.***)**

**Non functional**

- The push notification reaches the waiting patient within 2 minutes of the slot opening. *(Accepted feature: criterion 3.)*
- Join time is stored to the second. Entries are never reordered after joining. **(Proposed, default.** *Why: Order must be unambiguous (criterion 4).***)**
- The 30-minute offer timer fires within 1 minute of expiry. **(Proposed, default.** *Why: Criterion 5 is a timed rule; drift would hurt the next patient's chance.***)**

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

- **Monthly support chats asking for a waitlist.** Baseline: About 35 chats in the month discussed in the support escalation meeting. [M08-T033, M08-T034] Target: Fewer than 15 chats a month, three months after launch **(Proposed, decision.** *Why: Story 4 assumes the option reduces these chats; a drop of more than half would show it.***)**
- **Alerts delivered within 2 minutes of a slot opening.** Baseline: No baseline in the evidence. Target: 95% of alerts within 2 minutes **(Proposed, default.** *Why: Criterion 3 sets the 2-minute limit; 95% allows for push delays outside our control.***)**
- **Offers booked within 30 minutes.** Baseline: No baseline in the evidence. Target: At least 30% of offers booked **(Proposed, decision.** *Why: No baseline exists; this shows alerts lead to bookings and is to be revised once real data arrives.***)**
- **Cancelled slots refilled through the waitlist.** Baseline: No baseline in the evidence. Target: At least half of cancelled slots on fully booked doctors **(Proposed, decision.** *Why: Tests whether the waitlist replaces the notebook calls; no number exists today.***)**

## 6. Open items and dependencies

**Open items**

- Open item: expected number of waitlist entries per doctor and notifications per day are not known. **(Proposed, decision.** *Why: No item gives a volume; the team needs one to size the build.***)**
- Decide whether a notified patient's slot is held for 30 minutes or open to anyone who taps first. **(Proposed, decision.** *Why: Changes who gets a slot and how long it sits empty.***)**
- Decide the minimum lead time for an alert (proposed 60 minutes) and the window options (proposed 7, 14, 30 days). **(Proposed, decision.** *Why: Affects the alert volume and how often slots go unused.***)**
- Confirm whether physio and other non-doctor practitioners get a waitlist in this version. **(Proposed, decision.** *Why: One ticket mentions a physio slot, but the feature talks only about doctors.***)**
- Decide how the front desk moves from the paper notebook to the system, and when the notebook stops. **(Proposed, decision.** *Why: Notebook import is out of scope, so desk and system will hold two lists at launch.***)**
- Decide whether a patient who books another slot with the same doctor has the entry closed automatically or is asked first. **(Proposed, decision.** *Why: Edge case 5 gives no rule.***)**

**Dependencies**

- The app can already send push notifications, and the patient's device is registered for them. **(Proposed, default.** *Why: Alerts need a stored way to reach each patient's phone.***)**
- The booking system exposes a slot-cancelled event or can be polled for freed slots, within the 2-minute limit. **(Proposed, default.** *Why: The whole flow starts from a freed slot.***)**
- Staff sign-in with a front-desk role exists or is built first. **(Proposed, default.** *Why: Criterion 8 needs staff to sign in under a role.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- One patient saw the payment page stuck on a spinner and pressed Pay again. [T-022]
- That patient then had two pending charges on their statement. [T-022]
- One patient says their bank told them to talk to the merchant about a double charge, and asks when the refund will come. [T-037]

**Challenges**

- Four tickets report a patient charged twice for one copay or appointment. [T-022, T-002, T-037, T-049]
- One patient says this is the second double charge in two months. [T-049]
- One patient does not know whether they must call their bank or whether support can reverse one of the charges. [T-022]

**Opportunity**

- One patient wants one of the two charges refunded and wants to know why double charges keep happening. [T-049]
- If the feature works, patients no longer need to contact their bank or support about a second charge for one appointment. **(Proposed, default.** *Why: Follows from the feature: no duplicate charge and an automatic refund remove the reason to contact the bank or support.***)**

## 2. Scope boundary

**In scope**

- The Pay button stops accepting taps once a payment is submitted. *(Accepted feature: story 1.)*
- Only one charge is created for one copay or appointment, including when a second payment comes from a new page load. *(Accepted feature: story 2, criterion 3.)*
- A duplicate charge is refunded automatically and the patient is told. *(Accepted feature: story 3, criterion 5, criterion 6.)*
- The payment page shows the status of an earlier attempt before offering Pay. *(Accepted feature: story 4, criterion 4, criterion 7.)*
- A one-time sweep finds duplicate charges made before this fix ships and starts refunds for them. **(Proposed, decision.** *Why: The feature's edge cases say patients charged twice before the fix still need a refund, but no story or criterion covers it. The PM must rule it in or out.***)**

**Out of scope**

- Speeding up refunds after appointment cancellation is out of scope. It is a different problem. *(Accepted feature: out-of-scope 1.)*
- Double-booking of appointment slots is out of scope. *(Accepted feature: out-of-scope 2.)*
- Changing payment providers or adding payment methods is out of scope. *(Accepted feature: out-of-scope 3.)*
- Fixing the root cause of the payment page hanging on a spinner is out of scope. *(Accepted feature: out-of-scope 4.)*
- Handling disputes or chargebacks filed with the patient's bank is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- Once a patient submits a payment, the Pay button is disabled so a stuck spinner does not lead to a second tap. *(Accepted feature: story 1.)*
- The system also refuses a second payment for an appointment that already has a pending or recorded payment, even from a new page load. *(Accepted feature: story 2, criterion 3.)*
- If a duplicate gets through, the system refunds it without the patient asking and sends a message. The payment page shows the status of the earlier attempt. *(Accepted feature: story 3, story 4.)*

Flow **(Proposed, default.** *Why: Shows the main path of one payment tap and its three outcomes: blocked, failed or timed out, and charged with or without a duplicate refund.***)**

```mermaid
flowchart TD
    start(["Patient taps Pay"])
    disable["Disable Pay button and send request"]
    checkExisting{"Earlier attempt for this appointment pending or paid?"}
    rejected(["Reject, create no charge, show earlier status"])
    charge["Send charge to provider with attempt key"]
    result{"Provider response?"}
    failed(["Declined: show failure and offer Pay again"])
    pending(["No reply in 30s: reopen shows earlier status"])
    checkDup{"Second successful charge for same copay?"}
    paid(["Paid: show paid, no Pay button"])
    refund["Start refund of second charge within 1 business day"]
    notify["Message patient within 15 minutes"]
    refunded(["Duplicate refunded and patient told"])
    start --> disable
    disable --> checkExisting
    checkExisting -->|"yes"| rejected
    checkExisting -->|"no"| charge
    charge --> result
    result -->|"declined"| failed
    result -->|"timeout"| pending
    result -->|"charged"| checkDup
    checkDup -->|"no"| paid
    checkDup -->|"yes"| refund
    refund --> notify
    notify --> refunded
```

## 4. Solution details

**Business rules**

- The server decides whether a payment is allowed. The disabled button is a convenience and is never the only guard. **(Proposed, default.** *Why: A tap-level block alone fails with two tabs, two devices or a return from the bank. The server must be the authority.***)**
- Each payment attempt carries a key built from the appointment ID and the copay. A second request with the same key while an earlier attempt is pending or paid is rejected and creates no charge. **(Proposed, default.** *Why: One key per appointment and copay lets the server and the provider both recognise a repeat of the same payment.***)**
- A failed attempt, such as a declined card, does not block a new attempt for the same appointment. **(Proposed, default.** *Why: Criterion 8 requires a retry after a decline. Only pending and paid attempts block.***)**
- Two different appointments are never treated as duplicates of each other, even with the same amount, patient and day. **(Proposed, default.** *Why: The feature's edge cases say two appointments with the same copay on one day are separate payments.***)**
- When two successful charges exist for one copay on one appointment, the one with the later provider confirmation time is the duplicate and is refunded. **(Proposed, default.** *Why: Criterion 5 refunds the second charge. This rule fixes which charge counts as second.***)**
- A pending attempt that the provider has not resolved is re-checked with the provider on a schedule. If it is still unresolved after a set time, it is marked failed and no longer blocks Pay. **(Proposed, decision.** *Why: Without a rule, a pending attempt could block payment forever. Choosing the time is a product call.***)**

**Data**

- The feature reads and writes payment_attempt.appointment_id. Source: Payment page and appointment record **(Proposed, default.** *Why: Links each charge to one appointment so same-appointment duplicates can be told from separate payments.***)**
- The feature writes payment_attempt.attempt_key. Source: Generated by the server from the appointment ID and the copay **(Proposed, decision.** *Why: Lets the server and provider recognise a repeat of the same payment.***)**
- The feature reads and writes payment_attempt.status. Source: Server, updated from provider responses **(Proposed, default.** *Why: Drives the Pay block and the status shown on the payment page.***)**
- The feature reads and writes payment_attempt.amount. Source: Appointment copay **(Proposed, default.** *Why: The charge and refund amounts must match, and the message states the refunded amount.***)**
- The feature reads and writes payment_attempt.provider_reference. Source: Payment provider **(Proposed, default.** *Why: Needed to look up an earlier attempt and to refund the right charge.***)**
- The feature reads and writes payment_attempt.confirmed_at. Source: Payment provider **(Proposed, default.** *Why: Decides which of two charges is the second one.***)**
- The feature reads and writes refund.status. Source: Payment provider and server **(Proposed, default.** *Why: Tracks the refund against the 1 business day target.***)**
- The feature writes refund.started_at. Source: Server **(Proposed, default.** *Why: Measures time from detection to refund start.***)**
- The feature writes refund_message.sent_at. Source: Patient messaging **(Proposed, default.** *Why: Measures the 15 minute target for the patient message.***)**

**States and transitions**

- A payment attempt is in one of these states: pending, paid, failed. A paid attempt that is a duplicate also gets the state duplicate. **(Proposed, default.** *Why: Names the states a team and a tester need.***)**
- An attempt starts as pending when the request is sent. It moves to paid when the provider confirms the charge and to failed when the provider declines or the pending time runs out. **(Proposed, default.** *Why: Defines the moves out of pending.***)**
- A refund is in one of these states: started, completed, failed. It starts when a duplicate is detected. A failed refund is retried and raised to support. **(Proposed, default.** *Why: Gives the refund its own life cycle so it can be tracked against the 1 business day and 15 minute targets.***)**

**Configuration**

- Admins can change these settings: automatic duplicate refund on or off (default on), refund start deadline (default 1 business day), patient message deadline (default 15 minutes). **(Proposed, default.** *Why: Gives admins a switch if refunds misfire, and keeps the targets from criteria 5 and 6 as settings.***)**
- Admins can change how long an unresolved pending attempt blocks Pay before it is marked failed. The default is to be chosen by the PM. **(Proposed, decision.** *Why: The unresolved-pending time is a value users will feel, and no item gives one.***)**

**Exceptions**

- If the page hangs and the first charge has already gone through at the provider, a second tap is rejected. The page shows the status of the earlier attempt once it is known. **(Proposed, default.** *Why: Edge case: the first charge already went through at the provider while the page hung.***)**
- If the bank returns the patient to the merchant page after authorising, the page looks up the recorded payment. If it is recorded, the page shows paid and no Pay button. If it is not recorded yet, the page shows pending. **(Proposed, default.** *Why: Edge case: return from the bank page (criterion 7).***)**
- If the patient pays from two tabs or two devices at once, the server accepts one request and rejects the other. Concurrent requests must not both pass the check. **(Proposed, default.** *Why: Edge case: two tabs or two devices. Only a server-side check covers it.***)**
- If the provider does not respond within 30 seconds, the attempt stays pending and is not retried automatically. The patient sees the pending status on reopen. **(Proposed, default.** *Why: Edge case: criterion 4 covers the timeout. The rest needs a defined result.***)**
- If a duplicate is found later, for example one charged before this fix, it is refunded and the patient is messaged in the same way as a new duplicate. **(Proposed, default.** *Why: Edge case: the sweep or a missed check may leave a duplicate that was charged before the fix.***)**
- If the provider rejects the refund, the refund is marked failed, retried, and raised to support. The patient message is not sent until a refund exists. **(Proposed, default.** *Why: Prevents a patient being left without a refund or an answer if the provider refuses it.***)**

**Integrations**

- The payment provider receives the charge request with its attempt key. The product also asks it for the status of an earlier attempt and asks it to refund a duplicate. **(Proposed, default.** *Why: The feature needs charge, status and refund calls. No item names the provider.***)**
- The product's patient messaging sends the refund message, with the refunded amount and the appointment. **(Proposed, default.** *Why: Criterion 6 needs a message, but no item names a channel.***)**

**Permissions and audit**

- A patient can see the payment status only for their own appointments. **(Proposed, default.** *Why: Payments are personal data and the status screen must not leak another patient's attempts.***)**
- The system logs every payment attempt, every rejected second attempt, every duplicate detection, every refund and every refund message, each with a time and the appointment ID. **(Proposed, default.** *Why: Lets support answer 'why did this happen' and prove each refund was automatic.***)**
- Support staff can read the attempt history for an appointment. They cannot change an attempt. **(Proposed, default.** *Why: Support needs the same view as the patient to answer a ticket.***)**

**Reporting**

- A report shows, per day: rejected second attempts, duplicate charges detected, refunds started, time from detection to refund, and time from refund to patient message. **(Proposed, default.** *Why: The team needs to see whether the fix works and whether refunds meet the deadlines.***)**
- The report lists each duplicate with how it happened: repeat tap, new page load, second device, or return from the bank. **(Proposed, default.** *Why: One patient wants to know why double charges keep happening. The team needs the cause from data.***)**

**Non functional**

- A payment request is treated as timed out after 30 seconds with no response from the provider. *(Accepted feature: criterion 4.)*
- The Pay button is disabled in the same screen update as the first tap, before the request is sent. **(Proposed, default.** *Why: Criterion 1 needs the button to stop a quick double tap. A fixed time makes this testable.***)**
- The server check for an earlier attempt is atomic with creating the new attempt, so two simultaneous requests cannot both succeed. **(Proposed, default.** *Why: The check must hold under load, or duplicates still get through.***)**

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

- **Duplicate charges reaching patients per 1,000 payments.** Baseline: No baseline in the evidence. Target: 0 new duplicate charges caused by repeat taps, new page loads or bank returns **(Proposed, decision.** *Why: The feature exists to stop these. A count of zero is the plain goal.***)**
- **Tickets reporting a double charge.** Baseline: Four tickets in the cited evidence report a double charge. [T-022, T-002, T-037, T-049] Target: 0 double-charge tickets for payments made after release **(Proposed, default.** *Why: Patients should no longer need to write in about a second charge.***)**
- **Duplicate refunds started within 1 business day of detection.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 5 sets 1 business day as the deadline.***)**
- **Refund messages sent within 15 minutes of the refund.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 6 sets 15 minutes as the deadline.***)**

## 6. Open items and dependencies

**Open items**

- Open item: which calendar defines a business day for the refund deadline, and does it include public holidays? **(Proposed, decision.** *Why: Business day rules for the 1 business day target are not given.***)**
- Open item: through which channel does the refund message go (email, SMS, in-app), and what if the patient has no contact on file? **(Proposed, decision.** *Why: Needed to build criterion 6. No item names a channel.***)**
- Open item: how long an unresolved pending attempt may block Pay before it is marked failed. **(Proposed, decision.** *Why: Without it the team cannot build the pending rule.***)**
- Open item: do we refund duplicates charged before this fix, and how far back do we look? **(Proposed, decision.** *Why: The sweep may refund many patients and so needs a PM call on cost and scope.***)**
- Open item: does the payment provider support attempt keys and status lookups? No item names the provider. **(Proposed, decision.** *Why: Needed for the repeat-tap guard to work at the provider as well as in our system.***)**

**Dependencies**

- Every payment record must carry the appointment ID it pays for. **(Proposed, default.** *Why: The duplicate rule depends on linking every charge to an appointment.***)**
- The payment provider must allow refunds to be started through its interface. **(Proposed, default.** *Why: Criterion 5 needs refunds to be started by the system, not by hand.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- Staff ask for the insurance card and photocopy it. [D10-P009]
- Staff type the policy number and group into the billing screen by hand. [D10-P009]
- The app cannot save or send insurance details. [D10-P009]

**Challenges**

- Because the app cannot save insurance details, the typing is repeated at every visit. [D10-P009]
- Retyping the policy number and group may cause typing errors; no evidence item measures this yet. **(Proposed, default.** *Why: The problem statement names typing errors, but the SOP step does not mention errors, so treat it as a hypothesis to check.***)**

**Opportunity**

- Front-desk staff save a patient's policy number and group once and do not retype them at every visit. *(Accepted feature: story 1.)*
- If pre-fill works, the billing screen needs typing only when the card shows new details. **(Proposed, default.** *Why: An inference from pre-filling; needs measuring after launch.***)**

## 2. Scope boundary

**In scope**

- Save a patient's insurance policy number and group on the patient record. *(Accepted feature: story 1.)*
- Pre-fill the saved policy number and group on the billing screen. *(Accepted feature: story 2.)*
- Staff can change saved details, and can overwrite the pre-filled values for a single visit. *(Accepted feature: criterion 4, criterion 7.)*
- Staff keep photocopying the card as today; this feature changes only the typing. **(Proposed, default.** *Why: Out-of-scope 4 rules out replacing the photocopy, so the photocopy step stays as it is.***)**

**Out of scope**

- Scanning the card or reading it with OCR to fill the fields is out of scope. *(Accepted feature: out-of-scope 1.)*
- Checking with the insurer that the policy is active or what it covers is out of scope. *(Accepted feature: out-of-scope 2.)*
- Patients entering or uploading their own insurance details is out of scope. *(Accepted feature: out-of-scope 3.)*
- Storing a photo or image of the card in place of the photocopy is out of scope. *(Accepted feature: out-of-scope 4.)*
- Sending insurance details to external systems outside the billing screen is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- Front desk saves a patient's policy number and group once on the patient record. The billing screen then fills both fields from the saved values. *(Accepted feature: story 1, story 2.)*
- Pre-filled fields stay editable. Staff compare them with the card and correct them if they differ. **(Proposed, default.** *Why: Staff still need to match the card to the saved values, so the fields must stay editable.***)**

Flow **(Proposed, default.** *Why: Shows the billing screen path for patients with and without saved details, and where saved details get updated.***)**

```mermaid
flowchart TD
    start(["Patient arrives for a visit"])
    openBilling["Front desk opens billing screen"]
    hasSaved{"Insurance saved for patient?"}
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty policy and group fields"]
    checkCard["Staff compare fields with the card"]
    matches{"Fields match the card?"}
    typeOrEdit["Staff type or overwrite the values"]
    complete["Complete billing, visit stores the values"]
    updateSaved["Staff save details on insurance form"]
    done(["Billing done"])
    start --> openBilling
    openBilling --> hasSaved
    hasSaved -->|"yes"| prefill
    hasSaved -->|"no"| emptyFields
    prefill --> checkCard
    emptyFields --> checkCard
    checkCard --> matches
    matches -->|"yes"| complete
    matches -->|"no or empty"| typeOrEdit
    typeOrEdit --> complete
    complete -->|"details new or changed"| updateSaved
    complete -->|"details unchanged"| done
    updateSaved --> done
```

## 4. Solution details

**Business rules**

- Saving new values on the insurance form replaces the old saved values. No history is shown on screen. **(Proposed, default.** *Why: Saved details are only useful if edits carry forward; criterion 4 requires it.***)**
- Policy number is required to save. Group is optional, so a policy with no group can still be saved. **(Proposed, decision.** *Why: Criterion 6 names only the policy number field as required; group is not covered.***)**
- Overwriting a pre-filled value on the billing screen changes only that visit's billing record. The saved details stay unchanged until staff edit them on the insurance form. **(Proposed, decision.** *Why: Criterion 7 says only that the billing record stores the overwritten value. Keeping saved details unchanged avoids a one-off correction replacing good data.***)**
- Policy number and group accept letters, digits, spaces and dashes. They are stored as typed, with leading and trailing spaces removed. **(Proposed, default.** *Why: Cards carry letters, spaces and dashes (edge case); rejecting or altering them would create new mismatches.***)**
- Each patient has one set of insurance fields. A secondary policy is not supported in this feature. **(Proposed, decision.** *Why: Keeping one set of fields is the smallest change and matches the criteria; a second policy needs its own design.***)**
- Each patient record holds its own copy of the details. Patients on a family policy are not linked, so staff save the same values on each record. **(Proposed, decision.** *Why: Family members share values, but linking records adds sync rules the feature does not ask for.***)**

**Data**

- The feature reads patient.id. Source: The patient record that is open **(Proposed, default.** *Why: Links saved insurance and the billing screen to one patient***)**
- The feature reads and writes patient.insurance.policy_number. Source: Typed by front desk on the insurance form; read by the billing screen **(Proposed, default.** *Why: The saved policy number that gets pre-filled***)**
- The feature reads and writes patient.insurance.group. Source: Typed by front desk on the insurance form; read by the billing screen **(Proposed, default.** *Why: The saved group that gets pre-filled***)**
- The feature writes patient.insurance.updated_at. Source: Set by the system on each save **(Proposed, default.** *Why: Shows when the details were last confirmed***)**
- The feature writes patient.insurance.updated_by. Source: Logged-in user at save **(Proposed, default.** *Why: Supports the audit log***)**
- The feature reads and writes billing.policy_number. Source: Billing screen field, pre-filled from saved details, editable **(Proposed, default.** *Why: Stores the value used for that visit***)**
- The feature reads and writes billing.group. Source: Billing screen field, pre-filled from saved details, editable **(Proposed, default.** *Why: Stores the value used for that visit (criterion 7)***)**

**States and transitions**

- A patient's insurance state is either "none saved" or "saved". It moves from none to saved on a valid save, and stays saved after later edits. **(Proposed, default.** *Why: Criteria 5 and 1 define the two starting states.***)**
- A billing screen opens either pre-filled (patient has saved details) or empty (none saved). Staff edits on it apply to that visit only. **(Proposed, default.** *Why: Clarifies the billing screen behaviour for criteria 2, 3, 5 and 7.***)**

**Configuration**

- No admin settings. Pre-fill is always on for patients with saved details. **(Proposed, default.** *Why: Nothing in the feature needs admin settings; fewer settings means less to decide.***)**

**Exceptions**

- If the card shows different details from the saved ones, staff overwrite on the billing screen and then update the saved details on the insurance form. The screen does not detect a mismatch. **(Proposed, default.** *Why: Edge case: insurer changed between visits.***)**
- If the patient has no card and nothing is saved, the fields stay empty and billing can continue. Nothing is saved. **(Proposed, default.** *Why: Edge case: no card on the day; follows criterion 5.***)**
- A billing screen loads the saved values when it opens. A later edit by another user shows on the next billing screen opened, not on one already open. The last save wins. **(Proposed, default.** *Why: Edge case: concurrent edit. Simple, predictable rule.***)**
- If Save fails because policy number is blank, the form keeps what was typed and shows the error beside the policy number field. **(Proposed, default.** *Why: Criterion 6 says what happens with a blank policy number.***)**

**Integrations**

- No other system is involved. The details are saved in the app and read only by the billing screen. **(Proposed, default.** *Why: Out-of-scope 5 and 2: no external system is involved.***)**

**Permissions and audit**

- Front-desk staff may enter, edit and view saved insurance details. Other roles get no access unless the PM names them. **(Proposed, decision.** *Why: The stories name front-desk staff as the users; who else may see the data is not stated.***)**
- Each save is logged with the patient, user, time, and the old and new values. **(Proposed, default.** *Why: A usual log lets staff trace a wrong policy number.***)**

**Reporting**

- Report the share of billing screens opened pre-filled, and the share where staff overwrote a pre-filled value. **(Proposed, default.** *Why: Needed to show whether pre-fill is used and trusted.***)**

**Non functional**

- Pre-filled values appear when the billing screen opens, with no extra tap. **(Proposed, default.** *Why: Pre-fill must not add a step for staff.***)**
- Saved policy numbers and groups are stored with the same protection as other patient record data. **(Proposed, default.** *Why: Policy numbers are personal data.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Visits where staff type policy number and group by hand.** Baseline: Staff type the policy number and group at every visit. [D10-P009] Target: Typing only when details are new or changed; under 20% of visits for returning patients **(Proposed, decision.** *Why: Returning patients with unchanged insurance should need no typing. The exact figure is a guess for the PM to set.***)**
- **Billing screens opened pre-filled for patients with saved details.** Baseline: No baseline in the evidence. Target: 100% of billing screens for patients with saved details **(Proposed, default.** *Why: Criteria 2 and 3 require pre-fill whenever details are saved.***)**
- **Insurance typing errors found on billing records.** Baseline: No baseline in the evidence. Target: Fewer errors than before launch **(Proposed, decision.** *Why: No item gives a current error rate, so the team needs to measure one first.***)**

## 6. Open items and dependencies

**Open items**

- Open item: is group required to save, or optional as proposed? **(Proposed, decision.** *Why: Criterion 6 covers policy number only; the group rule changes what staff can save.***)**
- Open item: should an overwrite on the billing screen offer to update the saved details? **(Proposed, decision.** *Why: Criterion 7 does not say whether an overwrite should update the saved details.***)**
- Open item: how often do patients have a secondary policy or share a family policy? The answer decides whether one set of fields is enough. **(Proposed, decision.** *Why: The edge cases raise secondary policies and family policies; no evidence says how common they are.***)**
- Open item: how long saved insurance details are kept, and who may delete them. **(Proposed, decision.** *Why: No item gives a retention rule for insurance data.***)**

**Dependencies**

- A patient record screen and a billing screen already exist, and front-desk users can open both. **(Proposed, default.** *Why: The criteria assume both screens exist.***)**
- User accounts with a front-desk role are available, so saves can be attributed. **(Proposed, default.** *Why: Needed to restrict access and log who saved.***)**
