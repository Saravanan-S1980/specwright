# 0007: A problem can hold variants

Date: 2026-11-29

## Context
On dataset v2, `synthesize_v1` split "late reminders" into four problems (SMS after the visit, wrong time zone, next-morning push, time mismatch). That scored 7 of 8 found. For an engineer those are different causes. For a PM they are one problem the user feels: "my reminder didn't help me."

## Decision
Add an optional `variants` list to `Problem`. Each `Variant` has a `title` and `evidence_ids`. `synthesize_v2.md` tells Claude to group by the problem the user experiences and to put different causes or channels inside one problem as variants. v1 stays in place, and `run_evals.py --prompt` picks between them.

Code enforces the rules, not the prompt. `clean_citations` drops invented IDs from variants, and drops any variant ID that the parent problem doesn't cite. Frequency still counts the parent's tickets once, so variants never change ranking.

## Alternatives considered
- Merge the pieces in code after the fact: needs a second judgment call about which problems belong together, which is the model's job.
- Make variants a separate stage: one more API call and more cost for something one prompt can do.
- Replace the flat view: engineers still want the causes, so we keep both.

## Consequences
The eval scorer is unchanged, so found and covered stay comparable across prompts.

One thing to know: adding the field changed the tool schema every prompt sees. `synthesize_v1` never mentions variants, yet Claude used the field anyway and scored 8 of 8 in one run and 7 of 8 in the next. So the schema nudged v1 as well, and a single run isn't enough to tell the prompts apart. Two runs each is still a small sample. More runs, or a harder dataset, would be the next step.
