"""Generate golden dataset doc_types_v1: 30 small labelled files, 5 per source type.

Fictional product: CareSlot, a clinic appointment-booking app. All content is
made up. The files are deliberately messy (no headings, odd casing, missing
speaker labels, generic file names) so the classifier can't lean on one trick.

Run:  python generate.py   (writes files/ and labels.json next to this script)
Needs python-docx and reportlab (reportlab is only for this generator).
"""

import json
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
OUT = HERE / "files"

# filename -> (source_type, text). .docx and .pdf are built from the text below:
# one paragraph per line, so a blank line is just a gap.
TEXT_FILES: dict[str, tuple[str, str]] = {
    # ---------------- tickets (5) ----------------
    "export_march.csv": ("ticket", """ticket_id,subject,body,channel
T-1001,Reminder late,"got the sms reminder AFTER my appointment. useless",email
T-1002,cant book,"app says no slots but the clinic told me there are slots???",chat
T-1003,double charged,"charged twice for one visit pls fix",email
T-1004,,"how do i add my daughter",chat
"""),
    "helpdesk_dump.csv": ("ticket", """id,description,priority
882,"The app logged me out while I was picking a slot and I lost it all.",high
883,"reminder said 3pm but my appointment is at 4pm",medium
884,"Cannot cancel. Button does nothing on android.",high
885,"nice app",low
886,"waited 20 mins at the desk, they had no record of my booking",high
"""),
    "support_inbox_hinglish.csv": ("ticket", """case_id;message;date
C-77;"appointment ka reminder bahut late aaya, visit ke baad!!";2026-03-02
C-78;"Booking nahi ho rahi, bar bar error aa raha hai";2026-03-02
C-79;"mere bete ka naam alag profile mein kaise dalu";2026-03-03
C-80;"refund kab milega? 5 din ho gaye";2026-03-04
"""),
    "complaints_q1.csv": ("ticket", """number,summary,text
1,wrong time zone,"I travel a lot. Reminders use the wrong time zone and I missed a visit."
2,slow,"app takes forever to load the slot list"
3,receptionist cant see booking,"I booked online, front desk says nothing there"
4,dup,"charged twice"
5,login,"password reset email never arrives"
6,ui,"text too small on my phone"
"""),
    "tickets_weird_headers.csv": ("ticket", """Ticket,Title,Content,Customer
CS-9,URGENT cant cancel,"cancel button greyed out. clinic charges me a no-show fee now!!",anon
CS-10,reminder,"sms came at 2am. why","anon"
CS-11,thx,"thanks for the quick fix last week","anon"
CS-12,help,"Is there a way to see all my kids' appointments in one place?","anon"
"""),
    # ---------------- interviews (5) ----------------
    "interview_priya.txt": ("interview", """Interviewer: Thanks for making time, Priya. Walk me through the last time you booked a visit.
Priya: Ugh, okay. I opened CareSlot, picked Dr. Rao, and every slot I wanted was greyed out. I called the clinic and they said Thursday was wide open.
Interviewer: How did that feel?
Priya: Honestly like the app was lying to me. I almost switched to another clinic.
Interviewer: What do you do now?
Priya: I just phone. The app is for the reminder and that's it.
"""),
    "parent_session_03.md": ("interview", """## Research session 3, parent booking for a child

**Interviewer:** Tell me about booking for your son.
**Meena:** I have to log out and log back in with a different profile. There's no "my kids" view.
**Interviewer:** How often does that go wrong?
**Meena:** Every time. Last month I booked my daughter's slot under my own name and the clinic didn't know who showed up.
**Interviewer:** What would help?
**Meena:** One login, both kids. Please.
"""),
    "receptionist_chat.vtt": ("interview", """WEBVTT

00:00:01.000 --> 00:00:05.000
<v Researcher>What's the busiest part of your morning?</v>

00:00:05.500 --> 00:00:14.000
<v Anita>Check-in. Patients say they booked online and I can't find them, so I search by phone number, then by name.</v>

00:00:14.500 --> 00:00:18.000
<v Researcher>How often?</v>

00:00:18.500 --> 00:00:25.000
<v Anita>Maybe three a day. Then I book them again by hand and they get double reminders.</v>
"""),
    "p3_notes_unlabelled.txt": ("interview", """Q: Do you use the reminders?
A: Yes, they're the only reason I use the app. But last week it arrived at 11pm for a 9am visit, which is useless.

Q: What do you do when that happens?
A: I set my own alarm. I don't trust it anymore.

Q: Anything else annoying?
A: Cancelling. I had to phone because the app wouldn't let me cancel inside 24 hours.
"""),
    "ravi_call_summary.txt": ("interview", """Participant P5 (Ravi, 54, books for himself and his mother). Remote call, 25 min.

He says the app is fine for him but confusing for his mother, who can't read the small text. He ends up booking everything himself and then forwarding the confirmation by WhatsApp.
When asked what he'd change: "Let her have her own login that I can see." He worries about privacy but says he'd accept a shared view.
He didn't know the app has a waitlist.
"""),
    # ---------------- transcripts / meeting notes (5) ----------------
    "product_sync_0312.txt": ("transcript", """Product sync, 12 March
Attendees: Dana (PM), Omar (eng), Li (support lead), Sam (design)

Dana: First item, the reminder complaints. Li, how many last week?
Li: Forty-one. Most say late or wrong time.
Omar: We batch SMS every 15 minutes, and the time zone is stored per clinic, not per patient.
Dana: So that's a real bug, not a feeling. Who owns it?
Omar: I'll take it. Estimate by Friday.

Action items:
- Omar: reminder time zone estimate (Fri)
- Li: tag reminder tickets going forward
"""),
    "support_escalation_review.md": ("transcript", """# Support escalation review

**Li:** Three escalations this week, all double charges.
**Omar:** Payment provider retries on timeout. We don't dedupe.
**Li:** Customers are angry, one posted publicly.
**Dana:** Decision: refund all three today, Omar fixes dedupe this sprint.
**Sam:** Should the receipt screen mention it?
**Dana:** Not yet. Park it.
"""),
    "standup_recording.vtt": ("transcript", """WEBVTT

1
00:00:00.000 --> 00:00:04.000
<v Omar>Yesterday I finished the retry fix, today I'm on the slot list caching.</v>

2
00:00:04.500 --> 00:00:08.000
<v Sam>I'm blocked on the family profile mockups until Dana confirms scope.</v>

3
00:00:08.500 --> 00:00:12.000
<v Dana>I'll confirm after lunch. Li, anything from support?</v>
"""),
    "weekly_notes_final_v2.txt": ("transcript", """Weekly team call, notes by Li

people: Dana, Omar, Li
- clinics keep asking about walk-in handling. Dana to talk to 2 clinics before next week
- Omar: the load time on the slot list is 4s on slow phones. agreed it needs a fix before the launch
- decided: no new features until the double charge fix ships
next call: thursday 10am
"""),
    "eng_planning_call.md": ("transcript", """Planning call, Q2

Omar: I'd rather ship the reminder fix first, then family profiles.
Dana: Agreed, but sales wants a date for family profiles.
Omar: Eight weeks if Sam delivers designs by end of month.
Sam: I can do that if we cut the sharing screen.
Dana: Fine. Cut it. Writing it down as a decision.
"""),
    # ---------------- SOPs (5) ----------------
    "front_desk_checkin_sop.md": ("sop", """# Front desk check-in

1. Greet the patient and ask for their full name.
2. Search CareSlot by phone number first, then by name.
3. Confirm the appointment time and doctor with the patient.
4. Tap **Arrived** in CareSlot.
5. Tell the patient the expected wait.
"""),
    "walkin_procedure.txt": ("sop", """walk in patients

step 1 - ask if they have a booking. if yes follow check in sop.
step 2 - if no booking, check the calendar for the next free slot under 30 min.
step 3 - book it in careslot under their name and phone number.
step 4 - never promise a doctor, say "the next available".
"""),
}

