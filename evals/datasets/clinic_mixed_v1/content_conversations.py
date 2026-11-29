"""Interviews and meeting notes for clinic_mixed_v1.

One turn per line, as "Speaker: text". A trailing {P1,P3} tag marks the planted
problems that turn shows; generate.py strips it before writing the file and uses
it to build the answer key. Turns with no tag are small talk, questions, or
things unrelated to any planted problem.
"""

INTERVIEW_ANANYA = """\
Interviewer: Thanks for making time, Ananya. Tell me how you usually book at the clinic.
Ananya: Mostly on the app, late at night after my shift. I'm a nurse, so my days are all over the place.
Interviewer: What does a normal booking look like?
Ananya: Open the app, pick the doctor, scroll for a slot. It's fine until the last step.
Interviewer: What happens at the last step?
Ananya: I pick a slot, tap confirm, and about half the time it says the slot is no longer available. It was right there on the screen a second ago. {P4}
Interviewer: And then?
Ananya: I go back, the same slot is still showing as free, I try again, same error. Once I did that four times and then gave up and called the clinic. {P4}
Interviewer: Do you get a reminder before the visit?
Ananya: Yes, an SMS. Well, sometimes. Last month it arrived two hours after my appointment had started. {P1}
Interviewer: How did that feel?
Ananya: Honestly, I stopped trusting them. Now I put everything in my own calendar and ignore the app's reminders. {P1}
Interviewer: Have you ever needed to change an appointment?
Ananya: All the time, because of my shifts. And that's the worst part, there's no way to reschedule. {P2}
Interviewer: What do you do instead?
Ananya: Cancel and book again. But the slot I wanted goes to somebody else in the meantime. Twice I ended up with nothing for three weeks. {P2}
Interviewer: Did you think about calling the clinic?
Ananya: I did, they said exactly that, cancel and rebook. I said that's a bad system, and the lady agreed with me. {P2}
Interviewer: Okay. Is there anything you do like?
Ananya: The doctor profiles are good. I like seeing qualifications and the photo.
Interviewer: Anything about logging in?
Ananya: The login is fine on mobile data. On wifi the OTP sometimes takes ten minutes. {P5}
Interviewer: Ten minutes?
Ananya: By the time it comes, it's expired. I've learned to turn wifi off before I log in. {P5}
Interviewer: When you can't get a slot, what do you do?
Ananya: Check back every morning. I wish it would just tell me when something opens up with Dr. Rao. {P10}
Interviewer: Like a waitlist?
Ananya: Yes. Exactly like a waitlist. I'd put my name down for any cancellation in the next two weeks. {P10}
Interviewer: Do you book for other people?
Ananya: Not really, only me.
Interviewer: Do you share your phone with anyone?
Ananya: No.
Interviewer: How do you find new doctors?
Ananya: Word of mouth, mostly. Then I look them up in the app.
Interviewer: What would you change first if you could?
Ananya: Reschedule button. Easy. Then fix the slots that disappear. {P2,P4}
Interviewer: If I gave you a magic wand for one more thing?
Ananya: Make the reminder arrive when it says it will. {P1}
Interviewer: Anything else you want to tell us?
Ananya: Just that I want to keep using it. When it works it's quicker than calling.
Interviewer: Thank you, that's really helpful.
Ananya: Sure, happy to help.
Interviewer: One last thing. Did you ever use the in-app chat?
Ananya: Once. They replied the next day, which is fine for a billing question, not fine for a booking.
Interviewer: Understood. We'll be in touch.
"""

