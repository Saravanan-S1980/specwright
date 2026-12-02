# 0024: Define turns selected problems into features, with the numbers computed in code

Date: 2026-12-01

## Context
Session 19 adds stage 3. A PM picks problems and gets features: user stories, Given/When/Then criteria, edge cases, out-of-scope items and a RICE score. The brief takes `problem_ids`, but a problem had no ID and nothing stored the list. It also says the critic's verdict feeds the RICE confidence, and asks for the critic to review the features too.

## Decision
**Problems get IDs and a home.** `ProblemStore` (in `store.py`) keeps the latest list per project and numbers it PR-1, PR-2, ... in list order. `POST /synthesize` saves its list (the response is unchanged), `GET /projects/{id}/problems` shows it, and a new MCP tool `find_problems` does the same for Claude. Running synthesize again replaces the list and restarts at PR-1, so an ID only means something for the newest list. I chose a store over sending the problems in each request because the MCP tool `define_features(problem_ids)` has nothing else to read from.

**One feature per selected problem.** `Feature.problem_ids` is a list because the brief says so, but it holds one ID today. A problem the critic drops gets no feature and comes back in `skipped` with the critic's reason. This first version didn't fold a `merge_with` problem into its target's feature. ADR 0025 does.

**Three steps per problem, in this order.**
1. The problem critic (ADR 0023, Opus) reviews it. A stored verdict is reused, so a second define call doesn't pay again. You asked for this: no verdict, no score.
2. The writer (Sonnet, the main model, ADR 0006) turns the problem and only the evidence the critic vouched for into a `FeatureDraft`, using `define_v1.md`.
3. The feature critic (`agents/feature_critic.py`, Opus) checks each story and each criterion.

**Claude writes, code counts.** Code removes story citations that aren't in the allowed evidence and drops a story left with none (ADR 0004 again). The RICE numbers are arithmetic:

