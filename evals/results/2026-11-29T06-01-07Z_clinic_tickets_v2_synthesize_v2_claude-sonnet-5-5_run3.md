# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T06-01-07Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 8
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,724 in, 3,926 out over 1 call(s)
- Cost: $0.0687
- Latency: 24.0s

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

## Returned problems

1. Reminders arrive late, at the wrong time, or not in time (30 tickets, high)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: SMS reminder arrives after the appointment, causing a no-show fee (8 tickets)
   - variant: No-show fee charged because reminder came too late; refund requested (5 tickets)
   - variant: Reminder time differs from time shown in app (5 tickets)
   - variant: Reminders late, suspected wrong time zone when travelling (4 tickets)
2. Can't reschedule; cancelling and rebooking loses slots and wastes effort (22 tickets, high)
   - variant: Cancelled to rebook and lost the slot for weeks (5 tickets)
   - variant: Only cancel offered; unsure whether the spot is kept (11 tickets)
   - variant: Repeated rebooking means refilling the whole form (6 tickets)
3. Charged twice or charged without a successful booking at checkout (18 tickets, critical)
   - variant: Duplicate charge on bank statement for one booking (4 tickets)
   - variant: Error or frozen screen, retry causes a second charge (6 tickets)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
4. Language filter ignored; patients get doctors who don't speak their language (14 tickets, high)
   - variant: Filter shows all doctors regardless of language (10 tickets)
   - variant: Booked via filter but doctor only spoke English (4 tickets)
5. Can't manage or book for family members or dependants (10 tickets, high)
   - variant: Managing parents requires logging in and out of several accounts (5 tickets)
   - variant: Booking form only takes own details for a child (3 tickets)
   - variant: Can't book on behalf of spouse; clinic has booker's name (2 tickets)
6. Video consult won't open on Android phones (8 tickets, high)
   - variant: Blank screen on Samsung phone (3 tickets)
   - variant: Endless spinner on Android while iPhone works (3 tickets)
   - variant: Camera permission requested forever on Android 14 (2 tickets)
7. Prescription can't be downloaded or opens blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads but pages are blank (2 tickets)
8. Booking notes are not seen by clinic staff (4 tickets, high)
   - variant: Allergy details in notes not known to assistant (3 tickets)
   - variant: Wheelchair access request not seen by receptionist (1 tickets)
