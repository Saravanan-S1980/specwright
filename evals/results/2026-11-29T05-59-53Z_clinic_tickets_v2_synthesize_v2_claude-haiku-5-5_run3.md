# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-haiku-5-5
- Run at: 2026-11-29T05-59-53Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 9
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,724 in, 5,045 out over 1 call(s)
- Cost: $0.0040
- Latency: 19.0s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | 1 | yes | 83% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 2 | yes | 100% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 3 | yes | 100% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 4 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 5 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 6 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 7 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 9 | yes | 100% | yes | 100% |

## Split across several returned problems

- P1 Appointment reminders arrive late or at the wrong time: returned problems #1, #8

## Returned problems

1. Reminders arrive too late to use, causing missed visits and fees (25 tickets, critical)
   - variant: SMS reminder arrives an hour after appointment, no-show fee charged (13 tickets)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: Reminders late when travelling, suspected time zone error (4 tickets)
2. Cannot reschedule; must cancel, risking the slot and re-entering details (22 tickets, high)
   - variant: No reschedule option, asks whether cancelling loses the spot (11 tickets)
   - variant: Slot lost after cancelling to pick a new time (5 tickets)
   - variant: Full booking form re-entered on every rebook (6 tickets)
3. Charged for payments that fail, duplicate, or never confirm (18 tickets, critical)
   - variant: Duplicate charges after error or frozen payment screen (10 tickets)
   - variant: Checkout spins on mobile data then fails, money taken (8 tickets)
4. Language filter ignores doctors' languages; booked doctor cannot communicate (14 tickets, high)
   - variant: Language filter returns all doctors regardless of selection (10 tickets)
   - variant: Booked doctor only speaks English despite Hindi filter (4 tickets)
5. Cannot manage or book for family members in one account (10 tickets, medium)
   - variant: Multiple parents need separate logins (5 tickets)
   - variant: Cannot book on behalf of spouse; confirmation goes to the wrong person (2 tickets)
   - variant: Booking form only takes own details for a child (3 tickets)
6. Video consultation will not open on Android phones (8 tickets, high)
   - variant: Blank screen on Samsung when joining (3 tickets)
   - variant: Spinner or endless camera permission request on Android (5 tickets)
7. Prescriptions cannot be downloaded or are blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads with blank pages (2 tickets)
8. Reminder text shows a different time from the app (5 tickets, high)
9. Notes added to bookings are not seen by clinic staff (4 tickets, medium)
