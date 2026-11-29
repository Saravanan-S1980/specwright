# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T05-49-24Z
- **Found: 8 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 8
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,724 in, 4,024 out over 1 call(s)
- Cost: $0.0697
- Latency: 23.8s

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

1. Reminders arrive late or show the wrong time, causing missed visits and fees (30 tickets, high)
   - variant: Push notification arrives the next morning (8 tickets)
   - variant: SMS reminder arrives after the appointment, then no-show fee charged (8 tickets)
   - variant: Reminder text shows a different time than the app (5 tickets)
   - variant: Reminders late for travellers, likely wrong time zone (4 tickets)
   - variant: No-show fee disputed because reminder came too late (5 tickets)
2. No way to reschedule; cancelling risks losing the slot (22 tickets, high)
   - variant: Cancelled to rebook and lost the slot, no availability for weeks (5 tickets)
   - variant: Asking how to move an appointment without losing the spot (11 tickets)
   - variant: Repeated cancel-and-rebook means refilling the full form each time (6 tickets)
3. Checkout failures and double charges for a single consultation (18 tickets, critical)
   - variant: Checkout times out on mobile data but money is taken (8 tickets)
   - variant: Error or frozen screen, retry causes second charge (6 tickets)
   - variant: Bank statement shows consultation fee twice (4 tickets)
4. Language filter doesn't work, so patients get doctors who don't speak their language (14 tickets, high)
   - variant: Filter shows everyone, including doctors who don't speak the language (10 tickets)
   - variant: Booked with the Hindi filter but doctor spoke only English (4 tickets)
5. Can't manage or book for family members or others from one account (10 tickets, high)
   - variant: Managing elderly parents needs separate logins (5 tickets)
   - variant: Booking for a young child; form takes only parent's details (3 tickets)
   - variant: Booking for spouse; clinic has booker's name (2 tickets)
6. Video consult won't open on Android phones (8 tickets, high)
   - variant: Blank screen on Samsung phone (3 tickets)
   - variant: Endless spinner on Android while iPhone works (3 tickets)
   - variant: Camera permission prompt loops on Android 14 (2 tickets)
7. Prescription can't be downloaded or opens blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: PDF downloads but every page is blank (2 tickets)
8. Clinic staff never see notes entered in the booking (4 tickets, high)
