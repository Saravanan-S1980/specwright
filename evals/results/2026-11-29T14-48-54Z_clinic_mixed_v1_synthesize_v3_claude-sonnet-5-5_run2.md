# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-48-54Z
- **Found: 10 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 10 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 10
- Noise tickets wrongly cited: 8 of 210 (D10-P003, M02-T016, M03-T030, M04-T002, M04-T032, M07-T018, M07-T037, M08-T011)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,719 in, 4,694 out over 1 call(s)
- Cost: $0.0964
- Latency: 30.3s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 100% | yes | 100% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 100% | yes | 100% | 5 of 5 |
| P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing | 21 | 4 | 3 | yes | 90% | yes | 100% | 4 of 4 |
| P5 Login codes (OTP) arrive late or expire before they arrive | 14 | 6 | 5 | yes | 100% | yes | 100% | 3 of 3 |
| P6 App text is too small and too pale for older patients | 9 | 7 | 7 | yes | 89% | yes | 89% | 1 of 1 |
| P7 Front desk re-enters intake and insurance details by hand | 3 | 10 | 10 | yes | 100% | yes | 100% | 1 of 1 |
| P8 Patients are charged twice and refunds take weeks | 7 | 8 | 8 | yes | 100% | yes | 100% | 1 of 1 |
| P9 Doctor search can't filter by language, gender or distance | 4 | 9 | 9 | yes | 100% | yes | 100% | 2 of 2 |
| P10 No waitlist for fully booked doctors | 15 | 5 | 6 | yes | 93% | yes | 93% | 4 of 4 |

## Split across several returned problems

- P4 Booking confirm fails or double-books: slots vanish and confirmed bookings go missing: returned problems #2, #3

## Returned problems that match nothing in the answer key

None.

## Returned problems

1. Can't book for family members; wrong patient and wrong chart at the clinic (25 tickets, critical, voiced)
   - variant: Booking records only the account holder, so the wrong chart is opened (13 tickets)
   - variant: Partners sharing one login can see each other's records (2 tickets)
2. No reschedule: cancelling to move a visit loses the slot (24 tickets, high, voiced)
   - variant: Patients can't find any way to change a booking (6 tickets)
   - variant: Cancel frees the slot at once and the patient loses it (6 tickets)
   - variant: Front desk does manual cancel and rebook by phone (5 tickets)
3. Booking confirmation errors, phantom bookings and double bookings (22 tickets, high, voiced)
   - variant: Slot shown free but confirm fails, same slot on every retry (6 tickets)
   - variant: Confirmed in the app but no booking at the front desk (8 tickets)
   - variant: Double bookings at the same time (5 tickets)
4. Appointment reminders arrive late, at the wrong time, or not at all (21 tickets, high, voiced)
   - variant: Reminder sent late because of hourly batching and queueing (10 tickets)
   - variant: Wrong time, day or time zone in reminder text (5 tickets)
5. Login codes (OTP) arrive too late or expire, locking users out (15 tickets, high, voiced)
6. No waitlist or cancellation alerts for fully booked doctors (15 tickets, medium, voiced)
7. App text is small and low-contrast and ignores system font size (9 tickets, medium, voiced)
8. Patients charged twice and refunds slow or missing (7 tickets, high, voiced)
   - variant: Duplicate charge on one appointment or copay (4 tickets)
   - variant: Refund after cancellation not received for weeks (4 tickets)
9. Doctor search lacks language, gender and working distance filters (4 tickets, medium, voiced)
   - variant: No language filter (2 tickets)
   - variant: No gender filter (2 tickets)
   - variant: Distance sorting doesn't work (2 tickets)
10. Front desk re-enters intake, insurance and schedule data by hand on paper (4 tickets, medium, latent)
