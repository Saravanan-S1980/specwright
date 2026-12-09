# Live spec check: FT-1 on CareSlot, specify to PRD

- Spec prompt `specify_v3`, writer claude-sonnet-5-5
- The review choices are scripted (one edit, one rejection, the rest confirmed), not a PM's judgment.

1. Seeded CareSlot: 350 evidence items, 13 problems, FT-1 accepted.
2. PRD before any spec: HTTP 409. The PRD can't be written yet: every accepted feature needs an accepted spec. (1) FT-1 has no spec. Write one with the specify_feature tool or POST /projects/careslot-live/features/FT-1/spec. Review an
3. Spec v1 written: 77 lines, waiting by weight {'decision': 8, 'question': 8, 'check': 1, 'default': 28}, code checks pass, citation checker flagged 1 evidence line(s) (now checks), cost $0.10.
   Accepting before any review: refused (409), as it should be.
4. Reviewed 17 lines one by one (1 edited, 1 rejected), accepted the defaults in 6 sections. Accept: HTTP 200.
   Edited line:   solution_details.business_rules.6
     writer: The selector has no preselected value, even when the login has more than one profile. The user must choose each time.
   Rejected line: solution_details.business_rules.10
     writer: A profile that has upcoming bookings cannot be removed. Otherwise removing a profile archives it, and its past bookings stay on record.
5. PRD v1: code checks 8 of 8 pass. Functional specification section: 183 lines.
   The edited line is in the section as the PM's decision: True. The rejected line is absent: True.
6. Spec v2 written with project memory on: waiting by weight {'decision': 10, 'question': 7, 'check': 4, 'default': 25}. The rejected line came back word for word: False. A near copy: False.
   The decisions log holds 23 item(s); spec-line decisions are kept apart for the spec writer.

Result: PASS. Cost $0.82, 28 model calls.

## Functional specification as the PRD printed it

Built by code from each feature's accepted spec. A statement marked *PM decision* was proposed by the writer and confirmed or changed by a person. A proposal the PM rejected is not here. The acceptance criteria are in Scope.

### FT-1: Manage multiple patient profiles under one login (spec version 1)

#### 1. Problem statement

**As-is**

- Today there is one account per phone number, and it is treated as one person. [M03-T003, M03-T004, D09-P002]
- A parent booking for a child types the child's name into a notes box, and the booking itself records the account holder's name and date of birth. [M03-T005, M03-T006, D09-P002]
- The front-desk procedure for a child's booking is to check that the patient name matches the person present, and to correct the record before the doctor opens the chart. [D10-P010]

**Challenges**

- Priya says that when a mother books for a child the record says the mother, and she catches it about half the time. [M04-T019, M04-T020]
- When the mismatch is missed, the wrong chart is opened, and two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- Two chart mix-ups reached the clinic's complaints desk, and both were parent bookings where the patient's name was only in a notes field. [M08-T030, M08-T031]
- Deepa says the wrong-record mix-up happens maybe every third visit, and once the doctor started to prescribe for her instead of her child. *(PM decision.)*
- Separate accounts are not an option for Deepa: her kids have no phone numbers and her mother-in-law does not use a phone. [M03-T013, M03-T014]
- Couples who share a phone share one login, so each can see the other's appointments and records. [D09-P004, T-050]

**Opportunity**

- Deepa's ideal is one login with a list of people under it, where she picks who the visit is for. [M03-T015, M03-T016]
- Deepa says that if she could change one thing, it would be to add her family. [M03-T039, M03-T040]
- If each booking carries the real patient, the front desk stops relying on a manual name check, and the wrong chart is no longer opened from a parent's booking. *(PM decision.)*

#### 2. Scope boundary

**In scope**

- A parent picks which person in the family a visit is for, from a list of profiles under one login. *(Accepted feature: story 1.)*
- An account holder adds each family member as a separate profile, including a dependent who has no phone number. *(Accepted feature: story 2.)*
- Each booking records the actual patient's name, shown to front-desk staff apart from the account holder. *(Accepted feature: story 3.)*
- Each person on a shared phone has a profile of their own, so appointments and records are not mixed. *(Accepted feature: story 4.)*
- The booking carries the child's profile, so the doctor sees the right history. *(Accepted feature: story 5.)*

