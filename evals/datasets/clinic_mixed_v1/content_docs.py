"""The SOP, the requirements doc and the two founder ideas for clinic_mixed_v1.

Same {P7}-style tags as the conversations. They are stripped before the file is
written.
"""

SOP = """\
# Front desk SOP: patient check-in and booking changes

Owner: Front desk lead. Last reviewed: 4 March. Applies to all CareSlot partner clinics.

## Before opening

1. Log in to the admin tool and open today's schedule.
2. Print the day sheet. The tool has no live view on the waiting-room tablet, so staff work from paper.
3. Check the voicemail box and return calls about changes before 8:30.

## Check-in

4. Greet the patient and ask for the name on the booking.
5. Search today's schedule by name. If the patient shows a confirmation but has no booking on the schedule, ask for the confirmation number, search the confirmation email inbox, and create the booking by hand in the admin tool. Tick "created by desk" so billing can reconcile it. {P4}
6. Hand the patient the paper intake form. The app does not collect medical history, allergies or consent, so every patient fills the same one-page form on a clipboard. {P7}
7. Type the form into the patient record by hand once the patient sits down. Allow about four minutes per new patient. {P7}
8. Ask for the insurance card, photocopy it, and type the policy number and group into the billing screen. The app cannot save or send insurance details, so this is repeated at every visit. {P7}
9. If the booking is for a child, check that the patient name matches the person present, because the app records only the account holder's name. Correct the record before the doctor opens the chart. {P3}
10. Mark the patient as arrived and tell the nurse station.

## Changing or cancelling a booking

11. The app has no reschedule option. If a patient asks for a different time, cancel the old booking in the admin tool and create a new one in the new slot, in that order. {P2}
12. Do the new booking first if the patient is on the phone, so the slot is not lost to another patient between the two steps. {P2}
13. Record the reason in the notes field. Refunds are handled by the billing team, not the front desk.

## End of day

14. Reconcile the day sheet against the schedule and note no-shows.
15. Lock the cash drawer and log out of the admin tool.
"""

REQUIREMENTS = """\
# Family accounts: requirements

Status: draft for review. Owner: Sana (product).

## Background

Today one phone number is one person. A parent who books for a child or an elderly relative has to type that person's name into the notes box, and the booking itself records only the account holder. {P3}

At the clinic this means the front desk opens the wrong chart. Two near-misses involving allergies have been logged. {P3}

Couples who share a phone also share one login, which means each can see the other's appointments and records. {P3}

## Goal

Let one login manage several people, each with their own profile, records and reminders.

## Users

Parents booking for children, adult children booking for parents, and partners who share a device.

## Scope for the first release

The account holder can add up to six profiles, each with name, date of birth and relationship.

At booking time the app asks "Who is this visit for?" and shows the profile list.

The clinic sees the patient's name, not the account holder's, on the schedule and in the chart.

Reminders name the person the visit is for.

## Out of scope

Separate logins for each family member. Sharing records between profiles. Proxy access for people who are not family.

## Open questions

Do we need a consent step when a parent adds a teenager? Who can remove a profile? What happens to a profile when the account holder deletes their account?

## Acceptance criteria

A parent can book a visit for a child and the clinic schedule shows the child's name.

A profile's records are not visible from any other profile unless the account holder is the guardian.

Removing a profile keeps its past visits for the clinic but hides them in the app.
"""

IDEAS = {
    "idea_waitlist.txt": ("What if a patient could join a waitlist for a fully booked doctor and get a push the moment a slot opens up? {P10}"),
    "idea_search_filters.txt": ("Add filters to doctor search: language spoken, gender, and distance from where I actually am. {P9}"),
}
