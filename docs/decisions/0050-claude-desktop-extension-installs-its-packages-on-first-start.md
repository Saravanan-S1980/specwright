# 0050: The Claude Desktop extension installs its packages on first start

Date: 2026-12-10

## Context
Session 36 packages the MCP server as a `.mcpb` extension (manifest_version 0.3) so a colleague installs it with a double-click and runs it on their own Anthropic and Voyage keys. The author never sees the keys.

The MCPB spec (`modelcontextprotocol/mcpb`, README and MANIFEST.md) gives four server types:

| Type | What the spec says | Fit here |
| --- | --- | --- |
| `node` | Recommended: Node ships with Claude Desktop | The server is Python |
| `binary` | Self-contained executable per platform | Needs a PyInstaller-style build on every OS, and I can only test on none of them here |
| `python` | Bundle packages in `server/lib` or a venv. **"Cannot portably bundle compiled dependencies (e.g. pydantic, which the MCP Python SDK requires)"** | Our packages include `pydantic-core`, `numpy`, `tokenizers`, `orjson` and more, all compiled |
| `uv` | The host installs dependencies from `pyproject.toml`. Cross-platform, ~100 KB bundle | **manifest_version 0.4 only.** The 0.3 schema's `server.type` enum is `python`, `node`, `binary` |

The brief fixes manifest_version 0.3 and says "install Python 3.12" is step one, so `uv` is out for now. That leaves `python`, and the spec's own warning applies: a `server/lib` built on the CI's Linux machine would not run on a Windows laptop.

## Decision
**Type `python`. The bundle holds our code and a `requirements.txt`. On first start a small launcher (`extension/launcher.py`, standard library only) runs `pip install --target` into the data folder the person picked, then runs the server in the same process.**

- **Why not bundle wheels for every platform?** One `specwright.mcpb` would need cp312 wheels for Windows, two macOS chips and Linux. The compiled packages come to tens of MB per platform, and I can't test any of them on Windows from here.
- **Why `--target` and not a virtual environment?** It makes a plain folder. There is no activation, no `Scripts` or `bin` difference between Windows and macOS, and pip's "externally managed environment" refusal (Homebrew and Debian Pythons) doesn't apply to `--target`.
- **Why the same process and not a child?** The README already records that quitting Claude Desktop leaves `python.exe` running on Windows. A second process would double that problem. One process also keeps stdin and stdout as the protocol, untouched.
- **Where things go.** Packages are in `<data folder>/runtime/py<version>-<hash of requirements.txt>/`, so a new extension version or a different Python installs fresh and old folders are removed. The database, both caches and the model-call traces are in the data folder too. The launcher makes the data folder the working directory because traces use a relative `traces/` path. It sets `sys.dont_write_bytecode` so no `__pycache__` appears next to the code.
- **Keys are checked first,** before the data folder is created or anything is installed, so a missing key is reported in a second and names the key. The same check (`mcp_server/keys.py`) runs when the server is started by hand.
- **Left out of the extension:** `claude-agent-sdk` and `playwright` (the prototype builder, as briefed), and `fastapi`, `uvicorn` and `python-multipart` (the web API, which the MCP server never imports). `build_prototype` is registered only when both builder packages are importable, so it simply isn't listed in the extension.
- **One list of packages.** `scripts/build_mcpb.py` reads `backend/pyproject.toml` and removes the left-out ones, so the extension can't drift from the backend.

## Alternatives considered
- **`uv` type, manifest 0.4.** The spec's recommended route for Python: no Python install, no first-start download, no per-platform problem. I'd move to it once I can test it on Claude Desktop. It changes the brief's manifest version and step one, so it is not done here.
- **A bundled `server/lib` built in CI.** Works only on the platform that built it. The spec says so.
- **Wheels for every platform inside the bundle, installed offline.** Large, and I can't test it on Windows from here.
- **A virtual environment in the data folder.** More moving parts on Windows for no gain over `--target`.

## Consequences
- The first start needs the internet and takes a few minutes (10 seconds on a fast connection, measured here). Claude Desktop may show the server as disconnected until it finishes. Later starts take about 3 seconds.
- `requirements.txt` uses the same version ranges as `pyproject.toml`, not exact pins. A broken release of a dependency could break a fresh install until the range is tightened.
- Windows Smart App Control can block unsigned compiled packages (the README's existing gotcha). A pip-installed `pydantic-core` is no different from before.
- The extension has no web app, and no tool to review or accept a spec on purpose. `write_prd` needs every accepted feature to have an accepted spec, so a person with only the extension can go as far as `specify_feature`, and the PRD step needs the full install. The owner decided (2026-12-10) to keep it that way: no spec review or accept tool on MCP, ever, because accepting a spec is a person's decision made while reading it in the web app. **Reversed on 2026-12-20 by [ADR 0052](0052-review-specs-in-chat-with-a-word-copy.md) (Session 38): the spec can now be reviewed and accepted in chat or in a Word file, with guardrails.**
- The owner chose to keep the `python` type with the first-run install for now (2026-12-10). Revisit when `uv` (manifest 0.4) is supported by the Claude Desktop versions colleagues use.
