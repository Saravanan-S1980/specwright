# 0044: A read-only public demo that replays saved runs, and a builder container for self-hosting

Date: 2026-12-09

## Context
Session 30 puts Specwright where a stranger can open it. Two different people use it, and they need opposite things.

1. **A visitor** wants to click around. A public URL must never run a model, an agent or a shell on a stranger's behalf, and it must never cost money per visitor. The API spending limit was also reached for this whole session, so nothing here could be checked with a live call.
2. **Someone self-hosting** wants the real thing with their own keys. ADR 0038 left one gap for them: the prototype builder runs code a model wrote, fenced by a hook of our own and no OS-level wall.

## Decision

### The public demo
**The real API, answering from saved runs, locked and read only.** `backend/app/demo/server.py` starts the real FastAPI app with the scripted models of `app/demo/replay.py` (ADR 0034), fills a fresh database from saved eval runs, and then fences it in four layers:

| Layer | What it does | Why |
| --- | --- | --- |
| No keys | Refuses to start if `SPECWRIGHT_API_KEY`, `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN` or `VOYAGE_API_KEY` is set | The demo stores no secrets. A key on the host is a mistake, so it fails loudly instead of being usable |
| Replay while filling | Every model, agent and Voyage call is answered from a saved run (CareSlot: the problems, define, PRD, design and builder runs of Sessions 21 to 28. Ledgerly: run 1 of the v5 synthesis on `expense_mixed_v1.1`) | The demo is what the product really produced, not made-up screens |
| Locked after filling | Each live entry point (`call_structured`, `call_with_tools`, `build_prototype`, the Anthropic client, the Voyage client) is replaced with one that raises `DemoRefusal` | A call that got past the next layer still can't spend |
| Read only | Plain ASGI middleware answers anything but GET, HEAD and OPTIONS with 403 and "Run Specwright locally to try this with your own inputs", before any route runs. `/search` and websockets get the same | A write route added later is refused without anyone remembering to refuse it |

The web app learns it is the demo from `GET /demo`, a route on a wrapper around the real API (the same trick as the test switch in ADR 0034). A normal API answers 404 there, so one frontend build serves both. A banner shows on every page, a refused write is shown with a link to the README, and the Upload button says so instead of opening a file dialog.

**Hosting: Vercel for the web app, Render for the API, both on free tiers.** `render.yaml` is a blueprint with no secrets and one variable, `SPECWRIGHT_PUBLIC_DEMO=1`. On Vercel the project root is `frontend/` and the one setting is `SPECWRIGHT_API_URL`, the Render address, which `next.config.ts` reads when the app is built. The browser only talks to the Vercel address, so there is no CORS and no host in page code.

