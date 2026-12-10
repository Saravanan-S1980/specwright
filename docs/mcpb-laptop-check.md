# Check the extension on your Windows laptop

Nobody could test `specwright.mcpb` on Windows while it was built, so this is the list to run once. Each step says what you should see. If a step doesn't match, stop there and send me that step's number and the last 30 lines of the log (step 4 says where). Logs never contain your keys.

You need: Claude Desktop, both of your own keys (Anthropic and Voyage AI), and `specwright.mcpb` (from the release, or from the `extension` job's `specwright.mcpb` artifact on the pull request).

1. **Python is ready.** Open PowerShell and run `python --version`.
   You should see `Python 3.12.x` (3.13 also works). If a Microsoft Store window opens instead, Python isn't on your PATH: rerun the python.org installer, choose Modify, and tick "Add python.exe to PATH".

2. **The old setup is gone.** Follow "If you set Specwright up by hand before" in the README: delete the `specwright` block from `claude_desktop_config.json`, quit Claude Desktop from the tray, end every `python.exe` in Task Manager, reopen.
   Under Settings, Developer, Local MCP servers you should see no `specwright` entry.

3. **Install.** Double-click `specwright.mcpb`.
   Claude Desktop opens an install screen for Specwright 0.2.0 with three fields: Anthropic API key, Voyage AI API key (both shown as dots, not text) and Data folder (default `C:\Users\<you>\Specwright`). You can't finish with either key empty. Enter your keys and install.

4. **First start installs packages.** Open Settings, Extensions, Specwright.
   It may show as disconnected or starting for a few minutes. Meanwhile `C:\Users\<you>\Specwright\runtime\py312-xxxxxxxx` fills up with folders. The log is `mcp-server-Specwright.log` in `%APPDATA%\Claude\logs` (on an MSIX install: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs`). It should say `Specwright: installing packages for the first time`, then pip's lines, then `Processing request of type ListToolsRequest`. If it says "An Application Control policy has blocked this file", that is Windows Smart App Control (see the README gotchas).

5. **It's running, with 15 tools.** In a new chat, open the tools menu.
   Specwright lists 15 tools. `build_prototype` is not among them. There is no tool to review or accept a spec.

6. **A second start is quick.** In Settings, Extensions, turn Specwright off and on.
   It is running again within a few seconds, and the log has no pip lines.

7. **It works with your keys.** Ask: "Use Specwright to load clinic_mixed_v1.1, then search it for what the receptionist said about insurance."
   Claude calls `load_dataset`, then `search_evidence`, and answers with evidence IDs. Costs a few cents. `C:\Users\<you>\Specwright` now holds `specwright.db`, `cache` and `runtime`.

8. **Nothing is written next to the code.** Find the extension's own folder (search `%APPDATA%\Claude` for `launcher.py`).
   It has no `__pycache__`, no `.db` file and no `traces` folder. Those are in your data folder (`traces` appears after the first model call).

9. **A missing key is named.** Settings, Extensions, Specwright: clear the Voyage key and save.
   Either Claude Desktop refuses to start it, or the log says `Specwright can't start: the Voyage API key (VOYAGE_API_KEY) is missing.` Put the key back afterwards.

10. **Claude asks before accepting.** In a new chat: "Use Specwright to find the problems and define features for the top two."
    Claude shows you the drafts and asks which to accept. It does not call `review_feature` by itself. If you then ask for the PRD, `write_prd` should refuse, naming the accepted features that have no accepted spec. That is expected: specs are accepted in the web app.

11. **One server only.** In Task Manager, Details, with Claude Desktop open.
    One `python.exe` belongs to Specwright. After you quit Claude Desktop from the tray, it is gone.
