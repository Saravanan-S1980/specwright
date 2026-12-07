# Remaining flags: design_v2 on design_v1

3 flags over 1 runs, after the fix loop. Nothing unflagged is listed. For each, rule: **right** (the design really falls short), **critic wrong** (the design does let a user do it), or **criterion wrong** (the criterion can't be done by any design). For a surface, say which of screen, message or system it is.

## 1. Run 1, surface classifier

FT-1.AC4: Given A booking for Arjun Nair exists, when Front-desk staff open the chart from that booking, then The chart that opens is Arjun Nair's, not the account holder's.

**Why it was flagged:** Classified as screen, not sure. Staff open a chart on screen, but it could be a record-linking check in the backend.

**Your ruling:** 

## 2. Run 1, surface classifier

FT-1.AC8: Given An existing account with old bookings that have the patient's name only in the notes field, when The account holder opens the app after release, then The account holder's own profile is the only profile and the old bookings remain visible under it, unchanged.

**Why it was flagged:** Classified as screen, not sure. Visible profile and bookings on screen, but it is also a data migration check.

**Your ruling:** 

## 3. Run 1, surface classifier

FT-13.AC7: Given A patient with saved insurance and a billing screen pre-filled with it, when front desk overwrites the pre-filled group for this visit and completes billing, then the billing record for that visit stores the overwritten group

**Why it was flagged:** Classified as system, not sure. Billing record stores the overwritten group, a stored-record check; could be verified on screen.

**Your ruling:** 

