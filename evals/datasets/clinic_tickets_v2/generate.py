"""Generate golden dataset v2: 200 synthetic support tickets, honest noise.

Fictional product: CareSlot, a clinic appointment-booking app.
We plant 8 known problems at different frequencies, then mix in 88 one-off
noise tickets. Because we know the answer, we can score the synthesis stage:
how many of the 8 does it find, and does it rank the frequent ones higher?

Run:  python generate.py   (writes tickets.csv and planted_problems.json)
The output is committed, so evals are reproducible. Seed is fixed.

What changed from v1: the 8 planted problems are identical. The noise is now 88
distinct topics, each used once. v1 drew noise from 15 templates, so one
"noise" theme repeated ~6 times and became a real problem. See ADR 0005.
"""

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)
HERE = Path(__file__).parent

CLINICS = ["Lakeview Family Clinic", "Northside Pediatrics", "Greenfield Dental",
           "City Heart Centre", "Riverside Skin Clinic", "Hillcrest Ortho"]
DOCTORS = ["Dr. Mehta", "Dr. Alvarez", "Dr. Chen", "Dr. Okafor", "Dr. Rao", "Dr. Lindqvist"]
TIMES = ["9:30 AM", "10:15 AM", "11:00 AM", "2:45 PM", "4:30 PM", "6:00 PM"]
CHANNELS = ["email", "in-app chat", "app store review", "phone (transcribed)"]


def fill(template: str) -> str:
    return template.format(
        clinic=random.choice(CLINICS),
        doctor=random.choice(DOCTORS),
        time=random.choice(TIMES),
        n=random.randint(2, 5),
    )


# id, title, expected frequency, severity, phrasings
PLANTED = [
    ("P1", "Appointment reminders arrive late or at the wrong time", 30, "high", [
        ("Reminder came after my appointment",
         "Got the SMS reminder for my {time} slot with {doctor} about an hour AFTER the appointment. Missed it and got charged a no-show fee."),
        ("Wrong time in reminder",
         "The reminder text says my visit at {clinic} is at a different time than what the app shows. Which one is right??"),
        ("Reminder timing is off",
         "Reminders keep showing up late. I travel between cities and I think it's using the wrong time zone."),
        ("No-show fee unfair",
         "You charged me a no-show fee but your reminder arrived when I was supposed to already be at {clinic}. Please refund."),
        ("Notification delay",
         "Push notification for my appointment with {doctor} came the next morning. Useless."),
    ]),
    ("P2", "No way to reschedule; cancelling to rebook loses the slot", 22, "high", [
        ("How do I reschedule?",
         "I need to move my appointment with {doctor} by a day. Only option is cancel. If I cancel will I lose my spot?"),
        ("Lost my slot",
         "Cancelled my {time} booking to pick a new time and by then all slots at {clinic} were gone for {n} weeks. Please add a reschedule button."),
        ("Reschedule option missing",
         "Every other booking app lets you change the time. Why do I have to cancel and start over?"),
        ("Rebooking is painful",
         "Had to cancel and rebook {n} times this month because my shifts change. Each time I fill the whole form again."),
    ]),
    ("P3", "Payment charged twice when the app times out at checkout", 18, "critical", [
        ("Charged twice",
         "The payment screen froze, I tapped pay again and now I see two charges for the same consult at {clinic}."),
        ("Double payment",
         "App said 'something went wrong' at checkout but my card was charged. Tried again, charged again. Need a refund for one."),
        ("Duplicate charge on my card",
         "My bank statement shows the consultation fee twice on the same day. Only one appointment was booked."),
        ("Payment timeout",
         "Checkout spins forever on mobile data then fails, but money is gone. This happened {n} times."),
    ]),
    ("P4", "Doctor search ignores the language-spoken filter", 14, "medium", [
        ("Language filter not working",
         "I filtered for doctors who speak Tamil and it still shows everyone, including {doctor} who doesn't."),
        ("Need doctor who speaks my language",
         "Booked for my mother using the Hindi filter. The doctor at {clinic} only spoke English. She couldn't explain her symptoms."),
        ("Search filters broken",
         "Language filter seems to do nothing. Results are identical with or without it."),
    ]),
    ("P5", "Can't book for family members from one account", 10, "medium", [
        ("Booking for my child",
         "I want to book a visit for my son at {clinic} but the form only takes my own details. Do I need a separate account for a {n} year old?"),
        ("Family profiles",
         "I manage appointments for both my parents. Logging in and out of three accounts is exhausting. Please add family members."),
        ("Book for someone else",
         "There's no way to book on behalf of my wife. The confirmation goes to me and the clinic has my name, not hers."),
    ]),
    ("P6", "Video consult link fails on Android in-app browser", 8, "high", [
        ("Video call won't open",
         "Tapped 'Join video consult' for my {time} appointment and got a blank screen. Using a Samsung phone."),
        ("Can't join teleconsult",
         "Video link opens inside the app and asks for camera permission forever. Had to call the clinic instead. Android 14."),
        ("Video consult broken on Android",
         "My husband's iPhone joins fine but my Android just shows a spinner on the video consult page."),
    ]),
    ("P7", "Prescription PDF downloads blank or won't open", 6, "medium", [
        ("Prescription is blank",
         "{doctor} said the prescription is in the app. The PDF downloads but every page is blank."),
        ("Cannot download prescription",
         "Pharmacy needs the prescription from my visit at {clinic}. Download button does nothing."),
    ]),
    ("P8", "Clinic staff can't see notes patients add when booking", 4, "medium", [
        ("Notes ignored",
         "I wrote in the booking notes that I need wheelchair access. The receptionist at {clinic} said they never see those notes."),
        ("Does the clinic read my notes?",
         "I added my allergy details in the notes field. {doctor}'s assistant had no idea. What's the point of that field?"),
    ]),
]