INTERVIEW_WALTER = """\
Interviewer: Good morning Mr. Okafor. Thanks for talking with us. How long have you been a patient at the clinic?
Walter: Eleven years. Since before the app.
Interviewer: And how did you start using the app?
Walter: My granddaughter put it on my phone. She said it would save me the phone queue.
Interviewer: Has it?
Walter: When I can read it, yes.
Interviewer: Can you say more about reading it?
Walter: The writing is tiny. I've got a big phone already and I turn the text size up in the settings, and the app ignores it. {P6}
Interviewer: So the text stays small?
Walter: Small and grey. Light grey on white. I hold it up to the window to see the times. {P6}
Interviewer: Which screens are hardest?
Walter: The calendar. The little numbers for the days. I pressed the wrong day twice and booked myself for the 18th instead of the 13th. {P6}
Interviewer: What happened?
Walter: I didn't notice until the clinic called to ask where I was. I felt very foolish. {P6}
Interviewer: Do you have anyone who helps you?
Walter: My granddaughter, when she visits. Otherwise I ask the girl at the front desk to read the screen.
Interviewer: Tell me about reminders.
Walter: I get a message, sometimes. Once it came after the appointment. I only know because I'd already gone. {P1}
Interviewer: What do you do now?
Walter: I write the date in my diary. I don't wait for the phone. {P1}
Interviewer: And logging in?
Walter: They send a code. Sometimes it takes so long I forget what I was doing. {P5}
Interviewer: Do you ever have to type it from memory?
Walter: Yes, you have to switch to the messages and back, and then the app has logged me out again. I've done that five times in a row. {P5}
Interviewer: What about changing an appointment?
Walter: I had to move my blood pressure check. I looked everywhere for 'change'. There's only 'cancel'. {P2}
Interviewer: So what did you do?
Walter: I rang the clinic and the lady moved it herself. She said the app can't do it. {P2}
Interviewer: Ok. Anything that works well?
Walter: Being able to see my past visits. I like that.
Interviewer: And the doctor information?
Walter: Fine, but again, I can't read the small print. {P6}
Interviewer: Would a bigger font help?
Walter: A bigger font and darker writing. That's it. That's all I want. {P6}
Interviewer: Do you use the app for anything besides booking?
Walter: To look at the test results. They come as a PDF and that I can zoom.
Interviewer: How often do you go to the clinic?
Walter: Every two months, for my pressure. And whenever the knee acts up.
Interviewer: What do you do when there's no free slot?
Walter: I ring up. They usually squeeze me in. I don't use the app for that.
Interviewer: Have you ever tried the chat?
Walter: What chat?
Interviewer: Never mind. Anything else before we finish?
Walter: Tell them to make the writing bigger. Please. {P6}
Interviewer: I will. Thank you, Mr. Okafor.
Walter: You're welcome.
"""

INTERVIEW_DEEPA = """\
Interviewer: Deepa, thanks for joining. You're booking for your family, is that right?
Deepa: Yes. Me, my husband, my two boys, and my mother-in-law, who lives with us.
Interviewer: How do you do that in the app?
Deepa: Badly. There's one account per phone number and it's treated as one person. {P3}
Interviewer: What happens when you book for one of the boys?
Deepa: I have to put his name into a notes box. The booking itself says Deepa Nair, my date of birth. {P3}
Interviewer: And at the clinic?
Deepa: They call out Deepa. I stand up, then I say no, it's for Arjun. They've pulled up my records instead of his. {P3}
Interviewer: How often does that happen?
Deepa: Maybe every third visit. Once the doctor started to prescribe for me, not him. {P3}
Interviewer: That sounds stressful.
Deepa: It's the records that worry me. Wrong history in front of a doctor, that's not a small thing. {P3}
Interviewer: Have you tried making separate accounts?
Deepa: The kids don't have phone numbers. And my mother-in-law doesn't use a phone. I'm using mine for all of them. {P3}
Interviewer: What would your ideal setup be?
Deepa: One login, and a list of people under it. Pick who the visit is for. Like a streaming app with profiles. {P3}
Interviewer: Okay. Tell me about reminders.
Deepa: With five people the reminders are a mess. I get one for each, but they don't say who it's for. {P1}
Interviewer: And do they arrive on time?
Deepa: Not always. Arjun's vaccination reminder came the evening after. We had already missed the slot and the next one was in three weeks. {P1}
Interviewer: Three weeks!
Deepa: Pediatricians are always full. That's the other thing. There's never a gap and nobody tells you when one opens. {P10}
Interviewer: What do you do?
Deepa: I check the app during lunch, every day. If someone cancels I'm usually too late. I wish there was a list I could sit on. {P10}
Interviewer: Did the booking process ever fail?
Deepa: Yes. Last week I picked 5pm, pressed confirm, and it said sorry that slot isn't available. I'd chosen it two minutes before. {P4}
Interviewer: And then?
Deepa: Went back and it was still showing. Pressed again. It worked on the third go but I wasn't sure I'd not booked three times. {P4}
Interviewer: Did you get three confirmations?
Deepa: One. But I checked my list twice to be sure.
Interviewer: How about the login?
Deepa: I only log in rarely, it remembers me. When I changed phones, the code took forever. {P5}
Interviewer: Do you use the clinic's phone line too?
Deepa: When the app fails me, yes.
Interviewer: Do you pay inside the app?
Deepa: Yes, by card. No problems so far.
Interviewer: And how do you find the doctors?
Deepa: The pediatrician I've had since Arjun was born. I don't search.
Interviewer: If you could change one thing?
Deepa: Let me add my family. Everything else I can live with. {P3}
Interviewer: Is there a feature you'd pay for?
Deepa: Family profiles, easily. Even a small monthly fee.
Interviewer: Good to know. Anything else?
Deepa: Please tell the team the receptionists are lovely. It's the app that lets them down.
Interviewer: I'll pass that on. Thanks, Deepa.
"""

