A real prototype, saved for the browser tests (Session 27, replaced in Session 28).

`built/` is the built output (not called `dist/`, which .gitignore skips) of run 1 in `evals/results/2026-12-08T10-33-46Z_prototype_design_v1_prototype_builder_v1_claude-sonnet-5-5.json`:
the prototype the builder agent wrote for the design eval's accepted design (11 screens, 95 flow steps), with the repair loop on.
`report.json` is that run's build report: the five code checks (all passed), the click-through (20 of 20 flows, 0 dead links), the
one round the loop ran (round 0: nothing needed repair) and the gate (`ready`). The exact build is also saved as
`2026-12-08T10-33-46Z_prototype_design_v1_prototype_builder_v1_claude-sonnet-5-5_run1_build.tar.gz` next to the results.

The scripted server (`scripted_server.py`, through `replay.py`) copies `built/` into the project's prototype folder (as `dist/`) when a build is requested, so the web app's tests show a real prototype without running an agent. Nothing here was edited by hand.
