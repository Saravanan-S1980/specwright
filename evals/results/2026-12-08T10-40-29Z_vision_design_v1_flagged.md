# Flagged items: vision check design_v1

Only items the model could NOT see are listed. Write your ruling after each: **right** (really missing from the screen) or **wrong** (it is there, or the design doesn't ask for it in this state). The picture is saved next to each flag.

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `empty`: component `Records list` not seen

- Model's reason: No records list is visible; Records tab is not selected and no record titles or dates appear.
- State, as designed: The chosen profile has no appointments yet. An empty state offers to book a visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `loading`: component `Records list` not seen

- Model's reason: No records list is visible. The Records tab isn't selected, and the state description doesn't mention it.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `loading`: component `No appointments` not seen

- Model's reason: No empty-state message is shown, only loading placeholders.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `error`: component `Records list` not seen

- Model's reason: No records rows shown; Appointments tab is active and no record titles or dates appear.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `success`: component `Records list` not seen

- Model's reason: No record titles or dates are shown; the Appointments tab is active.
- State, as designed: Only the chosen profile's appointments are listed, each with weekday, date and time with its zone label. A parent with only their own profile sees their old bookings unchanged.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-2 Family profiles, state `error`: state `error` not seen

- Model's reason: The red banner reads 'The profile could not be saved. Your details are kept below.' But the Name field is empty and the date field is blank (mm/dd/yyyy), so the form does not keep what was typed.
- State, as designed: A banner says the profile could not be saved. The form keeps what was typed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-2_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `empty`: component `Selection error` not seen

- Model's reason: No error banner or dismiss control is visible. Only a neutral info box says 'Pick a profile to continue.'
- State, as designed: A new booking with a required 'Who is this visit for?' selector listing all profiles under the login, none picked.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `loading`: component `Selection error` not seen

- Model's reason: No error banner or dismiss control is visible. Only grey placeholder bars, which are not an error message.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `error`: component `Free slots` not seen

- Model's reason: No list of slot dates/times visible; only a 'Flows' box with flow descriptions.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `error`: component `Fully booked` not seen

- Model's reason: No empty-state sentence about no free slots in 30 days is shown.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `error`: component `Join waitlist` not seen

- Model's reason: No Join waitlist button; 'Taps Join waitlist' is only a flow text chip.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `error`: component `Waitlist window` not seen

- Model's reason: No modal with date window choice or confirm/cancel buttons is visible.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `success`: component `Waitlist window` not seen

- Model's reason: No modal with a date window choice, confirm or cancel is shown.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `loading`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or confirm/cancel dialog is on screen; 'Confirms leaving' only appears as a flow label.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `error`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or dialog with a leave question, confirm or cancel buttons. 'Confirms leaving' is only a flow chip.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `error`: component `No waitlists` not seen

- Model's reason: No empty-state message and no find-a-doctor button; only the flow description chips.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `success`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or dialog is open; no leaving question or 'alerts will stop' text is shown.
- State, as designed: Each entry shows the doctor, the status 'Waiting' and the date window, such as 14 days.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `fulfilled`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or dialog is on screen; 'Confirms leaving' appears only as a flow text chip.
- State, as designed: After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_fulfilled.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `loading`: component `Payment status` not seen

- Model's reason: No coloured banner with pending/paid/failed message or dismiss control; only grey placeholder bars and 'Processing payment...' text in a plain box.
- State, as designed: After Pay is tapped a spinner shows and the Pay button is disabled, even after 10 seconds.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `loading`: state `loading` not seen

- Model's reason: Pay is disabled and 'Processing payment...' with grey placeholders is shown, but there is no visible spinner, which the description requires.
- State, as designed: After Pay is tapped a spinner shows and the Pay button is disabled, even after 10 seconds.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `success`: component `Pay` not seen

- Model's reason: No Pay button on the screen. 'Taps Pay once' appears only as text in a Flows list, not as a button.
- State, as designed: The payment shows as paid with the amount and appointment.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `error`: component `Booking facts` not seen

- Model's reason: No card with patient name, date of birth, account holder, doctor or slot; only a 'Flows' card with flow labels.
- State, as designed: A banner says the booking or chart could not be opened.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `error`: component `Open chart` not seen

- Model's reason: No actual Open chart button; 'Taps Open chart' appears only as flow text chips in the Flows card.
- State, as designed: A banner says the booking or chart could not be opened.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `chart opened`: component `Booking facts` not seen

- Model's reason: No card with patient name, DOB, account holder, doctor, slot fields or an open chart action; only a chart info box and a Flows list.
- State, as designed: The chart opened from the booking is the booked patient's, not the account holder's.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_chart-opened.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `chart opened`: component `Open chart` not seen

- Model's reason: No Open chart button; 'Taps Open chart' appears only as flow label text in the Flows box, not an actionable button.
- State, as designed: The chart opened from the booking is the booked patient's, not the account holder's.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_chart-opened.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `empty`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows; the empty state says Asha has no appointments yet.
- State, as designed: The chosen profile has no appointments yet. An empty state offers to book a visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `loading`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: Only grey placeholder bars are shown, with no real rows. The loading state explains this.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `error`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows; error banner says appointments could not load.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `error`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message; the error banner is shown instead.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `success`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message is shown; the list has rows, as the success state expects.
- State, as designed: Only the chosen profile's appointments are listed, each with weekday, date and time with its zone label. A parent with only their own profile sees their old bookings unchanged.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `records view`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows are visible; the Records view is shown instead of appointments.
- State, as designed: The Records tab shows only the chosen profile's records. Other profiles' records do not appear.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_records-view.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-1 My appointments, state `records view`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message is visible; the records view is displayed instead.
- State, as designed: The Records tab shows only the chosen profile's records. Other profiles' records do not appear.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-1_records-view.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-3 Book a visit, state `success`: component `Selection error` not seen (the state's description explains it)

- Model's reason: No error banner; only a green confirmation banner is shown, which fits success state.
- State, as designed: The booking is confirmed and names the chosen profile, with the account holder shown separately.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-3_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `empty`: component `Free slots` not seen (the state's description explains it)

- Model's reason: No slot rows with dates/times; the doctor has no free slots in the empty state.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `empty`: component `Waitlist window` not seen (the state's description explains it)

- Model's reason: No modal or date window choice on screen; the form is untouched in this state.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `loading`: component `Free slots` not seen (the state's description explains it)

- Model's reason: No slot rows with dates/times; only grey placeholder bars, as the loading state says slots are loading.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `loading`: component `Fully booked` not seen (the state's description explains it)

