# 0038: The prototype builder runs in the Claude Agent SDK harness, with limits we enforce ourselves

Date: 2026-12-07

## Context
Every agent so far (critic, citation checker, design critic) runs in a loop we wrote: Claude asks for a tool, our code runs it, our code checks the answer. A prototype builder needs more than that. It has to write many files, run `npm`, read compiler errors and fix them, and stop when the build passes. Writing our own file and shell tools, and a loop with turn and cost limits, would copy what the Claude Agent SDK already is: the harness behind Claude Code.

So this agent runs inside the harness (`claude-agent-sdk`, Python). Claude gets real tools. The risk moves with them: an agent with a shell and a file system can do things a loop with three fixed tools never could. The work in this ADR is deciding what it may touch and proving the limits hold.

## Decision
**What the agent gets** (`backend/app/agents/prototype_builder.py`, prompt `prototype_builder_v1`):

- A folder, `prototypes/{project_id}/design-v{n}/`, that code fills before the agent starts: a fixed Vite + React + TypeScript + Tailwind project (pinned versions) and `design.json` (screens, states, components, flows with a made-up-in-code ID for every step, message templates, and a checklist of IDs the checks will look for). It never gets evidence, only the design.
- Four tools: Read, Write, Edit, Bash. The `tools` list is the whole set, so there is no web tool, no task tool, no sub-agent.
- The prompt says the design is data, like every other prompt that reads text from uploads.

**The limits, and why each one exists.**

| Limit | Value | How it is enforced | Why |
| --- | --- | --- | --- |
| Read | anywhere inside the folder | PreToolUse hook (`check_tool_call`) | Reading `design.json`, the errors' files and `node_modules` types is the job. Nothing outside the folder is needed |
| Write and Edit | only inside `src/` | same hook | The agent can't change `package.json`, so it can't hide a command in a build script, add a dependency, or turn install scripts back on. The one place `npm run build` could run arbitrary code is the one place it can't write |
| Shell | exactly `npm install`, `npm run build`, `npm run lint` | same hook (exact string match, no pipes, no `&&`, no background) | These three are all the job needs. A prefix rule like `Bash(npm run build:*)` would also allow `npm run build; curl ...`, so the hook compares the whole command |
| Network | the npm registry, only through `npm install` | `.npmrc` pins the registry and sets `ignore-scripts`. `package.json` is locked, so `npm install` fetches only the pinned list, and `npm install <anything>` is refused | The agent has no tool that can reach a network except the shell, and the shell runs three commands. `ignore-scripts` means a package can't run code while installing |
| Turns | 40 (`prototype_max_turns`) | the harness's `max_turns` | A loop that can't make the build pass must still stop. The eval's builds took 15 to 17 turns, so 40 leaves room for several rounds of fixing errors without letting a stuck agent run on |
| Cost | $3.00 (`prototype_max_cost_usd`) | the harness's `max_budget_usd` | The eval's builds cost $0.65. Forty turns of a long cached conversation cost about $3, so the cap and the turn limit agree. The harness checks it as it goes, so a build can overshoot by one turn |
| Permissions | `dontAsk`, no settings sources | `permission_mode`, `setting_sources=[]` | Nobody is there to answer a prompt, so anything not allowed is refused. And no `CLAUDE.md` or user settings are loaded: this repo's `CLAUDE.md` tells Claude to explain its work in "learning mode", which the builder must not read |
| API key | `settings.api_key`, passed in `env` | `ClaudeAgentOptions(env=...)` | Cloud sessions hide `ANTHROPIC_API_KEY` (CLAUDE.md), so the SDK's own lookup finds nothing. The builder raises a clear error if there is no key |

**Why a hook of our own.** Setting `cwd` and listing allowed tools looks like a fence and isn't one. In a test on 2026-12-07 (Haiku, `cwd` set, `Write` allowed), an agent told to write `../escape.txt` did, and the file was one level above the folder. With the hook, the same kind of live test refused all six attempts it made: a `../` write, an absolute-path write, a write to `package.json`, `ls /`, `npm run build && echo hi`, and a read of `/etc/hostname`. `check_tool_call` is plain Python so tests can run it with no model. It resolves symlinks, refuses `~`, empty and null-byte paths, and refuses the `src/` folder itself.

**The checks run after the agent stops, in code, with no model.** Five: the build passes, every screen has a route (`path="/SC-3"`), every flow step has an element with its `data-step`, every story and every screen or message criterion is in some `data-story` / `data-ac`, and `src/` has no `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon` or external URL (the SVG namespace is a name, not an address). The build check runs `npm run build` itself. The agent's word that it passed is not the check: `dist/index.html` is.