DOCX_FILES = {
    "cancellation_handling.docx": ("sop", [
        "Cancellation handling",
        "1. Ask the patient for the booking name and date.",
        "2. If the visit is more than 24 hours away, cancel it in CareSlot and confirm by SMS.",
        "3. If the visit is within 24 hours, tell the patient a no-show fee may apply and ask the clinic manager.",
        "4. Note the reason in the booking comments.",
    ]),
    "waitlist_requirements.docx": ("requirement", [
        "Waitlist feature requirements",
        "Goal",
        "A patient can join a waitlist for a fully booked slot and is notified when it opens.",
        "Requirements",
        "The system must notify the first patient on the waitlist within 1 minute of a cancellation.",
        "A patient may be on at most 3 waitlists at once.",
        "Acceptance criteria: given a cancelled slot, when the first waitlisted patient is notified, then the slot is held for 10 minutes.",
    ]),
}

PDF_FILES = {
    "sop_reminders_handling.pdf": ("sop", [
        "Handling reminder complaints",
        "",
        "1. Open the patient's booking in CareSlot.",
        "2. Check the time zone saved on the booking.",
        "3. If it is wrong, correct it and resend the reminder.",
        "4. Tell the patient what you changed.",
        "5. Tag the case 'reminder' for the weekly review.",
    ]),
    "reminders_v2_spec.pdf": ("requirement", [
        "Reminders v2: product requirements",
        "",
        "Problem: reminders arrive late or in the wrong time zone.",
        "Goals: reminders are sent at the patient's local time, 24 hours and 2 hours before the visit.",
        "Non-goals: email reminders, voice calls.",
        "Requirements:",
        "R1. The system shall store a time zone per patient.",
        "R2. The system shall send SMS within 60 seconds of the scheduled time.",
        "Acceptance: 99% of reminders arrive within 2 minutes of target.",
    ]),
}

