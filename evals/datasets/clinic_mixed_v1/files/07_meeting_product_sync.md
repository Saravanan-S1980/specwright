Maya: Okay, product sync, week of the 9th. We have four things. Reminders, family accounts, the waitlist idea, and Rohan wants five minutes on Lakeview.
Dev: Reminders first. I pulled the SMS provider logs. About one in five reminders is going out more than an hour after its scheduled time.
Maya: Why?
Dev: We send them in one big batch at the top of the hour. The provider queues them and the tail end can take two hours on busy mornings.
Maya: So the 10am appointment might get the reminder at 11:40.
Dev: Yes. And separately we store times in UTC and the reminder text formats them with the server's time zone, not the patient's. That's the wrong-time ones.
Maya: Support has a pile of tickets on both of those.
Dev: I'm not surprised.
Maya: Okay, owner for that? Dev, you. Spike this sprint.
Dev: Fine.
Maya: Family accounts. Sana, where are we?
Sana: Requirements doc is drafted. The problem statement is simple: one phone number equals one person today, and parents book for kids by typing the name in a notes box.
Maya: And that causes the wrong-record thing.
Sana: Yes. Reception opens the parent's chart instead of the child's. We have two near-misses logged.
Maya: That's the one I'm most worried about. Can we ship a first version in the next release?
Sana: Profiles under one login, pick the patient at booking. Three weeks of work.
Maya: Do it.
Maya: Waitlist. This came up in the support review too. Who's heard it?
Sana: Interviews, tickets, the front desk keeps a paper notebook.
Dev: Technically it's simple. Waitlist table, notify on cancel. The tricky part is what 'notify' means and who gets the slot first.
Maya: Parking it for the sprint after next. Sana, scope it.
Sana: Will do.
Rohan: Can I talk about Lakeview?
Maya: Go ahead.
Rohan: Lakeview Clinics will not sign unless the booking app uses their brand blue. Their director told me three times it's a dealbreaker. Three times!
Maya: Is it in the contract?
Rohan: No, but she was really loud about it. She also wants the logo bigger on the confirmation screen.
Dev: That's a theme change, a day or two.
Maya: How many other clinics asked?
Rohan: None. Just her.
Maya: Then I'm not putting it ahead of reminders. Park it, Rohan, we'll see if anybody else asks.
Rohan: She's going to be unhappy.
Maya: Noted.
Sana: Can I flag one more thing? A few people said the reschedule thing is still a problem.
Maya: Reschedule. Right. That's on the list. Everyone I speak to says they cancel and then lose the slot.
Dev: It's a slot-hold problem. The cancel frees the slot immediately and anyone can grab it.
Maya: And the booking errors?
Dev: Different issue. Two people tap the same slot at once, we don't lock it, the second gets an error, and sometimes the first is saved twice.
Maya: Support says it's causing double bookings.
Dev: It is. I'll write that up as a bug, separate from reminders.
Maya: Okay. Anything else? No? Thanks everyone.