# 88 one-off noise tickets. Every entry is its own topic, and each is used
# exactly once. That is what "noise" means: a single customer with a single
# question, not a pattern. If two entries could be filed under one problem,
# one of them is wrong. Keep subjects static so they stay unique after fill().
NOISE = [
    ("Forgot password", "I can't log in, reset email never arrives. Checked spam."),
    ("Change phone number", "I have a new number. How do I update it in my profile?"),
    ("Thank you to my doctor", "{doctor} was wonderful. Please pass on my thanks."),
    ("Insurance question", "Does {clinic} accept my insurance? The app doesn't say."),
    ("Dark mode please", "Would love a dark mode. The white screen is harsh at night."),
    ("Delete my account", "Please delete my account and data."),
    ("App slow today", "Everything is loading slowly today. Is there an outage?"),
    ("Receipt for claim", "Where can I find an itemised receipt for my employer claim?"),
    ("Wrong clinic address", "The map pin for {clinic} is on the wrong street."),
    ("Rating a doctor", "How do I leave a review for {doctor}?"),
    ("Referral letter", "My GP gave me a referral letter. Where do I upload it?"),
    ("Promo code not working", "The WELCOME10 code says invalid."),
    ("Where are my blood test results", "I gave blood at {clinic} last week. Where do the results show up?"),
    ("Waiting room delay", "I waited 90 minutes past my slot. Can the app show live waiting times?"),
    ("Typo on confirmation screen", "The confirmation screen says 'Apponitment confirmed'. Small thing, but it looks sloppy."),
    ("Home screen widget", "A widget on my home screen showing my next visit would be great."),
    ("Apple Watch app", "Any plans for an Apple Watch app?"),
    ("Crash on iPad rotation", "The app closes by itself when I rotate my iPad to landscape on the profile page."),
    ("Newsletter unsubscribe", "The monthly health newsletter keeps coming. I can't find an unsubscribe link."),
    ("Gift voucher", "Can I buy a consultation voucher as a birthday gift for my brother?"),
    ("Old doctor photo", "{doctor}'s photo in the app looks about fifteen years old."),
    ("Text size too small", "The text is tiny on my phone. Is there a setting to make it bigger?"),
    ("Sick note for employer", "I need a medical certificate for work. Can the doctor upload one?"),
    ("Clinic Wi-Fi", "Does {clinic} have guest Wi-Fi? I couldn't find a password anywhere."),
    ("Clinic hours on Sunday", "What time does {clinic} close on Sundays?"),
    ("Huawei phone", "I can't find the app in AppGallery on my Huawei phone."),
    ("Terms of service email", "I got an email saying the terms changed. What exactly changed?"),
    ("Counselling service", "Do you offer mental health counselling? I only see general doctors."),
    ("Antenatal packages", "Does {clinic} have a package for antenatal care?"),
    ("Cough syrup and blood pressure pills", "Which cough syrup is safe with my blood pressure tablets?"),
    ("Fax number", "My old employer wants a fax number for the clinic. Do you have one?"),
    ("Organ donor registration", "Can I register as an organ donor through the app?"),
    ("Job application", "Are you hiring front desk staff? Where do I send my CV?"),
    ("Press enquiry", "I'm a journalist writing about digital health. Who should I contact?"),
    ("Sales pitch", "We offer a cheaper SMS gateway for apps like yours. Can we book a call?"),
    ("Left my umbrella", "I left a blue umbrella at {clinic} on Tuesday. Has anyone handed it in?"),
    ("Charity donation", "I'd like to donate to the clinic's patient fund. Who do I pay?"),
    ("App takes too much storage", "The app uses 400 MB on my phone. Why is it so big?"),
    ("Flu shot stock", "Does {clinic} have flu vaccines in stock this month?"),
    ("Pediatric age limit", "At what age does {clinic} stop seeing children?"),
    ("Alexa skill", "Is there an Alexa skill so I can ask when my next visit is?"),
    ("Emergency number", "Which number should I call if something happens after hours?"),
    ("Mask policy", "Are masks still required inside {clinic}?"),
    ("Teeth whitening price", "How much does teeth whitening cost at Greenfield Dental?"),
    ("Wrong title in emails", "Your emails call me 'Mr' but I'm Ms. Where can I fix that?"),
    ("Hotline hold music", "The clinic phone line plays the same 10 second loop while you wait. It's driving me mad."),
    ("Quit smoking programme", "Does the app have a programme to help me stop smoking?"),
    ("Apple Health sync", "Can the app read my step count from Apple Health?"),
    ("Sleep apnea clinic", "Do you have a sleep clinic? My partner says I stop breathing at night."),
    ("Custom insoles timing", "How long do custom insoles take at Hillcrest Ortho?"),
    ("Dental X-ray copies", "Can I get a copy of my dental X-rays to take to another dentist?"),
    ("Nurse never called back", "A nurse said she'd call me back about my cholesterol and nobody did."),
    ("Front desk made my account", "The clinic made an account for me at the desk and now I can't register with my own email."),
    ("Pollen count", "Could the app show the local pollen count? My hay fever is brutal."),
    ("Using the app abroad", "I'm moving overseas for a year. Will the app still work there?"),
    ("Beta programme", "How do I join the beta programme for new features?"),
    ("Chatbot gave a useless answer", "I asked the in-app chatbot a question and it just said 'consult a doctor'."),
    ("QR code check-in", "Could I check in at the kiosk by scanning a QR code?"),
    ("Records transfer abroad", "I'm moving to Canada. How do I transfer my records to a new doctor there?"),
    ("Renting the community room", "Can we rent the community room at {clinic} for a weekly yoga class?"),
    ("Phone number shown in full", "My full phone number is visible on the confirmation screen. Shouldn't it be masked?"),
    ("Why does the app want my location", "The app asks for my location on first launch. Why does it need it?"),
    ("Privacy link broken", "The privacy policy link in the website footer gives a 404."),
    ("Old iPhone not supported", "The app says to update iOS but my phone can't go any higher."),
    ("Too many rating prompts", "The app asks me to rate it every time I open it."),
    ("Screenshots blocked", "I can't take a screenshot of my booking. Is that on purpose?"),
    ("Research recruitment", "I'm a university researcher. Can we recruit patients for a sleep study?"),
    ("Someone else's visit on my list", "My upcoming visits include one for a person I've never heard of."),
    ("Old visits missing", "My history only goes back to 2024. I saw {doctor} in 2022."),
    ("Website on Firefox", "The booking website renders as a blank page in Firefox."),
    ("Note for the nurse", "Please wish the nurse with the red glasses a happy birthday from me."),
    ("Phone charger in waiting room", "A charging point in the waiting room would be so helpful."),
    ("Dental floss brand", "Which dental floss brand does Dr. Alvarez recommend?"),
    ("Laser hair removal", "Does Riverside Skin Clinic do laser hair removal?"),
    ("Do you sell glasses", "Can I buy prescription glasses through the app?"),
    ("Name pronunciation", "Could there be a field where I can tell staff how to pronounce my name?"),
    ("Can't copy booking text", "I can't select and copy the booking reference to paste into an email."),
    ("Hearing test for kids", "Do you do hearing tests for toddlers?"),
    ("Long-time patient", "I've been a patient at {clinic} for ten years. Is there anything for long-time patients?"),
    ("Waiting room is cold", "The waiting room at {clinic} is freezing. Could someone turn the heating up?"),
    ("Taxi for elderly patients", "Can the clinic arrange a taxi for elderly patients with no family nearby?"),
    ("Heart health webinar", "Is City Heart Centre running a webinar on blood pressure soon?"),
    ("Guard sent me away from parking", "A guard at {clinic} told me I couldn't park there, even with an appointment."),
    ("Invoice from a clinic I never visited", "I got a bill from a clinic I have never been to."),
    ("Stickers for kids", "My daughter wants to know if the nurses give out stickers."),
    ("Physio recommendation", "Can you recommend a good physiotherapist near {clinic}?"),
    ("Post-visit survey too long", "The survey after my visit had 40 questions. Nobody will finish that."),
    ("Sunscreen advice", "Which SPF should I use on my face after a skin check at Riverside?"),
]

