# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-02-52Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 4 of 210 (M03-T029, M03-T030, M04-T002, M07-T018)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,581 in, 3,761 out over 1 call(s)
- Cost: $0.0868
- Latency: 24.2s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 86% | yes | 91% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 1 | yes | 96% | yes | 96% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 2 | yes | 88% | yes | 88% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 95% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 6 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 89% | yes | 89% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems

1. No reschedule: cancel-and-rebook loses the slot (23 tickets, high)
2. Can't book for family members; wrong patient chart opened (22 tickets, critical)
   - variant: Booking for a child or relative opens the wrong chart (13 tickets)
   - variant: Couples sharing one login see each other's records (2 tickets)
3. Booking confirmation fails, vanishes, or creates double bookings (22 tickets, high)
   - variant: Slot shows free but confirm errors, repeated retries (8 tickets)
   - variant: Confirmation shown but no booking at front desk (8 tickets)
   - variant: Double bookings at same time from failed retries / no slot lock (6 tickets)
4. Reminders arrive late or with the wrong time (19 tickets, high)
   - variant: Late delivery from batched sends (9 tickets)
   - variant: Wrong time, day or time zone in message (5 tickets)
5. No way to wait for a cancellation on fully booked doctors (15 tickets, medium)
6. Login OTP arrives late or expired, locking users out (14 tickets, high)
7. Small, pale text ignores font settings, causing misreads and wrong bookings (8 tickets, medium)
8. Charged twice for payments and refunds are slow (7 tickets, critical)
   - variant: Duplicate charges (4 tickets)
   - variant: Refunds delayed after cancellation (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium)