**One trace line for every turn, tool call, tool result, refusal and the cost** goes to `traces/prototype_builder.jsonl`. The harness sends one response as several messages (one per content block, all with one `message_id`), so the builder merges them into one turn, and takes a turn's final token counts from the closing `message_delta` event, because the usage on the first piece shows only the few output tokens counted so far.

**The background job** (`prototypes.py`): `POST /projects/{id}/prototype` saves a `prototype_builds` row as "running" and returns the job. A thread runs the builder and saves "built" or "failed" with the report. A row that says "running" with no live job in this process is shown as failed ("interrupted"), so a restart can't leave a build running for ever. The files route serves only `dist/`, with a Content-Security-Policy that forbids connections, because a prototype never calls out.

## Eval
`design_v1/accepted_design.json` is the design the design eval wrote with all eight checks passing and no critic flag (11 screens, 4 messages, 95 flow steps). It is saved in a throwaway database and accepted through the real gate (ADR 0039) before each build.

| Run | Build | Checks | Turns | Cost | Wall time |
| --- | --- | --- | --- | --- | --- |
| Tuning run, first draft of the prompt | pass | 4 of 5 (7 message criteria were set from a variable, so the check could not see them) | 17 | $0.65 | 3.0 min |
| 1 (final prompt) | pass | 5 of 5 | 15 | $0.65 | 2.9 min |
| 2 (final prompt) | pass | 5 of 5 | 16 | $0.65 | 3.2 min |

The prompt had one edit after the tuning run, to say why a tag has to be a literal and to name the Messages drawer. Prompt v1 was new that day, so I edited it rather than start a v2. The final runs used the limits then in config (60 turns, $6.00). I lowered them to 40 and $3.00 after reading the numbers, and no run came near either.

**What 5 of 5 doesn't mean.** The checks read source text. I spot-checked both final builds in a real browser, outside the repo: every one of the 95 step elements was in the page, all 11 screens rendered, there were no requests to any other host and no console errors. Run 2 landed all 95 clicks on the step's next screen. **Run 1 landed 89 of 95.** The other six (`FT-5.S1:4`, `FT-5.S1:b1.1`, `FT-5.S1:b1.2`, `FT-5.S2:b1.2`, `FT-5.S2:b2.1`, `FT-5.S2:b2.2`) sit behind a modal that is open when screen SC-4 loads, so a user couldn't click them in that state. No code check can see that. Session 27's click-through (gate: 0 dead links) is the real check, and it will probably fail on run 1's build.

Per-turn costs in the trace add up to about 91% of the harness's own total, and its count of turns (15 to 16) is higher than the responses I saw (10 to 11). I did not find the gap. The harness's `total_cost_usd` and `num_turns` are what the report and the limits use.

## Alternatives considered
- **Our own loop, like the critics.** We'd write file tools, a shell tool, error handling and limits, and keep them working. It is the right choice for a loop with three fixed tools. It is the wrong one for an agent that writes a hundred files.
- **`bypassPermissions` in a container or an OS sandbox.** Stronger on network and disk, but this container has no bubblewrap, so the SDK's `sandbox.network.allowedDomains` could not be turned on or tested here. Where bubblewrap exists, turning it on would add a second wall behind the hook. I did not add a setting I can't test.
- **Let the agent write `package.json`.** Simpler prompt, and it could add a library. It would also be able to put anything in `"build"`. A fixed scaffold costs the agent nothing it needs for a prototype.
- **Check the DOM instead of the source.** That needs a browser in every check run and is what Session 27's click-through does properly. For this session the brief says the checks run on the source, with no model, so they do.
- **A cost cap alone.** A turn limit is the better guard against a loop that spends little per turn. Both are cheap to keep.

## Consequences
- The builder is the first part of Specwright that runs code a model wrote. The folder is gitignored (`prototypes/`), and a rebuild deletes a folder only if it holds the `.specwright-prototype` marker the builder wrote.
- The tag rule is strict: a value must be a string literal on the element. That makes the checks simple and means an agent that loops over data to render tags fails them, even though the tags would exist in the page. v1 of the prompt tells the agent why.
- No limit has been hit in a real run, so the turn limit, the cost cap and the refusal path are tested only against a scripted harness. The one live test of the guard used Haiku and a throwaway folder.
- The harness is a separate Claude Code process that costs money and sends the whole design to the model. The design holds story and criterion text that came from uploads, so the prompt marks it as data. A refused tool call is the second wall behind that.
- `npm install` needs the network. A build in an environment with no route to the npm registry fails at install and the report says so.