assert len(NOISE) == 88, len(NOISE)  # the dataset promises exactly 88 noise tickets


def main() -> None:
    rows = []
    truth = []
    for pid, title, count, severity, phrasings in PLANTED:
        for _ in range(count):
            subject, body = random.choice(phrasings)
            rows.append({"pid": pid, "subject": fill(subject), "body": fill(body)})
        truth.append({"id": pid, "title": title, "expected_count": count,
                      "severity": severity})

    noise_count = 200 - len(rows)
    assert noise_count == len(NOISE)
    # Each noise pair is used exactly once. No random.choice here: that is
    # what caused v1's repeats.
    for subject, body in NOISE:
        rows.append({"pid": None, "subject": fill(subject), "body": fill(body)})

    random.shuffle(rows)
    start = datetime(2026, 9, 1, 8, 0)
    out = []
    for i, r in enumerate(rows, start=1):
        tid = f"T-{i:04d}"
        if r["pid"]:
            next(t for t in truth if t["id"] == r["pid"]).setdefault("ticket_ids", []).append(tid)
        out.append({
            "ticket_id": tid,
            "created_at": (start + timedelta(hours=random.randint(0, 24 * 60))).isoformat(timespec="minutes"),
            "channel": random.choice(CHANNELS),
            "subject": r["subject"],
            "body": r["body"],
        })
    out.sort(key=lambda r: r["created_at"])

    with open(HERE / "tickets.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        writer.writeheader()
        writer.writerows(out)

    with open(HERE / "planted_problems.json", "w", encoding="utf-8") as f:
        json.dump({"dataset": "clinic_tickets_v2", "total_tickets": len(out),
                   "noise_tickets": noise_count, "problems": truth}, f, indent=2)

    print(f"Wrote {len(out)} tickets, {len(truth)} planted problems, {noise_count} noise")


if __name__ == "__main__":
    main()
