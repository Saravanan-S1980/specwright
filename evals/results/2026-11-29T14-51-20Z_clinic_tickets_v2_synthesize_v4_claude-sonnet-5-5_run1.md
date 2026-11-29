# Eval report: synthesize_v4 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-51-20Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 8
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 16,871 in, 3,730 out over 1 call(s)
- Cost: $0.0710
- Latency: 22.4s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | 1 | yes | 100% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 2 | yes | 100% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 3 | yes | 100% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 4 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 5 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 6 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 7 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 8 | yes | 100% | yes | 100% |

## Split across several returned problems

None.

## Returned problems that match nothing in the answer key

None.

## Returned problems

1. Reminders arrive late or show wrong time, causing missed visits and no-show fees (30 tickets, high, voiced)
   - variant: SMS reminder arrives after the appointment; no-show fee charged (13 tickets)
   - variant: Push notification arrives next morning (8 tickets)
   - variant: Reminder time differs from time in app (5 tickets)
   - variant: Wrong time zone when travelling (4 tickets)
2. No way to reschedule; cancelling and rebooking loses slots and wastes effort (22 tickets, high, voiced)
   - variant: Cancelled to rebook and lost the slot (5 tickets)
   - variant: Asking how to move a booking; fear of losing spot (11 tickets)
   - variant: Repeated rebooking means refilling the whole form (6 tickets)
3. Charged for failed or retried payments, including double charges (18 tickets, critical, voiced)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
   - variant: Error or frozen screen, retry causes second charge (6 tickets)
   - variant: Duplicate charge on bank statement for one booking (4 tickets)
4. Language filter doesn't work, so patients get doctors who don't speak their language (14 tickets, high, voiced)
   - variant: Filter returns identical results (10 tickets)
   - variant: Booked via filter but doctor spoke only English (4 tickets)
5. Can't manage or book for family members or dependants (10 tickets, medium, voiced)
   - variant: Multiple logins for parents' accounts (5 tickets)
   - variant: Booking form only takes own details (child) (3 tickets)
   - variant: Can't book on behalf of spouse (2 tickets)
6. Video consult won't open on Android/Samsung phones (8 tickets, high, voiced)
   - variant: Blank screen on Samsung (3 tickets)
   - variant: Endless spinner on Android (3 tickets)
   - variant: Camera permission loop on Android 14 (2 tickets)
7. Prescription can't be downloaded or is blank (6 tickets, high, voiced)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads but pages are blank (2 tickets)
8. Booking notes (allergies, access needs) never reach clinic staff (4 tickets, high, voiced)
