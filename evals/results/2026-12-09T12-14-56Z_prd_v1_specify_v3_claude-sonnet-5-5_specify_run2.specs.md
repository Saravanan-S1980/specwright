# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T003, M03-T004, D09-P002]
- A parent who books for a child types the child's name into a notes box, and the booking itself records the account holder's name and date of birth. [M03-T005, M03-T006, D09-P002]
- The front-desk procedure tells staff to check that a child's booking name matches the person present and to correct the record before the doctor opens the chart. [D10-P010]
- Couples who share a phone share one login, so each can see the other's appointments and records. [D09-P004, T-050]

**Challenges**

- Priya says mothers book a child, the record says the mother, and she catches the mismatch about half the time. [M04-T019, M04-T020]
- When the mismatch is missed, the wrong chart is opened, and two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- Two chart mix-ups reached the clinic's complaints desk, and both were parent bookings where the patient's name was only in a notes field. [M08-T030, M08-T031]
- Deepa says the mix-up happens maybe every third visit, and once the doctor started to prescribe for her instead of her son. **(Proposed, to check.** *Why: M03-T009 only asks how often 'that' happens. The mix-up itself is described in uncited M03-T008, so cite M03-T008 as well.***)**
- One customer says the clinic called out her name and pulled up her records for her daughter's visit, and they lost 20 minutes. [T-040]
- Separate accounts do not work for Deepa's family because the kids have no phone numbers and her mother-in-law does not use a phone. [M03-T013, M03-T014]
- One customer who shares a login with her husband says it is very awkward when it is a gynae visit. [T-050]

**Opportunity**

