Nadia: Product sync, week of the 16th. Four items. Approval delays, delegation, receipt upload, and Jules wants five minutes on Brightwell.
Owen: Approval delays first. I looked at the notification logs. An approver gets exactly one email when a claim is submitted. After that, nothing.
Nadia: No reminder, no escalation.
Owen: None. If the email gets buried, the claim waits until someone nudges the approver.
Nadia: How long do they wait on average?
Owen: Median is four days. The long tail is past two weeks.
Nadia: Support has a pile of tickets on that.
Owen: I'm not surprised.
Nadia: Owner for reminders? Owen, you. Spike this sprint.
Owen: Fine.
Nadia: Delegation. Lars, where are we?
Lars: The requirements doc is drafted. Today a claim goes to one named approver. If that person is on leave, nobody else can act on it.
Nadia: And people share logins as a workaround.
Lars: We've heard that in interviews. It's a security problem as well as a delay.
Nadia: That's the one I'm most worried about. Can we get a first version into the next release?
Lars: Named delegate with start and end dates. Three weeks of work.
Nadia: Do it.
Nadia: Receipt upload. Owen?
Owen: We cap images at five megabytes and phone cameras now produce eight to twelve. Compression runs on the server and times out on big files, so people see "could not be processed".
Nadia: And HEIC from iPhones?
Owen: Not supported. The error is the same generic message.
Nadia: So we are rejecting normal photos with no explanation.
Owen: Yes. Resize on the phone before upload would fix most of it.
Nadia: Okay, queue it right after reminders.
Nadia: Splitting receipts across projects came up in the support review too. Who's heard it?
Lars: Interviews, tickets, an idea from Nadia's backlog. Finance flags the double claims as duplicates.
Owen: Technically it's a line-item table with an allocation per project. The tricky part is how approvals work for a split.
Nadia: Parking it for the sprint after next. Lars, scope it.
Lars: Will do.
Jules: Can I talk about Brightwell?
Nadia: Go ahead.
Jules: Brightwell's VP of sales says they will not renew unless approvals can be given by WhatsApp voice note. She told me three times it's a dealbreaker. Three times!
Nadia: Is it in the contract?
Jules: No, but she was very loud about it. She also wants to dictate the amount and have the app type it.
Owen: That's a speech-to-text integration, months of work, plus the approval trail.
Nadia: How many other customers asked?
Jules: None. Just her.
Nadia: Then I'd keep it as a note on the account for now.
Jules: Okay.
Nadia: Anything else? Thanks all.