**Out of scope**

- Out of scope: automatically migrating or guessing patient names from old notes-box text into profiles. *(Accepted feature: out-of-scope 1.)*
- Out of scope: legal consent or proxy-access rules for adult dependents or for children at a given age. *(Accepted feature: out-of-scope 2.)*
- Out of scope: giving each dependent a separate login or phone number. *(Accepted feature: out-of-scope 3.)*
- Out of scope: changing the clinic's chart system beyond showing the booked patient's name. *(Accepted feature: out-of-scope 4.)*
- Out of scope: billing or insurance changes for family members. *(Accepted feature: out-of-scope 5.)*

#### 3. Solution overview

**Description**

- One login holds several profiles. The account holder adds family members, picks a profile for each booking, and the clinic sees that patient's name on the booking. *(Accepted feature: story 1, story 2, story 3.)*
- Appointments and records are shown per selected profile, so one person's data is not shown under another's profile. *(Accepted feature: story 4, story 5.)*

**Process flow**

```mermaid
flowchart TD
    start(["Account holder starts a new booking"])
    hasProfile{"Is the person already a profile?"}
    addMember["Add family member: name and date of birth"]
    profileCreated["New profile appears in the list"]
    selectProfile["Pick profile in 'Who is this visit for?'"]
    submit["Account holder submits the booking"]
    selected{"Is a profile selected?"}
    showError["Show 'Select who the visit is for'"]
    saveBooking["Save booking with profile and account holder"]
    staffOpen["Staff open booking: patient name shown"]
    openChart["Staff open the booked patient's chart"]
    done(["Visit proceeds with the right chart"])
    start --> hasProfile
    hasProfile -->|"no"| addMember
    hasProfile -->|"yes"| selectProfile
    addMember --> profileCreated
    profileCreated --> selectProfile
    selectProfile --> submit
    submit --> selected
    selected -->|"no"| showError
    showError --> selectProfile
    selected -->|"yes"| saveBooking
    saveBooking --> staffOpen
    staffOpen --> openChart
    openChart --> done
```

#### 4. Solution details

**Business rules**

- Every account has an owner profile built from the account holder's own details. It cannot be removed while the account exists. *(PM decision.)*
- A dependent profile needs a full name and a date of birth. A phone number is not asked for. *(PM decision.)*
- A booking stores the profile ID of the patient and the ID of the account holder as two separate values. *(PM decision.)*
- The booking screen shows a required 'Who is this visit for?' selector that lists every profile under the login. *(Accepted feature: criterion 1.)*
- A booking cannot be submitted without a selected profile. The error 'Select who the visit is for' is shown. *(Accepted feature: criterion 7.)*
- A patient who cancels inside two hours keeps their slot released to the waitlist, and the clinic is told. *(PM decision, edited.)*
- With a profile selected, only that profile's appointments and medical records are shown, and none from other profiles under the login. *(Accepted feature: criterion 5, criterion 6.)*
- Old bookings stay under the account holder's own profile, unchanged. Notes-box text is not read or moved. *(Accepted feature: criterion 8.)*
- A new profile with the same full name and date of birth as an existing profile on the same login is refused with a message. *(PM decision.)*

**Data**

- The feature reads account.id. Source: Existing login *(PM decision.)*
- The feature writes profile.id. Source: Created by the system when a profile is added *(PM decision.)*
- The feature reads and writes profile.full_name. Source: Account holder, 'Add family member' form *(PM decision.)*
- The feature reads and writes profile.date_of_birth. Source: Account holder, 'Add family member' form *(PM decision.)*
- The feature writes profile.is_owner. Source: System, set when the account's own profile is created *(PM decision.)*
- The feature reads and writes profile.status. Source: System, set by the account holder's archive action *(PM decision.)*
- The feature writes booking.profile_id. Source: 'Who is this visit for?' selector *(PM decision.)*
- The feature reads booking.account_holder_name. Source: Existing account *(PM decision.)*
- The feature reads booking.notes. Source: Existing notes box *(PM decision.)*

**States and transitions**

