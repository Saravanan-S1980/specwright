# Check the extension on your Windows laptop

Nobody could test `specwright.mcpb` on Windows while it was built, so this is the list to run once. Each step says what you should see. If a step doesn't match, stop there and send me that step's number and the last 30 lines of the log (step 4 says where). Logs never contain your keys.

You need: Claude Desktop, both of your own keys (Anthropic and Voyage AI), and `specwright.mcpb` (from the release, or from the `extension` job's `specwright.mcpb` artifact on the pull request).

1. **Python is ready.** Open PowerShell and run `python --version`.
   You should see `Python 3.12.x` (3.13 also works). If a Microsoft Store window opens instead, Python isn't on your PATH: rerun the python.org installer, choose Modify, and tick "Add python.exe to PATH".

2. **The old setup is gone.** Follow "If you set Specwright up by hand before" in the README: delete the `specwright` block from `claude_desktop_config.json`, quit Claude Desktop from the tray, end every `python.exe` in Task Manager, reopen.
   Under Settings, Developer, Local MCP servers you should see no `specwright` entry.

3. **Install.** Double-click `specwright.mcpb`.
   Claude Desktop opens an install screen for Specwright 0.4.0 with three fields: Anthropic API key, Voyage AI API key (both shown as dots, not text) and Data folder (default `C:\Users\<you>\Specwright`). You can't finish with either key empty. Enter your keys and install.

4. **First start installs packages.** Open Settings, Extensions, Specwright.
   It may show as disconnected or starting for a few minutes. Meanwhile `C:\Users\<you>\Specwright\runtime\py312-xxxxxxxx` fills up with folders. The log is `mcp-server-Specwright.log` in `%APPDATA%\Claude\logs` (on an MSIX install: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs`). It should say `Specwright: installing packages for the first time`, then pip's lines, then `Processing request of type ListToolsRequest`. If it says "An Application Control policy has blocked this file", that is Windows Smart App Control (see the README gotchas).

5. **It's running, with 26 tools.** In a new chat, open the tools menu.
   Specwright lists 26 tools, including `list_projects`, `create_project`, `use_project`, `get_spec_review`, `export_spec`, `import_spec_review`, `review_spec_line`, `accept_section_defaults`, `accept_spec`, `export_prd` and `get_build_brief`. `build_prototype` is not among them: the extension has no builder.

6. **A second start is quick.** In Settings, Extensions, turn Specwright off and on.
   It is running again within a few seconds, and the log has no pip lines.

7. **It works with your keys, and asks for a project first.** In a new data folder, ask: "Use Specwright to load clinic_mixed_v1.1, then search it for what the receptionist said about insurance."
   Claude calls `load_dataset`, which refuses with "No project is active. Call create_project(name) to start one, or use_project(name) to pick one". Claude then asks you for a project name (or makes one if you gave it), calls `create_project`, and then `load_dataset` and `search_evidence`, and answers with evidence IDs. Every result names the project. Costs a few cents. `C:\Users\<you>\Specwright` now holds `specwright.db`, `cache` and `runtime`.

8. **Nothing is written next to the code.** Find the extension's own folder (search `%APPDATA%\Claude` for `launcher.py`).
   It has no `__pycache__`, no `.db` file and no `traces` folder. Those are in your data folder (`traces` appears after the first model call).

9. **A missing key is named.** Settings, Extensions, Specwright: clear the Voyage key and save.
   Either Claude Desktop refuses to start it, or the log says `Specwright can't start: the Voyage API key (VOYAGE_API_KEY) is missing.` Put the key back afterwards.

10. **Claude asks before accepting.** In a new chat: "Use Specwright to find the problems and define features for the top two."
    Claude shows you the drafts and asks which to accept. It does not call `review_feature` by itself. If you then ask for the PRD, `write_prd` should refuse, naming the accepted features that have no accepted spec. That is expected: each spec has to be reviewed and accepted first (steps 19 to 24).

11. **One server only.** In Task Manager, Details, with Claude Desktop open.
    One `python.exe` belongs to Specwright. After you quit Claude Desktop from the tray, it is gone.

## New in 0.3.0: projects, and one folder for chat and the web app

You need steps 1 to 11 done once, plus Python and Node for the web app (the "Run it" section of the README).

12. **Two projects stay apart.** In a chat: "Create a Specwright project called Refund requests and load clinic_tickets_v1 into it." Then: "Create a project called Onboarding and load clinic_mixed_v1.1 into it. Then switch back to Refund requests and search for double charges."
    Each answer names its project. The search in Refund requests finds only tickets, nothing from the interviews loaded into Onboarding. `list_projects` shows both, with Refund requests marked active.

13. **A second name is refused.** Ask: "Create another project called refund requests."
    Claude reports that the project already exists and offers to switch to it. It does not make a copy.

14. **The choice survives a restart.** Quit Claude Desktop from the tray, end every `python.exe`, reopen, and ask: "Which Specwright project are we in?"
    Claude calls `list_projects`, and the active project is the one you last used. If you wiped the data folder first, it says no project is active and asks you to pick one.

15. **No quiet default.** In a chat, ask: "Load this text into Specwright" before you pick a project, with a brand new data folder.
    The load fails and tells Claude to create or pick a project. Nothing appears in `list_projects`.

16. **Old data is "default".** If you copied an old `specwright.db` into the data folder (see the README), `list_projects` lists a project called `default` with your old files. It is not active until you ask Claude to use it.

17. **The web app sees chat's projects.** Follow "Review in the web app" in the README (set `SPECWRIGHT_DATA_DIR` to your Specwright folder, start the API and the web app).
    Open http://localhost:3000. Refund requests and Onboarding are listed, with their file counts. Open Refund requests and its files are there.

18. **Both at once.** With the web app still open, ask Claude to load another file into Refund requests, then refresh the web app.
    The new file shows up, and neither side reported "database is locked". Then upload a file in the web app while Claude is loading another into the same project: both finish.

## New in 0.4.0: review specs in chat, with a Word copy, and a prototype from the brief

You need steps 1 to 11 done once. These steps use up about five dollars of model calls (the spec, the PRD and the design). You don't need the web app.

19. **Get one accepted feature.** In a new chat: "In Specwright, create a project called Reminders, load clinic_mixed_v1.1, find the problems and define features for the top problem." When Claude shows the draft, say "Accept FT-1." Then: "Write the spec for FT-1."
    The spec takes a minute or two. Claude says how many lines need your call (about 15 to 40) and does not accept anything.

20. **Claude shows the lines first.** Ask: "What needs my call on FT-1?"
    Claude calls `get_spec_review` and shows the lines, numbered, each with its kind (decision, question, check or default) and the writer's reason. It does not summarise them away. Nothing has changed yet: ask again and you get the same list.

21. **A Word copy.** Ask: "Export the FT-1 spec to Word."
    Claude gives a path like `C:\Users\<you>\Specwright\exports\reminders\FT-1-spec-v1.docx`. Open it. You see the six sections, with each proposed line marked "(Proposed, line 7, default. Why: ...)", and the process flow as a list of steps. The last page is landscape and holds the **Review table** with five columns: No., Kind, Line, Reason, My call. My call is empty and shaded. Ask for the export again: you get `FT-1-spec-v1-2.docx`, and the first file is untouched.

22. **Mark it up and import it.** In the first file's My call column: write `Confirm` on a few rows, `Reject` on one, a full new sentence on one more, leave some blank, and type `Confrim` (a typo) on one row. Save the file, then ask: "Import that file."
    Claude calls `import_spec_review` and shows you the report. The rows you confirmed, rejected and reworded are listed as applied. The blank rows are listed as left open. The typo row is listed as not applied, with the reason, and that line is still open. Nothing is accepted.

23. **No skimming past it.** Ask: "Accept all the defaults." Claude accepts them one section at a time, and shows you each section's defaults before it does. It never accepts every section in one call. Then ask: "Accept the FT-1 spec."
    Claude first asks you "Accept the FT-1 spec?" by name. Say yes while a decision, question or check is still open. The tool refuses and names each open line by number. Settle those in chat (for example "confirm 15, and for 16 the answer is ...") and ask again. This time it accepts.

24. **Every choice is on record.** Ask: "Show the decisions log."
    Every spec decision (each line you decided in chat, each section of defaults, the acceptance) says it was made "via chat". The lines you decided in Word say "via chat" too, because the import is a chat tool.

25. **The PRD, and a Word copy.** Ask: "Write the PRD." Claude asks "Write the PRD from FT-1?" first. Say yes. When it is done, ask: "Export the PRD to Word."
    `exports\reminders\prd-v1.docx` opens with the summary, the scope, the functional specification (copied from your accepted spec) and the evidence appendix. Each sentence ends with its evidence IDs in brackets. The process flow is a bulleted list of steps, because Word can't draw the diagram.

26. **A prototype from the brief.** Ask: "Accept the PRD. Then design the screens, and accept the design if it looks right." Say yes each time Claude asks. Then: "Build a clickable prototype of it."
    Claude calls `get_build_brief` (there is no `build_prototype` tool) and writes an artifact. Check three things in it: every screen has a row of state buttons, every flow step is a button that goes to the next screen, and a Messages button opens a drawer. Then open the artifact's source and search for `data-story`, `data-step`, `data-screen` and `data-ac`. Each story ID of the design appears in some `data-story`, and the step buttons carry all four. The artifact contains no evidence IDs and makes no network calls.
