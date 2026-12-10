# Week 12 sessions: share it as a Claude Desktop extension

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number.

Where we are: the pipeline, the review screens and the new look are done, and the public demo is live. Today the MCP server only runs on my laptop, set up by hand in `claude_desktop_config.json`. I want colleagues and people who see it on LinkedIn to install it with a double-click and run it on **their own** Anthropic and Voyage keys, so every call is billed to them and I never see their keys.

## Session 36: the `.mcpb` extension

> First, a small fix: a stage page whose output is stale says so at the top, matching the rail (for example, the Prototype tab says "Built from an older design" instead of "ready").
>
> Then package the MCP server as a Claude Desktop extension (`.mcpb`, manifest_version 0.3). Read the MCPB spec in the `modelcontextprotocol/mcpb` repo before choosing how to ship Python and its dependencies, and record the choice in an ADR.
> - **User config:** an Anthropic API key and a Voyage API key, both `sensitive` and required, so Claude Desktop stores them in the OS keychain; and a data folder (directory, default `${HOME}/Specwright`). Map them to `SPECWRIGHT_API_KEY`, `VOYAGE_API_KEY`, the database URL and both cache paths, so nothing is written next to the code or in a folder the user didn't pick.
> - **No prototype builder in the extension.** Leave out `claude-agent-sdk` and Playwright. `build_prototype` is not listed when they're missing; the README says how to get it with the full install.
> - **No review or accept tools for specs**, as before. Tool descriptions say the user must ask before anything is accepted.
> - **Safety:** a test that fails if any key, `.env` file or database ends up in the bundle; the server refuses to start without both keys and names the missing one; uploaded content stays untrusted data.
> - **Build:** a script and a CI job that run `mcpb validate` and `mcpb pack`, and attach `specwright.mcpb` to a GitHub Release when I push a version tag. Version 0.2.0.
> - **Install guide in the README,** three steps at most: install Python 3.12, download `specwright.mcpb`, double-click and enter your keys. Its first line: use only data you're allowed to send to these accounts, so no employer or client documents on personal keys. Add how to remove my old hand-written config entry so the server doesn't run twice.
>
> You can't test it on Windows here. Write the steps I'll follow on my laptop to check it, and what I should see at each one.
