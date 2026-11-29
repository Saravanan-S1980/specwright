"""Build doc_types_hard_v1: 15 deliberately ambiguous CareSlot files.

Each one is built to sit near the edge between two types. The label says what
the file really is, and `confusable_with` records which type it could be mistaken
for, so a miss in the confusion table is easy to read.

Run from the repo root:  python evals/datasets/doc_types_hard_v1/generate.py
"""

import json
from pathlib import Path

from datetime import datetime

from docx import Document
from openpyxl import Workbook

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"

# name -> (label, confusable_with, content)
TEXT_FILES = {
    "interview_no_speakers.txt": ("interview", "transcript", """\
Thanks for coming in. How do you usually book your mother's checkups?

I do it on my phone, in the evening, after she's gone to bed. She has three doctors and I keep them in a notebook because the app only lets me see my own appointments.

What's the most annoying thing about that?

Honestly, having to guess. If I pick the wrong name in the notes box the receptionist calls out my name, and my mother doesn't answer to it.

Have you ever missed a visit?

Once. The reminder arrived after we had already left the clinic. I felt terrible, she'd waited weeks for that slot.

What would you change?

Let me add her as her own person. Then everything else follows.
"""),
    "product_sync_looks_like_reqs.md": ("transcript", "requirement", """\
# Product sync, 12 March

Attendees: Maya (product), Dev (engineering), Sana (design), Rohan (sales)

## Decisions

- The system will send reminders in the patient's own time zone. Owner: Dev.
- The booking screen must show who the visit is for before the Confirm button. Owner: Sana.
- The waitlist will be scoped in the sprint after next and must not block the family profiles work.
- Rohan to confirm with Lakeview whether the theme change is a hard requirement for signing.

## Discussion

Maya asked whether the reminder fix could ship alone. Dev said yes, and that the batching change was the larger piece. Sana raised the wrong-chart near-misses and asked that the profile picker be treated as a safety fix, not a nice-to-have. Nobody objected.

## Action items

- Dev: write up the time-zone bug by Friday.
- Sana: mock the profile picker.
- Maya: tell support the dates.
"""),
    "reminder_policy_prose.txt": ("sop", "requirement", """\
How we handle reminder complaints at the front desk

When a patient tells you they never got their reminder, the first thing to do is look at the notification log in the admin tool, because the app sometimes sends it and the phone drops it. If the log shows it was sent, apologise, tell the patient it was sent at the time shown, and offer to read out their next appointments. If the log shows nothing, treat it as our fault: move them to the next free slot with the same doctor without charging a missed-visit fee, and write "no reminder" in the notes field so the weekly report picks it up.

Never promise a patient that it won't happen again. Tell them we've logged it. If the same patient complains twice in a month, pass the case to the front desk lead, who will phone them personally.
"""),
    "export_odd_columns.csv": ("ticket", "idea", """\
ref,reported_by,what_they_said,logged_on,handled
884,P. Nair,"cant cancel from app, button greyed out",2026-03-02,n
885,Sunil,reminder showed up at midnight?? 3rd time,2026-03-02,y
886,,"OTP not coming",2026-03-03,n
887,K. Alvarez,Thanks for fixing my login. all good now.,2026-03-03,y
888,Meena,"booked wrong person, my son not me",2026-03-04,n
889,Walt O.,"font too small, cant read dates",2026-03-04,n
"""),
    "idea_that_reads_like_a_spec.md": ("idea", "requirement", """\
# Smart waitlist

Here's a thought I had in the shower and I think it's a big one. When every slot with a doctor is taken, the patient should be able to tap "Notify me" and we hold their place in a queue. When somebody cancels, the first person in the queue gets a push notification and fifteen minutes to accept. If they don't accept, it passes to the next person. The doctor's page shows how many people are waiting so patients know their odds.

We could also let patients set a window, like "any weekday after 5pm", and we'd only notify them for slots inside it. Clinics could see the queue and use it to decide when to open extra sessions. I'd love to see this in the next release. It would also help the front desk, who keep a paper notebook of people to call.

No idea what it would cost, that's your department.
"""),
    "reqs_pasted_from_email.txt": ("requirement", "idea", """\
Subject: what Lakeview needs from us

Hi team,

Pulling together what the clinic told me on the call. They need the following before they'll go live:

1. The booking confirmation must show the patient's name, not the account holder's.
2. Staff must be able to move an appointment without cancelling it.
3. The schedule export has to open in Excel.
4. Reminders must go out no later than 24 hours and no earlier than 2 hours before the visit.

Anything you can't commit to, tell me by Thursday so I can set expectations.

Thanks,
Rohan
"""),
    "helpdesk_semicolons.csv": ("ticket", "transcript", """\
case_id;opened;customer_message
C-1201;02/03/2026;reminder bahut late aaya yaar
C-1202;02/03/2026;I was charged twice for one visit, please refund
C-1203;03/03/2026;app logs me out every time I switch to messages to read the code
C-1204;03/03/2026;cant find a lady doctor
C-1205;04/03/2026;ok thanks
"""),
    "patient_call_recording.vtt": ("interview", "transcript", """\
WEBVTT

00:00:01.000 --> 00:00:05.000
<v Speaker 1>Can you tell me about the last time you booked an appointment?

00:00:05.500 --> 00:00:14.000
<v Speaker 2>Last Tuesday. I picked a slot at four, it said it wasn't available, and the same slot was still showing. I tried three times.

00:00:14.500 --> 00:00:18.000
<v Speaker 1>What did you do then?

00:00:18.500 --> 00:00:26.000
<v Speaker 2>I rang the clinic. The receptionist said it happens a lot and that I should try the next day.
"""),
    "front_desk_checklist.md": ("sop", "requirement", """\
# Opening checklist

- Log in to the admin tool before 7:45.
- Print the day sheet and put one copy at the nurse station.
- Check the voicemail box. Call back anyone who left a number.
- Make sure there are intake forms on the clipboards.
- Never leave the cash drawer open when the desk is unattended.
- If the schedule looks wrong, ring the clinic manager, not the app support line.
"""),
    "retro_bullets.txt": ("transcript", "idea", """\
Retro, week 11

went well
- reminder fix shipped, support chats about late SMS down
- Sana's profile picker mock got a thumbs up from the clinics

went badly
- two double bookings slipped through before the slot lock
- nobody owned the OTP email fallback

actions
- Dev to own OTP fallback
- Maya to ask Karthik for the chat counts by Friday
"""),
    "one_line_vague.txt": ("idea", "ticket", "Could we do something about people cancelling at the last minute?\n"),
}


