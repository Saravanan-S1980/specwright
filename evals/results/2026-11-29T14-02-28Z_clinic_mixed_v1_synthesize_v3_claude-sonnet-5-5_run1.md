# Eval report: synthesize_v3 on clinic_mixed_v1

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-02-28Z
- **Found: 9 of 10** (one problem matches 50%+ of the tickets)
- **Covered: 9 of 10** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 10 of 210 (D09-P006, M02-T016, M03-T030, M04-T002, M04-T019, M04-T032, M04-T033, M07-T013, M07-T018, M08-T011)
- Found problems in expected rank order: no
- Red herrings raised as problems: 0 of 2 (none)
- Tokens: 24,581 in, 4,217 out over 1 call(s)
- Cost: $0.0913
- Latency: 27.8s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union | Cross-source (cited of planted) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 22 | 3 | 4 | yes | 91% | yes | 96% | 3 of 3 |
| P2 No way to reschedule: patients cancel and risk losing the slot | 24 | 1 | 2 | yes | 96% | yes | 96% | 4 of 4 |
| P3 Can't book for a family member: bookings and records tied to the account holder | 24 | 2 | 1 | yes | 96% | yes | 96% | 5 of 5 |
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

1. Can't book or manage visits for family members as separate people (27 tickets, critical)
   - variant: Booking for child or relative records the account holder; wrong chart opened (12 tickets)
   - variant: Partners sharing a login see each other's records (2 tickets)
   - variant: Reminders don't say who the visit is for (1 tickets)
2. No way to reschedule; cancelling loses the slot (23 tickets, high)
3. Booking confirmation fails, duplicates, or silently doesn't save (21 tickets, high)
   - variant: Slot shown free but confirm errors repeatedly (7 tickets)
   - variant: Confirmation shown but booking missing at the clinic (8 tickets)
   - variant: Retries create double bookings (4 tickets)
4. Appointment reminders arrive late, at wrong times, or not at all (21 tickets, high)
   - variant: Reminder arrives late or after the appointment (10 tickets)
   - variant: Reminder shows wrong time, day or time zone (5 tickets)
5. No waitlist or alert when a fully booked doctor has an opening (16 tickets, medium)
6. Login OTP codes arrive too late or expire (15 tickets, high)
   - variant: Code delayed on wifi/wifi calling and expires (6 tickets)
   - variant: App logs user out when switching to read the code (1 tickets)
   - variant: Repeated failures lead to a 24-hour lockout (1 tickets)
7. App text is too small and low-contrast, ignoring system text size (9 tickets, medium)
8. Patients are charged twice and refunds take too long (7 tickets, critical)
   - variant: Duplicate charge after payment page stalls or repeats (4 tickets)
   - variant: Refund after cancellation delayed for weeks (4 tickets)
9. Doctor search lacks usable filters (language, gender, distance) (4 tickets, low)
   - variant: No language filter (2 tickets)
   - variant: No gender filter (2 tickets)
   - variant: Distance sorting doesn't work (2 tickets)
