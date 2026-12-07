"""Interviews and meeting notes for expense_mixed_v1 (the fictional Ledgerly app).

One turn per line, as "Speaker: text". A trailing {P1,P3} tag marks the planted
problems that turn shows; generate.py strips it before writing the file and uses
it to build the answer key. Turns with no tag are small talk, questions, or
things unrelated to any planted problem.

Ledgerly is a made-up B2B expense-approval app. Every name, number and company
here is invented.
"""

INTERVIEW_MEERA = """\
Interviewer: Thanks for making time, Meera. Walk me through how you file an expense.
Meera: I'm a sales rep, so I'm on the road three weeks out of four. I file from my phone, usually in an airport.
Interviewer: What does a normal claim look like?
Meera: Snap the receipt, pick the category, type the amount, submit. Two minutes when it works.
Interviewer: When doesn't it work?
Meera: The receipt photo. About one in three uploads fails with "file could not be processed". I retake it and get the same thing. {P2}
Interviewer: Does it say why?
Meera: No. Last week I tried a taxi receipt five times. In the end I typed the amount and wrote "receipt attached, can't upload" in the notes. {P2}
Interviewer: Did that go through?
Meera: Finance bounced it. They want the image. So I carried the paper receipt around for a month until I found a scanner. {P2}
Interviewer: Do you ever lose work in the app?
Meera: Constantly. I start a claim in the taxi, switch to my email to find a booking number, and when I come back it has logged me out and the draft is gone. {P6}
Interviewer: Gone completely?
Meera: Completely. Six line items for a conference trip, vanished. I retyped them on my laptop that night. {P6}
Interviewer: How long before it logs you out?
Meera: I don't know exactly. It feels like ten minutes. I now write the amounts in my notes app first and copy them across. {P6}
Interviewer: What happens after you submit?
Meera: Nothing, for a long time. My last hotel claim sat for eleven days. {P1}
Interviewer: Do you know why?
Meera: My manager says she never saw it. The only notice she gets is an email that lands in a folder with fifty other notifications. {P1}
Interviewer: What do you do about that?
Meera: I message her on chat: "can you approve my thing". That's my whole process. {P1}
Interviewer: Do you claim in foreign currencies?
Meera: Yes. I was in Frankfurt and Lisbon in March and paid in euros on my own card.
Interviewer: How did that look in the app?
Meera: I entered 212 euros. The app converted it to dollars and the number was almost four percent below what my card statement showed. {P4}
Interviewer: Which amount did you get paid?
Meera: The app's. So I'm out of pocket on every trip abroad. {P4}
Interviewer: Have you had one receipt that covers more than one project?
Meera: Yes, a client dinner and a team hotel on the same bill. The app lets me put a receipt on one project only. {P10}
Interviewer: What did you do?
Meera: I submitted it twice with half the amount each and the same photo. Then finance asked me why I'd submitted a duplicate. {P10}
Interviewer: Is there anything you like?
Meera: Submitting from the phone is quick when it works. The categories are sensible.
Interviewer: Anything about the approver side you've noticed?
Meera: I just see the status. It says "pending" and that's all it ever says. {P1}
Interviewer: Last thing. What would you change first?
Meera: Make the photo upload work. Everything else I can live with. {P2}
Interviewer: Thank you, that's very helpful.
Meera: Sure. Safe travels to you too.
"""

INTERVIEW_CARLOS = """\
Interviewer: Carlos, thanks for joining. What's your role?
Carlos: Field service engineer. I visit customer sites, so my expenses are fuel, parts, hotels and the odd lunch.
Interviewer: How often do you file?
Carlos: Weekly, on Friday night. I batch everything because I don't trust the app on the road.
Interviewer: Why not?
Carlos: Receipts. I photograph a fuel receipt and about a third of the time the upload fails. No message that helps, just an error. {P2}
Interviewer: What do you do when it fails?
Carlos: Try again, and again. Sometimes I email the photo to myself, shrink it, and then it goes through. Phone photos are huge. {P2}
Interviewer: Does the app lose anything if you leave it?
Carlos: Yes. If I switch to the maps app for a few minutes the claim is gone when I come back, and I'm logged out. {P6}
Interviewer: Is that every time?
Carlos: Most times on Android. I lost a whole day of fuel receipts once. {P6}
Interviewer: Tell me about foreign work.
Carlos: I do a couple of jobs a quarter in Poland and the Czech Republic. I pay locally on my own card.
Interviewer: And the conversion?
Carlos: The app converts at the rate on the day I submit, not the day I paid. I file on Friday, so the rate is a few days off at best. {P4}
Interviewer: Does it matter?
Carlos: When the rate moved two percent in a week it did. Finance told me the tool works that way and I should file the same day. {P4}
Interviewer: What about approvals?
Carlos: My manager is great, but when he's travelling nobody can approve. Last autumn he was out for two weeks and my claims just sat there. {P3}
Interviewer: Could someone else step in?
Carlos: There's no way to name a stand-in. His boss can't approve either, the tool only knows the one approver. {P3}
Interviewer: So what happened?
Carlos: I waited. I think I was out nine hundred dollars for a month. {P3}
Interviewer: Have you split a bill between customers?
Carlos: All the time. One parts order for two customer jobs, one receipt. The app wants one project per receipt. {P10}
Interviewer: How do you handle it?
Carlos: Two claims, same receipt photo. I put a note in each. The approvers always ask about it. {P10}
Interviewer: Anything else on the road?
Carlos: Hotels in small towns, mostly. Nothing special.
Interviewer: How do you feel about the app overall?
Carlos: It's fine for what it is. I wish it didn't make me re-do things.
Interviewer: Thanks, Carlos.
Carlos: No problem.
"""