- A profile is 'active' when created. It moves to 'archived' when the account holder removes it. Archived profiles are not offered in the selector. *(PM decision.)*
- A booking has no profile in draft. It becomes submitted only when a profile is selected; the profile cannot be changed by the account holder after that without a new booking. *(PM decision.)*

**Configuration**

- An admin sets the maximum number of profiles per login. Default: 10. *(PM decision.)*

**Exceptions and edge cases**

- A child's profile created from a name and date of birth with no phone number appears in the profile list within 5 seconds. *(Accepted feature: criterion 2.)*
- The staff screen shows the patient's full date of birth beside the patient name, so two children with the same name can be told apart. *(PM decision.)*
- An adult dependent's profile is created by the account holder alone, with no confirmation from the dependent, and this release adds no consent check. *(PM decision.)*
- An old booking with a patient name only in notes still opens the account holder's chart. The front-desk name check in the current procedure stays for those bookings. *(PM decision.)*
- For a couple on one shared login, existing bookings and records stay under the owner profile. They are not split automatically. *(PM decision.)*
- A dependent who turns 18 or gets a phone number stays a profile under the account holder in this release. Moving to their own login is not supported. *(PM decision.)*
- A reminder for a dependent's visit is sent to the account holder's phone and names the dependent. *(PM decision.)*

**Integrations**

- The clinic system shows the patient name field as the booked profile's name, and the account holder separately. *(Accepted feature: criterion 3.)*
- Opening the chart from a booking opens the booked patient's chart. The chart system changes nothing else. *(Accepted feature: criterion 4, out-of-scope 4.)*
- The booking passes to the clinic system the patient's name, the patient's date of birth and the account holder's name. *(PM decision.)*

**Permissions and audit**

- Only the logged-in account holder can add, edit or archive profiles under their login. Front-desk staff can read the patient name and date of birth on a booking but cannot edit profiles. *(PM decision.)*
- Each profile creation, edit and archive is logged with the account holder ID, profile ID and time. Each booking logs its profile ID. *(PM decision.)*

**Reporting**

- A report shows the number of bookings per week by profile type (owner or dependent), and the number of dependent profiles created. *(PM decision.)*
- The clinic's wrong-chart near-miss log is reviewed monthly against this feature's release date. *(PM decision.)*

**Non-functional needs**

- A newly created profile appears in the list within 5 seconds. *(Accepted feature: criterion 2.)*
- Profile data is stored with the same protection as existing account and medical record data, and a profile is only ever returned to its own login. *(PM decision.)*

#### 5. Evals

**Metric: Wrong-chart near-misses logged by the clinic**

- Baseline: Two near-misses involving allergies have been logged. [M04-T021, M04-T022, D09-P003]
- Target: 0 new near-misses from parent bookings made after release *(PM decision.)*

**Metric: Bookings made after release that carry a selected profile**

- Target: 100% *(PM decision.)*

**Metric: Wrong-record mix-ups at the visit, as a share of visits for family members**

- Baseline: Deepa says it happens maybe every third visit; this is one person's account. [M03-T009, M03-T010]

#### 6. Open items and dependencies

**Open items**

- Does a couple sharing one phone need a PIN or other lock on a profile, since either of them can switch to the other's profile on the same login? *(Open question, kept open by the PM.)*
- How will existing records mixed under a couple's shared login be split, and who does it? *(Open question, kept open by the PM.)*
- Is 10 profiles per login the right limit? *(Open question, kept open by the PM.)*
- Which channel and what wording are used for a dependent's reminder? *(Open question, kept open by the PM.)*
- How long is an archived profile and its data kept, and when is it deleted? *(Open question, kept open by the PM.)*
- What is the step 'chosen to continue booking' in criterion 7, and does it come before or after the selector? *(Open question, kept open by the PM.)*
- Set a target for the metric "Bookings where front-desk staff correct the patient name". *(Open question, kept open by the PM.)*
- Set a target for the metric "Wrong-record mix-ups at the visit, as a share of visits for family members". *(Open question, kept open by the PM.)*

**Dependencies**

- The clinic system must accept the patient name, date of birth and account holder name as separate values on a booking, and open the chart for the booked patient. *(PM decision.)*
- Every existing account must have an owner profile created from its account holder's details before release. *(PM decision.)*
