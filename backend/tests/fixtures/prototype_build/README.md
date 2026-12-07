A real prototype, saved for the browser tests (Session 27).

`built/` is the built output (not called `dist/`, which .gitignore skips) of run 2 in `evals/results/2026-12-07T04-36-20Z_prototype_design_v1_prototype_builder_v1_claude-sonnet-5-5.json`:
the prototype the builder agent wrote for the design eval's accepted design (11 screens, 95 flow steps). `report.json` is that run's
build report (turns, cost, time, the five code checks; four passed, and the one that failed is a real failure, kept as it was).

The scripted server (`scripted_server.py`, through `replay.py`) copies `built/` into the project's prototype folder (as `dist/`) when a build is requested, so the web app's tests show a real prototype without running an agent. Nothing here was edited by hand.