| Part | Rule |
| --- | --- |
| Reach | Number of evidence items the critic vouched for (the problem's own list if the critic gave no verdict) |
| Impact | Severity after the critic: low 0.5, medium 1, high 2, critical 3 (Intercom's RICE scale) |
| Confidence | Verdict factor times spread factor. Verdict: keep 1.0, downgrade 0.9, merge or split 0.7, no verdict 0.5. Spread, in distinct source files: 1 file 0.6, 2 files 0.8, 3 or more 1.0 |
| Effort | Empty. The user fills it in. `Rice.score` is None until then |

Every number comes with a note in `rice.notes` saying how it was worked out.

**The feature critic reports, it doesn't edit.** It is a small loop with two tools, `get_evidence` and `submit_review`. Code checks that every story and criterion is covered exactly once, and that a story is only called supported if the critic has read every item it cites. The findings become `warnings` on the feature. I kept the PM in charge of changes, as in ADR 0023. It reuses the critic's evidence tool, cost budget and step records instead of copying them.

**One cost cap for the run.** The $4.00 cap from ADR 0023 now covers both critics. The Sonnet writing call isn't counted against it.

**The judge.** The eval's judge uses the deep model, so it isn't the model that wrote the feature. It reads the problem, the cited evidence and the feature, and labels every story (evidence support) and every criterion (testability) 0, 1 or 2 with a reason. The rubric is `prompts/define_judge_v1.md`. One call per feature.

## Measured (the `define_v1` prompt)
`define_v1`: the 13 real problems from the v4 synthesis run on `clinic_mixed_v1.1`, run once.

| | Result |
| --- | --- |
| Features written | 13 of 13, none skipped, problem critic kept 12 and downgraded 1 |
| Stories judged supported (2) | 38 of 45 (84%), 7 partly, 0 unsupported |
| Criteria judged testable (2) | 74 of 100 (74%), 16 needing a question, 10 not testable |
| Feature critic against the judge, stories | flagged 3 of the 7 the judge rated below 2. 2 of its 5 flags were on stories the judge rated 2 |
| Feature critic against the judge, criteria | flagged 21 of the 26 rated below 2. 7 of its 28 flags were on criteria the judge rated 2 |
| Citations removed from stories by code | 0 |
| Cost | $2.34 for the run: $0.69 problem critic, $0.80 feature critic, $0.85 writer and judge. About $0.18 a feature |
| Feature critic steps | 2 per feature, every time |

The criteria are the weak part. The judge's reasons for the 10 untestable ones are mostly the same fault: a Then that holds two behaviours ("the refund is flagged and the patient gets a message"), so no single pass or fail exists. The stories are rarely wrong, but the 7 partial ones share a pattern too: the "so that" is the writer's inference. The writing prompt already asked for one behaviour per criterion, and the writer still bundled them. ADR 0025 tries a stricter prompt, `define_v2`, on the same 13 problems.

## Alternatives considered
- **Send the problem list in each request, no store.** No state to explain. The MCP tool then has to take the whole list as an argument, and the brief's `define_features(problem_ids)` signature stops working.
- **A neutral confidence when there is no critique.** Cheaper. You chose the critic run, so confidence is always real, at the price of about $0.05 for each problem the first time.
- **Let the feature critic rewrite what it flags.** One step to a clean feature. It also lets a model change the PM's spec silently, and I have no eval for rewrites.
- **Ask Claude for the RICE numbers.** One less module. A model "feeling" Reach is the thing RICE is meant to stop, and the evidence count is a fact.
- **Judge with the writer's model.** Cheaper (Sonnet is half the price). A model grading its own writing favours it.

## Consequences
- **The audit: the owner gave all 15 judgments a 2, and the judge was stricter.** The owner labelled 15 judgments (8 stories, 7 criteria, judge's label hidden) in chat on 2026-12-02. The judge agreed on 9 and gave a 1 on the other 6, never higher than the owner. All 15 verdicts are the same label, so there is no kappa to compute. The owner decided the judge's standard is the right one: the rubric stays `define_judge_v1`, and the writing prompt has to change to meet it. The 6 disagreements are three Thens that hold more than one outcome and three stories whose benefit or persona isn't in the cited items. 15 items is a small sample, and this is a decision about the standard, not a measurement that the judge is right. Rows and reasons are in `evals/datasets/define_v1/README.md`.
- **The feature critic and the judge are the same model.** When the critic flags what the judge rates below 2, some of that agreement is two copies of one opinion. The 7 of 28 flags on criteria the judge rated 2 are the disagreements I can see.
- **One run, 13 problems.** LLM output varies, and I didn't repeat the run. Two or three percent differences mean nothing.
- **Criteria numbers are invented.** The prompt tells the writer to pick a sensible round number when the evidence has none ("within 5 minutes"). The judge accepts it, as the rubric says. A PM must check every threshold before building.
- **Confidence is rough.** The weights are my judgment. Nothing tests them against what a PM would pick. A ticket CSV counts as one source file, so a problem with 25 tickets and nothing else gets spread 0.6. In this run that hit FT-8 (4 tickets, confidence 0.6) and FT-9 (3 tickets, 0.54), and both do rest on few reports, but the rule would treat 40 tickets the same.
- **Stored state is in memory.** A restart loses the problem list and the verdicts. Deleting or re-typing a file (`PATCH`) changes evidence IDs under a stored list, with no warning yet. A stored verdict can then point at evidence that is gone. The writer step skips a problem whose cited evidence has vanished completely.
- **The route blocks for a minute or two** and has no job queue. It runs in a worker thread, like `/critique`.
- **Effort has no endpoint.** The brief leaves it for the user to fill in, and nothing stores features yet, so the user fills it in on the JSON. That needs a place to live once features are stored.
- **No live injection test.** Evidence reaches the writer, both critics and the judge inside escaped tags, and unit tests check text can't close a tag. I haven't tried a real attack against the live models.
