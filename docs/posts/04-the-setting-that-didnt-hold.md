# Post 4: the harness setting that didn't hold

I built an agent that writes a prototype and runs npm. I gave it a working folder and a list of allowed tools.

That looks like a fence. It isn't.

I tested it on 2026-12-07 with a cheap model. The `cwd` was set to the project folder and `Write` was allowed. I told the agent to write `../escape.txt`.

It did. The file landed one level above the folder.

So I stopped trusting the setting and wrote a hook. It runs before every tool call, in plain Python, and checks the call against rules:
- Read: anywhere inside the folder.
- Write and Edit: only under `src/`.
- Shell: exactly three commands, `npm install`, `npm run build` and `npm run lint`. The whole string has to match. No pipes, no `&&`.

Because it's plain Python, I could test it with no model at all.

Then I ran the live test again with the hook on. The agent made six attempts and every one was refused: a `../` write, an absolute-path write, a write to `package.json`, `ls /`, `npm run build && echo hi`, and a read of `/etc/hostname`.

One more honest line. The hook is a rule inside my own code. It's not an OS wall. My cloud container had no sandbox tool, so I couldn't test one. Later I put the builder in its own container behind a proxy that allows two hosts. I haven't built those images end to end yet.

Test the fence by trying to climb it.

---

Sources (not part of the post)
- The `../escape.txt` test, the six refused attempts, the three allowed commands and the missing sandbox: `docs/decisions/0038-prototype-builder-in-the-agent-sdk-harness.md`.
- The container and two-host proxy: `docs/decisions/0044-public-demo-in-replay-mode-and-a-sandboxed-builder-for-self-hosting.md`. The "images not built end to end" status is in the README, "Run it yourself".
