# Flagged items: vision check design_v1

Only items the model could NOT see are listed. Write your ruling after each: **right** (really missing from the screen) or **wrong** (it is there, or the design doesn't ask for it in this state). The picture is saved next to each flag.

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `empty`: component `Selection error` not seen

- Model's reason: Only a plain 'No selection problems.' strip is shown. There is no error message and no dismiss action.
- State, as designed: A new booking with a required 'Who is this visit for?' selector listing all profiles under the login, none picked.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_empty__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `loading`: component `Selection error` not seen

- Model's reason: Only a plain 'No selection problems.' strip is shown. There is no error message and no dismiss action.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-2 Family profiles, state `loading`: component `Profile list` not seen (the state's description explains it)

- Model's reason: 'Profile list' heading is shown but only two grey placeholder bars, no names or dates of birth; loading replaces rows.
- State, as designed: The profile list is loading, or the new profile is being saved.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-2_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `success`: component `Selection error` not seen (the state's description explains it)

- Model's reason: Only a neutral 'No selection problems.' bar is shown; no error message and no dismiss action. Success state explains why no error shows.
- State, as designed: The booking is confirmed and names the chosen profile, with the account holder shown separately.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_success__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `empty`: component `Free slots` not seen (the state's description explains it)

- Model's reason: A "Free slots" card is present but only says "No slots."; no slot date/time rows, which is expected since the doctor has no free slots.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_empty__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_empty__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `loading`: component `Free slots` not seen (the state's description explains it)

- Model's reason: 'Free slots' heading has only grey placeholder bars, no slot dates or times; loading state replaces rows.
- State, as designed: The doctor's details and slots are loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `success`: component `Fully booked` not seen (the state's description explains it)

- Model's reason: A dashed, faded placeholder reads 'Shown when empty: Dr. Rao has no free slots...', but it is a dimmed annotation, not the live empty state. The success state has free slots, so it is not shown.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `success`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: A faded 'Join waitlist' button sits in the dashed 'shown when empty' preview box. The note says it is hidden while free slots exist, so it is not a live button.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `loading`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: Only the 'Waitlist entries' heading, column headers and grey placeholder bars show. No doctor names, statuses or windows, and no leave or open actions. Loading explains this.
- State, as designed: The entries are loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `loading`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: The dashed box reads 'Shown when empty: You are on no waitlists yet.' with a find-a-doctor button. It is only an annotation, not a real empty state, and the loading state hides the real one.
- State, as designed: The entries are loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `error`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: Only the heading and column headers (Doctor, Status, Window, Actions) appear. There are no entry rows. The error state says the waitlist could not load.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_error__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_error__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `fulfilled`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: Only a dashed placeholder 'Shown when empty: You are on no waitlists yet.' with a find-a-doctor button appears, which is a design annotation. The list has an entry, so the empty state is not really displayed.
- State, as designed: After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_fulfilled__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_fulfilled__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `success`: component `Pay` not seen (the state's description explains it)

- Model's reason: No Pay button in the picture; text says 'No Pay button: already paid.'
- State, as designed: The payment shows as paid with the amount and appointment.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_success__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `already paid`: component `Pay` not seen (the state's description explains it)

- Model's reason: No Pay button; text says 'No Pay button: already paid.', matching the state.
- State, as designed: After returning from the bank with a recorded payment, the page shows paid and has no Pay button.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_already-paid__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `empty`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: Only a "Waiting patients" heading with column headers Patient/Joined/Window is shown; no patient rows exist, as nobody is waiting.
- State, as designed: No one is waiting for this doctor.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_empty__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `loading`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: Only a dashed, faded note "Shown when empty: Nobody is waiting for this doctor." is shown. It is a hint and not an active empty state, which is expected while loading.
- State, as designed: The waitlist is loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `loading`: component `No delays` not seen (the state's description explains it)

- Model's reason: Only a dashed faded note 'Shown when empty: No reminders are delayed.' appears as a spec annotation, not an active empty state; loading state replaces it.
- State, as designed: The report is loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `success`: component `No delays` not seen (the state's description explains it)

- Model's reason: Only a dashed placeholder reading 'Shown when empty: No reminders are delayed.' is shown, an annotation, not an active empty state; the list has rows in success.
- State, as designed: Reminders unsent 30 minutes after their scheduled time are listed as delayed.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_success__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `loading`: component `Selection error` not seen

- Model's reason: A 'Selection error (banner)' card is there, but it says 'No selection error.' It has no error message and no dismiss action.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `empty`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: In Picture 1 the 'APPOINTMENT LIST' box is empty, with no rows. Rows with Dr. Rao and Dr. Iyer appear only in Picture 2, which is the success view. The empty state explains the missing rows in Picture 1.
- State, as designed: The chosen profile has no appointments yet. An empty state offers to book a visit.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_empty__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_empty__1.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_empty__2.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-2 Family profiles, state `loading`: component `Profile list` not seen (the state's description explains it)

- Model's reason: The 'PROFILE LIST' card shows only two grey placeholder bars and no profile names or dates of birth, because it is loading.
- State, as designed: The profile list is loading, or the new profile is being saved.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-2_loading__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `empty`: component `Selection error` not seen (the state's description explains it)

- Model's reason: The banner section is present but reads 'No selection error.' It has no error message or dismiss action, which fits the empty state where nothing has been picked or submitted.
- State, as designed: A new booking with a required 'Who is this visit for?' selector listing all profiles under the login, none picked.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_empty__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `empty`: component `Free slots` not seen (the state's description explains it)

- Model's reason: A 'FREE SLOTS (list)' card is there but it only says 'No free slots listed.' There are no slot rows with dates and times, which fits the empty state.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_empty__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_empty__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `loading`: component `Free slots` not seen (the state's description explains it)

- Model's reason: FREE SLOTS card shows only grey placeholder bars, no slot dates/times; loading explains it.
- State, as designed: The doctor's details and slots are loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `success`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: The JOIN WAITLIST (button) panel says 'Not shown: this doctor has free slots.' A faded Join waitlist button appears inside the Fully booked placeholder, but it is not an active button. The state explains why it is absent.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_success__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_success__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `empty`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: A "WAITLIST ENTRIES (list)" card is there, but it only says "No entries." There are no rows, doctor names, statuses, date windows or leave/open actions. The empty state explains why.
- State, as designed: The patient is on no waitlists. An empty state says so and points to finding a doctor.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_empty__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_empty__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `loading`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: The 'WAITLIST ENTRIES (list)' card shows only two grey placeholder bars, with no doctor names, statuses or date windows. The loading state explains this.
- State, as designed: The entries are loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_loading__0.jpg`, `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_loading__1.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `already paid`: component `Pay` not seen (the state's description explains it)

- Model's reason: No Pay button; the 'PAY (button)' section only says 'No Pay button: this appointment is already paid.'
- State, as designed: After returning from the bank with a recorded payment, the page shows paid and has no Pay button.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_already-paid__0.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `loading`: component `Booking facts` not seen (the state's description explains it)

- Model's reason: The 'BOOKING FACTS (card)' card is there, but it holds only grey placeholder bars. I can't see patient name, date of birth, account holder, doctor or slot, or an open chart action. The loading state explains this.
- State, as designed: The booking is loading.
- Pictures: `evals/results/2026-12-08T14-35-05Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_loading__0.jpg`

Ruling: 

