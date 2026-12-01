# 0018: Pooled relevance labels from a model judge, checked by a human audit

Date: 2026-12-01

## Context

ADR 0016 recorded a failed gate: hybrid + rerank reached precision@5 of 0.564 against a target of 0.85. Reading the misses showed the labels were part of the problem. The answer key lists the items that *prove* a planted problem, not every item *about* the question. "Can a parent book a visit for their child?" returned "A parent can book a visit for a child...", and the eval called it wrong.

Labelling all 350 items for all 38 questions by hand is 13,300 judgments. That's too many to do well.

## Decision

**Pool, then judge.** This is how search benchmarks like TREC do it. For each question, take the top 10 from every configuration we report (keyword, vector, hybrid, hybrid + `rerank-2.5`, hybrid + `rerank-3`, each with `plain` and `qa` chunking), and remove duplicates. That gives 991 (question, item) pairs, 21 to 34 per question. An item no configuration returned can't change any configuration's precision@5, so it doesn't need a label.

**The judge** is the main model (`claude-sonnet-5-5`) with a rubric in `prompts/relevance_judge_v1.md`: 0 not relevant, 1 partly relevant, 2 clearly relevant, with a one-line reason. One call per question. Items are sorted by ID and carry no rank or mode, so the judge can't favour a system. Items are wrapped in escaped tags and the prompt treats them as untrusted data. Only label 2 counts as relevant.

**A human audit** before the labels count as final. `audit.md` holds 30 judgments drawn with a fixed seed. The owner fills in a verdict per row, and `evals/audit_agreement.py` reports exact agreement, agreement on "is it a 2?", and Cohen's kappa. `qrels.json` carried `"status": "pending_human_audit"` until then. It's now `audited` (see below).

**The gate stays at 0.85** on plain precision@5.

## What the labels show

- 231 pairs labelled 2, 217 labelled 1, 543 labelled 0. Cost $0.61 for 38 calls.
- The judge agrees with the answer key where they overlap: of 236 answer-key items that reached a pool, it labelled 205 as 2, 29 as 1 and 2 as 0. It found 26 relevant items the key didn't list.
- No no-answer question got a single 2. That's the sanity check a judge should pass.
- It's strict where it should be. "Where does the front desk enter the same data twice?" gives a double-booking item a 1 and a double-charge ticket a 0.

## Results

`voyage-4-lite`, 33 answerable questions, pooled labels, `qa` chunking. Every top-5 item was judged (0 unjudged).

| Mode | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR |
| --- | --- | --- | --- | --- | --- |
| keyword | 0.758 | 0.345 | 0.395 | 0.520 | 0.593 |
| vector | 0.939 | 0.636 | 0.718 | 0.899 | 0.896 |
| hybrid | 0.879 | 0.497 | 0.556 | 0.815 | 0.805 |
| hybrid + `rerank-2.5` | 0.970 | **0.685** | 0.779 | 0.895 | 0.908 |
| hybrid + `rerank-3` | 0.970 | **0.685** | 0.775 | 0.901 | 0.958 |

**The gate failed again: 0.685 against 0.85.** A perfect retriever scores 0.879 here, because several questions have fewer than 5 relevant items. So the gate asks for 97% of the best possible, and we're at 78% (capped precision@5).

Fairer labels alone moved hybrid + `rerank-2.5` from 0.564 to 0.582. Most of the gain came from chunking (ADR 0017).

## Why it still fails

What's left is real search failure, not labelling:

- **Same words, different problem.** "Where does the front desk enter the same data twice?" scores 0.0: the top 5 are double bookings and double charges. "Is the app accessible for people with poor eyesight?" pulls in other Walter and Deepa turns about the app.
- **Latent problems are hard to find by question.** P7 and P11 live in SOP steps that describe work ("Search today's schedule by name") without naming the problem. A PM's question names the problem.
- **The ceiling.** P7, P9 and P11 have 2 to 4 relevant items each, so 0.85 leaves almost no room.

## Human audit

The owner labelled the 30 audit rows blind to the judge's labels, then corrected four verdicts after a second read against the rubric.

| | Result |
| --- | --- |
| Exact agreement (0, 1 or 2) | 73% (22 of 30) |
| Agreement on "is it a 2?" | 90% (27 of 30) |
| Cohen's kappa on "is it a 2?" | 0.706 |

Kappa above 0.6 is usually read as substantial agreement. The judge is slightly stricter than the owner: in 2 of the 3 "is it a 2?" disagreements the owner gave a 2 and the judge a 1.

The third shows a gap in the rubric. For "Can patients move their appointment to another day?", the judge gave a 2 to SOP step `D10-P013` ("Do the new booking first if the patient is on the phone..."). That's the front desk's workaround. It shows patients *can't* reschedule themselves, so it doesn't answer the question as asked.

**Rubric v2.** `prompts/relevance_judge_v2.md` adds one rule: answer from the point of view of the person the question asks about. A staff workaround is at most a 1 for a question about what patients can do.

**Not re-judged yet.** `qrels.json` still holds the v1 labels, and every number in this ADR uses them. Re-judging with v2 changes the labels, so it needs a fresh audit sample to check the new rule didn't break something else. Until then, `label_relevance.py` still uses v1.

## Alternatives considered

- **Label by hand.** Best quality, but 991 pairs is a day's work. The audit gives most of the confidence for 30.
- **Gate on capped precision@5.** It's the fairer number, and I'd recommend it, but changing the gate's metric after failing it twice is the kind of move that hides problems. That call is the owner's, after the audit.
- **Use the deep model as judge.** About twice the cost. Worth it only if the audit shows the main model disagreeing with a human.
- **Label 1 as relevant too.** Would raise every number, and would count interviewer prompts as answers. No.

## Consequences

- Never compare pooled-label numbers with Session 15's answer-key numbers. The README marks the rows.
- A new search configuration must be pooled and judged again before its numbers count. `label_relevance.py` only judges questions whose pool changed, and the eval reports unjudged items in the top 5.
- Reranker answers are now cached on disk, with the tokens and seconds of the live call, so a re-run is fast and still reports real latency and cost.
- Next steps, in order: the owner's audit; then query-side fixes for the weak questions (query rewriting, or a weighted RRF that trusts vectors more); then decide the gate's metric.
- `rerank-3` matches `rerank-2.5` on precision and wins on MRR (0.958 vs 0.908). Its price is still unverified, so the default stays `rerank-2.5` (ADR 0016).
- Update (Session 15c): the owner changed the gate to capped precision@5 of 0.85, the option listed above. The reasoning, and why the first result under it (0.850) is a borderline pass, are in ADR 0019.