- Model's reason: No 'no free slots in 30 days' sentence or join waitlist action visible; loading state explains it.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `loading`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: No Join waitlist button; 'Taps Join waitlist' appears only as a flow label text chip.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `loading`: component `Waitlist window` not seen (the state's description explains it)

- Model's reason: No modal with date window choice, confirm or cancel is shown; only flow text mentions it.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `success`: component `Fully booked` not seen (the state's description explains it)

- Model's reason: No 'no free slots in next 30 days' message; the success state has free slots so it is not shown.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-4 Doctor page, state `success`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: No Join waitlist button on screen; the state says it does not appear. Only a 'Taps Join waitlist' flow chip is present, which is not a button.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `empty`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: No rows with doctor name, status or date window; the patient is on no waitlists in the empty state.
- State, as designed: The patient is on no waitlists. An empty state says so and points to finding a doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `empty`: component `Leave waitlist confirm` not seen (the state's description explains it)

- Model's reason: No modal or dialog is shown; with no entries there is nothing to leave.
- State, as designed: The patient is on no waitlists. An empty state says so and points to finding a doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `loading`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: Only grey placeholder bars are shown; no doctor names, statuses or date windows. The loading state explains this.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `loading`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty-state message or 'find a doctor' button; the list is still loading, not empty.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `error`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: No rows with doctor name, status or date window; only a 'Flows' box of text chips. The error state means the list did not load.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `success`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty message or 'find a doctor' action; the list has an entry in the success state, so the empty state is not expected.
- State, as designed: Each entry shows the doctor, the status 'Waiting' and the date window, such as 14 days.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-5 My waitlist, state `fulfilled`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty-state message or 'find a doctor' button; the list has an entry, so it is not empty in this state.
- State, as designed: After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-5_fulfilled.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-6 Pay for appointment, state `already paid`: component `Pay` not seen (the state's description explains it)

- Model's reason: No Pay button anywhere on the page, which the already paid state says is expected.
- State, as designed: After returning from the bank with a recorded payment, the page shows paid and has no Pay button.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-6_already-paid.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `empty`: component `Booking facts` not seen (the state's description explains it)

- Model's reason: No patient name, DOB, account holder, doctor or slot fields shown; only a 'No booking is open' placeholder card. Empty state explains the absence.
- State, as designed: No booking is open yet. A search or pick prompt is shown.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `empty`: component `Open chart` not seen (the state's description explains it)

- Model's reason: No 'Open chart' button on the page; 'Taps Open chart' appears only as a flow label chip, and the only button is 'Pick booking for Arjun Nair'.
- State, as designed: No booking is open yet. A search or pick prompt is shown.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `loading`: component `Booking facts` not seen (the state's description explains it)

- Model's reason: Only grey placeholder bars in a card; no patient name, DOB, account holder, doctor, slot or open chart action shown, as the booking is loading.
- State, as designed: The booking is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-7 Booking detail (staff), state `loading`: component `Open chart` not seen (the state's description explains it)

- Model's reason: No Open chart button on the page; 'Taps Open chart' appears only as a flow label in the Flows list, not a button.
- State, as designed: The booking is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-7_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-8 Patient insurance, state `empty`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: No card with policy number/group or edit action; only a 'No insurance saved for Asha.' message box, and the state says no saved insurance.
- State, as designed: The patient has no saved insurance. The insurance form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-8_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-8 Patient insurance, state `loading`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: Only grey placeholder bars in a card; no policy number, group values or edit action shown. Loading state explains the placeholder.
- State, as designed: The record is loading or the insurance details are being saved.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-8_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-8 Patient insurance, state `error`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: No card showing saved policy number/group with an Edit action; nothing is saved per the error state.
- State, as designed: An error message names the policy number field and nothing is saved.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-8_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `empty`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No patient rows, names, or join dates are shown. The empty state means no one is waiting.
- State, as designed: No one is waiting for this doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `loading`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No rows with patient name, join date or date window; only grey placeholder bars are shown while loading.
- State, as designed: The waitlist is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `loading`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No sentence saying no one is waiting; the screen shows loading placeholders.
- State, as designed: The waitlist is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `error`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No rows with patient names, join times or date windows; only the error banner is shown, since the list failed to load.
- State, as designed: A banner says the waitlist could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `error`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No sentence saying no one is waiting; the error banner is shown instead.
- State, as designed: A banner says the waitlist could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-10 Doctor waitlist (staff), state `success`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No 'no one is waiting' sentence is shown; patients are listed, which fits the success state.
- State, as designed: All waiting patient names are listed in join order, each with the join date and time.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-10_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `empty`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: The screenshot shows no rows with patient name, appointment time, send time or 'Delayed' status. Only a section heading 'Delayed reminders' and the empty message appear. The empty state explains why.
- State, as designed: No reminders are delayed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `loading`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: No rows with patient name, times or 'Delayed' status; only grey placeholder bars are shown while loading.
- State, as designed: The report is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `loading`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; the screen is loading, not empty.
- State, as designed: The report is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `error`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: No list rows (patient name, times, 'Delayed' status) appear; only the error banner is shown, since the report failed to load.
- State, as designed: A banner says the report could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `error`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; the error state shows a load failure banner instead.
- State, as designed: A banner says the report could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run1/design-v1: SC-11 Delayed reminders report, state `success`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; the list has rows in the success state, so the empty state is absent.
- State, as designed: Reminders unsent 30 minutes after their scheduled time are listed as delayed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run1/SC-11_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `empty`: component `Records list` not seen

- Model's reason: Appointments tab is active; no record titles or dates are shown anywhere.
- State, as designed: The chosen profile has no appointments yet. An empty state offers to book a visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `loading`: component `Records list` not seen

- Model's reason: No records rows with titles or dates are visible; Records tab is not active.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `error`: component `Records list` not seen

- Model's reason: No records rows visible; Appointments tab is active and only the error banner is shown.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `success`: component `Records list` not seen

- Model's reason: No record titles or dates are shown; the Appointments tab is active and only appointments are listed.
- State, as designed: Only the chosen profile's appointments are listed, each with weekday, date and time with its zone label. A parent with only their own profile sees their old bookings unchanged.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-2 Family profiles, state `error`: component `Profile list` not seen

- Model's reason: No list rows with profile names or dates of birth appear; only the banner, form and flows box. The state description does not explain its absence.
- State, as designed: A banner says the profile could not be saved. The form keeps what was typed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-2_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `empty`: component `Selection error` not seen

- Model's reason: No error banner appears anywhere; the empty state description doesn't mention one being absent.
- State, as designed: A new booking with a required 'Who is this visit for?' selector listing all profiles under the login, none picked.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `success`: component `Booking form` not seen

- Model's reason: No doctor or slot fields and no submit/cancel buttons; only a flows list of chips is shown.
- State, as designed: The booking is confirmed and names the chosen profile, with the account holder shown separately.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `success`: component `Who is this visit for?` not seen

- Model's reason: No label, profile picker or required marker visible; the text 'Who is this visit for' appears only inside a flow chip.
- State, as designed: The booking is confirmed and names the chosen profile, with the account holder shown separately.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `error`: component `Free slots` not seen

- Model's reason: No list of slot dates/times visible; only a Flows box with flow-description buttons.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `error`: component `Fully booked` not seen

- Model's reason: No sentence about no free slots in next 30 days or empty state shown.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `error`: component `Join waitlist` not seen

- Model's reason: No Join waitlist button; 'Taps Join waitlist' is only a flow label in the Flows box.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `error`: component `Waitlist window` not seen

- Model's reason: No modal with date window choice, confirm or cancel visible.
- State, as designed: A banner says the page or the waitlist request failed, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `success`: component `Waitlist window` not seen

- Model's reason: No modal with date window choice is shown; 'next 14 days' appears only in a flow label.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `empty`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or dialog is shown; there is no leave question or confirm/cancel buttons.
- State, as designed: The patient is on no waitlists. An empty state says so and points to finding a doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `loading`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or dialog about leaving a waitlist is shown.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `loading`: component `No waitlists` not seen

- Model's reason: No empty-state message or 'find a doctor' action is visible. The loading state does not explain why it is absent.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `error`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or confirmation dialog is shown; 'Confirms leaving' is only a flow button label.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `success`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or confirmation dialog is open; only the 'Confirms leaving' flow chip text appears.
- State, as designed: Each entry shows the doctor, the status 'Waiting' and the date window, such as 14 days.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `fulfilled`: component `Leave waitlist confirm` not seen

- Model's reason: No modal or confirmation dialog is on screen; 'Confirms leaving' appears only as a flow label.
- State, as designed: After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_fulfilled.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `loading`: component `Payment status` not seen

- Model's reason: No coloured banner showing pending/paid/failed and no dismiss action; only a 'Processing payment...' text with grey placeholder bars inside a card.
- State, as designed: After Pay is tapped a spinner shows and the Pay button is disabled, even after 10 seconds.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `loading`: state `loading` not seen

- Model's reason: The Pay button is disabled and 'Processing payment...' with grey placeholder bars appears, but no spinner is visible anywhere, which the description requires.
- State, as designed: After Pay is tapped a spinner shows and the Pay button is disabled, even after 10 seconds.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `success`: component `Pay` not seen

- Model's reason: No Pay button anywhere; only the Back and Messages buttons and the flow chips (non-button labels like 'Taps Pay once') are visible.
- State, as designed: The payment shows as paid with the amount and appointment.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `error`: component `Booking facts` not seen

- Model's reason: No card showing patient name, date of birth, account holder, doctor or slot; only an error banner card and a Flows box.
- State, as designed: A banner says the booking or chart could not be opened.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `error`: component `Open chart` not seen

- Model's reason: No Open chart button on screen; 'Taps Open chart' is only a flow chip in the Flows box, not the actual button.
- State, as designed: A banner says the booking or chart could not be opened.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `chart opened`: component `Booking facts` not seen

- Model's reason: Only a card reading 'Chart: Arjun Nair (not Deepa Nair).' is shown; no date of birth, doctor, slot, or account holder fields, and no open chart action in the card.
- State, as designed: The chart opened from the booking is the booked patient's, not the account holder's.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_chart-opened.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `chart opened`: component `Open chart` not seen

- Model's reason: No Open chart button is visible; 'Taps Open chart' appears only as a flow label chip in the Flows panel, not a real button.
- State, as designed: The chart opened from the booking is the booked patient's, not the account holder's.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_chart-opened.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `error`: component `Billing form` not seen

- Model's reason: No form with visit charges, insurance fields, or submit/cancel buttons; only an error banner and a 'Flows' box of text chips.
- State, as designed: A banner says billing could not be completed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `error`: component `Policy number` not seen

- Model's reason: No Policy number label or input field; the text only appears in a flow description chip.
- State, as designed: A banner says billing could not be completed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `error`: component `Group` not seen

- Model's reason: No Group label or input field visible; 'group' appears only inside a flow description chip.
- State, as designed: A banner says billing could not be completed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `success`: component `Billing form` not seen

- Model's reason: No visit charges, insurance fields, or submit/cancel buttons visible; only a success banner and a Flows box.
- State, as designed: Billing is complete for the visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `success`: component `Policy number` not seen

- Model's reason: No Policy number label or input field; the text appears only inside a flow description.
- State, as designed: Billing is complete for the visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `success`: component `Group` not seen

- Model's reason: No Group field with label or input; the word only appears in a flow description.
- State, as designed: Billing is complete for the visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `empty`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows; only 'Asha has no appointments yet.' since the profile has none.
- State, as designed: The chosen profile has no appointments yet. An empty state offers to book a visit.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `loading`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: Only a 'Loading appointments...' card with grey placeholder bars; no appointment rows, as the loading state describes.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `loading`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message is shown; the list is loading instead.
- State, as designed: The profile switcher is shown and the appointment list is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `error`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows; only the error banner appears, since appointments could not load.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `error`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message; the error banner replaces it.
- State, as designed: A banner says appointments could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `success`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message is shown; appointments are listed, as the success state expects.
- State, as designed: Only the chosen profile's appointments are listed, each with weekday, date and time with its zone label. A parent with only their own profile sees their old bookings unchanged.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `records view`: component `Appointment list` not seen (the state's description explains it)

- Model's reason: No appointment rows with doctor, date, time or payment status; the Records tab content is shown instead.
- State, as designed: The Records tab shows only the chosen profile's records. Other profiles' records do not appear.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_records-view.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-1 My appointments, state `records view`: component `No appointments` not seen (the state's description explains it)

- Model's reason: No empty-state message; records are listed in the records view.
- State, as designed: The Records tab shows only the chosen profile's records. Other profiles' records do not appear.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-1_records-view.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-2 Family profiles, state `loading`: component `Profile list` not seen (the state's description explains it)

- Model's reason: No profile rows with names or dates of birth; a 'Saving profile...' card with grey placeholder bars replaces it while loading.
- State, as designed: The profile list is loading, or the new profile is being saved.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-2_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `loading`: component `Booking form` not seen (the state's description explains it)

- Model's reason: No doctor, slot, or profile fields, nor submit/cancel buttons; only a loading card with grey placeholder bars.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `loading`: component `Who is this visit for?` not seen (the state's description explains it)

- Model's reason: No label or profile picker visible; only skeleton bars and 'Loading profiles and slots...'.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `loading`: component `Selection error` not seen (the state's description explains it)

- Model's reason: No error banner or dismiss control is visible; the loading state doesn't show errors.
- State, as designed: Profiles and slots are loading, or the booking is being submitted.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-3 Book a visit, state `success`: component `Selection error` not seen (the state's description explains it)

- Model's reason: No error banner; a green success banner with Dismiss is shown instead, which fits the success state.
- State, as designed: The booking is confirmed and names the chosen profile, with the account holder shown separately.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-3_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `empty`: component `Free slots` not seen (the state's description explains it)

- Model's reason: No slot rows with dates/times are shown; the doctor has no free slots in the empty state.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `empty`: component `Waitlist window` not seen (the state's description explains it)

- Model's reason: No modal or date window choice is open; the form is untouched in the empty state.
- State, as designed: The doctor has no free slots in the next 30 days. A Join waitlist button is shown. The date window form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `loading`: component `Free slots` not seen (the state's description explains it)

- Model's reason: No slot rows; only grey skeleton placeholders under 'Loading doctor...' while loading.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `loading`: component `Fully booked` not seen (the state's description explains it)

- Model's reason: No 'no free slots in next 30 days' message or empty state; the slots are still loading.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `loading`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: No Join waitlist button on screen; 'Taps Join waitlist' appears only as a flow chip.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `loading`: component `Waitlist window` not seen (the state's description explains it)

- Model's reason: No modal with date window choice, confirm or cancel is shown; the doctor and slots are still loading.
- State, as designed: The doctor's details and slots are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `success`: component `Fully booked` not seen (the state's description explains it)

- Model's reason: No fully booked message; the doctor has free slots, so it is not shown.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-4 Doctor page, state `success`: component `Join waitlist` not seen (the state's description explains it)

- Model's reason: No Join waitlist button on the page; only appears in the Flows text list. The state says it is hidden.
- State, as designed: The doctor has at least one free slot in the next 30 days, so the slot list shows and no Join waitlist button appears.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-4_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `empty`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: No rows with doctor name, status or date window; the patient is on no waitlists in the empty state.
- State, as designed: The patient is on no waitlists. An empty state says so and points to finding a doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `loading`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: Only a 'Loading entries...' card with grey placeholder bars; no doctor names, statuses or date windows. The loading state explains this.
- State, as designed: The entries are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `error`: component `Waitlist entries` not seen (the state's description explains it)

- Model's reason: No list rows with doctor name, status or date window; only the error banner and flow buttons. The load/removal error explains the absence.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `error`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty-state message or 'find a doctor' button is shown. The error state shows a banner instead.
- State, as designed: A banner says the waitlist could not load or the entry could not be removed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `success`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty-state message or 'Find a doctor' button is shown; the list has an entry, as the success state describes.
- State, as designed: Each entry shows the doctor, the status 'Waiting' and the date window, such as 14 days.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-5 My waitlist, state `fulfilled`: component `No waitlists` not seen (the state's description explains it)

- Model's reason: No empty-state message or 'find a doctor' button; the list has an entry, so the empty state is not expected here.
- State, as designed: After the patient books the offered slot within 30 minutes, the entry shows 'Fulfilled' and gets no more alerts.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-5_fulfilled.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `empty`: component `Payment status` not seen (the state's description explains it)

- Model's reason: No coloured banner or dismiss control; only plain text 'Nothing paid or pending.' in a card, which fits the empty state where nothing is paid or pending.
- State, as designed: Nothing paid or pending for this appointment. The copay amount and an enabled Pay button are shown.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-6 Pay for appointment, state `already paid`: component `Pay` not seen (the state's description explains it)

- Model's reason: No Pay button anywhere on the page; the state says paid pages have no Pay button.
- State, as designed: After returning from the bank with a recorded payment, the page shows paid and has no Pay button.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-6_already-paid.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `empty`: component `Booking facts` not seen (the state's description explains it)

- Model's reason: No patient name, DOB, account holder, doctor or slot shown; only a 'Search or pick a booking to open it.' card. Empty state: no booking open.
- State, as designed: No booking is open yet. A search or pick prompt is shown.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `empty`: component `Open chart` not seen (the state's description explains it)

- Model's reason: No 'Open chart' button on the page; 'Taps Open chart' appears only as a flow chip in the Flows panel. Empty state: no booking open.
- State, as designed: No booking is open yet. A search or pick prompt is shown.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `loading`: component `Booking facts` not seen (the state's description explains it)

- Model's reason: Only a card with 'Loading booking...' and grey placeholder bars; no patient name, DOB, account holder, doctor, slot or open chart action. Loading explains it.
- State, as designed: The booking is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-7 Booking detail (staff), state `loading`: component `Open chart` not seen (the state's description explains it)

- Model's reason: No Open chart button on screen; only a 'Taps Open chart' flow chip in the Flows panel, which is not the button. Loading explains absence.
- State, as designed: The booking is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-7_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-8 Patient insurance, state `empty`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: Only a 'No insurance saved.' card is shown; no policy number, group or edit action, consistent with no saved insurance.
- State, as designed: The patient has no saved insurance. The insurance form is untouched.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-8_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-8 Patient insurance, state `loading`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: Card shows 'Saving insurance...' with grey placeholder bars; no policy number, group or edit button. Loading state explains replacement.
- State, as designed: The record is loading or the insurance details are being saved.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-8_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-8 Patient insurance, state `error`: component `Saved insurance` not seen (the state's description explains it)

- Model's reason: No card showing saved policy number/group with an Edit action; nothing is saved in the error state.
- State, as designed: An error message names the policy number field and nothing is saved.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-8_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `loading`: component `Billing form` not seen (the state's description explains it)

- Model's reason: Only a 'Loading billing...' card with grey placeholder bars; no charges, insurance fields, submit or cancel buttons.
- State, as designed: Billing details and saved insurance are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `loading`: component `Policy number` not seen (the state's description explains it)

- Model's reason: No labelled Policy number field; only placeholder bars while loading.
- State, as designed: Billing details and saved insurance are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-9 Billing, state `loading`: component `Group` not seen (the state's description explains it)

- Model's reason: No labelled Group field visible; only skeleton bars while loading.
- State, as designed: Billing details and saved insurance are loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-9_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `empty`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No list rows (patient name, join time, date window) are shown; the empty state explains there is no one waiting.
- State, as designed: No one is waiting for this doctor.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `loading`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No patient rows with names, join times or date windows; only grey placeholder bars and 'Loading waitlist...' text, as expected while loading.
- State, as designed: The waitlist is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `loading`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No sentence saying nobody is waiting; the screen is in the loading state.
- State, as designed: The waitlist is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `error`: component `Waiting patients` not seen (the state's description explains it)

- Model's reason: No patient rows, join dates or date windows; only the error banner is shown because the waitlist failed to load.
- State, as designed: A banner says the waitlist could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `error`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No 'no one is waiting' sentence; the error banner is shown instead.
- State, as designed: A banner says the waitlist could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-10 Doctor waitlist (staff), state `success`: component `Nobody waiting` not seen (the state's description explains it)

- Model's reason: No 'no one is waiting' message; success state lists patients, so the empty state is absent on purpose.
- State, as designed: All waiting patient names are listed in join order, each with the join date and time.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-10_success.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `empty`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: No rows with patient name, times or 'Delayed' status; only the empty message is shown, as expected when nothing is delayed.
- State, as designed: No reminders are delayed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_empty.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `loading`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: No rows with patient name, times or 'Delayed' status; only grey placeholder bars under 'Loading report...'.
- State, as designed: The report is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `loading`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; only the loading placeholder is shown.
- State, as designed: The report is loading.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_loading.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `error`: component `Delayed reminders` not seen (the state's description explains it)

- Model's reason: No rows with patient name, times or 'Delayed' status; only the error banner is shown, since the report failed to load.
- State, as designed: A banner says the report could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `error`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; the error state shows a load-failure banner instead.
- State, as designed: A banner says the report could not load, with a retry link.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_error.jpg`

Ruling: 

## prototypes/eval-design_v1-run2/design-v1: SC-11 Delayed reminders report, state `success`: component `No delays` not seen (the state's description explains it)

- Model's reason: No sentence saying no reminders are delayed; the list has rows in the success state, so it is absent on purpose.
- State, as designed: Reminders unsent 30 minutes after their scheduled time are listed as delayed.
- Picture: `evals/results/2026-12-08T10-40-29Z_vision_design_v1_screens/eval-design_v1-run2/SC-11_success.jpg`

Ruling: 

