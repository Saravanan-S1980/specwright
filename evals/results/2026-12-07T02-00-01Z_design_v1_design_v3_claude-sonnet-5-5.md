# Design eval: design_v3 + design_flows_v2 on design_v1

- Writer claude-sonnet-5-5, critic claude-opus-5-5 (prompt `design_critic_v3`), surfaces `design_surface_v2`, fixes `design_fix_v2` (up to 2 rounds)
- Run at: 2026-12-07T02-00-01Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 1
- **Code checks passed: 8 of 8 (100%) after the fix loop**, 7 of 8 (88%) before. Check problems: 4 before, 0 after
- **Screen and message criteria covered: 29 of 29 (100%)**
- **System criteria: 10, with a test approach in Behind the scenes: 10.** Not counted as uncovered
- **Design critic after the fix loop: 29 satisfiable, 0 flagged** (2 flagged before it), 0 not reviewed (of 29)
- Uncertain surfaces for the owner: 1
- Mean 11 screens, 4 messages and 20 flows per design
- **Cost: $1.2695** (surfaces, screens, flows, fixes and critic), of which the critic $0.7744

## Run 1

- 11 screens, 4 messages, 20 flows, 28 branches, for 20 stories and 39 criteria (22 screen, 7 message, 10 system)
- Code checks 7 of 8 before the fix loop, 8 after
- Fix loop: round 1 kept (6 to 0 problems)
- Covered 29 of 29 screen and message criteria. Critic: 29 satisfiable, 0 flagged (2 before the fix loop), 0 not reviewed
- Cost $1.2695, critic $0.7744

The flags still standing are in `*_flagged.md` next to this file, with a line for each ruling.
