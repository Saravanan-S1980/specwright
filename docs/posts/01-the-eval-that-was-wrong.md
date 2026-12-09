# Post 1: the eval that was wrong

My first eval said Claude cited 50 of 88 noise tickets.

That looked like a precision problem. I was ready to rewrite the prompt.

Then I read the tickets it cited. My generator drew the 88 "noise" tickets from 15 templates, with replacement. "Password reset email never arrives" showed up five times.

Five customers with the same complaint is a real problem. Claude was right. My eval was wrong.

If I'd fixed the prompt, I'd have taught it to ignore small clusters. One of my planted problems has 4 tickets. A prompt that skips clusters that small would have missed it.

So I fixed the dataset instead. I wrote 88 noise tickets by hand, each on its own topic, and added tests that fail if two share a subject.

Same prompt, same model, new dataset: 0 of 88 noise tickets cited.

The score for problems found didn't move. It was 7 of 8 before and 7 of 8 after. The model splits "late reminders" into four pieces, and that one is a real prompt question.

When a number looks bad, read the rows before you touch the model.

---

Sources (not part of the post)
- Before: `evals/results/2026-11-22T05-53-36Z_synthesize_v1.json` (dataset `clinic_tickets_v1`, 50 noise tickets cited, 88 total, found 7 of 8).
- After: `evals/results/2026-11-29T05-18-31Z_clinic_tickets_v2_synthesize_v1.json` (dataset `clinic_tickets_v2`, 0 noise tickets cited, found 7 of 8).
- Cause, the five repeats and the alternatives I turned down: `docs/decisions/0005-one-off-noise-in-eval-dataset.md`.
- The 4-ticket problem is P8 in `evals/datasets/clinic_tickets_v2`.
