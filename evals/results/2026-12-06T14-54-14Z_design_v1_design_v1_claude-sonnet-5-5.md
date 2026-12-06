# Design eval: design_v1 + design_flows_v1 on design_v1

- Writer claude-sonnet-5-5, critic claude-opus-5-5 (prompt `design_critic_v1`)
- Run at: 2026-12-06T14-54-14Z. Features: FT-1, FT-4, FT-5, FT-8, FT-13. Runs: 2
- **Code checks passed: 10 of 14 (71%)**
- **Criteria covered (named by a state or a step): 56 of 78 (72%)**
- **Design critic: 50 satisfiable, 28 flagged**, 0 not reviewed (of 78)
- Mean 11 screens and 20 flows per design
- **Cost: $1.4987** (screens, flows and critic), of which the critic $0.7587

## Run 1

- 11 screens, 20 flows, 20 branches, for 20 stories and 39 criteria
- Code checks 5 of 7, failed: criteria_mapped, flow_steps_valid
- Criteria covered 28 of 39. Critic: 26 satisfiable, 13 flagged, 0 not reviewed
- Cost $0.7760, critic $0.3900

## Run 2

- 11 screens, 20 flows, 26 branches, for 20 stories and 39 criteria
- Code checks 5 of 7, failed: criteria_mapped, screens_reachable
- Criteria covered 28 of 39. Critic: 24 satisfiable, 15 flagged, 0 not reviewed
- Cost $0.7227, critic $0.3687

The flagged items are in `*_flagged.md` next to this file, with a line for each ruling.
