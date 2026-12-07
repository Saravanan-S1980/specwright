# Design eval: design_v3 + design_flows_v2 on design_v1

- Writer claude-sonnet-5-5, critic claude-opus-5-5 (prompt `design_critic_v3`), surfaces `design_surface_v2`, fixes `design_fix_v2` (up to 2 rounds)
- Run at: 2026-12-07T01-54-18Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 1
- **Code checks passed: 5 of 8 (62%) after the fix loop**, 5 of 8 (62%) before. Check problems: 51 before, 51 after
- **Screen and message criteria covered: 3 of 29 (10%)**
- **System criteria: 10, with a test approach in Behind the scenes: 0.** Not counted as uncovered
- **Design critic after the fix loop: 1 satisfiable, 28 flagged** (28 flagged before it), 0 not reviewed (of 29)
- Uncertain surfaces for the owner: 1
- Mean 1 screens, 0 messages and 20 flows per design
- **Cost: $0.8313** (surfaces, screens, flows, fixes and critic), of which the critic $0.2453

## Run 1

- 1 screens, 0 messages, 20 flows, 0 branches, for 20 stories and 39 criteria (22 screen, 7 message, 10 system)
- Code checks 5 of 8 before the fix loop, 5 after, still failing: stories_have_screens, criteria_mapped, components_in_design_system
- Fix loop: round 1 reverted (79 to 79 problems), round 2 reverted (79 to 79 problems)
- Covered 3 of 29 screen and message criteria. Critic: 1 satisfiable, 28 flagged (28 before the fix loop), 0 not reviewed
- Cost $0.8313, critic $0.2453

The flags still standing are in `*_flagged.md` next to this file, with a line for each ruling.
