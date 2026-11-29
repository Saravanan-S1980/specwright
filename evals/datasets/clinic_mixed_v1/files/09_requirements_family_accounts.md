# Family accounts: requirements

Status: draft for review. Owner: Sana (product).

## Background

Today one phone number is one person. A parent who books for a child or an elderly relative has to type that person's name into the notes box, and the booking itself records only the account holder.

At the clinic this means the front desk opens the wrong chart. Two near-misses involving allergies have been logged.

Couples who share a phone also share one login, which means each can see the other's appointments and records.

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
