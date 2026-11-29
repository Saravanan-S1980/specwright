# Eval report: synthesize_v4 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-49-56Z
- **Found: 10 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 10 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 11
- Noise tickets wrongly cited: 10 of 210 (D10-P003, D10-P014, D10-P015, M02-T016, M03-T030, M04-T002, M04-T019, M04-T032, M07-T018, M07-T040)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 25,323 in, 4,416 out over 1 call(s)
- Cost: $0.0948
- Latency: 30.1s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 96% | yes | 96% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 96% | yes | 96% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 95% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 6 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | 10 | yes | 100% | yes | 100% | 1 of 1 |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems that match nothing in the answer key

- #11 Admin tool has no live schedule view; staff print day sheet (latent): D10-P003, D10-P015

## Returned problems

1. Can't book for family members; wrong patient chart opened (25 tickets, critical, voiced)
2. No reschedule option; cancelling to rebook loses the slot (24 tickets, high, voiced)
3. Booking confirmation fails or lies: errors, ghost bookings, double bookings (22 tickets, high, voiced)
   - variant: Slot shown free but confirm errors repeatedly (6 tickets)
   - variant: Confirmation shown but no booking at front desk (9 tickets)
   - variant: Double bookings at the same time with different doctors (5 tickets)
4. Appointment reminders arrive late, at odd hours, or with wrong time (21 tickets, high, voiced)
   - variant: Reminder sent late (batch queue delay) (10 tickets)
   - variant: Wrong time, day or time zone in reminder (5 tickets)
5. No waitlist or cancellation alerts for fully booked doctors (15 tickets, medium, voiced)
6. Login OTP codes arrive late or expire before arrival (14 tickets, high, voiced)
7. App text too small and pale, ignores system font size (10 tickets, high, voiced)
8. Patients charged twice and refunds not received (7 tickets, high, voiced)
   - variant: Charged twice for one appointment (4 tickets)
   - variant: Refund after cancellation not received (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
10. Intake and insurance details collected on paper, then retyped (3 tickets, medium, latent)
   - variant: Paper intake form retyped into patient record (2 tickets)
   - variant: Insurance card photocopied and retyped each visit (1 tickets)
11. Admin tool has no live schedule view; staff print day sheet (2 tickets, low, latent)
