# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-01-07Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 18 of 222 (M01-T036, M01-T038, M02-T016, M03-T014, M03-T030, M03-T040, M04-T002, M04-T019, M04-T029, M04-T033...)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,599 in, 4,106 out over 1 call(s)
- Cost: $0.0903
- Latency: 25.5s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 20 | 3 | 4 | yes | 90% | yes | 95% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 21 | 1 | 2 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 21 | 2 | 1 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 17 | 4 | 3 | yes | 100% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 5 | 6 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 7 | 7 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 7 | yes | 100% | yes | 100% | 2 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 14 | 6 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems

1. Booking for family members records the account holder, causing wrong-chart mix-ups (27 tickets, critical)
   - variant: Booking for a child or relative goes in the notes box; wrong chart opened (14 tickets)
   - variant: Couples sharing one login see each other's records (2 tickets)
   - variant: Reminders for several people don't say who they are for (1 tickets)
2. No reschedule: cancel-and-rebook loses the slot (24 tickets, high)
3. Booking confirmation unreliable: errors, missing or duplicate bookings (21 tickets, high)
   - variant: Slot shows free but confirm fails with 'no longer available' (6 tickets)
   - variant: Confirmation shown but booking missing at front desk (7 tickets)
   - variant: Retries create double bookings at the same time (7 tickets)
4. Appointment reminders arrive late, at wrong times, or not at all (21 tickets, high)
   - variant: Reminder sent late (batched sending, queue delays) (11 tickets)
   - variant: Reminder shows wrong time, day or time zone (5 tickets)
5. No waitlist or cancellation alerts for fully booked doctors (16 tickets, medium)
6. Login OTP codes arrive late or expire, locking users out (14 tickets, high)
7. Double charges and slow refunds for payments (8 tickets, high)
   - variant: Charged twice for the same appointment (4 tickets)
   - variant: Refund after cancellation not received for weeks (5 tickets)
8. App text is small and low-contrast, ignores system font size (8 tickets, medium)
9. Doctor search lacks filters for language, gender and working distance (4 tickets, medium)
   - variant: No language filter (2 tickets)
   - variant: No gender filter (2 tickets)
   - variant: Distance sorting doesn't work (2 tickets)
