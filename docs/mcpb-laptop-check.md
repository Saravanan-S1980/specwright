# Check the extension on your Windows laptop

Nobody could test `specwright.mcpb` on Windows while it was built, so this is the list to run once. Each step says what you should see. If a step doesn't match, stop there and send me that step's number and the last 30 lines of the log (step 4 says where). Logs never contain your keys.

You need: Claude Desktop, both of your own keys (Anthropic and Voyage AI), and `specwright.mcpb` (from the release, or from the `extension` job's `specwright.mcpb` artifact on the pull request).

1. **Python is ready.** Open PowerShell and run `python --version`.
   You should see `Python 3.12.x` (3.13 also works). If a Microsoft Store window opens instead, Python isn't on your PATH: rerun the python.org installer, choose Modify, and tick "Add python.exe to PATH".

2. **The old setup is gone.** Follow "If you set Specwright up by hand before" in the README: delete the `specwright` block from `claude_desktop_config.json`, quit Claude Desktop from the tray, end every `python.exe` in Task Manager, reopen.
   Under Settings, Developer, Local MCP servers you should see no `specwright` entry.

3. **Install.** Double-click `specwright.mcpb`.
   Claude Desktop opens an install screen for Specwright 0.3.0 with three fields: Anthropic API key, Voyage AI API key (both shown as dots, not text) and Data folder (default `C:\Users\<you>\Specwright`). You can't finish with either key empty. Enter your keys and install.

4. **First start installs packages.** Open Settings, Extensions, Specwright.
   It may show as disconnected or starting for a few minutes. Meanwhile `C:\Users\<you>\Specwright\runtime\py312-xxxxxxxx` fills up with folders. The log is `mcp-server-Specwright.log` in `%APPDATA%\Claude\logs` (on an MSIX install: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs`). It should say `Specwright: installing packages for the first time`, then pip's lines, then `Processing request of type ListToolsRequest`. If it says "An Application Control policy has blocked this file", that is Windows Smart App Control (see the README gotchas).

5. **It's running, with 18 tools.** In a new chat, open the tools menu.
   Specwright lists 18 tools, including `list_projects`, `create_project` and `use_project`. `build_prototype` is not among them. There is no tool to review or accept a spec.

6. **A second start is quick.** In Settings, Extensions, turn Specwright off and on.
   It is running again within a few seconds, and the log has no pip lines.

7. **It works with your keys, and asks for a project first.** In a new data folder, ask: "Use Specwright to load clinic_mixed_v1.1, then search it for what the receptionist said about insurance."
   Claude calls `load_dataset`, which refuses with "No project is active. Call create_project(name) to start one, or use_project(name) to pick one". Claude then asks you for a project name (or makes one if you gave it), calls `create_project`, and then `load_dataset` and `search_evidence`, and answers with evidence IDs. Every result names the project. Costs a few cents. `C:\Users\<you>\Specwright` now holds `specwright.db`, `cache` and `runtime`.

8. **Nothing is written next to the code.** Find the extension's own folder (search `%APPDATA%\Claude` for `launcher.py`).
   It has no `__pycache__`, no `.db` file and no `traces` folder. Those are in your data folder (`traces` appears after the first model call).

9. **A missing key is named.** Settings, Extensions, Specwright: clear the Voyage key and save.
   Either Claude Desktop refuses to start it, or the log says `Specwright can't start: the Voyage API key (VOYAGE_API_KEY) is missing.` Put the key back afterwards.

10. **Claude asks before accepting.** In a new chat: "Use Specwright to find the problems and define features for the top two."
    Claude shows you the drafts and asks which to accept. It does not call `review_feature` by itself. If you then ask for the PRD, `write_prd` should refuse, naming the accepted features that have no accepted spec. That is expected: specs are accepted in the web app.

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
