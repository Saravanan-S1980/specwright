# Week 13 sessions: many projects, one place

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number.

Where we are: the Claude Desktop extension (v0.2.0) is installed and working on my laptop with my own keys and a data folder I chose. Two gaps showed up on the first day:

1. **One project per data folder.** The MCP tools always use one project, so loading a second set of inputs mixes it with the first. I want one data folder for all my product work, with a project per feature or initiative.
2. **Chat and the web app don't share data.** Specs can only be accepted in the web app, but the web app reads `backend/.data`, while the extension writes to its own folder. A project started in chat never reaches the review screen.

## Session 37: projects in MCP, and one shared data folder

> **Projects in MCP.** Add `list_projects`, `create_project(name)` and `use_project(name)`. Every other tool works on the active project, and its result names that project, so Claude and I can always see which one we're in. The active project is remembered in the data folder, so it survives a restart. Loading inputs with no active project fails with a message that says to create or pick one; it never falls back to a default project silently. Existing data keeps working: what's there today becomes a project called "default".
>
> **One data folder for chat and the web app.** The web app and API can run against the extension's data folder: one setting (`SPECWRIGHT_DATA_DIR`) sets the database and both caches together. The README gets a short "review in the web app" section: point `SPECWRIGHT_DATA_DIR` at the same folder you gave the extension, start the API and web app, and every project created in chat is there to review. Both can run at once, so make SQLite safe for two processes (WAL mode and a busy timeout), and add a test that writes from two processes at the same time.
>
> **Release.** Bump to 0.3.0 so I can tag `v0.3.0` and the extension updates. Write the laptop check steps for the new tools and the shared folder.
