"""The SOP, the requirements doc and the two ideas for expense_mixed_v1.

Same {P7}-style tags as the conversations. They are stripped before the file is
written. Everything here is invented.
"""

SOP = """\
# Finance SOP: weekly expense processing and Friday close

Owner: Finance admin. Last reviewed: 12 March. Applies to all Ledgerly customer accounts handled by the finance team.

## Every morning

1. Open the approvals queue in the admin tool and list every claim that has waited more than three working days. {P1}
2. Message each approver on chat to ask them to approve. The tool sends no reminder after the first email and does not escalate, so this is done by hand. {P1}
3. If the approver is on leave, email their manager and ask them to approve in the tool. The tool has no delegate setting. Attach the email to the claim for audit. {P3}

## Reviewing approved claims

4. Open the receipt image. Reject the claim if the image is missing or cannot be read.
5. For each foreign-currency claim, compare the converted amount with the rate on the employee's card or bank statement for the day they paid. The tool converts at the rate on the submission date. Where the two differ by more than one percent, adjust the amount by hand and note why. {P4}
6. Check the cost center field. Employees type it freely, so map variants such as ENG-12, eng12 and "Engineering" to the code on the approved list before posting. {P5}
7. Check the category and policy limit. Send back anything above the limit with a reason.

## Friday close

8. Export every approved claim from the admin tool to a CSV file. {P7}
9. Open the accounting system and key each line from the CSV by hand: supplier, amount, GL code and cost center. The tool has no connector to the accounting system. Allow about three hours for 150 claims. {P7}
10. Tick "posted" on every claim you keyed, so it is not keyed twice. {P7}
11. Send the payment file to the bank before 15:00.
12. Archive the CSV and the weekly summary in the finance share.
"""

REQUIREMENTS = """\
# Delegated approval: requirements

Status: draft for review. Owner: Lars (product).

## Background

Today a claim goes to one named approver. If that person is on leave, in a meeting all day or has left the company, nobody else can act on the claim. {P3}

Teams work around this by sharing logins. That breaks the audit trail and security has asked us to stop it. {P3}

Finance can't approve in someone's place, so they ask the approver's manager to do it by email and attach the email to the claim. {P3}

## Goal

Let an approver name a stand-in for a period of time, so claims keep moving while they are away.

## Users

Team leads, department heads and executive assistants who act for a director.

## Scope for the first release

An approver can name one delegate and set a start and end date.

During that period new claims appear in the delegate's queue, and the audit trail shows "approved by Delegate on behalf of Approver".

The approver can end a delegation early.

## Routing

Claims are routed to an approver by the cost center code the employee typed in the claim. The field is free text. Finance corrects the code after approval where it does not match the approved list. {P5}

A mistyped code can send a claim to the wrong approver. We do not change routing in this release. {P5}

## Out of scope

Delegation chains longer than one person. Approval limits per delegate. Delegation across companies.

## Open questions

Does a delegate need the same spending authority as the approver? Who can see delegated claims afterwards? What happens if the delegate is also away?

## Acceptance criteria

An approver can name a delegate for next week and claims submitted that week reach the delegate.

The audit trail names both people.

When the end date passes, new claims return to the approver and open ones stay with the delegate until acted on.
"""

IDEAS = {
    "idea_policy_warning.txt": ("What if the app told me, while I'm entering a claim, that the amount is over the policy limit for that category, instead of the approver rejecting it a week later? {P9}"),
    "idea_split_receipts.txt": ("Let me split one receipt across several projects or cost centers, with the amounts adding up to the total on the receipt. {P10}"),
}
