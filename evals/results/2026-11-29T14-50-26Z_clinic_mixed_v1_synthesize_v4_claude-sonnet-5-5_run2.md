# Eval report: synthesize_v4 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-50-26Z
- **Found: 10 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 10 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 12
- Noise tickets wrongly cited: 15 of 210 (D10-P003, D10-P015, M02-T016, M03-T002, M03-T030, M04-T002, M04-T019, M04-T032, M04-T033, M07-T013...)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 25,323 in, 4,763 out over 1 call(s)
- Cost: $0.0983
- Latency: 30.6s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 3 | yes | 96% | yes | 96% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 96% | yes | 96% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 2 | yes | 90% | yes | 95% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 6 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 100% | yes | 100% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | 11 | yes | 67% | yes | 100% | 1 of 1 |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 5 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

None.

## Returned problems that match nothing in the answer key

- #10 Front desk prints day sheet because tool has no live view (latent): D10-P003, D10-P015
- #12 Insurance details photocopied and retyped at every visit (latent): D10-P009

## Returned problems

1. Cannot book for family members; wrong patient record opened (27 tickets, critical, voiced)
   - variant: Booking records only account holder; wrong chart opened at clinic (12 tickets)
   - variant: Partners sharing one login see each other's records (2 tickets)
   - variant: Reminders don't say who the visit is for (1 tickets)
2. Booking confirmation fails or doesn't match what the clinic sees (24 tickets, high, voiced)
   - variant: Confirm tap errors on a slot that still shows free; patient retries repeatedly (8 tickets)
   - variant: Confirmation shown but no booking on the desk's schedule (9 tickets)
   - variant: Double bookings at the same time with different doctors (7 tickets)
3. No reschedule option; cancel-and-rebook loses the slot (23 tickets, high, voiced)
4. Appointment reminders arrive late, at wrong time or on wrong day (21 tickets, high, voiced)
   - variant: Reminders sent in batch, arriving an hour or more late or after the visit (11 tickets)
   - variant: Reminder shows wrong time, day or time zone, or arrives at 2am (6 tickets)
5. No waitlist or cancellation alerts for fully booked doctors (16 tickets, medium, voiced)
6. Login OTP code arrives late or expires before arrival (15 tickets, high, voiced)
7. App text is too small and low-contrast, ignores system font size (10 tickets, high, voiced)
8. Patients charged twice and refunds not received (7 tickets, high, voiced)
   - variant: Duplicate charge for the same appointment (4 tickets)
   - variant: Refund after cancellation takes weeks with no answer (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
10. Front desk prints day sheet because tool has no live view (2 tickets, medium, latent)
11. Intake data and consent collected on paper then retyped (2 tickets, medium, latent)
12. Insurance details photocopied and retyped at every visit (1 tickets, medium, latent)
