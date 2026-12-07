# Delegated approval: requirements

Status: draft for review. Owner: Lars (product).

## Background

Today a claim goes to one named approver. If that person is on leave, in a meeting all day or has left the company, nobody else can act on the claim.

Teams work around this by sharing logins. That breaks the audit trail and security has asked us to stop it.

Finance can't approve in someone's place, so they ask the approver's manager to do it by email and attach the email to the claim.

## Goal

Let an approver name a stand-in for a period of time, so claims keep moving while they are away.

## Users

Team leads, department heads and executive assistants who act for a director.

## Scope for the first release

An approver can name one delegate and set a start and end date.

During that period new claims appear in the delegate's queue, and the audit trail shows "approved by Delegate on behalf of Approver".

The approver can end a delegation early.

## Routing

Claims are routed to an approver by the cost center code the employee typed in the claim. The field is free text. Finance corrects the code after approval where it does not match the approved list.

A mistyped code can send a claim to the wrong approver. We do not change routing in this release.

## Out of scope

Delegation chains longer than one person. Approval limits per delegate. Delegation across companies.

## Open questions

Does a delegate need the same spending authority as the approver? Who can see delegated claims afterwards? What happens if the delegate is also away?

## Acceptance criteria

An approver can name a delegate for next week and claims submitted that week reach the delegate.

The audit trail names both people.

When the end date passes, new claims return to the approver and open ones stay with the delegate until acted on.
