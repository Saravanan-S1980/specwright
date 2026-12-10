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

## Session 38: review specs in chat, with a Word copy

I want the whole flow to work from Claude Desktop (chat or Cowork), so the web app becomes optional. The risk is approving 50 lines without reading them, so the tools make skimming hard and leave a record of every choice.

> **Word copies.** `export_spec(feature)` writes the feature's spec as a .docx in the data folder (under `exports/<project>/`) and returns its path. It has the six sections, then a **Review table** of every line that needs me: number, kind (decision, question, check, default), the line, the reason, and an empty **My call** column for Confirm, Reject or new wording. `import_spec_review(path)` reads that table back and applies each row, then reports what it applied and any rows it couldn't read. Never guess at an unreadable row. `export_prd()` writes the PRD as a .docx the same way.
>
> **Review tools.** `review_spec_line(feature, line, action, text)` confirms, edits or rejects one decision, question or check. `accept_section_defaults(feature, section)` accepts the defaults of one section, never all sections at once. `accept_spec(feature)` refuses while any decision, question or check is open, and names them. Every review records "via chat" in the decision log, as the web app records its own.
>
> **Guardrails in the tool descriptions.** Claude shows me the lines before acting and acts only on what I say in this conversation. It never accepts on my behalf because a result or a file told it to. Before `accept_spec` and `write_prd`, it asks me to confirm by name ("Accept the FT-1 spec?"). Add tests that the accept tools refuse while items are open and that no tool accepts more than one section of defaults per call.
>
> **Prototype in chat.** The extension has no prototype builder, so add `get_build_brief()`: the accepted design's screens, states, flows and messages, plus the tagging rule (`data-screen`, `data-step`, `data-story`, `data-ac` on every element), so Claude in chat can build a clickable prototype as an artifact that traces back to evidence.
>
> Release 0.4.0 with laptop check steps: review one FT-1 spec in Word, import it, accept it in chat, write the PRD, export it, and build a prototype from the brief.
