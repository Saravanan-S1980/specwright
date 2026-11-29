# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-49-24Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 7 of 210 (M02-T016, M03-T030, M04-T002, M04-T032, M07-T018, M07-T037, M08-T011)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,719 in, 4,693 out over 1 call(s)
- Cost: $0.0964
- Latency: 30.1s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 96% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 5 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 6 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

- P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing: returned problems #2, #3

## Returned problems that match nothing in the answer key

None.

## Returned problems

1. Can't book for family members; one phone number is one person (24 tickets, critical, voiced)
   - variant: Booking records only the account holder, so the wrong chart is opened (13 tickets)
   - variant: Couples sharing one login can see each other's records (2 tickets)
   - variant: Reminders don't say who the visit is for (1 tickets)
2. No reschedule option; cancelling to rebook loses the slot (24 tickets, high, voiced)
   - variant: Patients can't find any reschedule/change button, only cancel (7 tickets)
   - variant: Cancel frees the slot immediately and it is lost to others (8 tickets)
   - variant: Front desk must move bookings manually, all the work goes to phones (5 tickets)
3. Booking confirmation fails, or doesn't match the actual booking (22 tickets, high, voiced)
   - variant: Slot shows free, then 'no longer available' on repeated taps (6 tickets)
   - variant: Confirmation shown but no booking in clinic system (9 tickets)
   - variant: Double bookings at the same time (5 tickets)
4. Appointment reminders arrive late, at wrong time, or on wrong day (21 tickets, high, voiced)
   - variant: Reminder arrives late or after the appointment (batch delay) (11 tickets)
   - variant: Reminder shows wrong time, day or time zone, or at odd hours (6 tickets)
5. Login OTP codes arrive late or expire before arrival (15 tickets, high, voiced)
   - variant: Code delayed on wifi or wifi calling or some carriers, expires (6 tickets)
   - variant: Retries lead to lockout, or the app logs the user out while they fetch the code (2 tickets)
6. No way to get a slot when doctors are fully booked (15 tickets, medium, voiced)
7. App text is too small and pale, ignoring system font size (10 tickets, high, voiced)
8. Patients are double charged and refunds are slow or unclear (7 tickets, critical, voiced)
   - variant: Duplicate charge, often after retrying a stuck payment (4 tickets)
   - variant: Refund delayed for weeks with no status or response (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
