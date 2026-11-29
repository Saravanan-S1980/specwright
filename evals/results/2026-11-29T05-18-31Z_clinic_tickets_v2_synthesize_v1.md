# Eval report: synthesize_v1 on clinic_tickets_v2

- Model: claude-sonnet-5-5
- Run at: 2026-11-29T05-18-31Z
- **Found: 7 of 8** (one problem matches 50%+ of the tickets)
- **Covered: 8 of 8** (all problems together cite 50%+ of the tickets)
- Returned problems: 11
- Noise tickets wrongly cited: 0 of 88 (none)
- Found problems in expected rank order: yes
- Tokens: 14,163 in, 3,023 out over 1 call(s)
- Cost: $0.0586
- Latency: 20.1s

| Planted | Tickets | Expected rank | Returned rank | Found | Best match | Covered | Union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Appointment reminders arrive late or at the wrong time | 30 | 1 | - | no | 43% | yes | 100% |
| P2 No way to reschedule; cancelling to rebook loses the slot | 22 | 2 | 1 | yes | 100% | yes | 100% |
| P3 Payment charged twice when the app times out at checkout | 18 | 3 | 2 | yes | 100% | yes | 100% |
| P4 Doctor search ignores the language-spoken filter | 14 | 4 | 3 | yes | 100% | yes | 100% |
| P5 Can't book for family members from one account | 10 | 5 | 5 | yes | 100% | yes | 100% |
| P6 Video consult link fails on Android in-app browser | 8 | 6 | 6 | yes | 100% | yes | 100% |
| P7 Prescription PDF downloads blank or won't open | 6 | 7 | 8 | yes | 100% | yes | 100% |
| P8 Clinic staff can't see notes patients add when booking | 4 | 8 | 10 | yes | 100% | yes | 100% |

## Split across several returned problems

- P1 Appointment reminders arrive late or at the wrong time: returned problems #4, #7, #9, #11

## Returned problems

1. No reschedule option; cancelling loses slot and forces full rebooking (22 tickets, high)
2. Charged for failed or repeated checkout, including double charges (18 tickets, critical)
3. Language filter ignored; doctors shown don't speak chosen language (14 tickets, high)
4. SMS reminders arrive after appointment, causing unfair no-show fees (13 tickets, high)
5. No way to manage or book for family members or dependants (10 tickets, high)
6. Video consult fails to open on Android phones (8 tickets, high)
7. Push notifications for appointments arrive the next morning (8 tickets, medium)
8. Prescription cannot be downloaded or downloads as blank PDF (6 tickets, high)
9. Reminder time differs from time shown in app (5 tickets, high)
10. Booking notes with allergies or access needs not seen by clinic (4 tickets, high)
11. Reminders late for travellers, likely wrong time zone (4 tickets, medium)
