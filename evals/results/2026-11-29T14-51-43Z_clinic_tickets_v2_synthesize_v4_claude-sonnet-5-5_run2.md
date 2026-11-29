# Eval report: synthesize_v4 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T14-51-43Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 8
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 16,871 in, 3,798 out over 1 call(s)
- Cost: $0.0717
- Latency: 22.5s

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

1. Reminders arrive late, wrong or too late, causing missed visits and fees (30 tickets, high, voiced)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: SMS reminder arrives after appointment; no-show fee charged (13 tickets)
   - variant: Reminder time differs from app time (5 tickets)
   - variant: Reminders late for travellers, suspected time zone issue (4 tickets)
2. No way to reschedule; cancel-and-rebook loses slot and forces re-entry (22 tickets, high, voiced)
   - variant: Cancelled to rebook and lost the slot (5 tickets)
   - variant: Unsure whether cancelling forfeits the spot / no reschedule option (11 tickets)
   - variant: Repeated rebooking means refilling the whole form (6 tickets)
3. Patients charged twice or charged for failed payments (18 tickets, critical, voiced)
   - variant: Duplicate charge on bank statement (4 tickets)
   - variant: Error or freeze at checkout, retry charges again (6 tickets)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
4. Language filter ignored, patients booked with doctors who don't speak their language (14 tickets, high, voiced)
   - variant: Filter has no effect on results (10 tickets)
   - variant: Booked via filter but doctor spoke only English (4 tickets)
5. Can't manage or book for family members from one account (10 tickets, high, voiced)
   - variant: Logging in and out of multiple accounts for parents (5 tickets)
   - variant: Booking form only takes own details (child/spouse) (5 tickets)
6. Video consult won't open on Android/Samsung phones (8 tickets, high, voiced)
   - variant: Blank screen on Samsung (3 tickets)
   - variant: Spinner on Android while iPhone works (3 tickets)
   - variant: Camera permission prompt loops on Android 14 (2 tickets)
7. Prescription can't be downloaded or is blank (6 tickets, high, voiced)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads with blank pages (2 tickets)
8. Booking notes with allergies or access needs never reach clinic staff (4 tickets, high, voiced)
