# Specify eval: specify_v1 on prd_v1

- Writer claude-sonnet-5-5, checker claude-opus-5-5 (`citation_checker_v3`)
- Run at: 2026-12-09T10-51-04Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2. Specs written: 10 of 10
- **Sections complete: 60 of 60 (100%)**
- Code checks passed: 50 of 50
- **`evidence` lines supported (checker): 78 of 114 read (68%)**, 0 not read, 114 written in all
- **Unlabelled proposals: 36** (an `evidence` line whose citations don't support it)
- **Proposals per feature: 62.6** (626 `proposed` lines)
- **Cost: $1.7660** (writer and checker)

Only flagged lines are listed below.

## Run 1

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 38 of 60; proposals per feature 62.4; $0.9024

Unlabelled proposals the checker flagged:

- `FT-1.problem_statement.challenges.1`: When the mismatch is missed, the wrong chart is opened. Two near-misses involving allergies have been logged. [M04-T022, D09-P003]. Checker: The 'when the mismatch is missed' condition comes only from question M04-T021, which isn't cited. D09-P003 doesn't tie the wrong chart to a missed catch.
- `FT-1.problem_statement.challenges.3`: One parent says the mix-up happens maybe every third visit, and once a doctor started to prescribe for the parent instead of the child. [M03-T010]. Checker: 'Maybe every third visit' answers question M03-T009 ('How often does that happen?'), which isn't cited. The answer alone doesn't name the mix-up.
- `FT-1.problem_statement.challenges.5`: Separate accounts are not an option for some families: the children have no phone numbers and one mother-in-law does not use a phone. [M03-T014]. Checker: The separate-accounts topic comes from question M03-T013, which isn't cited. M03-T014 alone only says the kids and mother-in-law have no phones.
- `FT-1.problem_statement.opportunity.1`: A parent says adding her family is the one change she wants most. [M03-T040]. Checker: 'The one change' comes from question M03-T039, which should also be cited; M03-T040 alone also doesn't show the speaker is a parent.
- `FT-1.solution_details.data.1`: The feature reads and writes profile.name. Source: Entered by the account holder on the 'Add family member' screen [T-008, M03-T006]. Checker: Cited items show names typed into the notes box; nothing about a profile.name field or an 'Add family member' screen.
- `FT-1.solution_details.data.2`: The feature reads and writes profile.date_of_birth. Source: Entered by the account holder on the 'Add family member' screen [T-008]. Checker: T-008 mentions the account holder's date of birth only; nothing about a profile.date_of_birth field or an 'Add family member' screen.
- `FT-1.solution_details.data.3`: The feature reads and writes profile.phone_number. Source: Optional; left empty for dependents with no phone [M03-T014]. Checker: M03-T014 shows dependents lack phones, but nothing about an optional profile.phone_number field; this is a design choice.
- `FT-1.solution_details.data.4`: The feature writes booking.patient_profile. Source: Chosen by the account holder in the 'Who is this visit for?' selector [D09-P002, T-040]. Checker: Items show bookings record only the account holder; no 'Who is this visit for?' selector or booking.patient_profile field.
- `FT-1.solution_details.data.6`: The feature reads booking.notes. Source: Existing notes box; old bookings keep their text unchanged [D09-P002, M03-T006]. Checker: Notes box exists per D09-P002/M03-T006, but 'old bookings keep their text unchanged' is not in the evidence.
- `FT-1.evals.metrics.2.baseline`: Front-desk staff catch the mismatch about half the time. [M04-T020]. Checker: Priya says she catches it about half the time, but the item never says she is front-desk staff. The role is unsupported.
- `FT-1.evals.metrics.3.baseline`: One parent says it happens maybe every third visit. [M03-T010]. Checker: 'Maybe every third visit' only says how often something happens because of the question. Should also cite M03-T009 ('How often does that happen?').
- `FT-4.problem_statement.challenges.7`: Front-desk staff hear that patients got reminders late or not at all, see the empty chair as a no-show, and do not know why. [M04-T030, M04-T032]. Checker: Answers need their questions: cite M04-T029 (topic: reminders) and M04-T031 (why). Priya's front-desk role isn't shown either.
- `FT-4.problem_statement.opportunity.2`: A patient asked for the reminder to arrive when it says it will. [M01-T038]. Checker: M01-T038 shows Ananya asking for on-time reminders, but no cited item identifies her as a patient.
- `FT-4.solution_details.business_rules.3`: The reminder text is formatted in the appointment's time zone, never the server's time zone. [M07-T006]. Checker: M07-T006 says text is formatted with the server's time zone, not the patient's: the opposite of the sentence.
- `FT-4.solution_details.data.1`: The feature reads appointment.start_utc. Source: Appointment record; times are stored in UTC [M07-T006]. Checker: M07-T006 says times are stored in UTC; field name appointment.start_utc and Appointment record source not in evidence.
- `FT-4.solution_details.integrations.2`: Push notifications are a second reminder channel and must follow the same timing rules. [T-027]. Checker: T-027 shows a late push notification only; 'second channel' and 'must follow same timing rules' not stated.
- `FT-4.open_items.dependencies.1`: The SMS provider logs must be available to measure send times. [M07-T002]. Checker: M07-T002 shows Dev pulled the logs; no item states they must be available to measure send times.
- `FT-5.problem_statement.challenges.1`: Patients are usually too late when someone cancels. [M03-T024]. Checker: Only Deepa says she is usually too late; sentence generalises one patient's experience to patients in general.
- `FT-5.problem_statement.challenges.4`: Support got about 35 chats this month from patients asking to join a list. [M08-T034]. Checker: M08-T034 gives only '35 chats'; topic 'can I join a list' is in question M08-T033, which must also be cited.
- `FT-5.evals.metrics.1.baseline`: About 35 chats this month from patients asking to join a list. [M08-T034]. Checker: M08-T034 says only 'about 35 chats'. The topic (joining a list) comes from the question M08-T033, which should also be cited.
- `FT-5.open_items.dependencies.1`: A push notification channel in the patient app is needed, since the idea is to push the patient the moment a slot opens. [I05]. Checker: I05 is an idea to push patients when a slot opens. It does not say a push channel is needed or missing.
- `FT-8.problem_statement.as_is.2`: Patients who see a stuck spinner press Pay again. [T-022]. Checker: T-022 shows one patient pressed Pay again. That does not support the general claim that patients do this.

## Run 2

- Sections complete 30 of 30; code checks 25 of 25; evidence lines supported 40 of 54; proposals per feature 62.8; $0.8636

Unlabelled proposals the checker flagged:

- `FT-1.problem_statement.challenges.3`: Both chart mix-ups that reached the clinic's complaints desk were parent bookings where the patient's name was only in a notes field. [M08-T031]. Checker: M08-T031 says only 'Both were' parent bookings with name in notes; nothing shows chart mix-ups or a complaints desk.
- `FT-1.problem_statement.challenges.4`: One parent says the wrong chart is opened maybe every third visit, and once the doctor started to prescribe for her instead of her child. [M03-T010]. Checker: The answer gives no topic, and question M03-T009 ('How often does that happen?') doesn't name the wrong chart; it's uncited anyway.
- `FT-1.problem_statement.challenges.7`: Separate accounts are not a workaround: the children have no phone numbers and the mother-in-law does not use a phone. [M03-T014]. Checker: M03-T014 says the kids lack phones and the mother-in-law doesn't use one. The 'separate accounts' topic comes from question M03-T013, which should be cited.
- `FT-1.solution_details.data.1`: The feature reads and writes profile.full_name. Source: Entered by the account holder on 'Add family member'; the account holder's own name comes from the existing account [T-008, D09-P005]. Checker: No cited item mentions an 'Add family member' screen or says the holder's name comes from the existing account. T-008 only says names go in notes.
- `FT-1.solution_details.data.2`: The feature reads and writes profile.date_of_birth. Source: Entered by the account holder on 'Add family member'; the account holder's own date of birth comes from the existing account [T-008, M03-T006]. Checker: M03-T006 and T-008 show bookings use the holder's DOB. Nothing cited mentions an 'Add family member' screen or entering dependents' DOBs.
- `FT-1.solution_details.data.7`: The feature reads booking.notes. Source: Free-text notes box; old bookings hold the patient's name here and it is not migrated [D09-P002, M08-T031]. Checker: D09-P002 and M08-T031 show patient names held in the notes field. Nothing cited says the notes are not migrated.
- `FT-4.problem_statement.challenges.7`: Front-desk staff hear that patients got reminders late or not at all, count the no-shows as lost money, and cannot see why. [M04-T030, M04-T032]. Checker: Topic 'reminders' and 'why' come from M04-T029 and M04-T031, which aren't cited; Priya's front-desk role is also not shown.
- `FT-4.solution_details.data.1`: The feature reads appointment.start_utc. Source: Appointment record; stored in UTC [M07-T006]. Checker: M07-T006 says times are stored in UTC, but the field name appointment.start_utc appears nowhere in it.
- `FT-4.solution_details.non_functional.1`: The current batch can take two hours to clear on busy mornings, so the new sending must handle a busy-morning load without that tail. [M07-T004]. Checker: M07-T004 supports the two-hour tail; the 'new sending must handle' requirement isn't in the evidence, and this is a fact sentence.
- `FT-5.problem_statement.challenges.4`: Support got about 35 chats this month from patients asking to join a list. [M08-T034]. Checker: M08-T034 gives only '35 chats'. The waitlist topic comes from question M08-T033, which should be cited too.
- `FT-5.solution_details.data.3`: The feature reads and writes waitlist_entry.window (start and end date). Source: Date window the patient selects when joining [M01-T028, T-011]. Checker: Neither item mentions a waitlist_entry.window field. They show only a patient wanting cancellations within a time frame.
- `FT-5.evals.metrics.1.baseline`: About 35 chats this month asked to join a list. [M08-T034]. Checker: The answer alone doesn't say what the chats were about. The question M08-T033 ('can I join a list') should be cited too.
- `FT-8.problem_statement.challenges.2`: A patient's bank tells them to talk to the merchant, so the patient has no clear place to get a refund. [T-037]. Checker: T-037 shows the bank said to talk to the merchant; it doesn't say the patient has no clear place to get a refund.
- `FT-8.problem_statement.challenges.4`: Patients ask when the refund will arrive and get no answer. [T-037]. Checker: T-037 is one patient asking when the refund will come; nothing shows they got no answer, or that other patients asked.

