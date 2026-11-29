# Eval report: synthesize_v2 on clinic_tickets_v2

- Model: claude-haiku-5-5
- Run at: 2026-11-29T05-59-34Z
- **Found: 7 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 12
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: no
- Tokens: 14,724 in, 5,828 out over 1 call(s)
- Cost: $0.0044
- Latency: 22.5s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | - | no | 43% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 1 | yes | 73% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 4 | yes | 56% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 2 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 5 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 9 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 10 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 12 | yes | 100% | yes | 100% |

## Split across several returned problems

- P1 Appointment reminders arrive late or at the wrong time: returned problems #3, #6, #8
- P2 No way to reschedule; cancelling to rebook loses the slot: returned problems #1, #11
- P3 Payment charged twice when the app times out at checkout: returned problems #4, #7

## Returned problems

1. Cannot reschedule an appointment without cancelling and risking the slot (16 tickets, high)
   - variant: No reschedule option; unsure if cancelling loses the spot (11 tickets)
   - variant: Slots gone after cancelling to pick a new time (5 tickets)
2. Language filter does not limit doctors to those who speak the language (14 tickets, high)
   - variant: Filter shows all doctors regardless of language (10 tickets)
   - variant: Hindi-speaking filter returns English-only doctor (4 tickets)
3. SMS reminders arrive after the appointment, causing no-show fees (13 tickets, high)
4. Card charged twice for one consultation (10 tickets, critical)
   - variant: Charged again after checkout error or frozen payment screen (6 tickets)
   - variant: Consultation fee appears twice on the same day (4 tickets)
5. Cannot manage or book appointments for family members (10 tickets, medium)
   - variant: No family profiles; multiple logins for parents (5 tickets)
   - variant: Cannot book on behalf of a spouse (2 tickets)
   - variant: Child booking requires own account (3 tickets)
6. Reminder shows a different time than the app (9 tickets, medium)
   - variant: Reminder text time differs from app time (5 tickets)
   - variant: Reminders late due to wrong time zone when travelling (4 tickets)
7. Checkout spins then fails while money is still taken (8 tickets, critical)
8. Push notifications for appointments arrive the next morning (8 tickets, high)
9. Video consult will not open on Android or Samsung phones (8 tickets, high)
   - variant: Blank screen on Samsung phone (3 tickets)
   - variant: Spinner or camera permission loop on Android (5 tickets)
10. Prescriptions cannot be downloaded or come out blank (6 tickets, high)
   - variant: Download button does nothing (4 tickets)
   - variant: Downloaded PDF has blank pages (2 tickets)
11. Rebooking after schedule changes means refilling the whole form (6 tickets, medium)
12. Notes entered at booking are not seen by the clinic (4 tickets, medium)
