A real prototype, saved for the browser tests (Session 27, replaced in Session 28, again in the Session 28 follow-up).

`built/` is the built output (not called `dist/`, which .gitignore skips) of run 1 in `evals/results/2026-12-08T14-14-39Z_prototype_design_v1_prototype_builder_v2_claude-sonnet-5-5.json`:
the prototype the builder agent wrote with prompt `prototype_builder_v2` for the design eval's accepted design (11 screens, 95 flow steps), with the repair loop on.
`report.json` is that run's build report: the five code checks (all passed), the click-through (20 of 20 flows, 0 dead links), the two rounds
(round 0: the first build had 1 dead link; round 1: one repair, kept, 0 failures) and the gate (`ready`). The exact build, with its `src/`, is also saved as
`2026-12-08T14-14-39Z_prototype_design_v1_prototype_builder_v2_claude-sonnet-5-5_run1_build.tar.gz` next to the results.
`vision.json` is the vision check's advice for this build (`prototype_vision_v2`, 18 flags, 2 of them unexplained by the state). It is not part of the gate.

The scripted server (`scripted_server.py`, through `replay.py`) copies `built/` into the project's prototype folder (as `dist/`) when a build is requested, and `vision.json` beside it, so the web app's tests show a real prototype without running an agent. Nothing here was edited by hand.
