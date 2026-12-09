# Specify eval: specify_v3 on prd_v1

- Writer claude-sonnet-5-5, checker claude-opus-5-5 (`citation_checker_v3`)
- Run at: 2026-12-09T12-14-56Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2. Specs written: 10 of 10
- **Sections complete: 60 of 60 (100%)**
- Code checks passed: 50 of 50 as the writer left the specs, 50 of 50 after the demotion
- **`evidence` lines supported (checker), before the demotion: 97 of 106 read (92%)**, 0 not read, 106 written as evidence in all
- **Unlabelled proposals, before the demotion: 9** (an `evidence` line whose citations don't support it). All 9 flagged by the checker were then demoted to proposals, none dropped
- Feature lines (restate the accepted feature, need no confirmation): 154
- **Proposals per feature, after the demotion: 48.7** (487 lines)
- **Decisions per feature: 10.3** (aim 15 or fewer; the most any feature had: 13; 0 of 10 specs over the aim). Defaults: 301 lines in all. Set by code: 74 questions (open items), 9 checks (demoted lines)
- **Weight flags: 14 defaults that name a trade-off, 2 lines weighted differently between the two runs**
- **Cost: $2.0206** (writer and checker)

Only flagged lines are listed below.

## Weight flags

Defaults whose words name a trade-off (a cancel, fallback, retry, limit or permission). Each may be fine: you decide.

- run 1, `FT-5.problem_statement.opportunity.2` (matched "cancellations"): Cancellations are offered to waiting patients by the system, so no single staff member holds the list. Writer's reason: Staff no longer need to phone names from a notebook, and the list survives staff changes.
- run 1, `FT-5.solution_details.configuration.2` (matched "cap"): An admin can change the date window choices (default 7, 14, 30 days) and the cap on active entries per patient (default 3). Writer's reason: Makes the cap and windows changeable without a release.
- run 1, `FT-5.solution_details.exceptions.1` (matched "cancelled"): A cancelled slot outside a patient's date window sends that patient no alert and does not change their entry. Writer's reason: Edge case: slot outside the window.
- run 1, `FT-5.open_items.dependencies.2` (matched "cancelled"): The booking system reports a cancelled slot as soon as it happens and supports holding a slot. Writer's reason: Alerts start from cancellations.
- run 1, `FT-8.solution_details.business_rules.2` (matched "at most"): Each charge request carries a unique key built from the appointment ID and the copay, and the system creates at most one non-failed charge per key. Writer's reason: Two taps or two tabs can arrive at the same moment, so a check-then-write is not safe.
- run 2, `FT-5.solution_overview.flow` (matched "cancelled"): The flow is: A doctor's slot is cancelled -> Slot starts at least 60 minutes away?; Slot starts at least 60 minutes away? -> Find Waiting entries whose window covers the slot (yes); Slot starts at least 60 minutes away? -> Slot returns to normal booking (no, too late to book); Find Waiting entries whose window covers the slot -> Any matching entry?; Any matching entry? -> Push earliest unnotified entry; start 30-minute timer (yes); Any matching entry? -> Slot returns to normal booking (no); Push earliest unnotified entry; start 30-minute timer -> Patient books within 30 minutes?; Patient books within 30 minutes? -> Mark entry Fulfilled; stop alerts (yes); Mark entry Fulfilled; stop alerts -> Slot taken by waitlist patient; Patient books within 30 minutes? -> More matching entries left? (no, 30 minutes passed); More matching entries left? -> Push earliest unnotified entry; start 30-minute timer (yes); More matching entries left? -> Slot returns to normal booking (no) Writer's reason: Shows the one-at-a-time offer loop from criteria 3 to 6, with the lead-time check from the edge cases.
- run 2, `FT-5.solution_details.data.7` (matched "cancelled"): The feature writes offer.slot_id. Source: Booking system, from the cancelled slot Writer's reason: Says which slot was offered.
- run 2, `FT-5.solution_details.data.11` (matched "permission"): The feature reads patient.push_enabled. Source: App or device push permission Writer's reason: Shows when the patient can't be reached by push.
- run 2, `FT-5.solution_details.exceptions.1` (matched "cancelled"): A cancelled slot outside a patient's window sends that patient no alert. Writer's reason: Edge case 1: out-of-window cancellations must not alert.
- run 2, `FT-5.solution_details.integrations.2` (matched "cancelled"): The booking system tells the waitlist when a slot is cancelled or booked. The waitlist reads slot status and time from it. Writer's reason: The feature must react to cancellations and booking.
- run 2, `FT-5.open_items.dependencies.1` (matched "permission"): The app can already send push notifications and holds each patient's push permission status. Writer's reason: The feature needs a working push channel in the app.
- run 2, `FT-5.open_items.dependencies.3` (matched "cancellation"): The booking system can report free slots per doctor for the next 30 days and send cancellation events. Writer's reason: Criterion 2 needs a way to check free slots in the next 30 days.
- run 2, `FT-13.solution_details.configuration.1` (matched "limit"): No admin settings. The required field and the length limit are fixed in the product. Writer's reason: The feature needs no admin choices; fewer settings keep it simple.
- run 2, `FT-13.open_items.dependencies.1` (matched "can edit"): A patient record exists in the app and holds fields staff can edit. Writer's reason: The feature saves details on the patient record and needs one to exist.

The same line in both runs of a feature, weighted differently:

- FT-5: run 1 `solution_details.exceptions.2` default, run 2 `solution_details.business_rules.6` decision (84% alike): If two patients try to book the same freed slot, the first confirmed booking wins. The other sees 'Slot no longer available' and keeps their waitlist entry.
- FT-13: run 1 `solution_details.data.5` default, run 2 `solution_details.data.5` decision (88% alike): The feature writes insurance.updated_by. Source: The signed-in front-desk user

## Run 1

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 50 of 53; demoted 3; proposals per feature 49.0; decisions per feature 10.2 {'FT-1': 12, 'FT-4': 13, 'FT-5': 10, 'FT-8': 8, 'FT-13': 8}; questions 36, checks 3; $0.9862

Unlabelled proposals the checker flagged (each is now a `proposed` decision, with this reason as its rationale):

- `FT-1.problem_statement.challenges.3`: Both chart mix-ups that reached the clinic's complaints desk were parent bookings where the patient's name was only in a notes field. [M08-T031]. Checker: M08-T031 says only 'Both were parent bookings'; the 'chart mix-ups reaching complaints desk' topic is in M08-T030, which should be cited.
- `FT-1.problem_statement.challenges.4`: Deepa says the wrong-patient problem happens maybe every third visit, that a doctor once started to prescribe for her instead of her son, and that wrong history in front of a doctor worries her. [M03-T009, M03-T010, M03-T012]. Checker: 'Every third visit' answers 'that', defined as records pulled up wrongly in M03-T008; sentence should cite M03-T008. Other parts are supported.
- `FT-5.problem_statement.as_is.1`: The front desk keeps a notebook and rings the next name when someone cancels. [M04-T035, M04-T036]. Checker: Priya keeps a notebook and rings the next name, but no cited item says she is front desk staff.

## Run 2

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 47 of 53; demoted 6; proposals per feature 48.4; decisions per feature 10.4 {'FT-1': 11, 'FT-4': 10, 'FT-5': 13, 'FT-8': 8, 'FT-13': 10}; questions 38, checks 6; $1.0344

Unlabelled proposals the checker flagged (each is now a `proposed` decision, with this reason as its rationale):

- `FT-1.problem_statement.challenges.4`: Deepa says the mix-up happens maybe every third visit, and once the doctor started to prescribe for her instead of her son. [M03-T009, M03-T010]. Checker: M03-T009 only asks how often 'that' happens. The mix-up itself is described in uncited M03-T008, so cite M03-T008 as well.
- `FT-1.evals.metrics.2.baseline`: One parent says the wrong chart comes up maybe every third visit. [M03-T009, M03-T010]. Checker: 'That' in M03-T009 is undefined in cited items; wrong-records topic is in M03-T008, which should be cited.
- `FT-4.problem_statement.challenges.7`: Front-desk staff say patients report not getting reminders or getting them after the appointment, and that a no-show costs the clinic money. [M04-T029, M04-T030]. Checker: T029/T030 show complaints and no-show cost, but cited items don't establish Priya as front-desk staff; 'at the desk' is in uncited M04-T034.
- `FT-4.evals.metrics.5.baseline`: 18 escalations, about half 'late' and half 'wrong time'; the period is not stated. [M08-T018]. Checker: Count and split match, but the cited turn says nothing about the period, so 'period is not stated' isn't shown.
- `FT-4.open_items.dependencies.1`: Appointment times are already stored in UTC, and the new text must be built from them. [M07-T006]. Checker: T006 confirms UTC storage, but not that new text must be built from it; it only describes server-time-zone formatting bug.
- `FT-5.problem_statement.as_is.1`: The front desk keeps a notebook and, when someone cancels, rings the next name. [M04-T035, M04-T036]. Checker: Priya keeps a notebook and rings next name, but cited items don't show it's the front desk; cite M04-T034.

