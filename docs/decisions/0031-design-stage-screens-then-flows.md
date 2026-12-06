# 0031: The design stage writes screens once, then flows per feature, and checks them in code

Date: 2026-12-06

> Partly superseded by [ADR 0032](0032-surfaces-messages-and-the-design-fix-loop.md): criteria now have a surface, the design adds message templates, there are eight checks, and a fix loop exists. The IDs, the two kinds of call and the reachability rule below still stand.

## Context
Session 23 turns an accepted PRD into a design spec: screens with states and components, and one flow per user story. Four questions had no obvious answer.

1. **Stories and criteria had no IDs.** A flow has to say which story it serves, and a state or step has to say which criterion it shows. `UserStory` and `AcceptanceCriterion` are plain objects in a list.
2. **Criteria belong to a feature, not to a story.** The brief says "every acceptance criterion maps to a screen state or flow step" and "the critic reads each story's criteria against its flow". In this repo a feature has several stories and one list of criteria.
3. **One answer can't hold the whole design.** The model answers in at most 16,000 tokens (`llm.py`). The five features in the eval have 20 stories, and their flows alone are more than that.
4. **What does "unreachable" mean?** A screen can be the start of a flow and still be one nobody can get to.

## Decision
**IDs are made in code from position.** A story is `FT-4.S2` (feature 4, its second story) and a criterion is `FT-4.AC3`. Screens are `SC-1`, `SC-2`, ... in the order the model lists them. The story and criterion text is copied from the PRD's scope into the spec, never rewritten, as the PRD does with scope (ADR 0027). Editing a feature after a PRD is accepted can't shift an ID in a saved design, because the design was written from the PRD copy.

**Criteria are judged per feature.** A criterion counts as covered when some state or some step of any of the feature's flows names it. The design critic runs once per feature and reads all of that feature's criteria against all of its flows. A criterion is satisfiable if one story's flow lets a user do it, and the critic must name that story (`via_story`). This is the plainest reading of the brief that fits how criteria are stored. It means the critic never penalises a flow for not covering a criterion that belongs to another story of the same feature.

**Two kinds of model call.** The screens are written first, in one Sonnet call, because every feature shares them (`design_v1.md`). Then each feature's flows are written in its own call, in parallel, against that fixed list of screens (`design_flows_v1.md`). The flows call is shown which criteria a screen state already covers (`already_on_state`), so it spends its steps on the rest. A flows call that never returns a valid answer doesn't fail the design: it is listed in `errors`, and the check "every story has a flow" names the stories it left out.

**Seven code checks, no model.**
1. `stories_have_screens`: every story is served by a screen, and no screen serves a story that doesn't exist.
2. `stories_have_flows`: exactly one flow per story.
3. `criteria_mapped`: every criterion is named by a state or a step, and nobody names one that doesn't exist.
4. `flow_steps_valid`: every step points at a screen that exists, a named state exists on its screen, each step starts where the last ended, and a branch leaves from a real step on that step's screen.
5. `components_in_design_system`: every component is one of the ten in `design_system.py`, and every screen has one.
6. `standard_states`: every screen has `empty`, `loading`, `error` and `success`. The brief lists these four in the schema. Making them a check keeps every screen the same shape for the prototype generator in week 8.
7. `screens_reachable`: a search from `SC-1` (the home screen) along the steps and branches of every flow reaches every screen. Being the first screen of a flow doesn't count. A screen nobody can navigate to is a design fault even if a flow starts there.

Checks 4, 6 and 7 go a little past the five named in the brief. They are what let the first, third and fifth checks mean anything: a "screen that exists" needs the steps to be well formed, and "no screen is unreachable" needs a home screen.

**The design critic is a third agent in the same shape** (`agents/design_critic.py`, Opus, the cost budget and trajectory records shared with the other critics). Its brief shows each flow as screen names and actions but not what is on the screens. It has to call `get_screen` to read the states and components, then `submit_review`. Code enforces two rules: every criterion is judged exactly once, and a criterion can only be called satisfiable through a story that has a flow whose screens the critic has read. It reports and never edits (ADR 0024).

**A design needs an accepted PRD.** `POST /projects/{id}/design` refuses with 409 until a PRD version is accepted, and designs from the newest accepted version, not the newest version. Every run is saved as the next design version with its checks and review attached, even if some fail, like the PRD. There is no fix loop: a PM reads the report.

## Result
`design_v1`: the PRD that run 1 of the last PRD eval wrote (five features, 20 stories, 39 criteria). `design_v1` + `design_flows_v1` + `design_critic_v1`, 2 runs (`evals/results/2026-12-06T14-54-14Z_design_v1_*`).

| | Run 1 | Run 2 | Both |
| --- | --- | --- | --- |
| Screens, flows | 11, 20 | 11, 20 | |
| Code checks passed | 5 of 7 | 5 of 7 | 10 of 14 (71%) |
| Criteria covered by a state or step | 28 of 39 | 28 of 39 | 56 of 78 (72%) |
| Critic: satisfiable, flagged | 26, 13 | 24, 15 | 50, 28 |
| Cost | $0.78 | $0.72 | $1.50 (critic $0.76) |

What the flags show:
- **The same 11 criteria sit on no state or step in both runs, and the critic flagged all 11 both times.** They are FT-4.AC1 to AC6 and AC8 (reminder send times, delivery rate, the text of the reminder), FT-5.AC3 to AC5 (push notifications and who is notified first) and FT-8.AC5 (a refund starts by itself). Each describes what the system does, and no screen shows it. This is a finding about the criteria, not the design: they can only be tested against the SMS provider, a log or an API. A PM can add a staff screen that shows them, or move them out of the UI spec.
- **The critic found more than the code check.** FT-8.AC6 (the patient gets a message within 15 minutes) was flagged in both runs: the flow only shows a banner when the patient opens the page. FT-1.AC4, FT-5.AC8 and FT-13.AC4 and AC5 were each flagged in one run for a missing path or step.
- **Structure failed differently each run.** Run 1 had two branches that start on a different screen from the step they leave (`flow_steps_valid`). Run 2 had two screens no flow reaches (`screens_reachable`). Neither run had a missing story, flow, component or state.

Not checked: whether each flag is right. The owner rules on each in `*_flagged.md`. The critic and the writer's tags are both model claims. Also not checked: whether a flow that passes every check is a good design. 40 of 40 Mermaid diagrams parse in Mermaid 11 (checked once in a browser, not in the test suite).

## Alternatives considered
- **One call for the whole design.** It would overflow the 16,000-token limit with 20 stories, and a failure would lose everything. Two kinds of call cost a second prompt file and make the screens a fixed input to the flows.
- **Ask the model to write the IDs.** It would number the same story differently from run to run. Position in the PRD scope is stable and checkable.
- **Tie each criterion to one story in the PRD.** That is the right long-term shape and a change to `schemas.py`, define and the PRD scope. It is beyond this session, so the critic judges per feature instead.
- **Reachable means "is the target of some step or the start of some flow".** Simpler, and it passes a design where a screen can only be reached by a flow that begins there. A search from the home screen finds that.
- **A fix loop for failed checks.** It could repair a branch that starts on the wrong screen. The brief doesn't ask for it, and half of the failed checks in the eval (`criteria_mapped`, in both runs) are about criteria no screen can show, which a loop can't fix. A candidate for a later session.
