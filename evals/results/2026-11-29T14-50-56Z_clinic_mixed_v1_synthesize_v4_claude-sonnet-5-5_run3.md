# Eval report: synthesize_v4 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-50-56Z
- **Found: 10 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 10 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 13
- Noise tickets wrongly cited: 12 of 210 (D10-P002, D10-P003, D10-P014, D10-P015, M02-T016, M03-T030, M04-T002, M04-T032, M07-T013, M07-T018...)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 25,323 in, 4,607 out over 1 call(s)
- Cost: $0.0967
- Latency: 30.0s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 96% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 5 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | 12 | yes | 67% | yes | 100% | 1 of 1 |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 57% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 10 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 6 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

- P8 Patients are charged twice and refunds take weeks: returned problems #8, #9

## Returned problems that match nothing in the answer key

- #11 Day schedule must be printed because admin tool has no live view (latent): D10-P002, D10-P003, D10-P015
- #13 Insurance details photocopied and retyped at every visit (latent): D10-P009

## Returned problems

1. Can't book for children or relatives; wrong patient chart opened (26 tickets, critical, voiced)
   - variant: Child's or relative's name only in a notes field; wrong chart opened (10 tickets)
   - variant: Couples sharing one login see each other's records (2 tickets)
2. No reschedule: cancelling to move an appointment loses the slot (24 tickets, high, voiced)
   - variant: Patients cancel and lose their slot (7 tickets)
   - variant: Desk staff reschedule manually via phone and admin tool (cancel + rebook, order matters) (7 tickets)
3. Booking confirmation fails or misleads: errors, ghost bookings, double bookings (22 tickets, high, voiced)
   - variant: Valid-looking slot rejected as 'no longer available', repeated retries (6 tickets)
   - variant: Confirmation shown but booking missing at front desk (9 tickets)
   - variant: Same patient double-booked at the same time (5 tickets)
4. Appointment reminders arrive late, at odd hours, or with the wrong time (21 tickets, high, voiced)
   - variant: Reminder sent late (batch queue), after the appointment (10 tickets)
   - variant: Reminder shows wrong time, day or sent at odd hours (time zone) (5 tickets)
5. Login OTP codes arrive late or expire before arrival (15 tickets, high, voiced)
6. No waitlist or cancellation alerts when doctors are fully booked (15 tickets, medium, voiced)
7. App text is small and low-contrast and ignores system text size (10 tickets, high, voiced)
8. Patients charged twice for the same appointment (4 tickets, critical, voiced)
9. Refunds after cancellation are slow or never arrive (4 tickets, high, voiced)
10. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
11. Day schedule must be printed because admin tool has no live view (3 tickets, low, latent)
12. Intake form is paper and retyped into the patient record (2 tickets, medium, latent)
13. Insurance details photocopied and retyped at every visit (1 tickets, medium, latent)
