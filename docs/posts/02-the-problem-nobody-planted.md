# Post 2: the problem nobody planted

I planted 10 problems in a synthetic set of 350 clinic items. Then the model found an 11th.

Front desk staff print a day sheet, because the admin tool has no live view. Nobody planted it. It showed up in all 3 runs.

I didn't add it to the answer key because the model said so. I read the two SOP lines it cited. One says the tool has no live view, so staff work from paper. The other is the step where they reconcile the sheet by hand. That's a real problem. I called it P11 and gave it a low severity.

I left out a third line the model cited in 1 of 3 runs. It's a login step. It doesn't describe the problem.

The rule I wrote down: the model surfaces, a person judges. The key doesn't follow whatever the model returns.

Here's the catch. I added the answer after I saw what the model said. So "11 of 11" is partly circular for P11. If you compare prompts, compare them on the original 10.

I kept the old dataset untouched and put the new key in a new version, so old scores still mean what they said.

The prompt that came after now finds all 11 in every run, and raises 0 of the 2 red herrings I planted.

Only one source type supports P11, the SOP. No ticket and no interview mentions paper. That's the kind of problem a ticket-only tool never sees.

---

Sources (not part of the post)
- Decision, the evidence lines (`D10-P003`, `D10-P015`, and `D10-P002` left out) and the circularity caveat: `docs/decisions/0015-add-p11-to-the-mixed-answer-key.md`.
- Why the prompt looks for problems nobody complains about: `docs/decisions/0014-latent-process-problems.md`.
- 11 of 11 in every run, 0 of 2 red herrings: `evals/results/2026-12-06T17-49-10Z_clinic_mixed_v1.1_synthesize_v5_claude-sonnet-5-5_summary.json`.
- P11 found in 3 of 3 runs of the earlier prompt: ADR 0015.
