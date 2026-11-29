# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-01-33Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 10
- Noise tickets wrongly cited: 18 of 222 (M01-T036, M01-T038, M02-T016, M02-T032, M02-T044, M03-T014, M03-T030, M03-T040, M04-T002, M04-T029...)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,599 in, 4,012 out over 1 call(s)
- Cost: $0.0893
- Latency: 25.6s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 20 | 3 | 4 | yes | 90% | yes | 90% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 21 | 1 | 1 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 21 | 2 | 2 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 17 | 4 | 3 | yes | 100% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 5 | 6 | yes | 93% | yes | 93% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 7 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 57% | yes | 100% | 2 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 10 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 14 | 6 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

- P8 Patients are charged twice and refunds take weeks: returned problems #8, #9

## Returned problems

1. No reschedule: cancelling to change time loses the slot (24 tickets, high)
2. Can't book for children or relatives; wrong patient chart opened (23 tickets, critical)
   - variant: Dependent's booking recorded under account holder, wrong chart opened (13 tickets)
   - variant: Shared login exposes partners' records to each other (2 tickets)
3. Booking confirmation fails, duplicates, or doesn't register (22 tickets, high)
   - variant: Open slot errors as 'no longer available' on confirm, repeated retries (6 tickets)
   - variant: Confirmation shown but booking missing or unclear at the front desk (7 tickets)
   - variant: Retries create double bookings at the same time (7 tickets)
4. Appointment reminders arrive late, at odd hours, or with wrong time (21 tickets, high)
   - variant: Late delivery from batched sending (10 tickets)
   - variant: Wrong time, day or time zone in reminder text (5 tickets)
5. No waitlist or alert when a fully booked doctor has an opening (15 tickets, medium)
6. Login OTP arrives late or expired, locking users out (13 tickets, high)
7. Small, low-contrast text that ignores system font size (10 tickets, high)
8. Refunds after cancellation take weeks or never arrive (5 tickets, high)
9. Customers charged twice for one payment (4 tickets, critical)
10. Doctor search lacks language, gender and working distance filters (4 tickets, medium)