**What the demo can do:** open every tab of CareSlot (inputs, 13 problems with the critic's verdicts, 5 features, the PRD with its citation panel, the design with its flows, the prototype with its trace panel), open any citation, click through the prototype and follow a click back to the evidence.

**What it can't do:** upload, run synthesis or the critic, define, edit, accept or reject, write a PRD or design, build a prototype, or search. Each shows the run-it-locally message.

**Ledgerly stops at Problems.** The brief says to replay the CareSlot and Ledgerly runs. Only Ledgerly's synthesis was ever saved: it never went through define, the PRD or the design. Showing those tabs would need live calls, which the brief rules out and the spending limit would refuse. So its Inputs and Problems tabs are real, the others are empty, and a line on the project says why. Running Ledgerly through the pipeline later and saving the runs adds those tabs with no change to the server beyond a seed function.

### Running it yourself
**`docker compose up` starts four things plus a proxy**: the API, the web app, the MCP server and the prototype builder, and a small egress proxy. Keys come from a local `.env` and are handed to each service by name (the web app gets none, the builder only the model key). Nothing is baked into an image, and every published port is bound to `127.0.0.1` because the API has no login.

**The builder is its own container, reached over HTTP.** `app/builder_service.py` wraps the existing `build_prototype` in two routes. With `SPECWRIGHT_BUILDER_URL` set, `prototypes.run_build` calls it through `agents/remote_builder.py` instead of building in the API process. With it unset, nothing changes: the API, the MCP server and the evals build in-process as before. The built files stay on a volume the builder writes and the API and the MCP server mount read only.

**The network is the wall.** The builder is on a docker network marked `internal` (no route to anywhere). Its only way out is `docker/egress_proxy.py`, which tunnels HTTPS to exact host names on an allowlist: `registry.npmjs.org` and `api.anthropic.com`. Any other host, any other port and any plain HTTP request is refused and logged. The container also drops all Linux capabilities and can't gain privileges. This closes the gap ADR 0038 named: an agent that got past the hook still can't reach a host of its own choosing.

**The builder may reach two hosts: the npm registry and `api.anthropic.com`, and nothing else.** The agent runs in the Claude Agent SDK harness, and the harness process has to talk to its model, so a builder limited to npm alone could not build anything. `registry.npmjs.org` is for `npm install`, `api.anthropic.com` is for the agent. The owner chose to keep this allowlist as it is. The alternative, a model gateway on our own network that holds the key and forwards calls, would let the builder reach npm only, and would also keep the key out of the container. It was considered and not built: it is one more service to write and trust.

**The MCP server gets a second transport.** Nobody can start a stdio server inside a container, so `SPECWRIGHT_MCP_TRANSPORT=streamable-http` makes it listen on `SPECWRIGHT_MCP_HOST` and `SPECWRIGHT_MCP_PORT`. The default is still stdio, so Claude Desktop is unaffected. (The `mcp` package ignores its own `FASTMCP_*` variables when a server is built in code, so these are read in our file.)

### The test that guards the demo
`backend/tests/test_demo_server.py` builds the demo with traps on every way a live call starts (the Anthropic client, the Voyage client, the Agent SDK's `query` and `ClaudeSDKClient`, `subprocess.run` and `Popen`). It then sends a request to every route in the real API's route table, with every method. Every write must be refused with the message, every read must answer, and no trap may fire. It also checks that all live entry points raise once the demo is built, that the start-up guard refuses each key variable, and that `render.yaml` names no secret. Two changes I made on purpose to see it fail (letting POST through, skipping the lock) each failed it.

`frontend/e2e/demo.spec.ts` (run with `npm run e2e:demo`, and in CI) makes the same claim from a visitor's side. It clicks through every CareSlot tab, a citation and the prototype trace panel in a real browser, presses the refused buttons, and fails if any non-GET request gets anything but the refusal.

`backend/tests/test_compose_file.py` and `backend/tests/test_egress_proxy.py` check the self-hosting claims the same way: the builder is on the internal network only and publishes no port, the proxy is the only container on both networks, its allowlist is the two hosts, the builder holds no Voyage key, and the proxy refuses wrong hosts, wrong ports and plain HTTP while tunnelling an allowed one.

## Alternatives considered
- **A static site: export every API answer as JSON and host that.** No server to sleep, no cold start, free forever. It would also have meant a second implementation of the read routes, and the brief asks for the API in replay mode. The wrapper approach shows the real API.
- **Replay in the browser** (mock the API with canned answers). The same objection as ADR 0034: it can pass against an API that no longer matches.
- **Leave the replay in `backend/tests/`.** That was the first version: Render ran a test file and needed the test extras. The replay, its fakes, the scripted server and the demo server now live in `backend/app/demo/`, which installs with the base package. Nothing in the product imports it.
- **Block writes in the frontend only.** Hiding buttons is not a fence. The server refuses writes, and the page explains.
- **gVisor, Firecracker or a rootless runtime for the builder.** Stronger than a container, and not something a compose file can ask for on every machine. Capabilities dropped plus no route out is the part that works everywhere.
- **Squid as the egress proxy.** It is the usual choice and I could not run it here. A 70-line proxy in the standard library can be tested in this repo, and it only has to do one thing.
- **Fly.io or Railway instead of Render.** Both work. Render's blueprint file keeps the deploy in the repo and its free tier needs no card for a web service.

## Consequences
- **Nothing is deployed yet.** This session had no Vercel or Render access. The files are ready (`render.yaml`, and the two Vercel settings above). The live link goes in the README after the owner deploys.
- **Cold starts.** Render's free web service sleeps after 15 minutes and takes about a minute to wake. Filling the database takes about four seconds of that. Vercel's rewrite may give up before a cold API answers, so the first visit after a nap can show an error until a reload. A pinger would fix it and is not in this change.
- **The Docker images were not built or run.** The cloud session has no Docker daemon, so nothing in `docker/` or `docker-compose.yml` has run. What is checked: the compose file parses and its security claims hold (tests above), `docker compose config` accepts it, the builder service and its client run in-process, the proxy was run for real in a test, and the MCP server was started on the HTTP transport and answered `initialize`. What is not checked: the image builds, Chromium inside the container, the harness honouring `HTTPS_PROXY`, `npm install` through the proxy, and the whole build end to end. Those need a first `docker compose up --build` on a machine with Docker and keys, and I would expect to fix something.
- **The model key sits in the builder container**, which holds the agent that runs generated code. The network allowlist stops it from being sent anywhere but Anthropic, and the per-build cost cap (ADR 0038) limits what a misbehaving agent could spend with it. A model gateway would remove the key from the container, and was left out on purpose. Worth revisiting if this is ever hosted for other people.
- **Chromium runs with `--no-sandbox` in the builder**, because docker's default profile blocks the features its own sandbox needs. The container is the sandbox there.
- **ADR 0034 names the old paths** (`backend/tests/replay.py`, `scripted_server.py`). They are in `backend/app/demo/` now. That ADR is left as written.
- **Seeding runs on every start**, so the demo is exactly as fresh as the saved runs in the repo. The saved prototype build it serves still sits in `backend/tests/fixtures/prototype_build/`, because moving data was not part of this change. Moving or deleting a saved run breaks the demo at start-up, and `tests/test_demo_server.py` names the file.
- **Ledgerly has no critic verdicts**, because the critic was never run on it. Its problems tab says "Not reviewed yet" on each card.
