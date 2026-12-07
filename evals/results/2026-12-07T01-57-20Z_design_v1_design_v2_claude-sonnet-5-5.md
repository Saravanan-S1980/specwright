# Design eval: design_v2 + design_flows_v2 on design_v1

- Writer claude-sonnet-5-5, critic claude-opus-5-5 (prompt `design_critic_v2`), surfaces `design_surface_v1`, fixes `design_fix_v2` (up to 2 rounds)
- Run at: 2026-12-07T01-57-20Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 1
- **Code checks passed: 8 of 8 (100%) after the fix loop**, 7 of 8 (88%) before. Check problems: 1 before, 0 after
- **Screen and message criteria covered: 29 of 29 (100%)**
- **System criteria: 10, with a test approach in Behind the scenes: 10.** Not counted as uncovered
- **Design critic after the fix loop: 29 satisfiable, 0 flagged** (3 flagged before it), 0 not reviewed (of 29)
- Uncertain surfaces for the owner: 3
- Mean 12 screens, 5 messages and 20 flows per design
- **Cost: $1.3063** (surfaces, screens, flows, fixes and critic), of which the critic $0.8278

## Run 1

- 12 screens, 5 messages, 20 flows, 21 branches, for 20 stories and 39 criteria (22 screen, 7 message, 10 system)
- Code checks 7 of 8 before the fix loop, 8 after
- Fix loop: round 1 kept (4 to 0 problems)
- Covered 29 of 29 screen and message criteria. Critic: 29 satisfiable, 0 flagged (3 before the fix loop), 0 not reviewed
- Cost $1.3063, critic $0.8278

The flags still standing are in `*_flagged.md` next to this file, with a line for each ruling.
