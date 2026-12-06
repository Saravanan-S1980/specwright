# 0030: Never drop a claim, and show an answer with its question

Date: 2026-12-06

## Context
Session 22 follow-up. The owner read the corrections from the two re-runs (ADR 0028) and found two faults.

1. **Claims were lost.** "The send schedule has to be agreed with engineering and the SMS provider" and "the payment provider must allow refunds" were dropped because no cited item said them. The checker was right that the evidence didn't say them. The PM may know they are true, and after the rewrite the PRD no longer mentions them.
2. **True claims were flagged.** "Support had about 35 chats this month asking for a list" was flagged in every run. M08-T034 says "About 35 chats this month." M08-T033, the turn before it, says "Waitlist. We keep hearing 'can I join a list'. Count?" Together they say it. The checker saw only the answer, and the fixer could only drop the words or cite what the PRD writer had listed.

## Decision
**No claim is deleted.** A correction has a new field, `moved_to_confirm`: one plain sentence for each claim the writer took out of the original. Code stores each as an open question with `origin: "removed"` and `source_ref` set to the sentence it left, and shows it under "Choices to confirm" next to the code-copied choices ("taken out of dependencies.3: no cited item says it"). It cites nothing, so the checker never reads it and nothing can flag it again. A rebuild of the choice copies after each round leaves it alone. The three ways out of a flag are now: cite what says it, take the clause out and list it, or turn the sentence into a question.

Code can't read meaning, so it checks a proxy. A corrected sentence with under 80% of the original's words and an empty `moved_to_confirm` is refused, and the sentence stays flagged with the reason. A writer that took something out and listed nothing is caught most of the time. A writer that drops a short clause and rephrases the rest to the same length gets through.

**An answer is shown with its question.** `question_before(item, evidence_by_id)` returns the turn before a transcript or interview item when that turn ends with "?" and a different speaker said it. Turn IDs are numbered in order inside a file, so it is one lookup. Then:
- The checker's `get_evidence` returns an answer followed by a `<question_before>` block (escaped like any evidence) and counts the question as read. `citation_checker_v2` says: judge both together if the sentence cites both, and if it needs the question's words and cites only the answer, mark it unsupported and say to cite the question as well.
- `allowed_evidence_ids` lists each question just ahead of its answer. The PRD writer, the code check "every cited ID was shown to the writer", the checker and the fixer all use that one list, so a question can be cited by any of them and no check refuses it. The writer sees it too, with `answers="M08-T033"` on the answer. That changes the writer's input a little (one more item per answer), so the next eval isn't an exact match with the last one.
- `prd_fix_v3` says: when the checker says a clause is missing and the question holds it, cite both and keep the clause.

Prompts are new files (`citation_checker_v2`, `prd_fix_v3`); v1 and v2 are untouched (ADR 0009). Their examples are invented, not taken from the eval's evidence, so the eval doesn't measure a prompt that was shown its own answers.

## Result
`prd_v1`, 2 runs, five fixed features, `prd_fix_v3` and `citation_checker_v2` (`evals/results/2026-12-06T14-29-56Z_*`):

| | Supported |
| --- | --- |
| Round 0, as written | 82 of 95 (86%) |
| After round 1 | 93 of 94 |
| After round 2 | 94 of 94 |

14 corrections applied, 0 refused, 9 flagged sentences in run 1 and 4 in run 2. Seven corrections left the text alone and only added citations, and each added the question before an answer (`M08-T033` for the 35-chat sentence in both runs). One claim was moved to Choices to confirm ("Reminder times depend on a time zone for each patient or clinic"). One sentence became an open question. Round 2 ran for the first time, for one sentence. The loop cost $0.2543 of $1.3383.

Round 0 is lower than before (91%) because the question is now evidence the checker holds sentences to: it flags a sentence whose clause comes from a question it doesn't cite, and the writer now sees the questions too. So re-run C is not a before and after of the same PRDs. What it shows is that the 35-chat sentence stops being flagged for good once it cites both turns.

Not checked: whether a writer that drops a short clause and rewords the rest to the same length slips past the 80% rule. This eval had no such case, and the report lists every moved claim for a person to read.

## Alternatives considered
- **Open question for the whole sentence instead of moving the clause.** It already exists (`open_question`), and it throws away the part that was supported. Moving only the unsupported clause keeps the rest in the PRD.
- **Make the checker read one extra turn of context for every item.** More text per read, and most items are tickets or SOP steps where the previous item is unrelated. Only an answer to a question needs it.
- **A model decides what counts as a question.** One more call per item. The rule "ends with a question mark, other speaker" is one line, and its misses are visible: a question without a "?" is shown on its own, as before.
- **Count removed claims as a code check.** It could fail a PRD where a claim was dropped, but it would have to compare sentences by meaning. The size test is the part code can do, and the eval report lists every moved claim for a person to read.

## Consequences
- **The PM has more to read.** "Choices to confirm" now also holds claims the evidence doesn't back. They aren't a gate: nothing blocks acceptance on them.
- **`source_ref` can go stale.** It is the sentence's ref when the claim left it. A later round that removes an earlier sentence in the same section moves the refs, and the label then points one line off.
- **The 80% rule can refuse a good rewrite.** A shorter, tighter sentence with nothing taken out is sent back to the writer (the sentence stays flagged and acceptance is blocked). It costs a round when it happens.
- **The question isn't a fact.** It shows what was asked. "Count?" doesn't prove anyone asked for a list, and the prompts say so, but the checker is still a model reading both.
- **Only meeting and interview turns have a question before them.** Tickets, ideas, SOP steps and documents are unchanged.