- Asked what one thing she would change, Deepa says to let her add her family and that she can live with everything else. [M03-T039, M03-T040]
- If the booking carries the real patient, the clinic opens the right chart without relying on staff to catch a mismatch. **(Proposed, default.** *Why: Follows from the booking carrying the patient's identity, which removes the manual check in the front-desk procedure.***)**

## 2. Scope boundary

**In scope**

- The requirements document asks that one login manage several people, each with their own profile, records and reminders. [D09-P005]
- A required 'Who is this visit for?' selector on the booking screen lists every profile under the login. *(Accepted feature: story 1, criterion 1.)*
- An account holder can add each family member as a separate profile with a name and date of birth, without a phone number for that person. *(Accepted feature: story 2, criterion 2.)*
- Each booking records the actual patient's name, and staff open the patient's chart from it. *(Accepted feature: story 3, criterion 3, criterion 4.)*
- Appointments and records are shown only for the profile that is selected. *(Accepted feature: story 4, criterion 5, criterion 6.)*
- Existing accounts get the account holder's own profile at release, and old bookings stay visible under it unchanged. *(Accepted feature: criterion 8.)*

**Out of scope**

- Automatically migrating or guessing patient names from old notes-box text into profiles is out of scope. *(Accepted feature: out-of-scope 1.)*
- Legal consent or proxy-access rules for adult dependents or for children at a given age are out of scope. *(Accepted feature: out-of-scope 2.)*
- Giving each dependent a separate login or phone number is out of scope. *(Accepted feature: out-of-scope 3.)*
- Changing the clinic's chart system beyond showing the booked patient's name is out of scope. *(Accepted feature: out-of-scope 4.)*
- Billing or insurance changes for family members are out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- One login holds a list of profiles, one per person. The account holder adds family members and picks one profile for each booking. *(Accepted feature: story 1, story 2.)*
- The booking carries the chosen profile to the clinic system, so staff see the patient's name and the account holder's name separately and open the patient's chart. *(Accepted feature: story 3, story 5.)*

Flow **(Proposed, default.** *Why: Shows the main path from choosing the patient to the clinic opening the right chart, with the add-person and missing-selection branches.***)**

```mermaid
flowchart TD
    begin(["Account holder starts a booking"])
    showSelector["Show 'Who is this visit for?' selector"]
    inList{"Is the patient in the list?"}
    addProfile["Add family member: name, date of birth"]
    selectProfile["Account holder selects a profile"]
    submitCheck{"Profile selected on submit?"}
    showError["Show 'Select who the visit is for'"]
    saveBooking["Save booking with the profile"]
    sendClinic["Send patient and account holder names to clinic"]
    openChart["Staff open the patient's chart"]
    done(["Visit booked for the right patient"])
    begin --> showSelector
    showSelector --> inList
    inList -->|"no"| addProfile
    inList -->|"yes"| selectProfile
    addProfile --> selectProfile
    selectProfile --> submitCheck
    submitCheck -->|"no"| showError
    showError --> selectProfile
    submitCheck -->|"yes"| saveBooking
    saveBooking --> sendClinic
    sendClinic --> openChart
    openChart --> done
```

## 4. Solution details

**Business rules**

- When a login has two or more profiles, no profile is preselected in the selector. **(Proposed, decision.** *Why: Selection must be a deliberate act, or a parent may book for herself by habit and recreate today's mix-up.***)**
- A profile needs a full name and a date of birth. A phone number is not asked for on a dependent's profile. **(Proposed, default.** *Why: Criterion 2 needs a profile without a phone, and the name and date of birth are the minimum to tell people apart.***)**
- The appointment list and records view return data for the selected profile only. Switching profile replaces what is shown. **(Proposed, default.** *Why: Criteria 5 and 6 are a privacy promise, so the filter must hold on the server and not only on the screen.***)**
- If a new profile has the same name and date of birth as an existing profile under the login, the app warns the account holder and still lets her save it. **(Proposed, decision.** *Why: Warning rather than blocking, because twins or a repeated name are possible, but a typo-duplicate is likely.***)**
- After a profile is added from the booking screen, it is selected for that booking. **(Proposed, default.** *Why: A parent who adds a profile in the middle of booking should not have to start over.***)**

**Data**

- The feature writes profile.id. Source: Generated by the system when a profile is created **(Proposed, default.** *Why: Each person needs a stable identity so bookings and records can be tied to them.***)**
- The feature writes profile.account_id. Source: The logged-in account that adds the profile **(Proposed, default.** *Why: Links each profile to the login that manages it.***)**
- The feature reads and writes profile.full_name. Source: 'Add family member' screen, or the existing account name for the own profile **(Proposed, default.** *Why: The patient's name must reach the booking and the staff screen.***)**
- The feature reads and writes profile.date_of_birth. Source: 'Add family member' screen, or the existing account date of birth for the own profile **(Proposed, default.** *Why: Required by criterion 2, and tells same-name patients apart.***)**
- The feature writes profile.is_account_holder. Source: Set by the system at release for existing accounts, and at sign-up for new ones **(Proposed, default.** *Why: Lets the clinic screen show the account holder separately from the patient.***)**
- The feature reads and writes profile.status. Source: Set to active on creation, to archived by the account holder **(Proposed, default.** *Why: Controls which profiles show in the selector.***)**
- The feature reads and writes booking.profile_id. Source: 'Who is this visit for?' selector on the booking screen **(Proposed, default.** *Why: The booking must carry the actual patient.***)**
- The feature reads booking.account_holder_name. Source: The logged-in account **(Proposed, default.** *Why: Shown separately from the patient name on the staff screen.***)**

**States and transitions**

- A profile is either active or archived. Only active profiles appear in the selector. **(Proposed, default.** *Why: Gives the account holder a way to retire a profile without deleting past bookings or chart links.***)**
- A profile becomes active when the account holder submits a name and date of birth, or at release for the account holder's own profile on an existing account. **(Proposed, default.** *Why: Creation is the only way in, and the first profile must exist for criterion 8.***)**
- When the account holder archives a profile, its past and upcoming bookings are kept and still show under that profile, and no new booking can be made for it. **(Proposed, decision.** *Why: Past bookings and appointment history must stay with the person they were for.***)**
- A booking with no profile selected cannot be submitted. The app shows 'Select who the visit is for' and the booking stays in draft. *(Accepted feature: criterion 7.)*

**Configuration**

- An admin can change the maximum number of profiles per login. The default is 10. **(Proposed, decision.** *Why: A cap is a limit users can feel, so the PM should choose it.***)**
- The selector label and the error message are fixed text, not admin settings. **(Proposed, default.** *Why: Keeps the build small; fixed wording is what the criteria already state.***)**

**Exceptions**

- Where two children under one login share a name and birth month, the staff screen shows each booking with the patient's full date of birth, so staff can tell them apart. **(Proposed, default.** *Why: Names alone cannot tell two same-name children apart, so staff need one more fact.***)**
- An adult dependent with no phone, such as a mother-in-law, is added by the account holder without the dependent confirming the profile. Consent rules are not handled. *(Accepted feature: criterion 2, out-of-scope 2.)*
- An old booking with the patient's name only in the notes box stays under the account holder's profile and still opens the account holder's chart. Nothing is guessed or moved. *(Accepted feature: criterion 8, out-of-scope 1.)*
- The front-desk check of patient name against the person present stays in force for bookings made before release. **(Proposed, decision.** *Why: The old bookings stay risky, so the existing manual check must remain for them.***)**
- A reminder for a dependent's visit goes to the account holder's phone and names the dependent. **(Proposed, decision.** *Why: Reminders go to the only phone the family has, and a reminder without the patient's name could lead to the wrong person attending.***)**
- Records already mixed under a shared couple login are not split automatically at release. Each partner starts with the one existing profile and has to add the other as a separate profile. **(Proposed, decision.** *Why: Splitting mixed records means guessing who owns what, and criterion 8 says only the own profile exists after release.***)**
- A child who turns 18, or a dependent who gets a phone, stays a profile under the account holder in this release. Moving to their own login is not supported. **(Proposed, decision.** *Why: Separate logins are out of scope (out-of-scope 3), so moving a person out cannot be built now.***)**

**Integrations**

- The booking passes the patient's name and the account holder's name to the clinic system as separate fields. The clinic system only shows them. Its chart logic is not changed. *(Accepted feature: criterion 3, out-of-scope 4.)*
- The booking also passes the patient's date of birth to the clinic system. **(Proposed, default.** *Why: Staff need the date of birth to tell same-name patients apart.***)**

**Permissions and audit**

- Only the account holder can add, edit, archive and select profiles under the login. **(Proposed, decision.** *Why: Access to a family's health data should have one clear owner.***)**
- Front-desk staff can see the patient name, date of birth and account holder on a booking, and cannot edit profiles. **(Proposed, decision.** *Why: Staff need to identify the patient and the booker, and have no reason to change profiles.***)**
- The system logs each profile creation, edit and archive with the account ID and a UTC time, and stores the profile ID on every booking. **(Proposed, default.** *Why: A standard trail helps trace any future chart mix-up.***)**

**Reporting**

- The team can see the number of logins with more than one profile, and the number of bookings made for a profile other than the account holder's own. **(Proposed, default.** *Why: Shows whether people use profiles and whether bookings still go to the wrong person.***)**
- The team can see the count of chart mix-ups and near-misses logged by the clinic, split by bookings made with a profile and bookings made before release. **(Proposed, default.** *Why: Chart mix-ups are the critical problem, so they should be counted after release.***)**

**Non functional**

- A newly added profile appears in the profile list within 5 seconds. *(Accepted feature: criterion 2.)*
- Profile data is encrypted in storage and in transit, as for other patient data in the product. **(Proposed, default.** *Why: Profiles hold health-related data; a standard protection is expected.***)**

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

- **Chart mix-ups and near-misses from bookings made with a profile.** Baseline: Two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003] Target: 0 after release, for bookings made with a profile **(Proposed, decision.** *Why: A booking that carries the real patient should remove this failure, and the harm is severe.***)**
- **Share of child bookings where the booked name differs from the person present.** Baseline: One parent says the wrong chart comes up maybe every third visit. **(Proposed, to check.** *Why: 'That' in M03-T009 is undefined in cited items; wrong-records topic is in M03-T008, which should be cited.***)** Target: None yet, see the open items.
- **Share of logins with more than one profile after release.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Time for a new profile to appear in the list.** Baseline: No baseline in the evidence. Target: 95% of new profiles appear within 5 seconds **(Proposed, default.** *Why: Criterion 2 sets 5 seconds as the limit, and a percentile makes it testable.***)**

## 6. Open items and dependencies

**Open items**

- Can a person on a shared phone switch to their partner's profile freely, or should switching need a PIN or other lock? **(Proposed, open question.** *Why: Without it a partner on a shared phone can open the other's records, which was the complaint behind story 4.***)**
- Who splits the mixed records of couples who already share a login, and how? **(Proposed, open question.** *Why: Decides how existing shared-login records are separated.***)**
- How does the clinic system match a new profile to a chart, and what happens for a patient with no chart yet? **(Proposed, open question.** *Why: Decides whether a new dependent gets a new chart or is matched to an existing one.***)**
- When a login has only one profile, is the selector still shown? **(Proposed, open question.** *Why: Affects the booking screen for the common case of one profile.***)**
- How many people do account holders book for today, and what is the most any one login needs? **(Proposed, open question.** *Why: No figure is given, and it sets the cap and the load.***)**
- Who owns the consent question for adult dependents, since it is out of scope here? **(Proposed, open question.** *Why: Out-of-scope 2 leaves consent open, but someone must own the answer before adults are added.***)**
- Set a target for the metric "Share of child bookings where the booked name differs from the person present". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Share of logins with more than one profile after release". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The clinic system must be able to receive and show the patient's name separately from the account holder's name. **(Proposed, default.** *Why: Criterion 3 depends on it, and the feature leaves the chart system unchanged beyond that.***)**
- Appointments and records must be stored against a profile, not only against the login. **(Proposed, default.** *Why: Criteria 5 and 6 need records tied to a profile, not to the login.***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- Reminders are sent in one big batch at the top of the hour. The provider queues them, and the tail end can take two hours on busy mornings. [M07-T003, M07-T004]
- Times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]
- Two patients have stopped waiting for the app: one puts everything in their own calendar and ignores the app's reminders, and one writes the date in a diary. [M01-T011, M01-T012, M02-T019, M02-T020]

**Challenges**

- About one in five reminders goes out more than an hour after its scheduled time, according to the SMS provider logs. [M07-T002]
- One patient says an SMS reminder arrived two hours after the appointment had started. [M01-T009, M01-T010]
- One parent's vaccination reminder came the evening after the slot, and the next slot was in three weeks. [M03-T019, M03-T020]
- One ticket says a reminder named Thursday when the appointment was on Wednesday. [T-047]
- One patient who travels for work says their reminders arrive about 5 hours off, and a reminder said the appointment was in 1 hour when it had been that morning. [T-038]
- One patient got a reminder at 2 am, which woke the whole house. [T-023]
- Front-desk staff say patients report not getting reminders or getting them after the appointment, and that a no-show costs the clinic money. **(Proposed, to check.** *Why: T029/T030 show complaints and no-show cost, but cited items don't establish Priya as front-desk staff; 'at the desk' is in uncited M04-T034.***)**
- Support counts 18 escalations, about half 'late' and half 'wrong time'. [M08-T018]

**Opportunity**

- Patients can act on a reminder because it arrives before the appointment and shows the right time and day, so fewer appointments are missed. **(Proposed, default.** *Why: Follows from the stories: reliable reminders are the point of the feature.***)**

## 2. Scope boundary

**In scope**

- Each reminder is handed to the SMS provider at its scheduled time, including on busy mornings. *(Accepted feature: story 1, criterion 1, criterion 2.)*
- The reminder text shows the correct time, weekday and date, with a time zone label when the patient is away from the clinic's zone. *(Accepted feature: story 2, criterion 3, criterion 4, criterion 5.)*
- Late reminders are not sent after the appointment starts, delayed reminders are listed for front-desk staff, and reminders due in the small hours are held. *(Accepted feature: criterion 6, criterion 7, criterion 8.)*

**Out of scope**

- Changing the SMS provider is out of scope. *(Accepted feature: out-of-scope 1.)*
- Calendar sync or adding appointments to a patient's own calendar is out of scope. *(Accepted feature: out-of-scope 2.)*
- Reducing the no-show rate in other ways, such as waitlists or overbooking, is out of scope. *(Accepted feature: out-of-scope 3.)*
- Letting patients choose reminder channels or times is out of scope. *(Accepted feature: out-of-scope 4.)*
- Automatic rebooking of missed appointments is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The feature sends each reminder when it is scheduled, instead of in one batch at the top of the hour. *(Accepted feature: story 1, story 2.)*
- It formats the appointment time, weekday and date from the stored UTC time in a named time zone, not the server's zone. *(Accepted feature: story 2, criterion 3, criterion 5.)*
- It never sends a reminder once the appointment has started, and it shows front-desk staff the reminders that are delayed. *(Accepted feature: criterion 6, criterion 7.)*

Flow **(Proposed, default.** *Why: Shows the main path from the criteria: check the start, apply quiet hours, format, hand over, flag delay.***)**

```mermaid
flowchart TD
    start(["Reminder reaches its scheduled time"])
    checkStarted{"Has the appointment already started?"}
    notSent(["Mark Not sent, no reminder"])
    checkQuiet{"Due in quiet hours and appointment at or after 10:00?"}
    hold["Hold until 08:00 local time"]
    format["Build text in clinic time zone with label"]
    handOver["Hand reminder to SMS provider"]
    checkLate{"Still unsent 30 minutes after schedule?"}
    flagDelayed["Flag Delayed on front-desk report"]
    sent(["Reminder sent"])
    start --> checkStarted
    checkStarted -->|"yes"| notSent
    checkStarted -->|"no"| checkQuiet
    checkQuiet -->|"yes"| hold
    checkQuiet -->|"no"| format
    hold -->|"08:00 reached"| checkStarted
    format --> handOver
    handOver --> checkLate
    checkLate -->|"yes"| flagDelayed
    checkLate -->|"no"| sent
    flagDelayed -->|"keep trying"| checkStarted
```

## 4. Solution details

**Business rules**

- A scheduler runs every minute and hands every reminder due at that minute to the SMS provider, oldest scheduled time first. **(Proposed, default.** *Why: A scheduler that runs each minute replaces the hourly batch and keeps the 5 minute target in criterion 1 within reach.***)**
- The text is built by converting the stored UTC start time into the chosen time zone first, and then reading the time, weekday and date from the converted value, never from the UTC date. **(Proposed, default.** *Why: Criteria 3 to 5 need one clear zone for the text. Taking the date after conversion fixes the wrong-day reminders.***)**
- The text always shows the appointment time in the clinic's time zone with its zone label, for example '2:30 pm IST', and never uses the phone's current zone. **(Proposed, decision.** *Why: Criterion 5 gives the clinic's zone as the reference when the phone is elsewhere. The zone label stops guessing between the app and the reminder.***)**
- If the send time passes the appointment start, no reminder is sent. *(Accepted feature: criterion 6.)*
- The check against the appointment start is made at the moment of handing over to the provider, not only when the reminder is scheduled. **(Proposed, default.** *Why: Criterion 6 is only safe if the check is made at the last moment, after any queue or hold.***)**
- A reminder scheduled for 02:00 local time is held until 08:00 local time, unless the appointment starts before 10:00. *(Accepted feature: criterion 8.)*
- If the same reminder is also sent as a push notification, the push follows the same rules as the SMS: no push after the appointment start. **(Proposed, decision.** *Why: Sending an alert after the appointment has started helps nobody and the feature's aim is reminders before the visit.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointment record, stored in UTC **(Proposed, default.** *Why: The start time is needed to check the cut-off and to build the text.***)**
- The feature reads clinic.time_zone. Source: Clinic settings, as an IANA zone such as Asia/Kolkata **(Proposed, decision.** *Why: Used to format the time and label in the reminder text.***)**
- The feature reads patient.profile_time_zone. Source: Patient profile **(Proposed, decision.** *Why: Criterion 3 names the profile zone, and it is needed if the profile zone is used for the text.***)**
- The feature reads reminder.scheduled_at_utc. Source: Reminder schedule **(Proposed, default.** *Why: Tells the scheduler when the reminder is due.***)**
- The feature reads and writes reminder.state. Source: Scheduler **(Proposed, default.** *Why: Holds Scheduled, Held, Handed to provider, Not sent or Delayed.***)**
- The feature writes reminder.handed_over_at. Source: Scheduler, at the moment of handing over to the SMS provider **(Proposed, default.** *Why: Needed to measure the 5 minute target and the delay.***)**
- The feature writes reminder.text. Source: Reminder generator **(Proposed, default.** *Why: Stores what the patient was told, to check disputes about time and day.***)**
- The feature reads patient.phone_number. Source: Patient profile **(Proposed, default.** *Why: Needed to address the SMS.***)**
- The feature reads and writes reminder.delayed_flag. Source: Scheduler, set at the delay threshold **(Proposed, default.** *Why: Feeds the front-desk delayed report.***)**

**States and transitions**

- A reminder is in one of these states: Scheduled, Held, Handed to provider, Not sent (appointment started), Delayed. **(Proposed, default.** *Why: The states are needed to build criteria 6 and 7 and to report on them.***)**
- Scheduled moves to Handed to provider when the scheduler hands it over, to Held when it falls in the quiet period, and to Not sent when the appointment start has passed. **(Proposed, default.** *Why: Direct statement of the moves in the flow.***)**
- Held moves to Scheduled again at 08:00 local time, so it is checked and sent like any other reminder. **(Proposed, default.** *Why: Criterion 8 holds reminders until 08:00.***)**
- A reminder still unsent 30 minutes after its scheduled time gets the Delayed flag. It can still be sent until the appointment starts. **(Proposed, default.** *Why: Criterion 7 sets the 30 minute mark. Delayed is a flag so the reminder can still be sent.***)**

**Configuration**

- An admin can change the quiet period start and end and the appointment-start cut-off. Defaults: quiet from 02:00 to 08:00 local, cut-off 10:00. **(Proposed, decision.** *Why: Quiet hours are a business choice about when patients are disturbed. Criterion 8 gives the 02:00 to 08:00 values and the 10:00 exception.***)**
- An admin can change the delay threshold for the front-desk report. Default: 30 minutes. **(Proposed, default.** *Why: Criterion 7 sets 30 minutes. Making it a setting costs little.***)**

**Exceptions**

- A patient whose phone is in another time zone gets the clinic's time and zone label, and the phone's zone is ignored. **(Proposed, default.** *Why: Edge case: traveller whose phone is in another zone, with reminders reported 5 hours off.***)**
- If an appointment is booked after its reminder was due but before it starts, the reminder is sent at once, once only. **(Proposed, decision.** *Why: Edge case: booking less than an hour before the start. Sending late is better than nothing, but a business could prefer to stay silent.***)**
- On a daylight saving change day, the conversion uses the zone's rules for that date, so the text shows the real local time. **(Proposed, default.** *Why: Edge case: daylight saving change day.***)**
- A reminder that reaches the front of the queue after the appointment start is dropped and marked Not sent. It is never sent late. **(Proposed, default.** *Why: Edge case: a 10:00 appointment reminded at 11:40 after a queue.***)**
- For an appointment where the UTC date differs from the local date, the weekday and date shown are the local ones. **(Proposed, default.** *Why: Edge case: UTC date and local date differ for late-evening or early-morning appointments.***)**
- If the provider rejects or fails a handover, the scheduler retries once a minute up to 3 times, and stops earlier if the appointment starts. After the last retry the reminder is flagged Delayed. **(Proposed, decision.** *Why: A rejected handover would otherwise lose the reminder silently. Retry count and spacing are business trade-offs.***)**

**Integrations**

- The feature relies on an SMS provider, and the provider's logs show when each reminder went out. [M07-T002]
- The product records the time it handed each reminder to the provider and the provider's reply, and reads the provider's delivery status if the provider offers it. **(Proposed, default.** *Why: Needed to check criterion 1 and to list delayed reminders.***)**

**Permissions and audit**

- Front-desk staff can see the delayed reminders on a report. *(Accepted feature: criterion 7.)*
- Each reminder logs its scheduled time, each state change with its time, the provider's reply, and the time zone used for the text. **(Proposed, default.** *Why: Support needs a trail to find out why a reminder was late. Priya says she has no idea why reminders fail.***)**
- The delayed report shows the patient name, appointment time, scheduled time and delay, and does not show the message text or the phone number. **(Proposed, decision.** *Why: Phone numbers and message text are personal health-related data, and staff need only the appointment and timing to chase a delay.***)**

**Reporting**

- The front-desk report lists reminders still unsent 30 minutes after their scheduled time. *(Accepted feature: criterion 7.)*
- A daily view shows reminders by state, the share handed over within 5 minutes, the share delivered within 15 minutes, and the count Not sent because the appointment had started. **(Proposed, default.** *Why: Gives the team the numbers behind criteria 1, 2 and 6, which nobody can see today.***)**

**Non functional**

- A reminder is handed to the provider within 5 minutes of its scheduled time, even with 500 other reminders in the same hour. *(Accepted feature: criterion 1.)*
- At least 99% of 1,000 reminders scheduled in one hour are delivered within 15 minutes of their scheduled time. *(Accepted feature: criterion 2.)*
- If the scheduler was down, reminders due during the outage are sent on restart, unless the appointment has started. **(Proposed, decision.** *Why: Reminders are time-critical, so the scheduler must not be down when they are due.***)**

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

- **Reminders sent more than 1 hour after scheduled time.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Under 1% **(Proposed, default.** *Why: Criterion 2 allows at most 1% beyond 15 minutes, so beyond an hour must be no more.***)**
- **Reminders delivered within 15 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, default.** *Why: Matches criterion 2.***)**
- **Reminders handed to the provider within 5 minutes of scheduled time.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, decision.** *Why: Criterion 1 sets 5 minutes for one case; applying it to all is a proposal to confirm.***)**
- **Reminders sent after the appointment start.** Baseline: No baseline in the evidence. Target: 0 **(Proposed, default.** *Why: Criterion 6 says none is sent after the start.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'; the period is not stated. **(Proposed, to check.** *Why: Count and split match, but the cited turn says nothing about the period, so 'period is not stated' isn't shown.***)** Target: None yet, see the open items.
- **No-show rate.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- Which time zone does the text use when the patient's profile zone differs from the clinic's zone: the profile zone (criterion 3) or the clinic's zone (criterion 5)? **(Proposed, open question.** *Why: Criterion 3 and criterion 5 name two different zones for the text, so the rule is unclear.***)**
- For a 02:00 reminder where the appointment starts before 10:00, is it sent at 02:00, or at some other time? **(Proposed, open question.** *Why: Criterion 8 does not say what happens to a reminder for an appointment starting before 10:00.***)**
- Is 'local time' in the quiet period the clinic's time or the patient's? **(Proposed, open question.** *Why: Criterion 8 uses 'local time' and the build needs to know whose.***)**
- Are push notifications part of this feature, or only SMS? **(Proposed, open question.** *Why: One ticket reports a late push notification, and the criteria only talk about SMS.***)**
- Does the SMS provider return delivery receipts that let us measure delivery within 15 minutes? **(Proposed, open question.** *Why: Criterion 2 measures delivery, not handover, so we need delivery receipts.***)**
- What is the real peak number of reminders per hour, and does the provider cap how many we can send per minute? **(Proposed, open question.** *Why: Criteria give 1,000 per hour as a busy morning, but the real peak and the provider's rate limits are not given.***)**
- Does every patient profile already hold a time zone, and what is used when it is empty? **(Proposed, open question.** *Why: Criterion 3 assumes a profile time zone exists.***)**
- Set a target for the metric "Support escalations about late or wrong-time reminders". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "No-show rate". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- Appointment times are already stored in UTC, and the new text must be built from them. **(Proposed, to check.** *Why: T006 confirms UTC storage, but not that new text must be built from it; it only describes server-time-zone formatting bug.***)**
- The SMS provider accepts messages through the hour and not only in one batch at the top of the hour. **(Proposed, default.** *Why: The provider must take messages through the hour instead of one batch for the scheduler to work.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- The front desk keeps a notebook and, when someone cancels, rings the next name. **(Proposed, to check.** *Why: Priya keeps a notebook and rings next name, but cited items don't show it's the front desk; cite M04-T034.***)**
- The paper list exists because there is nothing in the app for waiting on a cancellation. [M04-T033, M04-T034]
- One interviewee checks the app back every morning when she can't get a slot. [M01-T025, M01-T026]
- One ticket says the patient checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]

**Challenges**

- One interviewee checks the app every day at lunch and is usually too late when someone cancels. [M03-T023, M03-T024]
- The notebook works, but one interviewee says it depends on her and not on the system. [M04-T035, M04-T036]
- One interviewee says pediatricians are always full and nobody tells you when a gap opens. [M03-T022]
- One ticket says the patient has been waiting for a physio slot since February. [T-053]
- Support got about 35 chats this month from people asking to join a list. [M08-T033, M08-T034]

**Opportunity**

- One interviewee wishes the app would tell her when something opens up with Dr. Rao. [M01-T025, M01-T026]
- One interviewee would put her name down for any cancellation in the next two weeks. [M01-T027, M01-T028]
- Patients stop checking the app by hand, and front-desk staff stop phoning the next name from a notebook. **(Proposed, default.** *Why: Follows from replacing manual checking and phoning with a system queue; no item measures it.***)**

## 2. Scope boundary

**In scope**

- A signed-in patient can join the waitlist of a fully booked doctor and choose a date window, such as the next 14 days. *(Accepted feature: story 1, criterion 1.)*
- A waiting patient gets a push notification when a slot opens with that doctor. *(Accepted feature: story 2, criterion 3.)*
- Waiting patients are notified one at a time in join order, and the next name is notified if the first does not book in 30 minutes. *(Accepted feature: criterion 4, criterion 5.)*
- A patient can leave the waitlist. *(Accepted feature: criterion 7.)*
- Front-desk staff see a doctor's waitlist in the staff view, in join order with join date and time. *(Accepted feature: story 3, criterion 8.)*

**Out of scope**

- Automatically booking a slot for the patient without their confirmation is out of scope. *(Accepted feature: out-of-scope 1.)*
- Suggesting other doctors or specialities when the chosen doctor is full is out of scope. *(Accepted feature: out-of-scope 2.)*
- Increasing doctor capacity or opening extra slots is out of scope. *(Accepted feature: out-of-scope 3.)*
- Alerts by SMS, WhatsApp or email are out of scope; this version uses push only. *(Accepted feature: out-of-scope 4.)*
- Importing existing paper notebook entries is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- A patient who finds a doctor fully booked can join a waitlist for that doctor and pick a date window. *(Accepted feature: story 1, story 4.)*
- When a slot opens, the earliest matching name gets a push. If they don't book within 30 minutes, the next name gets it. Booking marks the entry Fulfilled. *(Accepted feature: criterion 4, criterion 5, criterion 6.)*
- Front-desk staff read the same waitlist in the staff view instead of a paper notebook. *(Accepted feature: story 3, criterion 8.)*

Flow **(Proposed, default.** *Why: Shows the one-at-a-time offer loop from criteria 3 to 6, with the lead-time check from the edge cases.***)**

```mermaid
flowchart TD
    start(["A doctor's slot is cancelled"])
    leadCheck{"Slot starts at least 60 minutes away?"}
    findMatch["Find Waiting entries whose window covers the slot"]
    anyMatch{"Any matching entry?"}
    notifyNext["Push earliest unnotified entry, start 30-minute timer"]
    booked{"Patient books within 30 minutes?"}
    fulfil["Mark entry Fulfilled, stop alerts"]
    moreNames{"More matching entries left?"}
    endFulfilled(["Slot taken by waitlist patient"])
    endOpen(["Slot returns to normal booking"])
    start --> leadCheck
    leadCheck -->|"yes"| findMatch
    leadCheck -->|"no, too late to book"| endOpen
    findMatch --> anyMatch
    anyMatch -->|"yes"| notifyNext
    anyMatch -->|"no"| endOpen
    notifyNext --> booked
    booked -->|"yes"| fulfil
    fulfil --> endFulfilled
    booked -->|"no, 30 minutes passed"| moreNames
    moreNames -->|"yes"| notifyNext
    moreNames -->|"no"| endOpen
```

## 4. Solution details

**Business rules**

- The 'Join waitlist' button shows only when the doctor has no free slot in the next 30 days. *(Accepted feature: criterion 2.)*
- The queue is ordered by join time; the earliest matching entry is notified first. *(Accepted feature: criterion 4.)*
- A freed slot matches an entry only if its date falls inside that entry's window. Non-matching entries are skipped, and keep their place in the queue. **(Proposed, default.** *Why: A slot is a match only if it falls inside the window the patient chose, per the first edge case.***)**
- The patient picks a window of 7, 14 or 30 days from the day they join. **(Proposed, decision.** *Why: The criteria show only a 14-day window; the choice of options changes what patients can ask for.***)**
- A patient can have only one active entry per doctor. A second join attempt shows the existing entry instead of creating a new one. **(Proposed, default.** *Why: Duplicate entries would let one patient be notified twice and block fairness; one active entry is the plain rule.***)**
- If two patients try to book the same freed slot, the first confirmed booking wins. The other sees that the slot is gone and stays on the waitlist. **(Proposed, decision.** *Why: Two taps on one slot need a single winner; first-confirmed is the usual rule and is fair to both.***)**
- No alert is sent if the slot starts in under 60 minutes. **(Proposed, decision.** *Why: A last-minute slot cannot be booked in time; the cut-off trades slots filled against useless alerts.***)**
- A patient who does not book within 30 minutes stays Waiting for later slots and is not offered that same slot again. **(Proposed, decision.** *Why: Patients who miss one offer may still want a later one; dropping them would punish a missed push.***)**
- When a patient books a regular slot with the same doctor, their waitlist entry for that doctor is closed as Fulfilled. This applies to bookings made by staff too. **(Proposed, decision.** *Why: The entry is stale once the patient holds a slot with that doctor; closing it avoids alerts they no longer need.***)**

**Data**

- The feature writes waitlist_entry.id. Source: Created by the system on join **(Proposed, default.** *Why: Identifies each entry.***)**
- The feature reads and writes waitlist_entry.patient_id. Source: Signed-in patient **(Proposed, default.** *Why: Links the entry to the patient.***)**
- The feature reads and writes waitlist_entry.doctor_id. Source: Doctor page the patient is on **(Proposed, default.** *Why: Says which doctor's waitlist.***)**
- The feature reads and writes waitlist_entry.window_end. Source: Date window chosen on the join screen **(Proposed, decision.** *Why: Decides which slots match and when the entry expires.***)**
- The feature writes waitlist_entry.joined_at. Source: System clock, stored in UTC **(Proposed, default.** *Why: Sets queue order and is shown to staff.***)**
- The feature reads and writes waitlist_entry.status. Source: System (Waiting, Fulfilled, Left, Expired) **(Proposed, default.** *Why: Drives alerts and screens.***)**
- The feature writes offer.slot_id. Source: Booking system, from the cancelled slot **(Proposed, default.** *Why: Says which slot was offered.***)**
- The feature writes offer.notified_at. Source: Push service send time **(Proposed, default.** *Why: Starts the 30-minute timer and measures delay.***)**
- The feature reads and writes offer.status. Source: System (Notified, Booked, Lapsed) **(Proposed, default.** *Why: Tracks whose turn it is.***)**
- The feature reads slot.start_time. Source: Booking system **(Proposed, default.** *Why: Needed to match the window and apply the minimum lead time.***)**
- The feature reads patient.push_enabled. Source: App or device push permission **(Proposed, default.** *Why: Shows when the patient can't be reached by push.***)**
- The feature writes waitlist_entry.removed_by. Source: Patient or staff ID at removal **(Proposed, default.** *Why: Audit of who removed an entry.***)**

**States and transitions**

- A Fulfilled or removed entry gets no further alerts. *(Accepted feature: criterion 6, criterion 7.)*
- An entry has four states: Waiting, Fulfilled, Left and Expired. **(Proposed, default.** *Why: Waiting and Fulfilled come from the criteria; Expired covers a window that ends with no slot.***)**
- A new entry starts as Waiting. It becomes Fulfilled when the patient books an offered slot, Left when the patient taps 'Leave waitlist', and Expired when its date window ends. **(Proposed, default.** *Why: Makes each move testable.***)**
- Each alert is an offer with its own state: Notified, then Booked if the patient books within 30 minutes, or Lapsed if they don't. **(Proposed, default.** *Why: The 30-minute turn-taking needs a state per offer, kept apart from the entry.***)**

**Configuration**

- An admin can change the offer time (default 30 minutes) and the minimum time before the slot starts (default 60 minutes). **(Proposed, decision.** *Why: The 30 minutes comes from the criteria, but a clinic may want a different length.***)**
- The window options and the 30-day free-slot check are fixed in this version and not admin settings. **(Proposed, default.** *Why: Keeps the first version simple; the criteria don't name a limit.***)**

**Exceptions**

- A cancelled slot outside a patient's window sends that patient no alert. **(Proposed, default.** *Why: Edge case 1: out-of-window cancellations must not alert.***)**
- If push is off on the patient's phone, the alert is not seen. The offer lapses after 30 minutes and the next name is notified. The waitlist screen shows that push is off. **(Proposed, decision.** *Why: Edge case 3: SMS and email are out of scope, so the fallback is the in-app screen and the queue moving on.***)**
- Staff who book a person by phone from the old notebook book normally. If that person has an entry for the doctor, it closes as Fulfilled. Staff can also remove an entry in the staff view. **(Proposed, decision.** *Why: Edge case 7: staff may still book from the old notebook, so the entry must not stay live.***)**
- A slot freed inside the minimum lead time is not offered, and stays open for normal booking. **(Proposed, default.** *Why: Edge case 6: the slot opens too late to book.***)**
- When no matching name remains, or the last offer lapses, the slot returns to normal booking. **(Proposed, default.** *Why: If the last name does not book, the slot must not be lost.***)**

**Integrations**

- The feature uses the app's push notification service to send alerts. It sends the doctor name and slot time. **(Proposed, default.** *Why: Alerts need push delivery; the items name no system.***)**
- The booking system tells the waitlist when a slot is cancelled or booked. The waitlist reads slot status and time from it. **(Proposed, default.** *Why: The feature must react to cancellations and booking.***)**

**Permissions and audit**

- Front-desk staff can view the full waitlist for a doctor, with patient names, in the staff view. *(Accepted feature: criterion 8.)*
- A patient sees only their own entries. Only signed-in patients can join, and only staff can see other patients' names. **(Proposed, decision.** *Why: Names on a list are personal data; limiting patients to their own entries is the safe choice.***)**
- The system logs each join, leave, alert sent, offer lapsed, booking and staff removal, with time and the patient or staff ID. **(Proposed, default.** *Why: Without a log, support can't answer a patient who says they got no alert.***)**
- Closed entries and logs are kept for 90 days, then deleted. **(Proposed, decision.** *Why: Retention is a privacy trade-off the PM must set.***)**

**Reporting**

- The team can see, per doctor, the number of Waiting entries, alerts sent, offers booked and offers lapsed. **(Proposed, default.** *Why: Shows demand and whether the queue works.***)**
- Support chats asking for a waitlist are counted each month and compared with before launch. **(Proposed, default.** *Why: Story 4 assumes support chats fall; the team needs to check it.***)**

**Non functional**

- The push notification arrives within 2 minutes of the slot being cancelled. *(Accepted feature: criterion 3.)*
- Booking a freed slot is atomic: only one booking succeeds per slot. **(Proposed, default.** *Why: Two patients tapping book at once must not both get the slot.***)**
- If a push send fails, the system retries up to 3 times, 1 minute apart. If all fail, the offer lapses early and the next name is notified. **(Proposed, decision.** *Why: Alerts are time-critical, so a failed send should be tried again.***)**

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

- **Support chats asking for a waitlist per month.** Baseline: About 35 chats this month [M08-T033, M08-T034] Target: 15 or fewer a month **(Proposed, decision.** *Why: Story 4 assumes the option cuts chats; this is a bit under half of the current count, and the assumption is untested.***)**
- **Time from slot cancellation to push notification.** Baseline: No baseline in the evidence. Target: Within 2 minutes for every alert **(Proposed, default.** *Why: Taken from criterion 3.***)**
- **Share of offered slots that are booked by the notified patient.** Baseline: No baseline in the evidence. Target: None yet, see the open items.
- **Cancelled slots refilled through the waitlist.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- What is the expected number of waitlist entries per doctor and cancellations per day? **(Proposed, open question.** *Why: The 30-minute timer and the cap both depend on volume nobody has given.***)**
- During the 30 minutes, can other patients book the offered slot, or is it held for the notified patient? **(Proposed, open question.** *Why: Criterion 5 does not say whether others can book during the 30 minutes.***)**
- Should booking a regular slot close the entry only if the new slot is later than the waitlist slot, or always? **(Proposed, open question.** *Why: A patient may want only an earlier slot; closing on any booking could be wrong.***)**
- Is there a limit on how many doctors one patient can wait on at once? **(Proposed, open question.** *Why: No item says whether a cap is wanted.***)**
- Can front-desk staff add a patient to a waitlist, or only view and remove entries? **(Proposed, open question.** *Why: Story 3 mentions the notebook but not whether staff add people.***)**
- Set a target for the metric "Share of offered slots that are booked by the notified patient". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**
- Set a target for the metric "Cancelled slots refilled through the waitlist". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The app can already send push notifications and holds each patient's push permission status. **(Proposed, default.** *Why: The feature needs a working push channel in the app.***)**
- A staff view of doctors' schedules exists to carry the waitlist screen. **(Proposed, default.** *Why: Criterion 8 needs a staff view to add the list to.***)**
- The booking system can report free slots per doctor for the next 30 days and send cancellation events. **(Proposed, default.** *Why: Criterion 2 needs a way to check free slots in the next 30 days.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- When the payment page stuck on a spinner, one patient pressed Pay again. [T-022]
- That patient then saw two pending charges on their statement and asked whether they had to call their bank or whether support could reverse one. [T-022]
- One patient says their bank told them to talk to the merchant about the second charge. [T-037]

**Challenges**

- Four tickets report a patient charged twice for one copay or appointment. [T-002, T-022, T-037, T-049]
- One patient says this is the second double charge in two months, and asks why it keeps happening. [T-049]
- One patient asks when the refund will arrive. [T-037]

**Opportunity**

- A patient who is charged twice no longer has to call the bank or support to get the second charge back. **(Proposed, default.** *Why: Follows from the tickets: each patient is left to chase the refund themselves.***)**
- Support receives fewer double-charge tickets. **(Proposed, default.** *Why: An inference: double-charge tickets should fall if duplicates are prevented and refunded automatically.***)**

## 2. Scope boundary

**In scope**

- The Pay button stops accepting taps once a payment is submitted. *(Accepted feature: story 1.)*
- The system creates only one charge for one copay or appointment, and rejects a second payment while the first is pending. *(Accepted feature: story 2, criterion 3.)*
- A duplicate charge is refunded automatically and the patient is told. *(Accepted feature: story 3.)*
- The payment page shows the status of an earlier attempt before offering Pay. *(Accepted feature: story 4, criterion 4.)*
- A one-time sweep finds duplicate charges made before release and refunds them under the same rules. **(Proposed, decision.** *Why: The edge cases include patients already charged twice before the fix ships. Refunding them costs money and effort, so the PM chooses.***)**

**Out of scope**

- Out of scope: speeding up refunds after appointment cancellation, which is a different problem. *(Accepted feature: out-of-scope 1.)*
- Out of scope: double-booking of appointment slots. *(Accepted feature: out-of-scope 2.)*
- Out of scope: changing payment providers or adding payment methods. *(Accepted feature: out-of-scope 3.)*
- Out of scope: fixing the root cause of the payment page hanging on a spinner. *(Accepted feature: out-of-scope 4.)*
- Out of scope: handling disputes or chargebacks filed with the patient's bank. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The payment page blocks repeat taps and the server allows only one open or successful payment per appointment copay. *(Accepted feature: story 1, story 2.)*
- If two charges still succeed, the system refunds the second one without the patient asking and sends the patient a message. *(Accepted feature: story 3.)*
- When a patient returns to the payment page, it shows what happened to the earlier attempt. *(Accepted feature: story 4.)*

Flow **(Proposed, default.** *Why: Shows the check before payment, the three provider outcomes, and the refund path if a duplicate still gets through.***)**

```mermaid
flowchart TD
    start(["Patient opens payment page"])
    checkPrior{"Earlier attempt for this appointment?"}
    showStatus(["Show earlier status, no Pay button"])
    offerPay["Show Pay button"]
    tapPay["Patient taps Pay, button disabled"]
    createCharge["Send one charge with unique key"]
    result{"Provider response?"}
    paid["Mark paid, show paid"]
    failed["Mark failed, re-enable Pay"]
    timeout(["Mark pending, status shown on reopen"])
    dupCheck{"Second successful charge found?"}
    refund["Start refund within 1 business day"]
    notify["Message patient within 15 minutes"]
    endOk(["Payment complete"])
    start --> checkPrior
    checkPrior -->|"paid or pending"| showStatus
    checkPrior -->|"none or failed"| offerPay
    offerPay --> tapPay
    tapPay --> createCharge
    createCharge --> result
    result -->|"confirmed"| paid
    result -->|"declined"| failed
    result -->|"no response in 30 seconds"| timeout
    failed --> offerPay
    paid --> dupCheck
    dupCheck -->|"yes"| refund
    dupCheck -->|"no"| endOk
    refund --> notify
    notify --> endOk
```

## 4. Solution details

**Business rules**

- A duplicate is a second successful charge for the same appointment and the same copay. **(Proposed, decision.** *Why: Two payments are duplicates only if they are for the same appointment and the same copay. A wrong definition would refund valid payments.***)**
- Each payment attempt carries a unique key tied to the appointment and the charge, so a repeat request is treated as the same charge. **(Proposed, default.** *Why: A server-side key stops duplicates from double taps, new page loads, tabs and devices, which a disabled button cannot.***)**
- The Pay button is disabled once a payment is submitted and while the spinner shows. *(Accepted feature: criterion 2.)*
- While an attempt for an appointment is pending, the server rejects a second payment for it and creates no new charge. *(Accepted feature: criterion 3.)*
- A failed attempt, such as a declined card, does not block a new attempt, which creates one new charge. *(Accepted feature: criterion 8.)*
- When a duplicate is detected, a refund of the second charge starts within 1 business day without the patient asking. *(Accepted feature: criterion 5.)*
- The patient receives a message within 15 minutes of the refund being created, stating the refunded amount and the appointment. *(Accepted feature: criterion 6.)*
- The refund is for the full amount of the second charge. **(Proposed, default.** *Why: The patient should get back exactly what they were over-charged.***)**

**Data**

- The feature reads payment_attempt.appointment_id. Source: Appointment the patient is paying for **(Proposed, default.** *Why: The duplicate check keys on the appointment.***)**
- The feature reads payment_attempt.charge_type. Source: Payment page (copay or appointment charge) **(Proposed, default.** *Why: Distinguishes one copay from another charge on the same appointment.***)**
- The feature writes payment_attempt.unique_key. Source: Generated by the server for each attempt **(Proposed, default.** *Why: Lets the provider and the server treat a repeat request as the same charge.***)**
- The feature reads and writes payment_attempt.status. Source: Payment provider result **(Proposed, default.** *Why: Holds pending, paid or failed, and drives the Pay button and the status shown.***)**
- The feature reads and writes payment_attempt.provider_reference. Source: Payment provider **(Proposed, default.** *Why: Needed to look up an earlier attempt and to refund the right charge.***)**
- The feature reads payment_attempt.amount. Source: Appointment copay **(Proposed, default.** *Why: The refund amount equals the second charge's amount.***)**
- The feature writes duplicate.cause. Source: System, when the duplicate is detected **(Proposed, default.** *Why: Lets the team report how duplicates arise.***)**
- The feature reads and writes refund.status. Source: Payment provider refund result **(Proposed, default.** *Why: Tracks started, refunded or failed, and feeds retries and the support queue.***)**
- The feature writes refund.started_at. Source: System clock when the refund is created **(Proposed, default.** *Why: Measures the 1 business day deadline and the 15-minute message window.***)**
- The feature writes refund.patient_notified_at. Source: Patient messaging **(Proposed, default.** *Why: Shows whether the 15-minute message was sent in time.***)**

**States and transitions**

- A payment attempt is in one of three states: pending, paid or failed. **(Proposed, default.** *Why: Each attempt needs a clear status for the page to show and the server to check.***)**
- A new attempt moves to pending when the patient taps Pay, to paid when the provider confirms, and to failed when the provider declines. **(Proposed, default.** *Why: Defines when a patient can and cannot pay again.***)**
- An attempt that times out with no provider response stays pending until the provider reports its outcome. **(Proposed, decision.** *Why: If a timed-out attempt were marked failed, the patient could pay again while the first charge may still go through. That is the case in the tickets.***)**
- A detected duplicate moves from duplicate detected to refund started to refunded, or to refund failed if the provider refuses the refund. **(Proposed, default.** *Why: Tracks the refund so support and reporting can see where it is.***)**

**Configuration**

- An admin can change the request timeout. The default is 30 seconds. **(Proposed, default.** *Why: Criterion 4 sets the 30 seconds. Keeping it as a setting lets the team change it without a release.***)**
- An admin can switch automatic refunds off. Detected duplicates then go to a support queue and the patient message is still sent. The default is on. **(Proposed, decision.** *Why: Refunding money automatically is a business risk. A switch gives a manual fallback.***)**

**Exceptions**

- If a patient taps Pay again after a hung spinner and the first charge has gone through, the server creates no new charge and the page shows the earlier attempt's status. **(Proposed, default.** *Why: Edge case 1: the first charge may already have succeeded at the provider.***)**
- If the bank returns the patient to the merchant page and the payment is already recorded, the page shows paid and offers no Pay button. *(Accepted feature: criterion 7.)*
- If a patient pays from two tabs or two devices, the server accepts the first request and rejects the second. **(Proposed, default.** *Why: The check is on the appointment and charge, not on the page session, so it also covers the edge case of two tabs or two devices.***)**
- Two different appointments with the same copay on the same day are separate payments and are never treated as duplicates. **(Proposed, default.** *Why: Edge case 5: separate appointments are separate payments.***)**
- If the page cannot get the status of an earlier attempt from the provider, it shows that the status is unavailable and offers no Pay button. **(Proposed, decision.** *Why: If the status can't be confirmed, offering Pay risks a second charge. Blocking pay trades a short delay for safety.***)**
- If a refund is refused or fails, it is retried once a day for 3 days, then goes to the support queue. **(Proposed, decision.** *Why: A refund that fails leaves the patient out of pocket, so it needs a defined retry and an owner.***)**

**Integrations**

- The payment provider receives the charge with its unique key, returns the result of an earlier attempt when asked, and creates the refund. **(Proposed, default.** *Why: Ties the feature to the payment provider already in use. The provider is not named in any item.***)**
- The patient message goes through the product's existing patient messaging, with the channel still to be confirmed. **(Proposed, default.** *Why: Criterion 6 needs a message but no item says which channel exists.***)**

**Permissions and audit**

- Support staff can view a patient's payment attempts and refund status. A patient sees only their own payments. **(Proposed, decision.** *Why: Support needs to see attempts and refunds to answer patients, but showing payment data widens access.***)**
- Every attempt, rejected second payment, duplicate detection, refund and patient message is logged with the appointment ID, the time and the actor, which is the patient or the system. **(Proposed, default.** *Why: A record of each step lets the team answer a patient who asks why it happened.***)**

**Reporting**

- Each detected duplicate records how it arose, such as a repeat tap, a new page load, the bank return page or another cause. **(Proposed, default.** *Why: One patient asks why it keeps happening. The team needs the cause of each duplicate to answer.***)**
- A weekly report shows duplicate charges detected, second payments rejected, refunds started within 1 business day and messages sent within 15 minutes. **(Proposed, default.** *Why: Shows whether the feature is working and whether refunds meet the deadlines.***)**

**Non functional**

- The check for an open attempt must hold when two requests for the same appointment arrive at the same moment: only one creates a charge. **(Proposed, default.** *Why: Without it, simultaneous requests could both pass the pending check.***)**
- Timestamps are stored in UTC, and the business-day deadline is calculated from a defined business calendar. **(Proposed, default.** *Why: Needed to measure the 1 business day deadline in criterion 5.***)**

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

- **Duplicate charges created after release.** Baseline: No baseline in the evidence. Target: 0 new duplicate charges caused by repeat taps, new page loads or bank return pages **(Proposed, default.** *Why: The feature exists to stop these, so any remaining case is a defect to investigate.***)**
- **Support tickets reporting a double charge.** Baseline: Four tickets in the evidence set report a double charge. The period they cover is not stated. [T-002, T-022, T-037, T-049] Target: None yet, see the open items.
- **Duplicate refunds started within 1 business day of detection.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 5 sets the 1 business day deadline for every duplicate.***)**
- **Refund messages sent within 15 minutes of the refund.** Baseline: No baseline in the evidence. Target: 99% **(Proposed, decision.** *Why: Criterion 6 sets 15 minutes. Allowing 1% covers messaging outages without hiding a real problem.***)**

## 6. Open items and dependencies

**Open items**

- Does the payment provider support unique request keys and a lookup of an earlier attempt's status? **(Proposed, open question.** *Why: The design depends on the provider's abilities, which no item states.***)**
- How long may an attempt stay pending before support is alerted or the patient is released to try again? **(Proposed, open question.** *Why: A pending attempt that never resolves blocks the patient from paying.***)**
- Which channel carries the refund message: email, SMS or in-app? **(Proposed, open question.** *Why: Criterion 6 requires a message, but the channel is not given.***)**
- If the duplicate is still pending at the bank, should it be voided instead of refunded? **(Proposed, open question.** *Why: One patient saw two pending charges. A pending charge may be voidable rather than refundable.***)**
- How far back should the one-time sweep for earlier duplicates go, and who approves the refunds? **(Proposed, open question.** *Why: Edge case 6 and the repeat report mean earlier duplicates exist, but their number and age are not given.***)**
- Which business calendar and time zone define a business day? **(Proposed, open question.** *Why: The 1 business day deadline needs a calendar and a time zone.***)**
- Is the status on the payment page enough for the patient who asked why this keeps happening, or must the refund message explain the cause? **(Proposed, open question.** *Why: Story 4 assumes a visible status answers the 'why does this keep happening' question. No cited item asks for a status screen.***)**
- Set a target for the metric "Support tickets reporting a double charge". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- The payment provider's interface must allow sending a unique key, looking up an earlier attempt and creating a refund. **(Proposed, default.** *Why: Prevention and the status lookup rely on the provider's interface.***)**
- Every payment record must carry the appointment ID and the charge type. **(Proposed, default.** *Why: The duplicate check keys on appointment and charge, so every payment must carry both.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- At each visit, staff ask for the insurance card, photocopy it and type the policy number and group into the billing screen. [D10-P009]
- The app cannot save or send insurance details. [D10-P009]

**Challenges**

- Because nothing is saved, the typing of policy number and group is repeated at every visit. [D10-P009]
- Typing errors in the policy number and group may occur, but no evidence item shows how often. **(Proposed, default.** *Why: The problem text names typing errors, but the cited SOP step does not, so this is unconfirmed.***)**

**Opportunity**

- Front desk types a patient's policy number and group once, then only when they change. **(Proposed, default.** *Why: Follows directly from saving once and pre-filling.***)**

## 2. Scope boundary

**In scope**

- Front-desk staff can save a patient's insurance policy number and group on the patient record. *(Accepted feature: story 1, criterion 1.)*
- The billing screen pre-fills the policy number and group from the saved details. *(Accepted feature: story 2, criterion 2, criterion 3.)*
- Front desk can change saved details, and the next billing screen shows the change. *(Accepted feature: criterion 4.)*
- Front desk can overwrite a pre-filled value for one visit, and the billing record keeps the overwritten value. *(Accepted feature: criterion 7.)*

**Out of scope**

- Out of scope: scanning the card or reading it with OCR to fill the fields. *(Accepted feature: out-of-scope 1.)*
- Out of scope: checking with the insurer that the policy is active or what it covers. *(Accepted feature: out-of-scope 2.)*
- Out of scope: patients entering or uploading their own insurance details. *(Accepted feature: out-of-scope 3.)*
- Out of scope: storing a photo or image of the card in place of the photocopy. *(Accepted feature: out-of-scope 4.)*
- Out of scope: sending insurance details to external systems outside the billing screen. *(Accepted feature: out-of-scope 5.)*
- Out of scope: a second (secondary) policy. One set of fields holds one policy per patient. **(Proposed, decision.** *Why: The feature's edge cases show only one set of fields exists; a second policy is a larger change.***)**

## 3. Solution overview

- Front desk saves a patient's policy number and group on the patient record. **(Proposed, default.** *Why: Summarises the feature in plain words.***)**
- When billing opens for that patient, both fields are pre-filled and staff can still overwrite them for the visit. **(Proposed, default.** *Why: Summarises the feature in plain words.***)**

Flow **(Proposed, default.** *Why: Shows the pre-fill path and the two ways staff handle a card that differs from the saved details.***)**

```mermaid
flowchart TD
    openBilling(["Front desk opens billing screen"])
    hasSaved{"Patient has saved insurance?"}
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty fields"]
    checkCard["Staff compare fields with the card"]
    matches{"Fields match the card?"}
    overwrite["Staff overwrite fields for this visit"]
    updateSaved["Staff save new details on patient record"]
    validate{"Policy number filled?"}
    showError["Show error naming policy number"]
    saveDetails["Save details to patient record"]
    complete(["Complete billing, store visit values"])
    openBilling --> hasSaved
    hasSaved -->|"yes"| prefill
    hasSaved -->|"no"| emptyFields
    prefill --> checkCard
    emptyFields --> checkCard
    checkCard --> matches
    matches -->|"yes"| complete
    matches -->|"no"| overwrite
    overwrite -->|"change is for this visit only"| complete
    matches -->|"no, and details should be kept"| updateSaved
    updateSaved --> validate
    validate -->|"no"| showError
    showError -->|"staff correct"| updateSaved
    validate -->|"yes"| saveDetails
    saveDetails --> complete
```

## 4. Solution details

**Business rules**

- Saved insurance details belong to one patient record and are read every time that patient's billing screen opens. **(Proposed, default.** *Why: Insurance details belong to the patient, so they are saved once per patient.***)**
- Policy number is required to save. Group may be left blank. **(Proposed, decision.** *Why: Criterion 6 only names the policy number. Whether group may be blank is not stated.***)**
- The policy number and group accept letters, digits, spaces and dashes, and are stored as typed except for trimming spaces at both ends. **(Proposed, default.** *Why: Edge case: letters, spaces or dashes must not be rejected or stripped, or the value will not match the card.***)**
- Policy number and group are each limited to 40 characters. **(Proposed, decision.** *Why: A cap stops absurd input; staff would feel a limit that is too low.***)**
- Overwriting a pre-filled value on the billing screen changes that visit's billing record only. The saved details stay unchanged. **(Proposed, decision.** *Why: Criterion 7 says the visit's billing record keeps the overwrite; it does not say the saved details change.***)**
- Each patient has their own saved copy. Editing one family member's details does not change another's. **(Proposed, decision.** *Why: Edge case: a family policy is shared by two patients. Separate copies avoid one edit altering another patient's record.***)**
- A billing screen shows the saved details as they were when it opened. It is not refreshed by a later edit, and the billing record stores what is on screen at completion. **(Proposed, decision.** *Why: Edge case: staff edit saved details while another staff member has billing open.***)**

**Data**

- The feature reads patient.id. Source: Patient record the user has open **(Proposed, default.** *Why: Links saved insurance and the billing screen to one patient.***)**
- The feature reads and writes patient.insurance_policy_number. Source: Typed by front desk on the insurance form; read when billing opens **(Proposed, default.** *Why: The saved value that pre-fills billing.***)**
- The feature reads and writes patient.insurance_group. Source: Typed by front desk on the insurance form; read when billing opens **(Proposed, default.** *Why: The saved value that pre-fills billing.***)**
- The feature writes patient.insurance_updated_at. Source: System clock at save **(Proposed, default.** *Why: Supports the change log.***)**
- The feature writes patient.insurance_updated_by. Source: Logged-in front-desk user **(Proposed, decision.** *Why: Supports the change log.***)**
- The feature reads and writes billing.policy_number. Source: Billing screen, pre-filled and editable **(Proposed, default.** *Why: Stores the value used for the visit, even if overwritten.***)**
- The feature reads and writes billing.group. Source: Billing screen, pre-filled and editable **(Proposed, default.** *Why: Stores the value used for the visit, even if overwritten (criterion 7).***)**

**States and transitions**

- State "No saved insurance": the patient has no policy number or group saved. The billing screen fields are empty. **(Proposed, default.** *Why: Two states are enough to describe the feature.***)**
- State "Insurance saved": the patient has a policy number, and a group if given. The billing screen fields are pre-filled. **(Proposed, default.** *Why: Two states are enough to describe the feature.***)**
- Move from "No saved insurance" to "Insurance saved" when staff tap Save with a policy number. A blank policy number shows an error and the state does not change. **(Proposed, default.** *Why: Follows criteria 1 and 6.***)**
- A save in "Insurance saved" replaces the saved values and the state stays "Insurance saved". **(Proposed, default.** *Why: Follows criterion 4.***)**

**Configuration**

- No admin settings. The required field and the length limit are fixed in the product. **(Proposed, default.** *Why: The feature needs no admin choices; fewer settings keep it simple.***)**

**Exceptions**

- If the card shows a different policy number than the pre-filled one, staff overwrite it for the visit or update the saved details. The app does not detect the mismatch. **(Proposed, default.** *Why: Edge case: insurer changed between visits.***)**
- A patient with a primary and a secondary policy has only the primary saved. Staff type the second policy by hand on the billing screen, as today. **(Proposed, decision.** *Why: Edge case: two policies and one set of fields.***)**
- A patient with no saved insurance, for example no card on the day, gets empty billing fields that accept typed input. *(Accepted feature: criterion 5.)*
- Saving with a blank policy number shows an error naming the policy number field and saves nothing. *(Accepted feature: criterion 6.)*
- Two patients may hold the same policy number and group. The app does not reject duplicates. **(Proposed, default.** *Why: Edge case: shared policy number and group on a family policy.***)**

**Integrations**

- No other system is involved. Details are not checked with the insurer or sent outside the billing screen. *(Accepted feature: out-of-scope 2, out-of-scope 5.)*

**Permissions and audit**

- Front-desk staff may view, enter and edit saved insurance details. Other roles follow existing patient-record permissions. **(Proposed, decision.** *Why: The feature's stories name front-desk staff; other roles are not stated.***)**
- Each save logs the patient, the user, the time, and the old and new values. **(Proposed, decision.** *Why: Insurance numbers are personal data, and a change history helps trace a wrong policy number.***)**

**Reporting**

- The billing record shows the policy number and group used for the visit, which may differ from the saved details. **(Proposed, default.** *Why: Needed to tell whether pre-filled values were changed at a visit.***)**
- The team can count patients with saved insurance and billing screens where staff overwrote a pre-filled value. **(Proposed, default.** *Why: Lets the team see whether staff use the feature.***)**

**Non functional**

- Pre-filled values appear within 1 second of the billing screen opening. **(Proposed, default.** *Why: Pre-fill replaces typing, so it must not slow the screen.***)**
- Saved insurance details are stored with the same protection as other patient data. **(Proposed, default.** *Why: Insurance numbers are personal data.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Visits where staff type policy number and group by hand.** Baseline: Staff type the policy number and group into the billing screen at every visit. [D10-P009] Target: Staff type them only at a patient's first visit or when the insurance changes. **(Proposed, default.** *Why: This is the purpose of saving the details once.***)**
- **Share of billing screens opened with pre-filled policy number for patients with saved insurance.** Baseline: No baseline in the evidence. Target: 100% of billing screens for patients with saved insurance **(Proposed, default.** *Why: Criteria 2 and 3 require pre-fill whenever details are saved.***)**
- **Insurance typing errors found on billing.** Baseline: No baseline in the evidence. Target: None yet, see the open items.

## 6. Open items and dependencies

**Open items**

- Can staff clear saved insurance details, for example when a patient leaves their insurer? **(Proposed, open question.** *Why: Criteria say nothing on removing saved details.***)**
- How many patients have a secondary policy, and should it be saved too? **(Proposed, open question.** *Why: Decides if one set of fields is enough.***)**
- Does staff still photocopy the card at each visit, or only at the first visit? **(Proposed, open question.** *Why: The SOP says staff photocopy the card; the feature does not replace this.***)**
- How often do typing errors occur today, and how are they found? **(Proposed, open question.** *Why: Story 2 assumes pre-filling removes typing errors, but no evidence shows the error rate.***)**
- How long are saved insurance details and their change log kept after a patient's last visit? **(Proposed, open question.** *Why: Retention is a business and legal choice.***)**
- Set a target for the metric "Insurance typing errors found on billing". **(Proposed, open question.** *Why: The writer couldn't choose a number without facts the evidence doesn't give.***)**

**Dependencies**

- A patient record exists in the app and holds fields staff can edit. **(Proposed, default.** *Why: The feature saves details on the patient record and needs one to exist.***)**
- The billing screen has a policy number field and a group field that can be pre-filled and overwritten. **(Proposed, default.** *Why: The feature pre-fills an existing screen.***)**
