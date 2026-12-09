# Post 5: two checks that failed in opposite ways

I had my agent build the same prototype twice from the same design. 11 screens, 20 flows, 95 steps, 29 acceptance criteria.

Build 1 passed all 5 of my code checks. Then a real browser clicked through it. 3 buttons were dead, sitting under a full-screen overlay that opens when the page loads. 18 of 20 flows completed.

Build 2 was the mirror image. The browser clicked all 95 steps and finished 20 of 20 flows. But my traceability check failed: 7 of 29 criteria weren't tagged anywhere in the code.

Each check caught what the other missed. If I'd shipped either one alone, I'd have called one of those builds done.

So the builder now runs both checks and sends every failure back to the same agent, with the element that was covering each dead button. A repair round is kept only if the total failures drop and nothing that passed starts failing. Otherwise the files go back to how they were.

On the next run, the original failures didn't come back. Two builds are not a failure rate.

With the newer builder prompt, both builds needed the repair round. One had 1 dead link and one had 3. Each repair took 3 turns and cost about $0.03. Both ended at 0 and reached `ready`.

A check that passes only means that check passed.

---

Sources (not part of the post)
- Build 1 and 2 results: `evals/results/2026-12-07T04-37-21Z_clickthrough_design_v1.json` (18 of 20 flows, 92 of 95 steps, 3 dead links; then 20 of 20, 95 of 95) and `evals/results/2026-12-07T04-36-20Z_prototype_design_v1_prototype_builder_v1_claude-sonnet-5-5.json` (traceability: "7 of 29 criteria are in no data-ac").
- The loop and the keep-or-restore rule: `docs/decisions/0041-prototype-repair-loop-and-the-ready-gate.md`.
- The next run with no failures (2 of 2 `ready`, no repair): `evals/results/2026-12-08T10-33-46Z_prototype_design_v1_prototype_builder_v1_claude-sonnet-5-5.json`.
- Repair rounds with the newer prompt (1 to 0 and 3 to 0 dead links, 3 turns each, $0.0318 and $0.0305): `evals/results/2026-12-08T14-14-39Z_prototype_design_v1_prototype_builder_v2_claude-sonnet-5-5.json`.
