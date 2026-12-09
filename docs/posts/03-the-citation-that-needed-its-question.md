# Post 3: the citation that needed its question

My PRD writer wrote: "Support had about 35 chats this month asking for a list."

The citation checker flagged it. In every run.

It had a point. The cited line, M08-T034, says "About 35 chats this month." It never says "list."

But the turn before it, M08-T033, says: "Waitlist. We keep hearing 'can I join a list'. Count?" Together, the two turns say exactly what the sentence says.

The checker only saw the answer. So did the fixer, so its only options were to cut words or cite something else.

The fix was small. When a cited line answers a question, code now hands the checker the question too, and either can be cited. Rule: the previous turn, from a different speaker, ending in "?".

Supported sentences went from 82 of 95 as written, to 93 of 94 after one fix round, to 94 of 94 after two. Seven of the 14 corrections changed only the citations. Each one added the question before an answer.

Two cautions.

Round 0 got lower, not higher (86%, down from 91%), because the checker now holds sentences to the question's words. So it isn't a clean before and after.

And a question isn't a fact. "Count?" doesn't prove anyone asked for a list. The prompts say so. A model still reads both.

An answer without its question is half a quote.

---

Sources (not part of the post)
- Everything above, including the rule and the cautions: `docs/decisions/0030-never-drop-a-claim-and-answers-with-their-questions.md`.
- 82 of 95, 93 of 94, 94 of 94, 14 corrections applied, 7 citation-only: `evals/results/2026-12-06T14-29-56Z_prd_v1_prd_v1_claude-sonnet-5-5.json` (`supported_by_round`, `checked_by_round`, `corrections_applied`).
- The 91% before: README, "Fix loop" section, first three evals (84 of 90, 75 of 81, 76 of 84).
- The two turns are visible in the live demo's PRD citation panel: `docs/screenshots/demo-2-prd-citation.jpg`.
