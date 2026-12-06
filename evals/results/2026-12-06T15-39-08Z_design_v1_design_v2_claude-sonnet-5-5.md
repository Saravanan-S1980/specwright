# Design eval: design_v2 + design_flows_v2 on design_v1

- Writer claude-sonnet-5-5, critic claude-opus-5-5 (prompt `design_critic_v2`), surfaces `design_surface_v1`, fixes `design_fix_v1` (up to 2 rounds)
- Run at: 2026-12-06T15-39-08Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 16 of 16 (100%) after the fix loop**, 16 of 16 (100%) before. Problems found: 0 before, 0 after
- **Screen and message criteria covered: 55 of 55 (100%)**
- **System criteria: 23, with a test approach in Behind the scenes: 23.** Not counted as uncovered
- **Design critic: 54 satisfiable, 1 flagged**, 0 not reviewed (of 55)
- Uncertain surfaces for the owner: 10
- Mean 11.5 screens, 4.5 messages and 20 flows per design
- **Cost: $1.5857** (surfaces, screens, flows, fixes and critic), of which the critic $0.7704

## Run 1

- 11 screens, 4 messages, 20 flows, 30 branches, for 20 stories and 39 criteria (21 screen, 6 message, 12 system)
- Code checks 8 of 8 before the fix loop, 8 after
- Fix loop: none needed
- Covered 27 of 27 screen and message criteria. Critic: 27 satisfiable, 0 flagged, 0 not reviewed
- Cost $0.7594, critic $0.3734

## Run 2

- 12 screens, 5 messages, 20 flows, 29 branches, for 20 stories and 39 criteria (21 screen, 7 message, 11 system)
- Code checks 8 of 8 before the fix loop, 8 after
- Fix loop: none needed
- Covered 28 of 28 screen and message criteria. Critic: 27 satisfiable, 1 flagged, 0 not reviewed
- Cost $0.8263, critic $0.3970

The flags still standing are in `*_flagged.md` next to this file, with a line for each ruling.
