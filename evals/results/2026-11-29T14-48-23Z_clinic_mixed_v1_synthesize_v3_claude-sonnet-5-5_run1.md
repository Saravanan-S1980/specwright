# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-48-23Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 8 of 210 (M02-T016, M03-T030, M03-T042, M04-T002, M07-T018, M07-T037, M07-T040, M08-T011)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,719 in, 4,145 out over 1 call(s)
- Cost: $0.0909
- Latency: 28.2s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 95% | yes | 100% | 4 of 4 |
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

1. Parents and carers can't book for family; wrong chart opened (26 tickets, critical, voiced)
   - variant: Booking records only account holder; wrong chart opened (12 tickets)
   - variant: Shared login exposes partners' records to each other (2 tickets)
2. Can't reschedule; cancel-and-rebook loses the slot (24 tickets, high, voiced)
   - variant: No reschedule option in app, only cancel (8 tickets)
   - variant: Cancel frees slot immediately, so it is lost to others (6 tickets)
   - variant: Front desk burden: manual moves and phone calls (5 tickets)
3. Booking confirm fails, double-books, or confirms with no real booking (24 tickets, high, voiced)
   - variant: Slot shown free but confirm errors, repeatedly (6 tickets)
   - variant: Confirmation shown but no booking at the front desk (9 tickets)
   - variant: Double bookings at the same time (5 tickets)
4. Reminders arrive late, at wrong time, or on wrong day (20 tickets, high, voiced)
   - variant: Reminder sent late due to batching and provider queue (10 tickets)
   - variant: Wrong time, day or hour due to server time zone (5 tickets)
5. Login OTP arrives late or expired, locking users out (15 tickets, high, voiced)
6. No waitlist or alert when a booked-out doctor has an opening (15 tickets, medium, voiced)
7. Small, low-contrast text ignores system font size (10 tickets, high, voiced)
8. Charged twice and refunds not received (7 tickets, critical, voiced)
   - variant: Duplicate charges for one appointment (4 tickets)
   - variant: Refund delayed or missing (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
