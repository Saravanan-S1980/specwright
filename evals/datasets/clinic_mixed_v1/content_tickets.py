"""The 60 hand-written support tickets for clinic_mixed_v1.

Each row is (channel, subject, body, tags). Tags name the planted problem the
ticket shows ("P1" ...) and are empty for one-off noise. generate.py strips the
tags before writing the CSV and uses them to build the answer key.

Written by hand on purpose: typos, Hinglish, one-word complaints and long
rambles, with no shared template. Order is mixed so problems aren't clustered.
"""

TICKETS = [
    ("in-app chat", "reminder", "reminder msg aya appointment ke baad. appointment was at 10 and the sms came at 11:40. kya faayda??", ["P1"]),
    ("email", "Charged twice", "charged twice for the same copay. please fix", ["P8"]),
    ("in-app chat", "help", "help", []),
    ("email", "Can't move my appointment", "How do I move my appt? I only see a cancel button. If I cancel will I lose my spot with Dr. Rao? Last time the slot was gone in like 5 minutes.", ["P2"]),
    ("play store", "bad", "bad", []),
    ("email", "OTP", "OTP nahi aa raha, 10 min se wait kar rahi hu. kya karu", ["P5"]),
    ("in-app chat", "Slot problem", "Slot showed 4pm available, I tapped it, got 'no longer available'. Did it three times in a row. Same slot every time.", ["P4"]),
    ("email", "Why can't I add my kids", "I book for my mother and my two kids from my own phone, but the app keeps asking for MY date of birth and I can't add them as separate people. I end up typing their names in the notes box and praying.", ["P3"]),
    ("phone note", "reminder time wrong", "reminder says 3pm app says 2:30 which one is right??", ["P1"]),
    ("in-app chat", "app crashes", "App crashes every time I rotate my phone to landscape. Pixel 7.", []),
    ("email", "Everything is full", "Everything is booked out for the next month. Is there a waitlist or something? I'd happily take a cancellation, I keep refreshing the page every morning like a lunatic.", ["P10"]),
    ("email", "refund", "Cancelled my appointment on the 3rd, refund still not received after 3 weeks. Bank says nothing came. Ticket number? Nobody answers", ["P8"]),
    ("play store", "uninstall", "uninstalling", []),
    ("in-app chat", "reschedule option kahan hai", "reschedule option kahan hai?? sirf cancel dikh raha hai. doctor ne bola tha agle hafte aana but main busy hu", ["P2"]),
    ("email", "No reminder at all, then NEXT DAY", "Got my reminder the NEXT day. Appointment was yesterday. I missed it because I never got told. This is the third time this year and honestly I'm thinking of going to a different clinic.", ["P1"]),
    ("email", "Hindi speaking doctor", "Search for a Hindi speaking doctor gives me everyone. No language filter?? My mother only speaks Hindi and Gujarati.", ["P9"]),
    ("in-app chat", "login code", "login code never arrives. tried 5 times. now it says try again after 24 hours. locked out of my own appointments", ["P5"]),
    ("play store", "Great service", "Great service thanks! Dr. Mehta was lovely.", []),
    ("email", "double booked??", "I have two appointments at the exact same time with two different doctors. 9:30 Tuesday. How did the app allow this", ["P4"]),
    ("email", "Prescription PDF", "The prescription PDF won't download on my iPad, just spins. Works on my phone.", []),
    ("in-app chat", "bacche ka appointment", "bacche ka appointment book karna hai, par app mein sirf mera naam aata hai. beta ka naam kahan daalu", ["P3"]),
    ("email", "Payment page", "Payment page was stuck on a spinner so I pressed Pay again. Now I've been billed twice, two pending charges on my statement. Do I have to call my bank or can you reverse one?", ["P8"]),
    ("phone note", "remindr", "remindr came at 2 am lol who sends reminders at 2am. woke up the whole house", ["P1"]),
    ("email", "Rescheduling", "Wanted to shift my appointment by one day. The only way was to cancel and the next opening with the same doctor was 3 weeks away. Please just add a reschedule button, it's 2026.", ["P2"]),
    ("in-app chat", "UPI?", "Can I pay with UPI", []),
    ("email", "Confirmation but no booking", "Confirmation screen said BOOKED and I even got the email, but my Appointments list is empty. I turned up on Friday and the receptionist had no record of me. I took half a day off work for this. Please tell me what the confirmation number actually means.", ["P4"]),
    ("play store", "notification delay", "Push notification for my appointment came the next morning. Useless.", ["P1"]),
    ("email", "Wheres my refund", "wheres my refund", ["P8"]),
    ("in-app chat", "dentist near me", "Searched 'dentist near me' and got clinics 40 km away at the top. I'm in the city centre. Distance sorting doesn't seem to work.", ["P9"]),
    ("email", "Notify me if someone cancels", "jab koi cancel kare toh mujhe notify karo please. I check the app 10 times a day for an earlier slot with Dr. Iyer.", ["P10"]),
    ("play store", "slow", "app is very slow on my old phone, takes a minute to open", []),
    ("email", "Family account", "family account??", ["P3"]),
    ("in-app chat", "OTP not coming", "I am not getting the OTP when I am on wifi calling. Switch to mobile data and it comes after 8 minutes, by which time it has expired. This happens EVERY time I log in and I've given up on the app and call the clinic instead.", ["P5"]),
    ("email", "Female doctor", "Can't filter by female doctor. I'm only comfortable with a woman gynaecologist and I had to open 14 profiles to find one.", ["P9"]),
    ("in-app chat", "slots show open then fail", "slots show open then fail", ["P4"]),
    ("email", "Delete account", "How do I delete my account and all my data?", []),
    ("email", "paisa kat gaya", "paisa kat gaya do baar, ek hi appointment ke liye. refund kab milega? bank wale bol rahe hain merchant se baat karo", ["P8"]),
    ("phone note", "Wrong time zone?", "I travel for work and since last month all my reminders arrive in some other time zone, like 5 hours off. I land, the reminder says 'your appointment is in 1 hour', and the appointment was this morning. I haven't changed any setting. Could you check?", ["P1"]),
    ("in-app chat", "Clinic phone number", "The clinic phone number on the details page isn't clickable. Had to copy it by hand.", []),
    ("email", "booked for daughter, called by my name", "Booked for my daughter but when we reached the clinic they called out MY name and pulled up MY records. The receptionist was confused, I was confused, we lost 20 minutes. The booking has no field for who the patient is.", ["P3"]),
    ("in-app chat", "no reschedule", "no reschedule", ["P2"]),
    ("play store", "Update broke login", "Last update broke my fingerprint login on Pixel. Have to type password now.", []),
    ("email", "Spelling", "Terms page has a spelling mistake: 'recieve'. Just saying.", []),
    ("email", "cancel and lost slot", "I called the clinic and they said to cancel and rebook. Cancelled, and by the time I tried to book again someone else had taken my slot. So I now have no appointment at all. What was the point of that??", ["P2"]),
    ("play store", "waiting list please", "waiting list option please. every doctor is full until next month", ["P10"]),
    ("in-app chat", "otp otp otp", "otp otp otp!!!", ["P5"]),
    ("email", "Reminder for wrong day", "The reminder said Thursday, my appointment is on Wednesday. Luckily I double checked with the clinic. Not everyone would.", ["P1"]),
    ("in-app chat", "Location", "Why do you need my location? I only want to book a checkup.", []),
    ("email", "Billed twice again", "Charged twice AGAIN. Second time in two months. I've attached both bank messages. I want one refunded and I want to know why this keeps happening.", ["P8"]),
    ("phone note", "sharing login with husband", "My husband and I share one login because there's no way to add a second person, so now I can see his records and he sees mine. Very awkward when it's a gynae visit. Is there a way to add family members?", ["P3"]),
    ("play store", "asdfgh", "asdfgh", []),
    ("email", "can't change time", "cant change time of booking, only delete it", ["P2"]),
    ("in-app chat", "No earlier slots", "No earlier slots ever. Let us join a queue for cancellations or something, I've been waiting for a physio slot since February.", ["P10"]),
    ("email", "Doctor photo", "The photo on Dr. Banerjee's profile is 10 years old. Please update, patients don't recognise her.", []),
    ("in-app chat", "Kids section?", "Do you have a pediatrics section? I couldn't find one.", []),
    ("email", "Confirmed then vanished", "I booked, it said confirmed, I refreshed and the slot was shown as free again and somebody else booked it. Was I booked or not? Nobody could tell me at the desk either.", ["P4"]),
    ("phone note", "Close to useless", "Sms reminder late again", ["P1"]),
    ("email", "Refund after cancellation", "Refund after cancelling is taking forever. The app says 'processing' for 18 days. Mera paisa wapas karo", ["P8"]),
    ("play store", "OTP expired", "OTP arrives after it has expired. Every. Single. Time.", ["P5"]),
    ("in-app chat", "Language", "Please add Tamil", []),
]

assert len(TICKETS) == 60, len(TICKETS)
