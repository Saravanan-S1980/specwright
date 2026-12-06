# Remaining flags: design_v2 on design_v1

2 flags over 1 runs, after the fix loop. Nothing unflagged is listed. For each, rule: **right** (the design really falls short), **critic wrong** (the design does let a user do it), or **criterion wrong** (the criterion can't be done by any design). For a surface, say which of screen, message or system it is.

## 1. Run 1, surface classifier

FT-5.AC5: Given Patient A was notified of an open slot and has not booked it, when 30 minutes pass, then Patient B, the next matching name on the waitlist, receives a push notification for that slot.

**Why it was flagged:** Classified as message, not sure. Push to Patient B after 30 minutes; could also be read as internal waitlist ordering logic.

**Your ruling:** 

## 2. Run 1, surface classifier

FT-8.AC8: Given A patient whose first attempt failed with a declined card, when the patient taps Pay again with a different card, then one new charge of $30 is created

**Why it was flagged:** Classified as system, not sure. One new $30 charge is a backend record check, though it follows a user tap on Pay.

**Your ruling:** 

