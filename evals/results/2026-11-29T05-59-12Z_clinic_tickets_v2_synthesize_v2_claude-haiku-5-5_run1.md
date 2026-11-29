# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-haiku-5-5
- Run at: 2026-11-29T05-59-12Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 11
- Noise tickets wrongly cited: 2 of 88 (T-0028, T-0147)
- Found problems in expected rank order: no
- Tokens: 14,724 in, 6,091 out over 1 call(s)
- Cost: $0.0045
- Latency: 23.6s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | 1 | yes | 83% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 3 | yes | 73% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 2 | yes | 100% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 4 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 5 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 6 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 7 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 10 | yes | 100% | yes | 100% |

## Split across several returned problems

- P1 Appointment reminders arrive late or at the wrong time: returned problems #1, #9
- P2 No way to reschedule; cancelling to rebook loses the slot: returned problems #3, #8

## Returned problems

1. Reminders arrive late or at the wrong time (25 tickets, high)
   - variant: SMS reminder arrives after the appointment; no-show fee charged (13 tickets)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: Reminders late due to wrong time zone when travelling (4 tickets)
2. Charged for checkout that failed or charged twice (18 tickets, critical)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
   - variant: Double charge after payment screen error or retry (10 tickets)
3. Cannot reschedule; cancelling risks losing the slot (16 tickets, high)
   - variant: No reschedule option, only cancel (11 tickets)
   - variant: Slot gone after cancelling to pick a new time (5 tickets)
4. Language filter does not find doctors who speak the language (14 tickets, high)
   - variant: Language filter returns all doctors (10 tickets)
   - variant: Hindi-filtered booking with English-only doctor (4 tickets)
5. Cannot manage or book for family members in one place (10 tickets, medium)
   - variant: Switching between several parents' accounts (5 tickets)
   - variant: Booking for a young child needs own account (3 tickets)
   - variant: Booking for a spouse sends confirmation to the wrong person (2 tickets)
6. Video consult will not open on Android or Samsung (8 tickets, high)
   - variant: Blank screen on Samsung phones (3 tickets)
   - variant: Endless spinner on Android (3 tickets)
   - variant: Endless camera permission prompt on Android 14 (2 tickets)
7. Prescription download fails or is blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: Downloaded PDF has blank pages (2 tickets)
8. Rebooking forces full form re-entry each time (6 tickets, medium)
9. Reminder text shows a different time than the app (5 tickets, high)
10. Notes and special needs do not reach clinic staff (4 tickets, high)
11. Cannot copy or screenshot booking details (2 tickets, low)
