# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T06-00-19Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 8
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,724 in, 4,007 out over 1 call(s)
- Cost: $0.0695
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

1. Reminders arrive late or show wrong time, causing missed visits and no-show fees (30 tickets, high)
   - variant: SMS reminder arrives after appointment, then no-show fee (8 tickets)
   - variant: No-show fee charged though reminder came too late (5 tickets)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: Reminder time differs from the time in the app (5 tickets)
   - variant: Reminders late for travellers, likely time zone issue (4 tickets)
2. Can't reschedule; must cancel, risk losing slot, and rebook from scratch (22 tickets, high)
   - variant: Cancelled to rebook and lost the slot (5 tickets)
   - variant: Unsure whether cancelling loses the spot; no reschedule button (11 tickets)
   - variant: Repeated cancel-and-rebook, refilling the whole form each time (6 tickets)
3. Charged twice or charged without booking after payment errors (18 tickets, critical)
   - variant: Duplicate consultation fee on bank statement (4 tickets)
   - variant: Error or frozen screen at checkout, retry charged again (6 tickets)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
4. Language filter ignored, leading to doctors who don't speak the language (14 tickets, high)
   - variant: Filter shows everyone, including non-speakers (10 tickets)
   - variant: Booked via filter but doctor didn't speak the language (4 tickets)
5. Can't manage or book appointments for family members (10 tickets, high)
   - variant: Managing parents needs multiple logins; wants family profiles (5 tickets)
   - variant: Booking form only takes own details for a young child (3 tickets)
   - variant: Can't book for spouse; clinic gets wrong name (2 tickets)
6. Video consult won't open on Android phones (8 tickets, high)
   - variant: Blank screen on Samsung phone (3 tickets)
   - variant: Endless spinner on Android, iPhone works (3 tickets)
   - variant: Camera permission request loops on Android 14 (2 tickets)
7. Prescription can't be downloaded or opens blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads but all pages blank (2 tickets)
8. Notes added to bookings are not seen by clinic staff (4 tickets, high)
   - variant: Allergy details not seen by doctor's assistant (3 tickets)
   - variant: Wheelchair access note not visible to receptionist (1 tickets)
