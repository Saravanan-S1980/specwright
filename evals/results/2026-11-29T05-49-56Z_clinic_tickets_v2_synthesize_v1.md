# Eval report: synthesize_v1 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T05-49-56Z
- **Found: 7 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 10
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,483 in, 4,265 out over 1 call(s)
- Cost: $0.0716
- Latency: 25.9s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | - | no | 43% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 1 | yes | 100% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 2 | yes | 100% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 3 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 6 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 7 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 8 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 10 | yes | 100% | yes | 100% |

## Split across several returned problems

- P1 Appointment reminders arrive late or at the wrong time: returned problems #4, #5, #9

## Returned problems

1. No reschedule option; cancelling loses the slot (22 tickets, high)
   - variant: Asking how to reschedule; only cancel offered (11 tickets)
   - variant: Cancelled to rebook and lost all slots for weeks (5 tickets)
   - variant: Repeated cancel and rebook requires refilling full form (6 tickets)
2. Payment fails or double-charges at checkout (18 tickets, critical)
   - variant: Checkout spins/times out but money is taken (8 tickets)
   - variant: Error or frozen screen, retry leads to second charge (6 tickets)
   - variant: Duplicate charge seen on bank statement for one booking (4 tickets)
3. Language filter doesn't work, leading to language-mismatched doctors (14 tickets, high)
   - variant: Tamil filter returns all doctors (6 tickets)
   - variant: Filter makes no difference to results (4 tickets)
   - variant: Hindi-filter booking ended with English-only doctor (4 tickets)
4. SMS reminders arrive after appointment, causing no-show fees (13 tickets, high)
   - variant: Reminder SMS arrived about an hour after the appointment (8 tickets)
   - variant: Requesting refund of no-show fee due to late reminder (5 tickets)
5. Push notifications and reminders delayed or in wrong time zone (12 tickets, medium)
   - variant: Push notification arrives next morning (8 tickets)
   - variant: Reminders late for travellers; likely wrong time zone (4 tickets)
6. No way to manage or book for family members (10 tickets, high)
   - variant: Managing parents requires multiple accounts (5 tickets)
   - variant: Booking form for a young child only takes own details (3 tickets)
   - variant: Cannot book on behalf of spouse (2 tickets)
7. Video consult fails to open on Android phones (8 tickets, high)
   - variant: Blank screen on Samsung phone (3 tickets)
   - variant: Endless spinner on Android video page (3 tickets)
   - variant: Camera permission prompt loops on Android 14 (2 tickets)
8. Prescription cannot be downloaded or is blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads but pages are blank (2 tickets)
9. Reminder text shows different appointment time than the app (5 tickets, high)
10. Booking notes not seen by clinic staff (4 tickets, high)