INTERVIEW_HANNAH = """\
Interviewer: Hannah, thanks for talking with me. How many people approve through you?
Hannah: I lead a team of eleven, so I approve about forty claims a month.
Interviewer: How do you find out a claim is waiting?
Hannah: There's an email when someone submits. I get a lot of email. Honestly I usually find out when somebody pings me on chat. {P1}
Interviewer: Is there a reminder?
Hannah: None that I've ever seen. Nothing says "this has been waiting a week". The claims just wait. {P1}
Interviewer: How long do they wait?
Hannah: I checked once. The oldest one was nineteen days and I hadn't known it was there. {P1}
Interviewer: What happens when you're away?
Hannah: That's the thing that bothers me most. I was on leave for three weeks in the summer and my whole team's claims froze. {P3}
Interviewer: Could anyone cover?
Hannah: No, there's no way to hand approvals to someone else. In the end I gave my login to my deputy, which security would hate. {P3}
Interviewer: Did finance know?
Hannah: They knew. They said the tool has no delegate setting, so the only options are wait or share a login. {P3}
Interviewer: What does an approval look like for you?
Hannah: I open the claim, check the receipt, check the amount, approve. It's quick if the receipt shows.
Interviewer: Does the receipt always show?
Hannah: Not always. A couple of my team send claims with a note saying the photo wouldn't upload. I can't approve those. {P2}
Interviewer: What else do you see on claims?
Hannah: People put one receipt on two claims to share it between projects. It looks like fraud and it isn't. {P10}
Interviewer: How do you tell?
Hannah: I ask. Every time. It's a waste of both our time. {P10}
Interviewer: Do claims look unusual often?
Hannah: Now and then, but most are routine.
Interviewer: What about foreign currency claims?
Hannah: I just approve what the app shows me. I don't check conversions.
Interviewer: Do you use the mobile app to approve?
Hannah: Mostly on my laptop. On my phone it times out on me. I get thrown back to the login screen. {P6}
Interviewer: Anything you'd keep?
Hannah: The approval screen itself. One tap to approve, one to reject, with a reason.
Interviewer: Thank you.
Hannah: You're welcome.
"""

INTERVIEW_TOMASZ = """\
Interviewer: Tomasz, thanks for making time. What does your week look like?
Tomasz: I'm the finance admin for expenses. Mornings I work the approvals queue, Fridays I close the week.
Interviewer: Walk me through the queue.
Tomasz: I look for anything older than three working days and chase the approver. By chat, mostly. The tool doesn't chase for me. {P1}
Interviewer: How many do you chase?
Tomasz: On a bad week, twenty or thirty. Some approvers I chase every single week. {P1}
Interviewer: And when the approver is away?
Tomasz: I can't approve in their place, I'm not allowed. I email their manager, the manager approves in the tool, and I attach the email to the claim for audit. {P3}
Interviewer: How often?
Tomasz: Leave season, a few times a week. It's not a rare thing. {P3}
Interviewer: What about currencies?
Tomasz: People dispute the converted amount all the time. Our tool uses the rate from the submission date, not the date they paid. {P4}
Interviewer: What do you do about it?
Tomasz: If it's off by more than one percent against their statement I adjust by hand and write a note. It's the same dispute every time. {P4}
Interviewer: Do you review every claim before it's paid?
Tomasz: Yes. I check the receipt is legible, the category is right, and I tidy the cost center.
Interviewer: Tidy the cost center?
Tomasz: People type it in free. ENG-12, eng12, "Engineering". I map it to the code list before posting. It's a minute a claim, nothing dramatic. {P5}
Interviewer: Do you reject claims for missing receipts?
Tomasz: A lot. Mostly the ones that say "couldn't upload". I tell them to use the website, which isn't much of an answer. {P2}
Interviewer: Do duplicates ever worry you?
Tomasz: Sometimes someone submits the same receipt twice. Usually it's a split bill, so I ask first. {P10}
Interviewer: How do you feel about Friday?
Tomasz: Long day, but I've got a routine and I know where everything is.
Interviewer: How big is the finance team?
Tomasz: Three of us. I own expenses, the other two do payables and payroll.
Interviewer: How long have you used the tool?
Tomasz: Two years. Before that it was a shared spreadsheet and email.
Interviewer: Which was better?
Tomasz: The tool is better for the audit trail. The spreadsheet was easier to fix.
Interviewer: Is there anything you'd change?
Tomasz: If approvers saw a reminder I'd have half the chasing gone. {P1}
Interviewer: Thanks, Tomasz.
Tomasz: Thank you.
"""