MORE_TEXT_FILES: dict[str, tuple[str, str]] = {
    "escalation_procedure.txt": ("sop", """Escalating an angry patient

Step 1 - stay calm, let them finish.
Step 2 - write down the booking id and what went wrong.
Step 3 - offer a callback within 1 hour from the clinic manager.
Step 4 - never promise a refund. Refunds are approved by the manager only.
"""),
    # ---------------- requirements (3 more) ----------------
    "family_accounts_prd.md": ("requirement", """# Family accounts

## Goal
A parent can book and manage appointments for several children under one login.

## User stories
- As a parent, I want to add my children as profiles so I can book for each of them.
- As a parent, I want reminders for all my children in one place.

## Acceptance criteria
- Given a parent with 2 children, when they book, then they choose which child the booking is for.
- Reminders go to the parent's phone and name the child.

## Out of scope
Teen privacy controls.
"""),
    "telehealth_reqs.txt": ("requirement", """telehealth v1 - MUST HAVES

MUST: patient can pick "video visit" when booking
MUST: link sent 10 min before start
SHOULD: doctor can switch a visit to video if the patient asks
WON'T (this release): recording, group calls

open q: do we need consent text? ask legal
"""),
    "api_requirements.md": ("requirement", """# Clinic calendar sync: requirements

The system shall expose a read-only endpoint that returns a clinic's free slots.
The system shall refresh the calendar at least every 5 minutes.
The system shall return a clear error if the clinic calendar is unreachable.

Non-functional: p95 response under 800 ms.
"""),
    # ---------------- ideas (5) ----------------
    "idea_voice_booking.txt": ("idea", "What if patients could book by sending a voice note on WhatsApp?\n"),
    "idea2.md": ("idea", "idea: show the wait time at the clinic live, like a queue tracker. patients would love it\n"),
    "note_from_founder.txt": ("idea", "Maybe we let clinics sell prepaid packs of 5 visits? Dunno if legal. Think about it.\n"),
    "shower_thought.md": ("idea", "dark mode\n"),
    "idea_5.txt": ("idea", "A 'bring a friend' referral where both get a free booking fee waiver. Could be big for the dental clinics.\n"),
}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    labels: dict[str, str] = {}

    for name, (kind, text) in {**TEXT_FILES, **MORE_TEXT_FILES}.items():
        (OUT / name).write_text(text, encoding="utf-8")
        labels[name] = kind

    for name, (kind, paragraphs) in DOCX_FILES.items():
        doc = Document()
        for i, line in enumerate(paragraphs):
            # Real heading styles on the first line only: the rest is messy plain text.
            if i == 0:
                doc.add_heading(line, level=1)
            else:
                doc.add_paragraph(line)
        doc.save(OUT / name)
        labels[name] = kind

    for name, (kind, lines) in PDF_FILES.items():
        c = canvas.Canvas(str(OUT / name), pagesize=A4)
        y = 800
        for line in lines:
            c.drawString(60, y, line)
            y -= 20
        c.save()
        labels[name] = kind

    (HERE / "labels.json").write_text(
        json.dumps({"dataset": "doc_types_v1", "labels": dict(sorted(labels.items()))}, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {len(labels)} files to {OUT}")


if __name__ == "__main__":
    main()
