# FT-1: Manage multiple patient profiles under one login

## 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T003, M03-T004, D09-P002]
- A parent booking for a child types the child's name into a notes box, and the booking itself records only the account holder. [M03-T005, M03-T006, D09-P002]
- The front-desk SOP tells staff to check that the patient name on a child's booking matches the person present, and to correct the record before the doctor opens the chart. [D10-P010]
- Couples who share a phone share one login, so each can see the other's appointments and records. [D09-P004, T-050]

**Challenges**

- Priya says many mothers book a child and the record shows the mother, and she catches it about half the time. [M04-T019, M04-T020]
- When the mismatch is missed, the wrong chart is opened. Two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- Two chart mix-ups reached the clinic's complaints desk. Both were parent bookings where the patient's name was only in a notes field. [M08-T030, M08-T031]
- Deepa says the wrong chart opens maybe every third visit. Once the doctor started to prescribe for her, not her son. She says wrong history in front of a doctor is not a small thing. **(Proposed, decision.** *Why: 'Wrong chart opens' and 'son' (Arjun) come from uncited M03-T008; T009 asks only 'that'. Cite M03-T008.***)**
- One customer booked for her daughter, was called by her own name, and lost 20 minutes at the clinic. [T-040]
- Separate accounts are not a way out for Deepa: her children have no phone numbers and her mother-in-law does not use a phone. [M03-T013, M03-T014]
- One customer who shares a login with her husband says it is very awkward when it is a gynae visit. [T-050]
- One customer says the app keeps asking for her own date of birth and she cannot add her mother and two kids as separate people. [T-008]

**Opportunity**

- Deepa's ideal is one login with a list of people under it, where she picks who the visit is for. [M03-T015, M03-T016]
- Asked to change one thing, Deepa says: let me add my family. She can live with everything else. [M03-T039, M03-T040]
- If bookings carry the real patient, front-desk staff no longer depend on a manual name check to open the right chart. **(Proposed, default.** *Why: Inferred: if the booking names the patient, the manual name check stops being the only safeguard.***)**

## 2. Scope boundary

**In scope**

- A parent picks who a visit is for from a list of profiles under one login, using a required 'Who is this visit for?' selector. *(Accepted feature: story 1, criterion 1.)*
- An account holder adds each family member as a separate profile with a name and date of birth, with no phone number needed for a dependent. *(Accepted feature: story 2, criterion 2.)*
- Each booking records the actual patient's name, and front-desk staff see the account holder separately. *(Accepted feature: story 3, criterion 3.)*
- Each person on a shared phone has their own profile, with appointments and records shown per profile. *(Accepted feature: story 4, criterion 5, criterion 6.)*
- The booking carries the selected profile, so the chart opened from it is that patient's. *(Accepted feature: story 5, criterion 4.)*

**Out of scope**

- Out of scope: automatically migrating or guessing patient names from old notes-box text into profiles. *(Accepted feature: out-of-scope 1.)*
- Out of scope: legal consent or proxy-access rules for adult dependents or for children at a given age. *(Accepted feature: out-of-scope 2.)*
- Out of scope: giving each dependent a separate login or phone number. *(Accepted feature: out-of-scope 3.)*
- Out of scope: changing the clinic's chart system beyond showing the booked patient's name. *(Accepted feature: out-of-scope 4.)*
- Out of scope: billing or insurance changes for family members. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- One login holds a list of profiles, one per person the account holder books for, and she can add a family member to it. *(Accepted feature: story 1, story 2.)*
- Every new booking asks who the visit is for, and the booking carries that profile to the clinic. *(Accepted feature: story 1, story 5.)*
- Front-desk staff see the patient's name on the booking, with the account holder shown separately. *(Accepted feature: story 3.)*

