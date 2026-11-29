# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-00-42Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 13 of 222 (M01-T036, M01-T038, M02-T032, M03-T014, M03-T030, M04-T002, M04-T032, M04-T033, M07-T018, M07-T034...)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,599 in, 4,300 out over 1 call(s)
- Cost: $0.0922
- Latency: 29.1s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 20 | 3 | 3 | yes | 90% | yes | 95% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 21 | 1 | 1 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 21 | 2 | 2 | yes | 95% | yes | 95% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 17 | 4 | 4 | yes | 94% | yes | 94% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 5 | 6 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 7 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 14 | 6 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems

1. No way to reschedule; cancel and rebook loses the slot (23 tickets, high)
   - variant: App has no reschedule or change option, only cancel (8 tickets)
   - variant: Cancelled slot is released at once and taken by someone else (8 tickets)
2. Booking for family members records the account holder, so the wrong chart is opened (22 tickets, critical)
   - variant: Child or relative booked under the account holder's name (10 tickets)
   - variant: Partners sharing one login see each other's records (2 tickets)
3. Appointment reminders arrive late, at wrong times, or on the wrong day (20 tickets, high)
   - variant: Late delivery from the hourly batch and provider queue (10 tickets)
   - variant: Wrong time, day or time zone in the reminder text (5 tickets)
4. Booking confirmation fails, duplicates, or doesn't match what the clinic sees (20 tickets, high)
   - variant: Free-looking slot errors with "no longer available" on confirm (6 tickets)
   - variant: Confirmation shown but no booking at the front desk (8 tickets)
   - variant: Double bookings at the same time (5 tickets)
5. No way to join a waitlist or be told when a slot opens (16 tickets, medium)
6. Login codes (OTP) arrive late or expired, blocking login (14 tickets, high)
7. App text is too small and pale, ignores system font size (8 tickets, medium)
8. Patients are charged twice and refunds are slow or missing (7 tickets, critical)
   - variant: Double charge for the same payment (4 tickets)
   - variant: Refund delayed or never received (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium)