MEETING_PRODUCT_SYNC = """\
Nadia: Product sync, week of the 16th. Four items. Approval delays, delegation, receipt upload, and Jules wants five minutes on Brightwell.
Owen: Approval delays first. I looked at the notification logs. An approver gets exactly one email when a claim is submitted. After that, nothing.
Nadia: No reminder, no escalation.
Owen: None. If the email gets buried, the claim waits until someone nudges the approver. {P1}
Nadia: How long do they wait on average?
Owen: Median is four days. The long tail is past two weeks. {P1}
Nadia: Support has a pile of tickets on that.
Owen: I'm not surprised.
Nadia: Owner for reminders? Owen, you. Spike this sprint.
Owen: Fine.
Nadia: Delegation. Lars, where are we?
Lars: The requirements doc is drafted. Today a claim goes to one named approver. If that person is on leave, nobody else can act on it. {P3}
Nadia: And people share logins as a workaround.
Lars: We've heard that in interviews. It's a security problem as well as a delay. {P3}
Nadia: That's the one I'm most worried about. Can we get a first version into the next release?
Lars: Named delegate with start and end dates. Three weeks of work.
Nadia: Do it.
Nadia: Receipt upload. Owen?
Owen: We cap images at five megabytes and phone cameras now produce eight to twelve. Compression runs on the server and times out on big files, so people see "could not be processed". {P2}
Nadia: And HEIC from iPhones?
Owen: Not supported. The error is the same generic message. {P2}
Nadia: So we are rejecting normal photos with no explanation. {P2}
Owen: Yes. Resize on the phone before upload would fix most of it. {P2}
Nadia: Okay, queue it right after reminders.
Nadia: Splitting receipts across projects came up in the support review too. Who's heard it?
Lars: Interviews, tickets, an idea from Nadia's backlog. Finance flags the double claims as duplicates.
Owen: Technically it's a line-item table with an allocation per project. The tricky part is how approvals work for a split.
Nadia: Parking it for the sprint after next. Lars, scope it. {P10}
Lars: Will do.
Jules: Can I talk about Brightwell?
Nadia: Go ahead.
Jules: Brightwell's VP of sales says they will not renew unless approvals can be given by WhatsApp voice note. She told me three times it's a dealbreaker. Three times! {RH1}
Nadia: Is it in the contract?
Jules: No, but she was very loud about it. She also wants to dictate the amount and have the app type it. {RH1}
Owen: That's a speech-to-text integration, months of work, plus the approval trail.
Nadia: How many other customers asked?
Jules: None. Just her.
Nadia: Then I'd keep it as a note on the account for now. {RH1}
Jules: Okay.
Nadia: Anything else? Thanks all.
"""

MEETING_ESCALATION = """\
Ines: Support escalation review. Ten tickets over the threshold this month. Let's go in order of volume.
Ines: Biggest bucket is receipts that won't upload. Fourteen tickets, six repeat contacts.
Pavel: Same pattern. People retry five or six times and then email us a photo. Finance rejects the claim if the image isn't in the tool. {P2}
Ines: Do we have a workaround for them?
Pavel: Tell them to shrink the photo or use the website. It's not a fix. {P2}
Ines: Second, approvals taking forever. Eleven tickets.
Pavel: Approvers say they never got a nudge. Some say the email went to spam. {P1}
Ines: Customers ask us to remind them. We've been doing it by hand, which isn't our job. {P1}
Ines: Third, foreign currency disputes.
Pavel: Nine tickets. The converted amount doesn't match what the employee's bank shows. We explain it uses the submission date rate. {P4}
Ines: Does the employee lose money?
Pavel: When the currency moves against them, yes. The customers' finance teams are getting tired of the disputes. {P4}
Ines: Fourth, approvers who are away.
Pavel: Seven tickets. Whole departments blocked while a director is on holiday, and finance can't approve for them. {P3}
Ines: Same thing as the delegation work Lars has scoped?
Pavel: Same thing. I pointed the customers to that. {P3}
Ines: Fifth, people who need to split a receipt.
Pavel: Four tickets. They file it twice and then finance asks about duplicates. {P10}
Ines: Okay. Lastly, an escalation from a customer, Northgate Freight.
Pavel: Their finance controller wants a printable monthly PDF ledger book of every claim, laid out like their old paper one, one claim per row. {RH2}
Ines: Is that in the contract?
Pavel: No. She sent three emails. She says the auditors expect a bound copy. {RH2}
Ines: Do other customers ask for this?
Pavel: No one else. Their auditors, not ours. {RH2}
Ines: Then I'd log it and answer that exports can be printed from the browser. {RH2}
Pavel: I'll reply that way.
Ines: Anything else on the list? No? Thanks everyone.
"""
