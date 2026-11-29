# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-03-18Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 5 of 210 (M03-T030, M04-T002, M04-T033, M07-T018, M08-T011)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,581 in, 4,117 out over 1 call(s)
- Cost: $0.0903
- Latency: 26.3s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 6 | yes | 93% | yes | 93% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | - | no | 0% | no | 0% | - |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

- P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing: returned problems #2, #3

## Returned problems

1. Parents and carers can't book for family; wrong patient chart gets opened (25 tickets, critical)
   - variant: Child or relative booked under account holder's name, wrong chart opened (13 tickets)
   - variant: Shared login exposes partners' appointments and records (2 tickets)
2. No reschedule option; cancelling to rebook loses the slot (24 tickets, high)
3. Booking confirmation fails, errors, or doesn't result in a real booking (21 tickets, high)
   - variant: Slot shown free but confirm errors; retries needed (8 tickets)
   - variant: Confirmation shown but booking missing at front desk (9 tickets)
   - variant: Double bookings at the same time (4 tickets)
4. Appointment reminders arrive late, at odd hours, or with the wrong time (20 tickets, high)
   - variant: Reminders sent late because of batching at the SMS provider (10 tickets)
   - variant: Wrong time, day or time zone in reminder text (5 tickets)
5. No way to join a waitlist or be told when a slot opens (16 tickets, medium)
6. Login OTP codes arrive late or after expiry, blocking access (14 tickets, high)
7. App text is too small and pale, ignoring system font size (9 tickets, high)
8. Patients are charged twice and refunds are slow or missing (7 tickets, high)
   - variant: Double charge for the same payment (4 tickets)
   - variant: Refund delayed or not received (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium)
   - variant: No language or gender filter (3 tickets)
   - variant: Distance sorting returns far-away clinics (2 tickets)