def build_docx() -> None:
    doc = Document()
    doc.add_heading("Family profiles: user stories", level=1)
    for story in (
        "As a parent, I want to add my children as profiles so that the clinic sees their names, not mine.",
        "As an adult child, I want to book for my mother so that I can manage her visits from my phone.",
        "As a front desk worker, I want the schedule to show the patient's name so that I open the right chart.",
        "As an account holder, I want to remove a profile so that old relatives don't clutter the list.",
    ):
        doc.add_paragraph(story)
    doc.save(FILES / "family_profiles_stories.docx")


def build_office() -> dict[str, tuple[str, str]]:
    """Excel and Word files that sit near the edge of two types (session 13)."""
    # An idea backlog that looks like a helpdesk export: ids, a status, a "requested by".
    wb = Workbook()
    ws = wb.active
    ws.title = "Requests"
    ws.append(["Ref", "Requested by", "Status", "Request", "Votes"])
    for r in [
        ("R-17", "Lakeview Clinic", "Open", "Please let us show our own logo in the app header", 8),
        ("R-18", "Priya S.", "Open", "Add a way to book for my mother without sharing my login", 15),
        ("R-19", "Front desk", "Planned", "Print a day sheet of arrivals", 5),
        ("R-20", "Dev", "Open", "Offer a text-only mode for slow connections", 3),
    ]:
        ws.append(list(r))
    wb.save(FILES / "request_tracker.xlsx")

    # A ticket export that reads like feature requests, with odd column names.
    wb = Workbook()
    ws = wb.active
    ws.title = "Log"
    ws.append(["Case Ref", "Reporter", "What happened", "Logged"])
    for r in [
        (9001, "patient", "I wish I could see the doctor's photo before booking, I booked the wrong one", datetime(2026, 3, 9)),
        (9002, "patient", "Reminder said 9am but my slot was 9:30, I left home early for nothing", datetime(2026, 3, 9)),
        (9003, "parent", "Cannot add my son, only me. Please fix", datetime(2026, 3, 10)),
        (9004, "clinic", "Schedule shows my name instead of the patient name, we pulled the wrong chart", datetime(2026, 3, 11)),
    ]:
        ws.append(list(r))
    wb.save(FILES / "case_log_wide.xlsx")

    # Internal minutes whose speakers talk like customers: close to an interview.
    doc = Document()
    doc.add_heading("Front desk huddle", level=1)
    for who, said in [
        ("Asha", "Patients keep telling me the app never warned them about the new slot rules."),
        ("Priya", "My mother can't use it at all. I book everything for her over the phone."),
        ("Asha", "So we're doing the booking by hand. Honestly it takes twice as long."),
        ("Dev", "Noted. I'll raise it in the product sync."),
    ]:
        doc.add_paragraph(f"{who}: {said}")
    doc.save(FILES / "front_desk_huddle.docx")
    return {
        "request_tracker.xlsx": ("idea", "ticket"),
        "case_log_wide.xlsx": ("ticket", "idea"),
        "front_desk_huddle.docx": ("transcript", "interview"),
    }


def main() -> None:
    FILES.mkdir(exist_ok=True)
    labels, confusable = {}, {}
    for name, (label, other, content) in TEXT_FILES.items():
        (FILES / name).write_text(content, encoding="utf-8")
        labels[name], confusable[name] = label, other
    build_docx()
    labels["family_profiles_stories.docx"] = "requirement"
    confusable["family_profiles_stories.docx"] = "idea"
    for name, (label, other) in build_office().items():
        labels[name], confusable[name] = label, other
    assert len(labels) == 15, len(labels)
    out = {"dataset": "doc_types_hard_v1", "labels": dict(sorted(labels.items())),
           "confusable_with": dict(sorted(confusable.items()))}
    (HERE / "labels.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(labels)} files")


if __name__ == "__main__":
    main()