Flow **(Proposed, default.** *Why: Follows the criteria: pick or add a profile, submit is blocked without one, staff open the booked patient's chart.***)**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    showSelector["App shows 'Who is this visit for?' selector"]
    listed{"Is the person already a profile?"}
    addMember["Tap 'Add family member', enter name and date of birth"]
    createProfile["New profile appears in list within 5 seconds"]
    trySubmit["Account holder submits the booking"]
    selected{"Is a profile selected?"}
    blockError["Block booking, show 'Select who the visit is for'"]
    saveBooking["Save booking with the profile"]
    staffView["Clinic system shows patient and account holder separately"]
    openChart["Front desk opens the patient's chart"]
    done(["Visit proceeds with the right chart"])
    start --> showSelector
    showSelector --> listed
    listed -->|"yes, select the profile"| trySubmit
    listed -->|"no"| addMember
    addMember --> createProfile
    createProfile -->|"select the new profile"| trySubmit
    trySubmit --> selected
    selected -->|"no"| blockError
    blockError --> showSelector
    selected -->|"yes"| saveBooking
    saveBooking --> staffView
    staffView --> openChart
    openChart --> done
```

## 4. Solution details

**Business rules**

- A booking cannot be submitted without a selected profile. The app shows 'Select who the visit is for'. *(Accepted feature: criterion 7.)*
- When a login has more than one profile, no profile is pre-selected. When it has only one, that profile is pre-selected. **(Proposed, decision.** *Why: Criterion 7 implies no silent default when there are several profiles. A single profile has nothing to choose, but a PM may want the choice always explicit.***)**
- A dependent's profile needs a name and date of birth and no phone number. It appears in the profile list within 5 seconds. *(Accepted feature: criterion 2.)*
- With a profile selected, the appointment list and the records view show only that profile's data. *(Accepted feature: criterion 5, criterion 6.)*
- The chart opened from a booking is the chart of the profile on that booking, never the account holder's by default. *(Accepted feature: criterion 4.)*
- At release, an existing account gets one profile for the account holder. Old bookings stay under it unchanged. *(Accepted feature: criterion 8.)*
- The staff booking view and the profile selector show the patient's full date of birth next to the name. **(Proposed, default.** *Why: Edge case: two children with the same name and birth month must be told apart on the staff screen.***)**
- If an account holder adds a profile with the same name and date of birth as one already on the login, the app warns her and asks her to confirm. **(Proposed, default.** *Why: Cheap guard against duplicate profiles from a double tap or a repeat entry.***)**
- A reminder for a dependent's visit goes to the account holder's phone and names the dependent. **(Proposed, default.** *Why: Edge case: reminders go to the account holder's phone and must say whose visit it is.***)**

**Data**

- The feature writes profile.id. Source: Generated by the system when a profile is created **(Proposed, default.** *Why: Lets bookings, appointments and records point to one person.***)**
- The feature reads and writes profile.account_id. Source: The login the profile is created under **(Proposed, default.** *Why: Links every profile to the account holder.***)**
- The feature reads and writes profile.full_name. Source: Account holder, on the 'Add family member' screen **(Proposed, default.** *Why: Shown in the selector, on the booking and to front-desk staff.***)**
- The feature reads and writes profile.date_of_birth. Source: Account holder, on the 'Add family member' screen **(Proposed, default.** *Why: Required to create a profile and to tell same-name children apart.***)**
- The feature reads and writes booking.profile_id. Source: The 'Who is this visit for?' selector **(Proposed, default.** *Why: Carries the actual patient on every booking.***)**
- The feature reads booking.account_holder_name. Source: The login's own profile **(Proposed, default.** *Why: Shown separately from the patient name on the staff screen.***)**
- The feature reads reminder.patient_name. Source: profile.full_name of the booked profile **(Proposed, default.** *Why: Reminders sent to the account holder must name the dependent.***)**
- The feature writes audit.profile_event. Source: System log: profile creation and booking profile choice **(Proposed, default.** *Why: Gives a trail for later review of chart mix-ups.***)**

**States and transitions**

- A profile is active as soon as the account holder saves it. The dependent does not confirm it. **(Proposed, default.** *Why: A dependent has no phone and cannot confirm; consent rules are out of scope, so the account holder alone creates the profile.***)**
- A booking draft is 'incomplete' until a profile is selected, and moves to 'submitted' only when one is selected. **(Proposed, default.** *Why: Makes the block in criterion 7 testable as a state.***)**
- An existing login moves from no profiles to one profile, the account holder's, when the account holder first opens the app after release. **(Proposed, default.** *Why: Follows criterion 8: every existing login starts with exactly one profile.***)**

**Configuration**

- An admin can set the maximum number of profiles per login. The default is 6. **(Proposed, decision.** *Why: A cap is needed for the selector and the staff screen, and the number is a product call.***)**
- The selector label and the error message are fixed text and are not admin settings. **(Proposed, default.** *Why: The criteria fix the wording, so there is nothing to configure.***)**

**Exceptions**

- Two children with the same name and birth month are told apart by full date of birth on the staff screen and in the selector. **(Proposed, default.** *Why: Edge case: two children with the same name and birth month under one login.***)**
- An adult dependent with no phone, such as a mother-in-law, is added by the account holder. Legal consent and proxy rules are out of scope. *(Accepted feature: out-of-scope 2.)*
- For a couple who already share one login, existing bookings and records stay under the account holder's profile after release and are not split automatically. **(Proposed, decision.** *Why: Splitting needs a rule for whose data is whose, and no source gives one. Auto-guessing is out of scope.***)**
- An old booking with the patient's name only in the notes box still opens the account holder's chart, so the front-desk name check in the SOP stays for those bookings. **(Proposed, default.** *Why: Old bookings are not rewritten (criterion 8), so the risk the SOP covers remains for them.***)**
- A child who turns 18, or a dependent who gets a phone, stays a profile under the account holder's login. Moving to their own login is not supported in this feature. **(Proposed, decision.** *Why: Separate logins are out of scope, so the feature must say what happens meanwhile.***)**
- If creating a profile fails, the app shows an error, keeps what she typed and creates no profile. **(Proposed, default.** *Why: Avoids the account holder retyping and avoids a half-created profile.***)**

**Integrations**

- Each booking sent to the clinic system carries the patient's name and date of birth, the account holder's name and the profile ID. **(Proposed, default.** *Why: Staff need the patient and the account holder on the booking, but out-of-scope 4 limits changes to the clinic system.***)**
- The clinic system shows the patient name field as the booked patient and the account holder separately. Nothing else in the chart system changes. *(Accepted feature: criterion 3, out-of-scope 4.)*

**Permissions and audit**

- An account holder can add and view every profile under her own login. **(Proposed, default.** *Why: Needed so a parent can run the whole family from one login.***)**
- Front-desk staff see the booked patient and the account holder on a booking, and not the other profiles on the login. **(Proposed, default.** *Why: Limits what staff see to the booking in front of them.***)**
- The system logs each profile creation (who, when, which login) and, for each booking, the profile ID and the account holder. **(Proposed, default.** *Why: Records are sensitive and chart mix-ups are the problem, so a trail helps any later review.***)**
- Whether one partner on a shared phone can switch to the other's profile and see their records is not settled. A per-profile lock is one option. **(Proposed, decision.** *Why: Couples share a phone and one login, so profile separation alone may not keep records apart. The sources do not say how much protection is wanted.***)**

**Reporting**

- The team can see the number of loglogins with more than one profile, and the number of bookings made for a profile other than the account holder's. **(Proposed, default.** *Why: Shows whether the feature is used and whether bookings carry the right patient.***)**
- The team can see the count of wrong-chart incidents and near-misses logged by the clinic after release. **(Proposed, default.** *Why: Near-misses are the critical harm, so staff-reported mismatches need to be counted after release.***)**

**Non functional**

- A new profile appears in the profile list within 5 seconds of submission. *(Accepted feature: criterion 2.)*
- The profile list and the selector show every profile without paging, up to the profile cap. **(Proposed, default.** *Why: With the default cap, a plain list is enough.***)**
- Profile data is stored and sent with the same protection as existing account and records data. **(Proposed, default.** *Why: Profiles hold dates of birth of children and records are sensitive, so they should not be weaker than existing account data.***)**
- Expected volume of profiles per login and of accounts that will add profiles is not known, so no volume target is set. **(Proposed, default.** *Why: No source gives the number of accounts that book for family.***)**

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

- **Visits where the wrong patient's chart is opened.** Baseline: Deepa says maybe every third visit opened the wrong chart when she booked for her son. **(Proposed, decision.** *Why: T009/T010 give 'every third visit' for an unnamed 'that'; wrong chart and son booking aren't shown. Cite the earlier turn defining 'that'.***)** Target: 0 wrong-chart openings on bookings made with a selected profile **(Proposed, decision.** *Why: The feature exists to remove this error, and allergy near-misses make any remaining case serious.***)**
- **Allergy near-misses logged from wrong charts.** Baseline: Two near-misses involving allergies have been logged. [D09-P003] Target: 0 new near-misses in the first 3 months after release **(Proposed, decision.** *Why: Same harm as above, measured as logged incidents. The 3-month window is a proposal.***)**
- **Family bookings made with a selected profile rather than a name in the notes box.** Baseline: No baseline in the evidence. Target: At least 90% of bookings for someone other than the account holder use a profile within 3 months of release **(Proposed, decision.** *Why: Shows adoption. No item counts family bookings today, so the baseline is missing and the target is a proposal.***)**
- **New profiles appearing in the list within 5 seconds of submission.** Baseline: No baseline in the evidence. Target: 95% of profile creations appear within 5 seconds **(Proposed, default.** *Why: Criterion 2 sets the 5-second limit. The 95% share is a proposal.***)**

## 6. Open items and dependencies

**Open items**

- Decide whether profiles on a shared phone need a lock (PIN or similar) so one partner cannot open the other's appointments and records. **(Proposed, decision.** *Why: Story 4 asks for separate views for a couple, but one login on one phone can switch profiles freely.***)**
- Decide how records already mixed under a couple's shared login are split, and who does it. **(Proposed, decision.** *Why: The edge case says existing data needs splitting, but auto-guessing is out of scope and no rule exists.***)**
- Decide how a dependent later moves to their own login, for example at 18 or on getting a phone number. **(Proposed, decision.** *Why: Edge case with no stated owner; separate logins are out of scope.***)**
- Decide whether an account holder can edit or remove a profile, and what happens to its past bookings. **(Proposed, decision.** *Why: The criteria cover adding a profile only.***)**
- Confirm the clinic system can show the patient's date of birth, or decide how same-name children are told apart there. **(Proposed, decision.** *Why: Showing the date of birth for same-name children may be more than the patient name that out-of-scope 4 allows.***)**
- Confirm the channel used for reminders and that it can carry the dependent's name. **(Proposed, default.** *Why: The sources do not say how reminders are sent today.***)**

**Dependencies**

- The clinic system must be able to receive and show a patient name that differs from the account holder's name. **(Proposed, default.** *Why: Criterion 3 depends on the clinic system showing both names.***)**
- Appointments, records and reminders must be linkable to a profile ID, not only to the login. **(Proposed, default.** *Why: Criteria 5 and 6 and the requirement for own records and reminders per profile need data keyed by profile.***)**
- A release step must create the account holder's profile for every existing account. **(Proposed, default.** *Why: Needed to attach the first profile to existing accounts (criterion 8).***)**


# FT-4: Send reminders on time, in the patient's local time

## 1. Problem statement

**As-is**

- Reminders are sent in one big batch at the top of the hour. The SMS provider queues them, and the tail end can take two hours on busy mornings. [M07-T003, M07-T004]
- Appointment times are stored in UTC, and the reminder text formats them with the server's time zone, not the patient's. [M07-T006]
- One interviewee gets the reminder as an SMS, but only sometimes. [M01-T009, M01-T010]

**Challenges**

- The SMS provider logs show about one in five reminders going out more than an hour after its scheduled time. [M07-T002]
- One interviewee's reminder arrived two hours after her appointment had started. [M01-T009, M01-T010]
- A 10am appointment can get its reminder at 11:40, after the appointment has started. [M07-T005, T-001]
- One interviewee's child's vaccination reminder came the evening after the slot. The family had missed it, and the next slot was in three weeks. **(Proposed, decision.** *Why: M03-T020 mentions Arjun's vaccination reminder, missed slot, and three-week wait, but never says Arjun is her child.***)**
- One ticket says a reminder came the day after the appointment, that this was the third time this year, and that the writer is thinking of going to a different clinic. [T-015]
- One ticket says the reminder showed 3pm while the app showed 2:30, and asks which is right. [T-009]
- One ticket says the reminder named Thursday while the appointment was on Wednesday. [T-047]
- One ticket from a patient who travels for work says reminders arrive in another time zone, about 5 hours off, with no setting changed. [T-038]
- One ticket says a reminder came at 2 am and woke the whole house. [T-023]
- One ticket says a push notification for an appointment came the next morning. [T-027]
- One interviewee says patients tell them they didn't get reminders, or got them after, and that this is a no-show, which is money. [M04-T029, M04-T030]
- The same interviewee has no way to tell why a reminder failed: they only see the empty chair. [M04-T031, M04-T032]
- Support has 18 escalations on reminders, about half 'late' and half 'wrong time'. **(Proposed, decision.** *Why: M08-T018 gives 18 escalations, half late/half wrong time, but doesn't name reminders; that topic is in M08-T017, which should also be cited.***)**
- Two interviewees no longer wait for the app's reminders: one stopped trusting them and uses her own calendar, the other writes the date in his diary. [M01-T011, M01-T012, M02-T019, M02-T020]

**Opportunity**

- Asked for one more wish, one interviewee said: make the reminder arrive when it says it will. [M01-T037, M01-T038]
- If reminders arrive before the appointment with the right time and day, fewer patients should miss appointments because they were not told in time. **(Proposed, default.** *Why: Follows from the feature's purpose; no item measures it yet.***)**

## 2. Scope boundary

**In scope**

- Each reminder is handed to the SMS provider at its scheduled time, including on busy mornings. *(Accepted feature: story 1, criterion 1, criterion 2.)*
- The reminder shows the appointment's correct time and day, with a zone label. *(Accepted feature: story 2, criterion 3, criterion 4, criterion 5.)*
- A reminder is not sent after the appointment starts, and a reminder due in the small hours is held until morning. *(Accepted feature: criterion 6, criterion 8.)*
- Front-desk staff can see reminders that are still unsent 30 minutes after their scheduled time. *(Accepted feature: story 4, criterion 7.)*

**Out of scope**

- Changing the SMS provider is out of scope. *(Accepted feature: out-of-scope 1.)*
- Calendar sync, or adding appointments to a patient's own calendar, is out of scope. *(Accepted feature: out-of-scope 2.)*
- Reducing the no-show rate in other ways, such as waitlists or overbooking, is out of scope. *(Accepted feature: out-of-scope 3.)*
- Letting patients choose reminder channels or times is out of scope. *(Accepted feature: out-of-scope 4.)*
- Automatic rebooking of missed appointments is out of scope. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The system sends each reminder when it is due, in small steady groups, instead of one batch at the top of the hour. **(Proposed, default.** *Why: The cause the team found is the hourly batch, so the send step must stop working in hourly batches.***)**
- The reminder text turns the stored UTC time into local time in the clinic's time zone and shows the zone label, the weekday and the date. **(Proposed, default.** *Why: Names the wrong-time cause the team found.***)**
- Every reminder keeps a record of what happened to it, and late ones are listed for front-desk staff. **(Proposed, default.** *Why: Gives staff the missing view of why reminders fail.***)**

Flow **(Proposed, default.** *Why: Shows the main path from due time to handover, with the checks that stop a late or night-time reminder.***)**

```mermaid
flowchart TD
    start(["Reminder's scheduled time arrives"])
    checkStart{"Has the appointment started?"}
    skip["Do not send, record reason"]
    endSkipped(["Reminder not sent"])
    checkQuiet{"Is it in quiet hours?"}
    hold["Hold until 08:00 local time"]
    format["Build text in clinic time zone with label"]
    send["Hand reminder to SMS provider"]
    checkHandover{"Handed over within 30 minutes?"}
    flag["List as delayed on staff report"]
    endSent(["Reminder handed over and logged"])
    start --> checkStart
    checkStart -->|"yes"| skip
    skip --> endSkipped
    checkStart -->|"no"| checkQuiet
    checkQuiet -->|"yes"| hold
    hold -->|"08:00 reached"| checkStart
    checkQuiet -->|"no"| format
    format --> send
    send --> checkHandover
    checkHandover -->|"yes"| endSent
    checkHandover -->|"no"| flag
    flag -->|"keep trying until appointment starts"| checkStart
```

## 4. Solution details

**Business rules**

- A scheduler checks for due reminders every minute and hands each due reminder to the SMS provider. **(Proposed, default.** *Why: A scheduler that checks often is the simplest way to meet the 5-minute criterion.***)**
- When more reminders are due than can be handed over at once, the reminder whose appointment starts soonest goes first. **(Proposed, default.** *Why: If the provider cannot take everything at once, the reminders closest to their appointment are the most at risk.***)**
- The reminder always shows the appointment time in the appointment's clinic time zone, with its zone label. The phone's current time zone is never used. **(Proposed, decision.** *Why: Criterion 5 shows the clinic's zone, and a traveller's phone zone caused the 5-hour error in a ticket. The PM should confirm.***)**
- The weekday and the date are worked out from the local time, not from the UTC time. **(Proposed, default.** *Why: Prevents the wrong-day error when the UTC date and local date differ.***)**
- The conversion uses the zone rules in force on the appointment's date, not a fixed offset. **(Proposed, default.** *Why: On a daylight saving change day the usual offset is wrong.***)**
- The check 'has the appointment started?' is made again just before the reminder is handed to the provider. If it has started, the reminder is not sent and is marked 'not sent: appointment started'. **(Proposed, default.** *Why: Turns criterion 6 into a check made at the moment of sending, so a delayed queue cannot send a late reminder.***)**
- Quiet hours run from 21:00 to 08:00 local time. A reminder due in this window is held until 08:00 unless the appointment starts before 10:00. **(Proposed, decision.** *Why: Criterion 8 gives the end (08:00) and one case. The start of the quiet window is not given. A ticket shows a 2 am reminder is unwelcome.***)**
- If an appointment is booked after its reminder time has passed but before the appointment starts, the reminder is sent at once, subject to quiet hours. **(Proposed, decision.** *Why: The scheduled time can already be past when the booking is made. Sending at once beats silence if the appointment is still ahead.***)**
- If an appointment is cancelled, its unsent reminder is cancelled. If it is moved, the reminder is rescheduled and its time and day are rebuilt from the new time. **(Proposed, default.** *Why: A reminder for a cancelled appointment would be wrong; a moved appointment needs a new time.***)**
- If the provider rejects a handover, the system retries every minute until the reminder is handed over or the appointment starts. **(Proposed, default.** *Why: A provider error should not lose the reminder, and the criterion 6 check stops a late retry.***)**

**Data**

- The feature reads appointment.start_utc. Source: Appointments database (stored in UTC) **(Proposed, default.** *Why: The appointment time to show and to check against the send time.***)**
- The feature reads clinic.time_zone. Source: Clinic settings, a named zone such as Asia/Kolkata **(Proposed, decision.** *Why: The zone used to show the time and day.***)**
- The feature reads patient.profile_time_zone. Source: Patient profile **(Proposed, decision.** *Why: Named in criterion 3; which zone wins is an open item.***)**
- The feature reads patient.phone_number. Source: Patient profile **(Proposed, default.** *Why: Where the SMS goes.***)**
- The feature reads reminder.scheduled_at. Source: Reminder scheduler **(Proposed, default.** *Why: The time the reminder is due.***)**
- The feature writes reminder.text. Source: Generated when the reminder is sent **(Proposed, default.** *Why: The message with local time, weekday, date and zone label.***)**
- The feature reads and writes reminder.state. Source: Reminder scheduler and provider reports **(Proposed, default.** *Why: Holds Scheduled, Held, Handed to provider, Delivered, Delayed, Not sent or Cancelled.***)**
- The feature writes reminder.handed_over_at. Source: Reminder scheduler, at handover to the SMS provider **(Proposed, default.** *Why: Measures the 5-minute criterion.***)**
- The feature writes reminder.delivered_at. Source: SMS provider delivery report **(Proposed, default.** *Why: Measures the 15-minute criterion.***)**
- The feature writes reminder.not_sent_reason. Source: Reminder scheduler **(Proposed, default.** *Why: Tells staff and the team why a reminder was not sent.***)**

**States and transitions**

- A reminder has these states: Scheduled, Held, Handed to provider, Delivered, Delayed, Not sent, Cancelled. **(Proposed, default.** *Why: Defines the life of a reminder so the report and the audit use the same words.***)**
- Scheduled moves to Handed to provider when the reminder is due and the appointment has not started. Handed to provider moves to Delivered when the provider reports delivery. **(Proposed, default.** *Why: Basic path of the reminder.***)**
- Scheduled moves to Held when the due time falls in quiet hours. Held moves back to Scheduled at 08:00 local time. **(Proposed, default.** *Why: Covers quiet hours and the criterion 8 hold.***)**
- A Scheduled reminder becomes Delayed when it is still unsent 30 minutes after its scheduled time. A Delayed reminder moves to Handed to provider if it is sent in time. **(Proposed, default.** *Why: Delayed is a flag on the report, not an end state: the reminder can still be sent before the appointment.***)**
- Scheduled, Held or Delayed moves to Not sent when the appointment starts first. It moves to Cancelled when the appointment is cancelled. **(Proposed, default.** *Why: Covers criterion 6 and the cancel rule.***)**

**Configuration**

- Each clinic has a time zone setting, stored as a named zone such as Asia/Kolkata. No default: it must be set. **(Proposed, default.** *Why: Gives clinics a correct zone without a patient setting; choosing times is out of scope.***)**
- An admin can change the quiet hours (default 21:00 to 08:00), the 'appointment starts before' exception (default 10:00) and the delayed threshold (default 30 minutes). **(Proposed, default.** *Why: Values come from criteria 7 and 8 and the quiet hours proposal; admins may need to adjust them.***)**

**Exceptions**

- Traveller whose phone is in another zone: the reminder still shows the clinic's time and zone label. **(Proposed, default.** *Why: Edge case: traveller with a phone in another zone (ticket reports 5 hours off).***)**
- Appointment booked less than an hour before it starts: the reminder is sent at once if the appointment has not started, subject to quiet hours. **(Proposed, decision.** *Why: Edge case: booking less than an hour before the start.***)**
- Daylight saving change day: the offset for that date is used, and the reminder shows the correct local time. **(Proposed, default.** *Why: Edge case: daylight saving change day.***)**
- A reminder still queued when the appointment starts is not sent. It stays on the delayed report from the 30-minute mark. **(Proposed, default.** *Why: Edge case: the 11:40 reminder for a 10:00 appointment.***)**
- A push notification for a reminder follows the same rules as the SMS: it is not sent after the appointment starts, and not sent if the SMS for the same reminder is already sent and the push would be later. **(Proposed, decision.** *Why: Edge case: a push arriving the next morning while the SMS was on time gives two conflicting signals. A ticket reports a late push.***)**
- Late evening or early morning appointment where the UTC date differs from the local date: the weekday and date shown are the local ones. **(Proposed, default.** *Why: Edge case: UTC date and local date differ.***)**
- If a clinic has no valid time zone, the reminder is not sent in a guessed zone. It is marked 'not sent: no time zone' and listed for staff. **(Proposed, default.** *Why: A missing or invalid zone would silently bring back the server-zone bug.***)**

**Integrations**

- The SMS provider keeps logs from which the team can see when reminders actually went out. [M07-T002]
- To the SMS provider the system passes the phone number, the message text and a reminder ID. From the provider it receives the handover result and a delivery report. **(Proposed, default.** *Why: Delivery is needed to measure the 15-minute criterion.***)**

**Permissions and audit**

- Front-desk staff can view the delayed report. They cannot edit or resend reminders from it. **(Proposed, default.** *Why: Staff need to see late reminders and nothing more; the front desk cannot change them.***)**
- Every state change of a reminder is logged with a timestamp: scheduled time, handover time, delivery time and the reason if it was not sent. **(Proposed, default.** *Why: Front-desk staff today cannot tell why a reminder failed; a log answers it.***)**

**Reporting**

- A front-desk staff report lists reminders still unsent 30 minutes after their scheduled time as delayed. *(Accepted feature: criterion 7, story 4.)*
- The team can see, per day, how many reminders were handed over within 5 minutes, delivered within 15 minutes, delayed and not sent, with reasons. **(Proposed, default.** *Why: Lets the team check the criteria and see slips before patients complain.***)**

**Non functional**

- A reminder is handed to the SMS provider by 08:05 for an 08:00 schedule, even with 500 other reminders in the hour. At least 99% of 1,000 reminders in an hour are delivered within 15 minutes. *(Accepted feature: criterion 1, criterion 2.)*
- A reminder is handed over at most once. A restart of the scheduler neither loses nor repeats a due reminder. **(Proposed, default.** *Why: A restart or a retry must not send a patient the same SMS twice.***)**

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

- **Reminders handed to the SMS provider within 5 minutes of schedule.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, decision.** *Why: Criterion 1 sets 5 minutes for a single reminder; 99% matches criterion 2.***)**
- **Reminders delivered within 15 minutes of schedule.** Baseline: No baseline in the evidence. Target: At least 99% **(Proposed, default.** *Why: Set by criterion 2.***)**
- **Reminders going out more than an hour after schedule.** Baseline: About one in five reminders goes out more than an hour after its scheduled time. [M07-T002] Target: Under 1% **(Proposed, default.** *Why: If 99% arrive within 15 minutes, no more than 1% can be later.***)**
- **Reminders sent after the appointment start.** Baseline: No baseline in the evidence. Target: 0 **(Proposed, default.** *Why: Criterion 6 forbids them.***)**
- **Support escalations about late or wrong-time reminders.** Baseline: 18 escalations, about half 'late' and half 'wrong time'. [M08-T018] Target: No 'wrong time' escalations; 'late' ones fall sharply **(Proposed, decision.** *Why: Both causes have a known fix. The period behind the 18 is not given.***)**
- **No-show rate.** Baseline: No baseline in the evidence. Target: To be set once a baseline is measured **(Proposed, decision.** *Why: No item gives a no-show rate, so a number would be a guess.***)**

## 6. Open items and dependencies

**Open items**

- Open: when a patient's profile time zone differs from the clinic's, which zone does the reminder show? **(Proposed, decision.** *Why: Criteria 3 and 5 conflict: criterion 3 names the profile zone, criterion 5 shows the clinic's zone when the phone is elsewhere. The rule needs one answer.***)**
- Open: for an appointment starting before 10:00, is the 02:00 reminder sent at once, or at another time? When do quiet hours start? **(Proposed, decision.** *Why: Criterion 8 is ambiguous for appointments before 10:00, and the start of quiet hours is not given.***)**
- Open: are push notifications in scope for timing and zone fixes, or only SMS? **(Proposed, decision.** *Why: A ticket reports a push arriving the next morning; the feature criteria only cover SMS.***)**
- Open: how many reminders are never delivered, and why? No item gives the number or the cause. **(Proposed, decision.** *Why: One interviewee says patients get no reminder or a late one and has no idea why; no item shows how many are never delivered.***)**
- Open: does the SMS provider limit how fast it takes reminders? If so, the 5-minute target may not hold. **(Proposed, decision.** *Why: The criteria assume the provider can take 1,000 an hour at the scheduled time. No item says what the provider limits are.***)**

**Dependencies**

- Appointment times are already stored in UTC, so the fix builds on that and changes only how the time is shown. **(Proposed, decision.** *Why: M07-T006 confirms UTC storage and server-time-zone formatting; nothing says the fix builds on that or changes only how the time is shown.***)**
- A valid named time zone must be stored for every clinic before launch. **(Proposed, default.** *Why: Without a stored zone, the system cannot format local time.***)**
- The SMS provider must return delivery reports, or the 15-minute measure uses the handover time only. **(Proposed, default.** *Why: Needed to measure the 15-minute criterion.***)**


# FT-5: Waitlist with cancellation alerts for fully booked doctors

## 1. Problem statement

**As-is**

- One interviewee checks the app during lunch every day for a cancellation. [M03-T023, M03-T024]
- One interviewee checks back every morning when they can't get a slot. [M01-T025, M01-T026]
- Front desk staff keep a paper notebook and ring the next name when someone cancels. [M04-T035, M04-T036, M08-T033, M08-T034]
- About 35 support chats this month were about joining a waitlist. [M08-T033, M08-T034]

**Challenges**

- One interviewee is usually too late when someone cancels. [M03-T023, M03-T024]
- One ticket writer checks the app 10 times a day for an earlier slot with Dr. Iyer. [T-030]
- One ticket writer has been waiting for a physio slot since February. [T-053]
- Two tickets say doctors are booked out until next month. [T-011, T-045]
- One interviewee says pediatricians are always full and nobody tells you when a gap opens. [M03-T022]
- One interviewee who keeps the notebook says it works but depends on them, not on the system. [M04-T035, M04-T036]

**Opportunity**

- One interviewee wishes the app would tell them when something opens up with Dr. Rao. [M01-T025, M01-T026]
- An idea on file proposes that a patient joins a waitlist for a fully booked doctor and gets a push when a slot opens. [I05]
- Support chats asking for a list fall once patients can join in the app. **(Proposed, default.** *Why: Story 4 states this as an assumption; no item shows patients would stop asking once the option exists.***)**

## 2. Scope boundary

**In scope**

- A patient can join a waitlist for a fully booked doctor for a date window. *(Accepted feature: story 1.)*
- A patient gets a push notification when a slot opens with their doctor. *(Accepted feature: story 2.)*
- Front-desk staff see the waitlist for a doctor in the system, in join order. *(Accepted feature: story 3, criterion 8.)*
- A fully booked doctor shows a waitlist option; a doctor with a free slot in the next 30 days does not. *(Accepted feature: story 4, criterion 2.)*

**Out of scope**

- Out of scope: automatically booking a slot for the patient without their confirmation. *(Accepted feature: out-of-scope 1.)*
- Out of scope: suggesting other doctors or specialities when the chosen doctor is full. *(Accepted feature: out-of-scope 2.)*
- Out of scope: increasing doctor capacity or opening extra slots. *(Accepted feature: out-of-scope 3.)*
- Out of scope: alerts by SMS, WhatsApp or email; push only for this version. *(Accepted feature: out-of-scope 4.)*
- Out of scope: importing the existing paper notebook entries. *(Accepted feature: out-of-scope 5.)*
- Out of scope: staff adding or removing patients on the waitlist from the staff view. **(Proposed, decision.** *Why: Criterion 8 gives staff a read view only; adding or removing names for phone callers is a separate build.***)**

## 3. Solution overview

- When a doctor has no free slots in the next 30 days, the patient can join that doctor's waitlist and choose a date window. *(Accepted feature: story 1, story 4.)*
- When a slot opens, the first matching patient gets a push notification and 30 minutes to book; if they don't, the next matching patient is notified. *(Accepted feature: story 2, criterion 4, criterion 5.)*
- Front-desk staff see the same list in the system instead of a paper notebook. *(Accepted feature: story 3, criterion 8.)*

Flow **(Proposed, default.** *Why: Follows criteria 3 to 6 plus the lead-time and no-match edge cases.***)**

```mermaid
flowchart TD
    slotOpens(["Slot opens with a doctor"])
    leadTime{"Slot starts after minimum lead time?"}
    matchEntries{"Any Waiting entry whose window covers slot?"}
    notifyFirst["Push first matching patient, start 30-minute offer"]
    booked{"Patient books within offer time?"}
    fulfil["Mark entry Fulfilled, stop alerts"]
    nextEntry{"Another matching entry in join order?"}
    normal(["Slot returns to normal booking"])
    done(["Slot filled from waitlist"])
    slotOpens --> leadTime
    leadTime -->|"yes"| matchEntries
    leadTime -->|"no, too close to start"| normal
    matchEntries -->|"yes"| notifyFirst
    matchEntries -->|"no"| normal
    notifyFirst --> booked
    booked -->|"yes"| fulfil
    fulfil --> done
    booked -->|"no, 30 minutes passed"| nextEntry
    nextEntry -->|"yes, notify next patient"| notifyFirst
    nextEntry -->|"no"| normal
```

## 4. Solution details

**Business rules**

- The patient picks one window from a fixed list: next 7, 14 or 30 days. **(Proposed, decision.** *Why: Fixed choices keep matching simple and the screen easy to read; criterion 1 only names 14 days.***)**
- The window starts when the patient joins and ends after the chosen number of days; it does not roll forward. **(Proposed, decision.** *Why: A fixed window means the same entry cannot quietly match slots weeks later than the patient expects.***)**
- Entries are ordered by join time; if two share a timestamp, the lower entry ID goes first. **(Proposed, default.** *Why: Criterion 4 sets join order; a tie-break is needed for identical timestamps.***)**
- A patient has at most one active entry per doctor. **(Proposed, default.** *Why: Stops duplicate entries and double alerts (edge case 4).***)**
- While an offer is open, the slot is held for the notified patient and other patients cannot book it. **(Proposed, decision.** *Why: Without a hold, a patient could be notified and lose the slot to someone browsing; a reasonable PM could choose open booking instead.***)**
- No alert is sent if the slot starts in under 30 minutes; the slot returns to normal booking. **(Proposed, decision.** *Why: Offering a slot that starts in minutes wastes the patient's turn (edge case 6).***)**
- An offer ends at the earlier of 30 minutes after the alert or the slot start time. **(Proposed, default.** *Why: An offer that outlasts the appointment makes no sense.***)**
- When a patient books any regular slot with that doctor inside their window, the entry becomes 'Fulfilled' and sends no more alerts. **(Proposed, decision.** *Why: Covers edge case 5: the entry is no longer needed once the patient has an appointment in their window.***)**

**Data**

- The feature writes waitlist_entry.id. Source: Created by the system when a patient joins **(Proposed, default.** *Why: Identifies an entry and breaks ties in join order.***)**
- The feature writes waitlist_entry.patient_id. Source: Signed-in patient **(Proposed, default.** *Why: Links the entry to the patient to notify.***)**
- The feature writes waitlist_entry.doctor_id. Source: Doctor page where 'Join waitlist' was tapped **(Proposed, default.** *Why: Links the entry to the doctor.***)**
- The feature reads and writes waitlist_entry.window_start / window_end. Source: Join time and the window the patient picks **(Proposed, decision.** *Why: Decides which slots match and when the entry expires.***)**
- The feature reads and writes waitlist_entry.status. Source: System, on alert, booking, expiry **(Proposed, default.** *Why: Shown to the patient; decides who gets alerts.***)**
- The feature writes waitlist_entry.joined_at. Source: System clock at join **(Proposed, default.** *Why: Sets the order and is shown to staff (criterion 8).***)**
- The feature reads and writes waitlist_entry.offer_slot_id / offer_expires_at. Source: System, when an alert is sent **(Proposed, default.** *Why: Tracks the open offer and its 30-minute timer.***)**
- The feature reads slot.start_time and slot.status. Source: Booking system **(Proposed, default.** *Why: Needed to check the window, lead time and whether the slot is still free.***)**
- The feature reads doctor.free_slots_next_30_days. Source: Booking system **(Proposed, default.** *Why: Decides whether 'Join waitlist' is shown (criteria 1 and 2).***)**
- The feature reads patient.push_token and push_enabled. Source: Patient's device registration **(Proposed, default.** *Why: Needed to send the alert and warn when push is off.***)**
- The feature writes waitlist_event_log. Source: System **(Proposed, default.** *Why: Audit trail of joins, alerts, bookings, expiries.***)**

**States and transitions**

- States: Waiting, Notified, Fulfilled, Expired. **(Proposed, default.** *Why: Needed to build and test the status shown on the waitlist screen.***)**
- A new entry starts as 'Waiting' when the patient joins. **(Proposed, default.** *Why: Criterion 1 sets the start state.***)**
- Waiting to Notified: the patient is first in order among matching entries when a slot opens and the push is sent. **(Proposed, default.** *Why: Lets the screen show an open offer and lets the offer timer be tracked.***)**
- Notified to Waiting: the offer ends without a booking, and the entry keeps its original join time. **(Proposed, default.** *Why: Criterion 5 moves the offer to the next name; the first patient should still catch later cancellations.***)**
- Notified to Fulfilled: the patient books the offered slot within the offer time. **(Proposed, default.** *Why: Criterion 6 sets 'Fulfilled' and no more alerts.***)**
- Waiting to Expired: the window end passes with no booking; no alerts are sent. **(Proposed, default.** *Why: Entries must not live forever.***)**
- Leaving the waitlist from any active state deletes the entry from the patient's screen; the leave is kept in the log. **(Proposed, default.** *Why: Criterion 7 says the entry is removed on leave.***)**

**Configuration**

- Admins can change the offer time; the default is 30 minutes. **(Proposed, default.** *Why: Criterion 5 gives 30 minutes; an admin may need to tune it.***)**
- Admins can change the minimum lead time before slot start for sending an alert; the default is 30 minutes. **(Proposed, default.** *Why: Supports the lead-time rule without a release.***)**
- Admins can change the 'fully booked' horizon; the default is 30 days. **(Proposed, default.** *Why: Criteria 1 and 2 use a 30-day horizon.***)**

**Exceptions**

- A cancelled slot outside the patient's window sends no alert to that patient. **(Proposed, default.** *Why: Edge case 1: only slots in the patient's window count.***)**
- If two patients try to book the same freed slot, the first confirmed booking wins and the other sees 'slot no longer available'. **(Proposed, default.** *Why: Edge case 2: the first confirmed booking must win.***)**
- If push is off on the patient's phone, show a warning when they join; the offer still runs and passes to the next name after the offer time. **(Proposed, default.** *Why: Edge case 3: push is the only channel, so warn early.***)**
- A patient already on a doctor's waitlist sees their existing entry instead of a join button. **(Proposed, default.** *Why: Edge case 4.***)**
- If staff book an open slot by phone while an offer is open, the offer ends, the patient is told the slot is gone, and the next name is not notified for it. **(Proposed, default.** *Why: Edge case 7: a desk booking must not leave the offer dangling.***)**
- If the desk books a waitlisted patient outside the waitlist, the entry follows the same Fulfilled rule as a regular booking. **(Proposed, default.** *Why: A desk booking for a patient who is on the list is the stale-entry case in edge cases 5 and 7.***)**
- Each freed slot runs its own offer; one patient can hold several open offers. **(Proposed, default.** *Why: Several cancellations can happen close together.***)**

**Integrations**

- The booking system sends a slot-opened event with doctor and slot time; the waitlist reads it and the booking path tells the waitlist when a slot is booked. **(Proposed, default.** *Why: The feature needs to know when a slot opens and to book it.***)**
- The app's push service receives the patient, doctor name and slot time for each alert. **(Proposed, default.** *Why: Push is the only channel (out-of-scope 4).***)**

**Permissions and audit**

- A signed-in patient can join, view and leave only their own entries. **(Proposed, default.** *Why: Patients should only see and change their own data.***)**
- Only front-desk staff can open a doctor's waitlist in the staff view, and it is read-only. **(Proposed, decision.** *Why: Names are personal data and the desk needs them (criterion 8); who else may see them is a choice.***)**
- Log each join, leave, alert sent, offer end, booking and expiry with patient, doctor, slot and timestamp. **(Proposed, default.** *Why: Lets the team settle disputes over who was notified and when.***)**

**Reporting**

- Report per doctor: active entries, alerts sent, offers booked, offers lapsed and entries expired, by week. **(Proposed, default.** *Why: Shows whether the feature works and replaces the notebook.***)**
- Track monthly support chats about a waitlist next to waitlist joins. **(Proposed, default.** *Why: Story 4 assumes chats will fall; the team needs to check.***)**

**Non functional**

- A push alert reaches the waiting patient within 2 minutes of the slot opening. *(Accepted feature: criterion 3.)*
- If the push service fails, retry once; if it still fails, log it and treat the offer as lapsed after the offer time. **(Proposed, default.** *Why: A failed push should not silently skip a patient.***)**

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

- **Support chats asking for a waitlist per month.** Baseline: About 35 chats this month [M08-T033, M08-T034] Target: 10 or fewer a month **(Proposed, decision.** *Why: A large drop would show patients use the in-app option; story 4 says this is unproven.***)**
- **Share of alerts that end in a booking by the notified patient.** Baseline: No baseline in the evidence. Target: 40% of alerts **(Proposed, decision.** *Why: No baseline exists; a first target gives a line to judge the feature against.***)**
- **Share of alerts delivered within 2 minutes of the slot opening.** Baseline: No baseline in the evidence. Target: 95% within 2 minutes **(Proposed, default.** *Why: Criterion 3 sets 2 minutes; 95% allows for push delays.***)**
- **Share of freed slots in fully booked doctors filled through the waitlist.** Baseline: No baseline in the evidence. Target: 50% of freed slots **(Proposed, decision.** *Why: Shows whether the waitlist replaces manual checking and the notebook.***)**

## 6. Open items and dependencies

**Open items**

- Expected waitlist size and cancellations per day are unknown and must be set before build. **(Proposed, decision.** *Why: No item gives how many patients join a list or how many slots open a day; this is needed for load planning.***)**
- Decide whether a slot is held for the notified patient or stays open to all during the offer time. **(Proposed, decision.** *Why: Changes what patients get and how fair the queue feels.***)**
- Decide how the desk handles patients who ask by phone, since staff cannot add names in this version. **(Proposed, decision.** *Why: Phone callers and desk requests will still exist and the notebook is not imported.***)**
- Decide when the paper notebook stops being used. **(Proposed, decision.** *Why: Notebook entries are not imported, so two lists will exist for a while.***)**
- Confirm the waitlist is per doctor and not per speciality or clinic. **(Proposed, default.** *Why: One ticket mentions physio; criteria only name doctors.***)**

**Dependencies**

- The app must already register patients' devices for push notifications. **(Proposed, default.** *Why: Alerts need a device registered for push.***)**
- The booking system must emit an event when a slot is cancelled or freed. **(Proposed, default.** *Why: Without a cancellation event, nothing can trigger an alert.***)**
- Patient sign-in and a staff role for front-desk staff must exist. **(Proposed, default.** *Why: Criteria 1 and 2 use a signed-in patient and a staff view.***)**


# FT-8: Prevent duplicate charges on appointment payments

## 1. Problem statement

**As-is**

- One patient found the payment page stuck on a spinner, pressed Pay again, and was billed twice, with two pending charges on the statement. [T-022]
- One patient says the bank told them to talk to the merchant about the double charge. [T-037]

**Challenges**

- Four tickets report being charged twice for one copay or appointment. [T-022, T-002, T-037, T-049]
- One patient says this is the second double charge in two months and wants to know why it keeps happening. [T-049]
- One patient asks whether they must call their bank or whether support can reverse one of the charges. [T-022]
- One patient asks when the refund will arrive. [T-037]

**Opportunity**

- If the feature works, patients are charged once per payment and do not need to contact their bank or support about a duplicate. **(Proposed, default.** *Why: Inferred from the stories: the patient no longer carries the cost of a duplicate.***)**
- Support spends less time on double-charge tickets. **(Proposed, default.** *Why: Follows from fewer duplicates, but no ticket volume is given to size it.***)**

## 2. Scope boundary

**In scope**

- The Pay button stops accepting taps once a payment is submitted. *(Accepted feature: story 1.)*
- Only one charge is created for one copay or appointment. *(Accepted feature: story 2.)*
- A duplicate charge is refunded automatically and the patient is told. *(Accepted feature: story 3.)*
- The patient sees the status of their payment on screen before trying again. *(Accepted feature: story 4.)*
- Duplicates charged before this fix ships are found and refunded by the same refund and message steps. **(Proposed, decision.** *Why: The edge cases include patients already double-charged before the fix. Whether to refund them is a scope call.***)**

**Out of scope**

- Out of scope: speeding up refunds after appointment cancellation. *(Accepted feature: out-of-scope 1.)*
- Out of scope: double-booking of appointment slots. *(Accepted feature: out-of-scope 2.)*
- Out of scope: changing payment providers or adding payment methods. *(Accepted feature: out-of-scope 3.)*
- Out of scope: fixing the root cause of the payment page hanging on a spinner. *(Accepted feature: out-of-scope 4.)*
- Out of scope: handling disputes or chargebacks filed with the patient's bank. *(Accepted feature: out-of-scope 5.)*

## 3. Solution overview

- The payment page locks the Pay button after one tap, and the system allows only one charge per copay or appointment, even if the page is reloaded. *(Accepted feature: story 1, story 2.)*
- If a duplicate still gets through, the system refunds it automatically and messages the patient. The page shows the status of earlier attempts. *(Accepted feature: story 3, story 4.)*
- The one-charge rule is enforced on the server before any call to the payment provider. The disabled button is only a first layer. **(Proposed, default.** *Why: The check has to run on the server, because a button lock alone cannot stop two tabs or devices.***)**

Flow **(Proposed, default.** *Why: Shows the main path: block repeats first, then handle each provider result, then refund any duplicate that still gets through.***)**

```mermaid
flowchart TD
    start(["Patient taps Pay"])
    checkAttempt{"Pending or paid attempt exists for appointment?"}
    endRejected(["Reject, create no charge, show earlier status"])
    lockButton["Disable Pay and create attempt with key"]
    sendCharge["Send charge to payment provider"]
    result{"Provider result within 30 seconds?"}
    endDeclined(["Show declined, allow Pay again"])
    endPending(["Show pending status, no Pay button"])
    checkDup{"Second paid charge for same copay?"}
    endPaid(["Show paid, no Pay button"])
    startRefund["Start refund within 1 business day"]
    notify["Message patient within 15 minutes"]
    endRefunded(["Duplicate refunded and patient told"])
    start --> checkAttempt
    checkAttempt -->|"yes"| endRejected
    checkAttempt -->|"no, or last attempt failed"| lockButton
    lockButton --> sendCharge
    sendCharge --> result
    result -->|"declined"| endDeclined
    result -->|"timeout, no response"| endPending
    result -->|"paid"| checkDup
    checkDup -->|"no"| endPaid
    checkDup -->|"yes"| startRefund
    startRefund --> notify
    notify --> endRefunded
```

## 4. Solution details

**Business rules**

- Two charges are duplicates when they are for the same appointment and the same copay. Charges for different appointments are never duplicates, even for the same amount on the same day. **(Proposed, decision.** *Why: Defines what counts as a duplicate, so that two appointments with the same copay on one day are not merged. A reasonable PM could pick a different key.***)**
- An appointment payment can have only one attempt in pending or paid status. A new submission while one exists is rejected and creates no charge. **(Proposed, default.** *Why: Needed to make criteria 1, 3 and 7 hold across taps, page loads, tabs and devices.***)**
- Each attempt carries a unique key that is sent to the payment provider. The provider must treat a repeat of that key as the same charge. **(Proposed, default.** *Why: Makes retries of the same attempt safe even if the first request reached the provider.***)**
- A failed attempt does not block a new one. The patient can tap Pay again with the same or a different card, and a new attempt is created. **(Proposed, default.** *Why: Criterion 8 and the declined-card edge case say a legitimate retry must not be blocked.***)**
- The Pay button stays disabled from the tap until the attempt has a final result or the request times out. After a timeout, the patient sees the earlier attempt's status and not a live Pay button. **(Proposed, default.** *Why: Criterion 4 gives the 30 seconds but not what happens to the button afterwards.***)**
- A duplicate refund is for the full amount of the later charge and goes back to the payment method used for that charge. **(Proposed, default.** *Why: Criterion 5 names the second charge but not how the money is returned.***)**
- Duplicate detection runs when a charge is confirmed as paid and again when a pending attempt is later reconciled with the provider. **(Proposed, default.** *Why: Covers duplicates that the pre-check missed, such as a timeout where the provider charged late.***)**

**Data**

- The feature reads appointment.id. Source: Appointment record linked to the payment page **(Proposed, default.** *Why: Key for the one-charge rule.***)**
- The feature writes payment_attempt.id. Source: Created by the system on each Pay submission **(Proposed, default.** *Why: Identifies each attempt for logs and status.***)**
- The feature writes payment_attempt.idempotency_key. Source: Generated by the system, sent to the payment provider **(Proposed, default.** *Why: Makes a repeated request count as the same charge.***)**
- The feature reads and writes payment_attempt.status. Source: Payment provider result and system timeout **(Proposed, default.** *Why: Drives the page status and the block on new attempts.***)**
- The feature reads and writes payment_attempt.amount. Source: Copay amount on the appointment **(Proposed, default.** *Why: Checked for duplicates and shown in the refund message.***)**
- The feature reads and writes charge.provider_reference. Source: Payment provider **(Proposed, default.** *Why: Needed to look up a charge and to refund it.***)**
- The feature reads and writes refund.status. Source: System and payment provider **(Proposed, default.** *Why: Tracks refund started, refunded and refund failed.***)**
- The feature writes refund.created_at. Source: System clock when the refund starts **(Proposed, default.** *Why: Checks the 1 business day deadline.***)**
- The feature writes refund.notified_at. Source: System clock when the message is sent **(Proposed, default.** *Why: Checks the 15 minute message deadline.***)**
- The feature reads patient.contact. Source: Patient profile **(Proposed, default.** *Why: Where the refund message goes.***)**

**States and transitions**

- A payment attempt has the states pending, paid and failed. **(Proposed, default.** *Why: Gives the team named attempt states to build and test. Criterion 4 names pending, paid and failed.***)**
- An attempt moves from pending to paid when the provider confirms the charge, and from pending to failed when the provider declines it. **(Proposed, default.** *Why: Normal path and decline path.***)**
- If there is no provider response within 30 seconds, the attempt stays pending until the provider's real result is looked up. **(Proposed, default.** *Why: A timeout means the outcome is unknown, so the attempt must not be marked failed, or a retry could double charge.***)**
- A paid charge that is detected as a duplicate gets a refund with the states refund started, then refunded. A refund that the provider rejects is marked refund failed. **(Proposed, default.** *Why: A refund needs its own state so it can be tracked, retried and reported.***)**

**Configuration**

- Settings, with defaults from the criteria: provider timeout 30 seconds, refund start deadline 1 business day, patient message deadline 15 minutes. **(Proposed, default.** *Why: The criteria fix these values. Holding them as settings lets the team adjust them without a release.***)**
- A setting sets how long an unresolved pending attempt blocks a new payment. The value is not set yet. **(Proposed, decision.** *Why: No item says how long a silent provider should block a new payment. Too long strands the patient, too short risks a second charge.***)**

**Exceptions**

- If the patient taps Pay again after a spinner hang and the first charge already went through, the second request is rejected and the page shows the earlier attempt as paid. **(Proposed, default.** *Why: First edge case: the page hangs and the charge has already gone through.***)**
- If the bank returns the patient to the page after authorising, the page shows paid when the payment is recorded. If it is not recorded yet, the page shows pending and offers no Pay button. **(Proposed, default.** *Why: Second edge case and criterion 7. The late-record case is not covered by the criteria.***)**
- If the patient pays in two tabs or on two devices, the first submission wins and the second is rejected by the server. **(Proposed, default.** *Why: Third edge case. The server-side check covers it and the button lock does not.***)**
- Two appointments with the same copay on the same day are treated as separate payments, and each can be paid once. **(Proposed, default.** *Why: Fifth edge case.***)**
- If a duplicate refund fails at the provider, the system retries it and flags it for support so it still starts within the deadline where possible. **(Proposed, default.** *Why: A refund that fails silently would repeat the original problem for the patient.***)**
- If the duplicate is still pending at the provider and cannot be refunded yet, the system cancels it when the provider allows, otherwise it refunds it once it is paid. **(Proposed, decision.** *Why: T-022 mentions two pending charges. A pending charge may be voidable instead of refundable, and no item says which.***)**

**Integrations**

- Payment provider: the system sends a charge with its attempt key, looks up the status of an earlier attempt, and creates refunds. **(Proposed, default.** *Why: The criteria name a payment provider but no item names which one. The feature changes no provider.***)**
- Patient messaging: the refund message states the refunded amount and the appointment it relates to. The channel is the one the product already uses to contact patients. **(Proposed, decision.** *Why: Criterion 6 needs a message to the patient, but no item names the channel.***)**

**Permissions and audit**

- A duplicate refund is started by the system without staff approval. Support staff can see it but do not have to act. **(Proposed, default.** *Why: Removes the manual step that makes patients chase support.***)**
- The system logs, with a timestamp, each attempt, each rejected submission, each duplicate detected, each refund and each patient message, linked to the appointment. **(Proposed, default.** *Why: Support and finance need this to answer a patient and to check the refund deadline.***)**
- A patient sees only the payment status of their own appointments. **(Proposed, default.** *Why: Payment data is personal and the page shows status.***)**

**Reporting**

- A report shows, per week: duplicate charges detected, submissions rejected as repeats, refunds started within 1 business day, and messages sent within 15 minutes. **(Proposed, default.** *Why: Lets the team see whether the fix works and whether refunds meet the criteria.***)**
- Support can list duplicate charges by patient and appointment. **(Proposed, default.** *Why: T-049 says it happens again for the same patient. A list lets support see repeat cases.***)**

**Non functional**

- The payment request times out after 30 seconds with no provider response. *(Accepted feature: criterion 4.)*
- The check for an existing attempt and the creation of a new one happen as one step, so two simultaneous requests cannot both create a charge. **(Proposed, default.** *Why: Criterion 1 requires one charge for two taps within 2 seconds, so concurrent requests must be handled safely.***)**
- The Pay button is disabled within 200 milliseconds of a tap. **(Proposed, default.** *Why: The button lock must beat a second tap within the 2 seconds in criterion 1. The 200 ms figure is a proposal.***)**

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

- **New duplicate charges caused by repeated Pay submissions, per month.** Baseline: No baseline in the evidence. Target: 0 duplicates from repeated taps, reloads, tabs or devices **(Proposed, default.** *Why: Criteria 1 and 3 require exactly one charge in these cases.***)**
- **Share of duplicate charges with a refund started within 1 business day.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 5 sets the deadline for every duplicate.***)**
- **Share of duplicate refunds with a patient message within 15 minutes.** Baseline: No baseline in the evidence. Target: 100% **(Proposed, default.** *Why: Criterion 6 sets the deadline for every refund.***)**
- **Support tickets about double charges, per month.** Baseline: No baseline in the evidence. Target: Fewer than half of the pre-launch monthly count, once a baseline is measured **(Proposed, decision.** *Why: No tickets give a monthly count yet. The target needs a baseline first.***)**

## 6. Open items and dependencies

**Open items**

- Open: what should the product tell a patient who asks why the duplicate happened, given the root cause of the spinner hang is out of scope? **(Proposed, decision.** *Why: T-049 asks why it keeps happening. Root-cause work is out of scope, so what to tell patients is not settled.***)**
- Open: does the payment provider support repeat-safe request keys and status lookup of an earlier attempt? **(Proposed, decision.** *Why: Decides whether the button-lock design is enough or the system must handle the case itself.***)**
- Open: how many patients were charged twice before the fix, and can their duplicates be found in payment records? **(Proposed, decision.** *Why: Needed for the pre-fix refund scope decision.***)**
- Open: is a status on the payment page enough for patients, or do they also need a payment history screen? **(Proposed, decision.** *Why: Story 4 assumes a visible status answers the patient's question, but no item asks for a status screen.***)**

**Dependencies**

- The payment provider must allow lookups of earlier attempts and refunds through its API. **(Proposed, default.** *Why: The refund and the status lookup both call the provider.***)**
- Every payment must be tied to an appointment ID that stays the same across page loads and devices. **(Proposed, default.** *Why: The one-charge rule is keyed on the appointment.***)**
- A way to send a message to the patient must exist and hold a working contact for them. **(Proposed, default.** *Why: Criterion 6 needs a way to reach the patient within 15 minutes.***)**


# FT-13: Save insurance details and pre-fill billing screen

## 1. Problem statement

**As-is**

- Staff ask for the insurance card, photocopy it, and type the policy number and group into the billing screen. [D10-P009]

**Challenges**

- The app cannot save or send insurance details. [D10-P009]
- Because nothing is saved, the photocopying and typing are repeated at every visit. [D10-P009]
- Whether staff make typing errors on the policy number is not yet measured, so the error benefit is an assumption. **(Proposed, default.** *Why: Story 2 assumes typing errors; the SOP does not show them, so they need checking.***)**

**Opportunity**

- If it works, staff type the policy number and group once per patient and only re-type when the insurance changes. **(Proposed, default.** *Why: Follows from saving once and pre-filling.***)**

## 2. Scope boundary

**In scope**

- Front-desk staff can save a patient's insurance policy number and group once on the patient record. *(Accepted feature: story 1.)*
- Saved insurance details appear on the billing screen automatically, so staff no longer type them by hand. *(Accepted feature: story 2.)*

**Out of scope**

- Out of scope: scanning the card or reading it with OCR to fill the fields. *(Accepted feature: out-of-scope 1.)*
- Out of scope: checking with the insurer that the policy is active or what it covers. *(Accepted feature: out-of-scope 2.)*
- Out of scope: patients entering or uploading their own insurance details. *(Accepted feature: out-of-scope 3.)*
- Out of scope: storing a photo or image of the card in place of the photocopy. *(Accepted feature: out-of-scope 4.)*
- Out of scope: sending insurance details to external systems outside the billing screen. *(Accepted feature: out-of-scope 5.)*
- Out of scope for this version: a second (secondary) policy. One set of policy number and group fields exists per patient. **(Proposed, decision.** *Why: Secondary insurance is a real case in the edge cases but adds fields and billing logic; the PM should rule on it.***)**

## 3. Solution overview

- Front desk saves a patient's policy number and group on the patient record. The app stores them with that patient. **(Proposed, default.** *Why: Plain summary of the feature.***)**
- When front desk opens the billing screen for that patient, the policy number and group fields are pre-filled. Staff can overwrite them for the visit. **(Proposed, default.** *Why: Plain summary of the feature.***)**

Flow **(Proposed, default.** *Why: Shows the save path, the pre-fill path and the paths where staff type by hand.***)**

```mermaid
flowchart TD
    start(["Patient arrives for a visit"])
    hasSaved{"Patient has saved insurance?"}
    enterNew["Front desk enters policy number and group"]
    validate{"Policy number filled in?"}
    showError["Show error naming policy number field"]
    save["Save details to patient record"]
    openBilling["Open billing screen"]
    prefill["Pre-fill policy number and group"]
    emptyFields["Show empty fields that accept input"]
    matches{"Card matches pre-filled values?"}
    overwrite["Overwrite values for this visit"]
    complete["Complete billing and store values on record"]
    done(["Visit billed"])
    start --> hasSaved
    hasSaved -->|"yes"| openBilling
    hasSaved -->|"no, card available"| enterNew
    hasSaved -->|"no, no card"| emptyFields
    enterNew --> validate
    validate -->|"no"| showError
    showError --> enterNew
    validate -->|"yes"| save
    save --> openBilling
    openBilling --> prefill
    prefill --> matches
    matches -->|"yes"| complete
    matches -->|"no"| overwrite
    overwrite --> complete
    emptyFields --> complete
    complete --> done
```

## 4. Solution details

**Business rules**

- The policy number is required to save. The group is optional, because the criteria only require an error for a blank policy number. **(Proposed, decision.** *Why: Criterion 6 requires a policy number; it says nothing on the group.***)**
- The policy number and group accept letters, digits, spaces and dashes. The app stores them exactly as typed, except leading and trailing spaces are trimmed. **(Proposed, default.** *Why: Policy numbers may have letters, spaces or dashes; rejecting or stripping them would corrupt the value.***)**
- Overwriting a pre-filled value on the billing screen changes only that visit's billing record. It does not change the saved insurance details. Saved details change only through the insurance form. **(Proposed, decision.** *Why: Criterion 7 stores the overwrite on the billing record only; whether it also updates saved details is a choice. Keeping them separate avoids a one-off change silently altering the patient record.***)**
- The billing screen always pre-fills from the most recently saved details at the moment it opens. **(Proposed, default.** *Why: Criterion 4 needs the latest save to win.***)**
- Each patient holds their own saved copy of the details. Patients on one family policy are not linked, so staff save the same values on each record. **(Proposed, decision.** *Why: Family members on one policy need no linking for a first version.***)**

**Data**

- The feature reads and writes patient.insurance.policy_number. Source: Front-desk user on the insurance form; read when the billing screen opens **(Proposed, default.** *Why: The saved policy number that pre-fills billing.***)**
- The feature reads and writes patient.insurance.group. Source: Front-desk user on the insurance form; read when the billing screen opens **(Proposed, default.** *Why: The saved group that pre-fills billing.***)**
- The feature writes patient.insurance.updated_at. Source: System clock at save **(Proposed, default.** *Why: Shows when details were last saved, for the audit log.***)**
- The feature writes patient.insurance.updated_by. Source: Signed-in front-desk user **(Proposed, default.** *Why: Shows who last changed the details, for the audit log.***)**
- The feature reads and writes billing.policy_number. Source: Billing screen, pre-filled from the saved value and editable **(Proposed, default.** *Why: Stores what was used for that visit (criterion 7 for group; same for policy number).***)**
- The feature reads and writes billing.group. Source: Billing screen, pre-filled from the saved value and editable **(Proposed, default.** *Why: Stores the overwritten group for that visit.***)**

**States and transitions**

- A patient has one of two states: no saved insurance, or saved insurance. **(Proposed, default.** *Why: Needed to cover criteria 1, 5 and 6.***)**
- No saved insurance becomes saved insurance when staff save a form with a policy number. A blank policy number leaves the state unchanged. **(Proposed, default.** *Why: Covers criteria 1 and 6.***)**
- Saved insurance stays saved when staff edit and save new values. The new values replace the old ones. **(Proposed, default.** *Why: Covers criterion 4.***)**
- Saved insurance cannot be deleted in this version. Staff can only replace it. **(Proposed, decision.** *Why: Staff may need to clear details after a mistake or a lapse; the feature does not say.***)**

**Configuration**

- No admin setting is needed. Pre-fill is always on for patients with saved insurance. **(Proposed, default.** *Why: No admin setting is needed for the criteria.***)**

**Exceptions**

- When the card shows a different policy number from the saved one, staff overwrite it on the billing screen for the visit or edit the saved details on the insurance form. The app does not detect the mismatch. **(Proposed, default.** *Why: Edge case: insurer change.***)**
- A patient with a primary and a secondary policy has only one set of fields. Staff save the primary and type the secondary by hand if needed. **(Proposed, decision.** *Why: Edge case: two policies.***)**
- A patient with no card and nothing saved sees empty, typeable fields on the billing screen. Billing can be completed without insurance details. **(Proposed, default.** *Why: Edge case: no card.***)**
- If saved details are edited while another staff member has the billing screen open, that screen keeps the values it loaded. The new values appear the next time a billing screen opens. The last save wins. **(Proposed, decision.** *Why: Edge case: concurrent edit. Refreshing a screen under staff would change values mid-billing.***)**
- A save with a blank policy number shows an error naming the policy number field and keeps any other typed input on screen. Nothing is saved. **(Proposed, default.** *Why: Criterion 6 asks for a field-named error.***)**

**Integrations**

- No other system is involved. The feature only reads and writes data inside the app, between the patient record and the billing screen. **(Proposed, default.** *Why: Out-of-scope 5 rules out external systems.***)**

**Permissions and audit**

- Front-desk users can view, save and edit saved insurance details and overwrite them on the billing screen. Other roles follow existing patient record access. **(Proposed, default.** *Why: Stories name front-desk staff only.***)**
- Each save of insurance details logs the user, the time, the patient, and the old and new values. **(Proposed, default.** *Why: Insurance numbers are sensitive and billing disputes need a trail.***)**

**Reporting**

- The team can see how many billing screens opened with pre-filled details, and how many of those were overwritten before billing was completed. **(Proposed, default.** *Why: Needed to measure whether the feature is used.***)**

**Non functional**

- Pre-filled values appear when the billing screen opens, with no extra tap or wait. **(Proposed, default.** *Why: Pre-fill must not slow the desk.***)**
- Saved insurance details are stored with the same protection as other patient data. The PM must confirm any privacy rules that apply. **(Proposed, decision.** *Why: Insurance details identify a person.***)**

**Acceptance criteria** (copied from the accepted feature)

1. Given A patient with no saved insurance and a front-desk user on the patient record, when the user enters policy number "ABC123456" and group "G-7788" and taps Save, then the patient record shows policy number "ABC123456" and group "G-7788" as saved insurance details
2. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the policy number field is pre-filled with the saved policy number
3. Given A patient whose insurance was saved at a visit on 3 May, when front desk opens the billing screen for a new visit on 10 June, then the group field is pre-filled with the saved group
4. Given A patient with saved policy number "ABC123456", when front desk changes it to "XYZ987654" and saves, then the next billing screen opened for that patient pre-fills "XYZ987654"
5. Given A patient with no saved insurance, when front desk opens the billing screen, then the policy number and group fields are empty and accept typed input
6. Given A front-desk user on the insurance form with the policy number field blank, when the user taps Save, then an error message names the policy number field and no record is saved
7. Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

## 5. Evals

- **Share of billing screens opened with pre-filled insurance details, for patients with saved insurance.** Baseline: No baseline in the evidence. Target: At least 95% of such billing screens pre-filled **(Proposed, default.** *Why: Pre-fill should work for nearly every patient with saved details.***)**
- **Share of pre-filled billing screens where staff overwrite the policy number or group.** Baseline: No baseline in the evidence. Target: Track only; no target until a first month of data **(Proposed, default.** *Why: A high rate would show that saved details go out of date.***)**
- **Policy number typing errors on billing records.** Baseline: No baseline in the evidence. Target: Fewer errors than before launch **(Proposed, decision.** *Why: Story 2 assumes pre-fill removes typing errors, but no error rate is measured yet.***)**

## 6. Open items and dependencies

**Open items**

- Open: does staff still ask for and photocopy the card at every visit? The feature saves the numbers but does not replace the photocopy. **(Proposed, decision.** *Why: Affects whether the SOP changes.***)**
- Open: is a secondary policy needed soon? One set of fields cannot hold it. **(Proposed, decision.** *Why: Changes the form and billing data.***)**
- Open: is the group always printed on cards? If not, it stays optional. **(Proposed, default.** *Why: Changes validation.***)**

**Dependencies**

- A patient record screen and a billing screen must already exist, and the billing record must have fields for policy number and group. **(Proposed, default.** *Why: The feature adds fields to two existing screens.***)**