INTERVIEW_PRIYA = """\
Interviewer: Priya, you run the front desk. Walk me through a normal morning.
Priya: Doors open at eight. First hour is check-ins, phones, and the walk-ins who say they booked on the app but don't appear on my screen.
Interviewer: How often is that?
Priya: Two or three a day. They show me a confirmation on their phone and I have nothing in the system. {P4}
Interviewer: What do you do?
Priya: Ask for the confirmation code, search around, and if I can't find it I just squeeze them in. It's embarrassing for everyone. {P4}
Interviewer: Any pattern?
Priya: It's the same thing. They tapped confirm, got an error, tried again, and one of the tries went through twice, or not at all. And I have two bookings for one patient at the same time. {P4}
Interviewer: Tell me about cancellations.
Priya: That's my other pain. People can't reschedule in the app. They cancel and try to rebook, and then call me crying because the slot has gone. {P2}
Interviewer: How do you handle that?
Priya: I move it for them in the admin screen. It takes me two minutes, but it's the fifth time today. {P2}
Interviewer: How many a week?
Priya: Maybe forty. We should not be doing forty phone calls for something a button could do. {P2}
Interviewer: What about older patients?
Priya: Oh, they're the ones who can't read the screen. They come to the desk holding their phone out to me. Can I read this for you, they ask. {P6}
Interviewer: What can't they read?
Priya: Everything is small and pale. One gentleman picked the wrong date on the calendar and showed up on a Thursday for a Tuesday booking. It's the font size. {P6}
Interviewer: What about the people who book for family?
Priya: A lot of mums. They book a child and the record says mum. I catch it about half the time. {P3}
Interviewer: And when you don't catch it?
Priya: Wrong chart gets opened. We've had two near-misses with allergies. {P3}
Interviewer: That's serious.
Priya: It is. I've told the manager more than once.
Interviewer: Do patients bring up login problems?
Priya: Constantly. 'The code didn't come.' I tell them to wait, turn off wifi, try again. {P5}
Interviewer: Do you track how often?
Priya: I made a tally on a sticky note last week. Twenty-three in five days. {P5}
Interviewer: What about reminders?
Priya: Patients say they didn't get them, or got them after. That's a no-show for us, which is money. {P1}
Interviewer: Any clue why?
Priya: No idea. I just see the empty chair.
Interviewer: Do patients ask about waiting for a cancellation?
Priya: All the time. We keep a paper list at the desk, honestly, because there's nothing in the app. {P10}
Interviewer: A paper list?
Priya: A notebook. If someone cancels I ring the next name. It works but it's me, not the system. {P10}
Interviewer: What do patients like?
Priya: They like that they can see their doctor's profile and get a confirmation.
Interviewer: And what do you wish the app did for you?
Priya: Fewer phone calls. That's it.
Interviewer: If you could pick the top three fixes?
Priya: Reschedule, family members, and the confirmation that doesn't confirm. {P2,P3,P4}
Interviewer: Thanks, Priya.
"""

MEETING_PRODUCT_SYNC = """\
Maya: Okay, product sync, week of the 9th. We have four things. Reminders, family accounts, the waitlist idea, and Rohan wants five minutes on Lakeview.
Dev: Reminders first. I pulled the SMS provider logs. About one in five reminders is going out more than an hour after its scheduled time. {P1}
Maya: Why?
Dev: We send them in one big batch at the top of the hour. The provider queues them and the tail end can take two hours on busy mornings. {P1}
Maya: So the 10am appointment might get the reminder at 11:40. {P1}
Dev: Yes. And separately we store times in UTC and the reminder text formats them with the server's time zone, not the patient's. That's the wrong-time ones. {P1}
Maya: Support has a pile of tickets on both of those.
Dev: I'm not surprised.
Maya: Okay, owner for that? Dev, you. Spike this sprint.
Dev: Fine.
Maya: Family accounts. Sana, where are we?
Sana: Requirements doc is drafted. The problem statement is simple: one phone number equals one person today, and parents book for kids by typing the name in a notes box. {P3}
Maya: And that causes the wrong-record thing.
Sana: Yes. Reception opens the parent's chart instead of the child's. We have two near-misses logged. {P3}
Maya: That's the one I'm most worried about. Can we ship a first version in the next release?
Sana: Profiles under one login, pick the patient at booking. Three weeks of work.
Maya: Do it.
Maya: Waitlist. This came up in the support review too. Who's heard it?
Sana: Interviews, tickets, the front desk keeps a paper notebook. {P10}
Dev: Technically it's simple. Waitlist table, notify on cancel. The tricky part is what 'notify' means and who gets the slot first. {P10}
Maya: Parking it for the sprint after next. Sana, scope it.
Sana: Will do.
Rohan: Can I talk about Lakeview?
Maya: Go ahead.
Rohan: Lakeview Clinics will not sign unless the booking app uses their brand blue. Their director told me three times it's a dealbreaker. Three times! {RH1}
Maya: Is it in the contract?
Rohan: No, but she was really loud about it. She also wants the logo bigger on the confirmation screen. {RH1}
Dev: That's a theme change, a day or two.
Maya: How many other clinics asked?
Rohan: None. Just her. {RH1}
Maya: Then I'm not putting it ahead of reminders. Park it, Rohan, we'll see if anybody else asks.
Rohan: She's going to be unhappy.
Maya: Noted.
Sana: Can I flag one more thing? A few people said the reschedule thing is still a problem. {P2}
Maya: Reschedule. Right. That's on the list. Everyone I speak to says they cancel and then lose the slot. {P2}
Dev: It's a slot-hold problem. The cancel frees the slot immediately and anyone can grab it. {P2}
Maya: And the booking errors?
Dev: Different issue. Two people tap the same slot at once, we don't lock it, the second gets an error, and sometimes the first is saved twice. {P4}
Maya: Support says it's causing double bookings. {P4}
Dev: It is. I'll write that up as a bug, separate from reminders.
Maya: Okay. Anything else? No? Thanks everyone.
"""

MEETING_ESCALATION = """\
Meera: Welcome to the support escalation review for the month. I've got the top escalations from the tracker.
Meera: First, bookings that don't show at the front desk. We had 31 this month. Patients show a confirmation, reception has nothing. {P4}
Karthik: I looked at six of those. Three were double submits, where the confirm button was tapped twice and one request failed halfway. {P4}
Meera: Is anyone double-booked as a result?
Karthik: Yes. Seven patients have two appointments at the same time with different doctors. {P4}
Meera: Fix owner?
Karthik: Dev. Needs a lock on the slot while a booking is in progress. {P4}
Meera: Second, OTP. Support got 140 chats this month about codes. {P5}
Karthik: Same pattern. Codes take more than five minutes on wifi calling and some carriers. Expired before arrival. {P5}
Meera: Can we extend the expiry?
Karthik: Possible, but security wants it at five. We could offer email as a backup.
Meera: Add that to the list.
Meera: Third, the cancel-and-lose-slot cases. We had 22 escalations from people who cancelled to reschedule and then couldn't get a slot back. {P2}
Karthik: Two threatened to leave the clinic over it. {P2}
Meera: Does the front desk have a workaround?
Karthik: They move it in the admin tool. But the app has no reschedule so it all goes to the phones. {P2}
Meera: Fourth, reminders. {P1}
Karthik: 18 escalations, about half 'late', half 'wrong time'. We know why, engineering is on it. {P1}
Meera: Okay. Fifth is the one Dilip is angry about.
Dilip: I've brought up the weekly schedule export about six times. I'm annoyed. Our clinic manager at the Eastside branch can't get a printable weekly schedule out of the portal. {RH2}
Meera: How many clinics have asked?
Dilip: Well, only hers. But she emails me every Monday. Very upset. Calls it unacceptable. {RH2}
Karthik: Can she screenshot it?
Dilip: She says screenshots are unprofessional. She also wants it in landscape and with her logo. {RH2}
Meera: Has any patient raised it?
Dilip: It's not a patient thing. It's her. {RH2}
Meera: I'll log it as a feature request with one requester. We can't prioritise that over reliability.
Dilip: She'll escalate to the director.
Meera: Then she escalates. It's one clinic.
Meera: Next, parents booking for kids. We had two chart mix-ups reach the clinic's complaints desk. {P3}
Karthik: Both were bookings made by a parent where the patient's name was only in a notes field. {P3}
Meera: That one goes to product. They know about it.
Meera: Waitlist. We keep hearing 'can I join a list'. Count? {P10}
Karthik: About 35 chats this month. And front desk staff say they keep a notebook. {P10}
Meera: Log it for product with the chat count.
Karthik: Will do.
Meera: Anything else? Okay, good. Thanks all.
"""
