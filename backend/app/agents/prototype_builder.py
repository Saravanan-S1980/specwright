"""The prototype builder: an agent that runs inside the Claude Agent SDK harness. Session 26, ADR 0038.

Every other agent here (critic, citation checker, design critic) runs in a loop WE wrote: Claude calls our tools,
our code runs them and checks the answers. This one is different. The Agent SDK is the harness behind Claude Code.
It gives Claude real tools (read, write and edit files, run a shell command), runs the loop itself, and stops it at a
turn limit or a cost cap. We don't write the loop. We decide what Claude may touch, and we check the result.

    accepted design + PRD scope ──► folder with a fixed Vite/React/Tailwind project and design.json
                                         │
              Claude (Sonnet) in the harness: write src/, `npm install`, `npm run build`, read errors, fix, repeat
                                         │         every tool call goes through our guard first (`check_tool_call`)
                                         ▼
                      code checks, no model (build passes, routes, flow steps, story and criterion tags, no network calls)

Why a guard of our own? Because the harness setting that looks like a fence (`cwd`) is not one. In a test on
2026-12-07, an agent told to write `../escape.txt` did, with `cwd` set and the tool allowed. So every call passes a
PreToolUse hook that says yes or no in plain Python (`check_tool_call`), which tests can run without a model.

The limits, and the one-line reason for each (the ADR has the long version):
- Read anywhere in the folder, write only in `src/`: the agent can't change package.json, so it can't hide a command in a
  build script, and it can't touch anything outside the folder.
- Shell: exactly `npm install`, `npm run build`, `npm run lint`. Nothing else can reach the network or the disk.
- Network: the folder's `.npmrc` pins the npm registry and turns install scripts off. No tool but the shell can reach a
  network at all (web tools are not in the tool list).
- A turn cap and a cost cap (config.py): a loop that can't make the build pass must still stop.

The prototype is a static site. The agent never sees evidence: only the design, which holds stories and criteria.
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, computed_field

from app.config import cost_usd, settings
from app.design_system import COMPONENTS
from app.llm import write_trace
from app.stages.design import DesignSpec, Flow, FlowStep
from app.stages.prd import CheckResult, ScopeItem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
TRACE_PATH = Path("traces/prototype_builder.jsonl")
MARKER = ".specwright-prototype"  # proves a folder is one of ours, so a rebuild never deletes anything else

ALLOWED_COMMANDS = ("npm install", "npm run build", "npm run lint")
AGENT_TOOLS = ["Read", "Write", "Edit", "Bash"]  # the only tools the agent is given; no web tools, no task tools
SVG_NAMESPACE = "http://www.w3.org/"  # xmlns="http://www.w3.org/2000/svg" is a name, not a request


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("prototype_builder_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.prototype_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- the fixed project the agent starts in ------------------------------------------------
# Plain strings, not a template folder, so there is nothing to forget to ship with the package. The agent can read
# all of these and write none of them (the guard only lets it write under src/). Versions are pinned so a build
# today is a build next month. TypeScript stays on 6.0 because typescript-eslint does not support 7 yet.

SCAFFOLD: dict[str, str] = {
    MARKER: "Made by Specwright's prototype builder. A rebuild may delete this folder.\n",
    "package.json": json.dumps({
        "name": "specwright-prototype", "private": True, "version": "0.0.0", "type": "module",
        "scripts": {"build": "tsc --noEmit && vite build", "lint": "eslint src"},
        "dependencies": {"react": "19.3.1", "react-dom": "19.3.1", "react-router-dom": "7.18.7"},
        "devDependencies": {
            "@eslint/js": "10.0.1", "@tailwindcss/vite": "4.3.5", "@types/react": "19.3.3", "@types/react-dom": "19.3.0",
            "@vitejs/plugin-react": "6.3.1", "eslint": "10.16.0", "eslint-plugin-react-hooks": "7.1.1", "globals": "17.15.0",
            "tailwindcss": "4.3.5", "typescript": "6.0.3", "typescript-eslint": "8.74.0", "vite": "8.4.1"},
    }, indent=2) + "\n",
    # The registry is pinned here, and install scripts are off: a package can't run code on our machine while installing.
    ".npmrc": "registry=https://registry.npmjs.org/\nignore-scripts=true\naudit=false\nfund=false\n",
    "vite.config.ts": ('import { defineConfig } from "vite";\nimport react from "@vitejs/plugin-react";\n'
                       'import tailwindcss from "@tailwindcss/vite";\n\n'
                       '// base "./" makes the built files work from any sub-path, which is how the API serves them.\n'
                       'export default defineConfig({ base: "./", plugins: [react(), tailwindcss()] });\n'),
    "tsconfig.json": json.dumps({"compilerOptions": {
        "target": "ES2022", "lib": ["ES2022", "DOM", "DOM.Iterable"], "module": "ESNext", "moduleResolution": "Bundler",
        "jsx": "react-jsx", "strict": True, "noEmit": True, "skipLibCheck": True, "types": ["vite/client"], "isolatedModules": True},
        "include": ["src"]}, indent=2) + "\n",
    "eslint.config.js": ('import js from "@eslint/js";\nimport globals from "globals";\nimport reactHooks from "eslint-plugin-react-hooks";\n'
                         'import tseslint from "typescript-eslint";\n\nexport default tseslint.config({\n'
                         '  files: ["src/**/*.{ts,tsx}"],\n  extends: [js.configs.recommended, ...tseslint.configs.recommended],\n'
                         '  languageOptions: { globals: globals.browser },\n  plugins: { "react-hooks": reactHooks },\n'
                         '  rules: { ...reactHooks.configs.recommended.rules },\n});\n'),
    "index.html": ('<!doctype html>\n<html lang="en">\n  <head>\n    <meta charset="UTF-8" />\n'
                   '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n    <title>Prototype</title>\n  </head>\n'
                   '  <body>\n    <div id="root"></div>\n    <script type="module" src="/src/main.tsx"></script>\n  </body>\n</html>\n'),
    "src/index.css": '@import "tailwindcss";\n',
}


# ---- ids and the design the agent reads ---------------------------------------------------

def flow_steps(flow: Flow) -> list[tuple[str, FlowStep]]:
    """Every step of a flow with its ID: `FT-4.S2:3` is the third main step, `FT-4.S2:b1.2` the second step of the first branch.

    The IDs are made here, in code, like every other ID in the design (ADR 0031). The agent copies them into `data-step`
    and the checks look for them, so the two can't disagree. Session 27's click-through uses the same function.
    """
    main = [(f"{flow.story_id}:{n}", s) for n, s in enumerate(flow.steps, start=1)]
    branched = [(f"{flow.story_id}:b{b}.{n}", s) for b, branch in enumerate(flow.branches, start=1) for n, s in enumerate(branch.steps, start=1)]
    return main + branched


def _step_json(step_id: str, step: FlowStep) -> dict:
    return {"id": step_id, "screen": step.screen, "action": step.action, "next_screen": step.next_screen,
            "next_state": step.next_state, "criteria": step.criteria}


def required_ids(spec: DesignSpec) -> dict[str, list[str]]:
    """What the code checks will look for. Screen and message criteria only: a system criterion has nothing to show."""
    return {
        "routes": [f"/{s.id}" for s in spec.screens],
        "step_ids": [sid for f in spec.flows for sid, _ in flow_steps(f)],
        "story_ids": [s.id for s in spec.stories],
        "criterion_ids": [c.id for c in spec.criteria if c.surface != "system"],
    }


def design_for_agent(spec: DesignSpec, scope: list[ScopeItem]) -> dict:
    """The design as `design.json`. It has no evidence: the design never did, and the agent must not invent a link to any."""
    return {
        "entry_screen": spec.entry_screen,
        "features": [{"id": i.feature_id, "title": i.title} for i in scope],
        "stories": [s.model_dump(include={"id", "feature_id", "text"}) for s in spec.stories],
        "criteria": [c.model_dump(include={"id", "feature_id", "surface", "given", "when", "then"}) for c in spec.criteria if c.surface != "system"],
        "screens": [s.model_dump() for s in spec.screens],
        "messages": [m.model_dump() for m in spec.messages],
        "flows": [{"story_id": f.story_id,
                   "steps": [_step_json(sid, s) for sid, s in flow_steps(f) if ":b" not in sid],
                   "branches": [{"at_step": b.at_step, "condition": b.condition,
                                 "steps": [_step_json(sid, s) for sid, s in flow_steps(f) if sid.startswith(f"{f.story_id}:b{n}.")]}
                                for n, b in enumerate(f.branches, start=1)]} for f in spec.flows],
        "design_system": {c.name: {"shows": c.shows, "offers": c.offers} for c in COMPONENTS.values()},
        "required": required_ids(spec),
    }


def prepare_folder(out_dir: Path, spec: DesignSpec, scope: list[ScopeItem]) -> None:
    """Make `out_dir` the starting project. A folder from an earlier build is replaced, but only if it is one of ours."""
    if out_dir.exists():
        if not (out_dir / MARKER).exists():
            raise ValueError(f"{out_dir} exists and is not a prototype folder this builder made, so it is not deleted.")
        shutil.rmtree(out_dir)
    for rel, text in SCAFFOLD.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (out_dir / "design.json").write_text(json.dumps(design_for_agent(spec, scope), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


# ---- the guard: what the agent may do -----------------------------------------------------

def _resolve(raw: object, root: Path) -> Path | None:
    """The real path a tool would touch, or None if it is not a plain path. Symlinks are followed, so they can't be a way out."""
    if not isinstance(raw, str) or not raw.strip() or "\0" in raw or raw.startswith("~"):
        return None  # "~" is expanded by some tools and not by Path, so it is refused instead of guessed at
    return (root / raw).resolve()  # an absolute `raw` replaces `root`, which is the point


def check_tool_call(tool: str, tool_input: dict[str, Any], out_dir: Path) -> str | None:
    """None if the harness may run this call, otherwise the reason it may not (the agent reads the reason).

    Plain Python on purpose: the rule that keeps the agent in its folder is the one thing worth testing without a model.
    """
    root = out_dir.resolve()
    if tool not in AGENT_TOOLS:
        return f"The tool {tool} is not available. Use Read, Write, Edit and Bash."
    if tool == "Bash":
        command = tool_input.get("command")
        if tool_input.get("run_in_background") or tool_input.get("dangerouslyDisableSandbox"):
            return "Run the command in the foreground, with the normal settings."
        if not isinstance(command, str) or command.strip() not in ALLOWED_COMMANDS:
            return (f"Only these commands are allowed, written exactly like this: {', '.join(ALLOWED_COMMANDS)}. "
                    "No cd, pipes, && or other commands. Use Read to look at files.")
        return None
    path = _resolve(tool_input.get("file_path"), root)
    if path is None:
        return "The file_path is not a plain path inside the project folder."
    if not path.is_relative_to(root):
        return f"{tool} is limited to the project folder. {tool_input.get('file_path')} is outside it."
    if tool in ("Write", "Edit") and (path == root / "src" or not path.is_relative_to(root / "src")):
        return "Write and Edit work only on files inside src/. Everything else in the project is fixed."
    return None


@dataclass
class Denial:
    tool: str
    reason: str
    detail: str


def make_guard(out_dir: Path, denials: list[Denial]):
    """The PreToolUse hook the harness calls before every tool call. A denial is recorded and sent back to the agent."""

    async def guard(input_data: dict, tool_use_id: str | None, context: Any) -> dict:
        tool, tool_input = input_data.get("tool_name", ""), input_data.get("tool_input") or {}
        reason = check_tool_call(tool, tool_input, out_dir)
        if reason is None:
            return {}  # no opinion: the allowed-tools list still has to say yes
        denials.append(Denial(tool=tool, reason=reason, detail=str(tool_input.get("file_path") or tool_input.get("command") or "")[:200]))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}

    return guard


def agent_options(out_dir: Path, system_prompt: str, denials: list[Denial]):
    """The harness settings. Imported here so the module (and its tests) load without the SDK's CLI being used."""
    from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

    if not settings.api_key:
        raise RuntimeError("No API key. Set SPECWRIGHT_API_KEY (or ANTHROPIC_API_KEY): the Agent SDK is not allowed to look for one itself.")
    return ClaudeAgentOptions(
        model=settings.model_main,
        system_prompt=system_prompt,
        cwd=str(out_dir),
        tools=AGENT_TOOLS,  # what exists at all
        allowed_tools=["Read", "Write", "Edit", *(f"Bash({c})" for c in ALLOWED_COMMANDS)],  # what needs no prompt
        permission_mode="dontAsk",  # nobody is there to ask: anything not allowed is refused
        setting_sources=[],  # no CLAUDE.md, no user settings, no project hooks: the agent gets this prompt and nothing else
        max_turns=settings.prototype_max_turns,
        max_budget_usd=settings.prototype_max_cost_usd,
        env={"ANTHROPIC_API_KEY": settings.api_key},  # explicit: cloud sessions hide the usual variable (CLAUDE.md)
        hooks={"PreToolUse": [HookMatcher(hooks=[make_guard(out_dir, denials)])]},
    )


# ---- what we hand back --------------------------------------------------------------------

Outcome = Literal["finished", "max_turns", "cost_cap", "error"]


class TurnLog(BaseModel):
    """One model response in the harness. A turn may call several tools."""

    turn: int
    tools: list[str] = Field(default_factory=list)  # e.g. "Write src/App.tsx", "Bash npm run build"
    errors: int = 0  # tool results that came back as errors in the turn after
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0  # from the tokens and config.PRICES, so the turns add up to roughly the total the harness reports


class DeniedCall(BaseModel):
    tool: str
    reason: str
    detail: str


class BuildReport(BaseModel):
    """What one build did and what the checks said."""

    project_id: str = ""
    design_version: int = 0
    outcome: Outcome = "error"
    stop_reason: str = ""  # the harness's own words, for example "error_max_turns"
    error: str | None = None
    prompt: str = ""
    model: str = ""
    max_turns: int = 0
    max_cost_usd: float = 0.0
    turns: int = 0
    tool_calls: int = 0
    cost_usd: float = 0.0  # the harness's total
    duration_s: float = 0.0
    checks: list[CheckResult] = Field(default_factory=list)
    denied: list[DeniedCall] = Field(default_factory=list)
    turn_log: list[TurnLog] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)  # what is under src/ afterwards

    @computed_field
    @property
    def checks_passed(self) -> int:
        return sum(c.passed for c in self.checks)

    @computed_field
    @property
    def build_passed(self) -> bool:
        return any(c.name == "build" and c.passed for c in self.checks)

    @computed_field
    @property
    def all_checks_passed(self) -> bool:
        return bool(self.checks) and all(c.passed for c in self.checks)


# ---- code checks, no model -----------------------------------------------------------------

@dataclass
class CommandResult:
    returncode: int
    output: str


CommandRunner = Callable[[list[str], Path, int], CommandResult]
# npm needs its own environment (a proxy, a CA file, HOME for its cache), but not our keys: a package script has no use for them.
SECRET_ENV = {"SPECWRIGHT_API_KEY", "ANTHROPIC_API_KEY", "VOYAGE_API_KEY"}


def run_shell(args: list[str], cwd: Path, timeout: int) -> CommandResult:
    env = {k: v for k, v in os.environ.items() if k not in SECRET_ENV}
    try:
        done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return CommandResult(124, f"Timed out after {timeout} seconds.")
    except OSError as exc:
        return CommandResult(127, str(exc))
    return CommandResult(done.returncode, (done.stdout + done.stderr).strip())


SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".json"}


def read_sources(out_dir: Path) -> dict[str, str]:
    """Every source file the agent wrote, by path relative to the folder."""
    src = out_dir / "src"
    if not src.is_dir():
        return {}
    return {str(p.relative_to(out_dir)): p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(src.rglob("*")) if p.is_file() and p.suffix in SOURCE_SUFFIXES}


def _result(name: str, problems: list[str]) -> CheckResult:
    return CheckResult(name=name, passed=not problems, problems=problems)


def _missing(label: str, wanted: list[str], found: set[str]) -> list[str]:
    gone = [w for w in wanted if w not in found]
    if not gone:
        return []
    shown = ", ".join(gone[:12]) + (f" and {len(gone) - 12} more" if len(gone) > 12 else "")
    return [f"{len(gone)} of {len(wanted)} {label}: {shown}"]


# A literal attribute value: data-step="X", data-step='X' or data-step={"X"} (also with a plain template string).
# Values built from variables can't be read from source, which is why the prompt says to write them as literals.
_ATTR_VALUE = r"""\s*=\s*(?:"([^"]*)"|'([^']*)'|\{\s*(?:"([^"]*)"|'([^']*)'|`([^`$]*)`)\s*\})"""


def attribute_values(sources: dict[str, str], attribute: str) -> list[str]:
    """Every literal value of `attribute` (like data-step) in the source, in file order."""
    pattern = re.compile(re.escape(attribute) + _ATTR_VALUE)
    return [next(g for g in m.groups() if g is not None) for text in sources.values() for m in pattern.finditer(text)]


def check_build(out_dir: Path, run_command: CommandRunner) -> CheckResult:
    """Run the build ourselves. The agent's word that it passed is not the check: dist/ is."""
    done = run_command(["npm", "run", "build"], out_dir, settings.prototype_check_timeout_s)
    problems = []
    if done.returncode != 0:
        problems.append(f"`npm run build` exited with {done.returncode}: " + done.output[-1200:])
    elif not (out_dir / "dist" / "index.html").is_file():
        problems.append("The build exited cleanly but dist/index.html does not exist.")
    return _result("build", problems)


def check_routes(spec: DesignSpec, sources: dict[str, str]) -> CheckResult:
    """Every screen has a route written as its ID: path="/SC-3" (or path: "/SC-3" in a route object)."""
    text = "\n".join(sources.values())
    found = {s.id for s in spec.screens if re.search(r"""path\s*[=:]\s*\{?\s*["'`]""" + re.escape(f"/{s.id}") + r"""["'`]""", text)}
    return _result("routes", _missing("screens have no route", [s.id for s in spec.screens], found))


def check_flow_steps(spec: DesignSpec, sources: dict[str, str]) -> CheckResult:
    """Every flow step has an element tagged with its data-step. That the click goes where it should is Session 27's click-through."""
    wanted = required_ids(spec)["step_ids"]
    return _result("flow_steps", _missing("flow steps have no data-step element", wanted, set(attribute_values(sources, "data-step"))))


def check_traceability(spec: DesignSpec, sources: dict[str, str]) -> CheckResult:
    """Every story appears in some data-story and every screen or message criterion in some data-ac."""
    need = required_ids(spec)
    stories = {t for v in attribute_values(sources, "data-story") for t in re.split(r"[\s,]+", v) if t}
    criteria = {t for v in attribute_values(sources, "data-ac") for t in re.split(r"[\s,]+", v) if t}
    problems = _missing("stories are in no data-story", need["story_ids"], stories) + _missing("criteria are in no data-ac", need["criterion_ids"], criteria)
    return _result("traceability", problems)


_COMMENT = re.compile(r"/\*[\s\S]*?\*/|^[ \t]*//.*$", re.MULTILINE)  # block comments, and lines that are only a comment
_NETWORK = [
    (re.compile(r"\bfetch\s*\("), "fetch(...)"), (re.compile(r"\bXMLHttpRequest\b"), "XMLHttpRequest"),
    (re.compile(r"\bWebSocket\b"), "WebSocket"), (re.compile(r"\bEventSource\b"), "EventSource"),
    (re.compile(r"\bsendBeacon\b"), "sendBeacon"),
    (re.compile(r"""["'`]\s*//[A-Za-z0-9-]+\.[A-Za-z]{2,}"""), "a protocol-relative URL"),
]
_URL = re.compile(r"https?://[^\s\"'`)<>]*", re.IGNORECASE)


def check_no_external_calls(sources: dict[str, str]) -> CheckResult:
    """No fetch and no external URL anywhere in src/. The SVG namespace is a name, not an address, so it is allowed."""
    problems = []
    for path, text in sources.items():
        text = _COMMENT.sub("", text)
        for pattern, label in _NETWORK:
            if pattern.search(text):
                problems.append(f"{path} uses {label}")
        for url in sorted({u for u in _URL.findall(text) if not u.lower().startswith(("http://www.w3.org/", "https://www.w3.org/"))}):
            problems.append(f"{path} has the external URL {url[:80]}")
    return _result("no_external_calls", problems)


def run_checks(spec: DesignSpec, out_dir: Path, run_command: CommandRunner) -> list[CheckResult]:
    sources = read_sources(out_dir)
    return [check_build(out_dir, run_command), check_routes(spec, sources), check_flow_steps(spec, sources),
            check_traceability(spec, sources), check_no_external_calls(sources)]


# ---- running the agent ---------------------------------------------------------------------

AgentRunner = Callable[..., AsyncIterator[Any]]  # claude_agent_sdk.query, or a scripted stand-in in tests

BRIEF = ("Build the prototype described in design.json, following your instructions. It has {screens} screens, {stories} stories, "
         "{steps} flow steps and {messages} message templates. Start by reading design.json.")


def _tool_label(name: str, tool_input: dict) -> str:
    target = tool_input.get("file_path") or tool_input.get("command") or ""
    return f"{name} {target}".strip()[:160]


def _stop_to_outcome(subtype: str) -> Outcome:
    return {"success": "finished", "error_max_turns": "max_turns", "error_max_budget_usd": "cost_cap"}.get(subtype, "error")


def _apply_usage(log: "TurnLog", usage: dict, model: str) -> None:
    """Keep the largest token counts seen for a turn and price them. Usage arrives twice: at the start of a response (input and
    cache tokens, but only a few output tokens) and in its closing `message_delta` event (the real output tokens)."""
    log.input_tokens = max(log.input_tokens, usage.get("input_tokens") or 0)
    log.output_tokens = max(log.output_tokens, usage.get("output_tokens") or 0)
    log.cache_read_tokens = max(log.cache_read_tokens, usage.get("cache_read_input_tokens") or 0)
    log.cache_write_tokens = max(log.cache_write_tokens, usage.get("cache_creation_input_tokens") or 0)
    log.cost_usd = round(cost_usd(model, log.input_tokens, log.output_tokens, log.cache_read_tokens, log.cache_write_tokens), 6)


async def _drive(stream: AsyncIterator[Any], report: BuildReport, trace_path: Path) -> None:
    """Read the harness's messages and keep a record of every turn, tool call and the cost. Written to the trace as it happens.

    The harness reports one model response as several AssistantMessages (one per content block: thinking, text, each tool
    call) that share a `message_id`. They are one turn.
    """
    from claude_agent_sdk import AssistantMessage, ResultMessage, StreamEvent, ToolResultBlock, ToolUseBlock, UserMessage

    by_message: dict[str, TurnLog] = {}
    turn_of_tool: dict[str, TurnLog] = {}
    async for message in stream:
        if isinstance(message, AssistantMessage):
            log = by_message.get(message.message_id) if message.message_id else None
            if log is None:
                log = TurnLog(turn=len(report.turn_log) + 1)
                report.turn_log.append(log)
                if message.message_id:
                    by_message[message.message_id] = log
                write_trace({"event": "turn", "turn": log.turn, "model": message.model, "message_id": message.message_id}, trace_path)
            _apply_usage(log, message.usage or {}, message.model or settings.model_main)
            calls = [b for b in message.content if isinstance(b, ToolUseBlock)]
            for call in calls:
                log.tools.append(_tool_label(call.name, call.input))
                turn_of_tool[call.id] = log
                write_trace({"event": "tool_call", "turn": log.turn, "tool": call.name, "tool_use_id": call.id,
                             "input": {k: (v if k in ("file_path", "command") else f"<{len(str(v))} chars>") for k, v in call.input.items()}}, trace_path)
            report.tool_calls += len(calls)
            text = " ".join(getattr(b, "text", "") for b in message.content if hasattr(b, "text"))[:300]
            if text.strip():
                write_trace({"event": "text", "turn": log.turn, "text": text}, trace_path)
        elif isinstance(message, StreamEvent):
            event = message.event or {}
            if event.get("type") == "message_delta" and report.turn_log and event.get("usage"):
                log = report.turn_log[-1]  # the response that just ended is the newest one
                _apply_usage(log, event["usage"], settings.model_main)
                write_trace({"event": "turn_usage", "turn": log.turn, "input_tokens": log.input_tokens, "output_tokens": log.output_tokens,
                             "cache_read_tokens": log.cache_read_tokens, "cache_write_tokens": log.cache_write_tokens, "cost_usd": log.cost_usd}, trace_path)
        elif isinstance(message, UserMessage) and isinstance(message.content, list):
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    if block.is_error and block.tool_use_id in turn_of_tool:
                        turn_of_tool[block.tool_use_id].errors += 1
                    size = len(block.content) if isinstance(block.content, str) else len(json.dumps(block.content or ""))
                    write_trace({"event": "tool_result", "tool_use_id": block.tool_use_id, "is_error": bool(block.is_error), "chars": size}, trace_path)
        elif isinstance(message, ResultMessage):
            report.stop_reason = message.subtype
            report.outcome = _stop_to_outcome(message.subtype)
            if message.is_error and message.subtype == "success":
                report.outcome = "error"  # the harness finished but the last API call failed
                report.error = f"API error {message.api_error_status}: {message.result or ''}"[:500]
            report.turns = message.num_turns
            report.cost_usd = round(message.total_cost_usd, 6) if message.total_cost_usd is not None else 0.0
            write_trace({"event": "result", "subtype": message.subtype, "turns": message.num_turns, "cost_usd": report.cost_usd,
                         "duration_ms": message.duration_ms, "stop_reason": message.stop_reason}, trace_path)


def _fill_from_turns(report: BuildReport) -> None:
    """If the harness never sent its closing message (it crashed), the turns we saw are the best count of turns and cost."""
    if not report.turns:
        report.turns = len(report.turn_log)
    if not report.cost_usd:
        report.cost_usd = round(sum(t.cost_usd for t in report.turn_log), 6)


def build_prototype(
    spec: DesignSpec, scope: list[ScopeItem], out_dir: Path, *, project_id: str = "", design_version: int = 0,
    run_agent: AgentRunner | None = None, run_command: CommandRunner | None = None, trace_path: Path | None = None,
) -> BuildReport:
    """Build the prototype for an accepted design into `out_dir`, check it, and say what happened. Blocking: it takes minutes.

    `run_agent` and `run_command` are what tests replace: a scripted harness and a fake npm. Never raises for what the
    model or the harness does (a stopped or failed run is a report with an outcome); it raises ValueError if `out_dir`
    holds something that isn't a prototype folder, and RuntimeError if there is no API key.
    """
    trace_path = trace_path or TRACE_PATH
    run_command = run_command or run_shell
    prepare_folder(out_dir, spec, scope)
    report = BuildReport(project_id=project_id, design_version=design_version, prompt=settings.prototype_prompt, model=settings.model_main,
                         max_turns=settings.prototype_max_turns, max_cost_usd=settings.prototype_max_cost_usd)
    denials: list[Denial] = []
    options = agent_options(out_dir, load_prompt(), denials)
    if run_agent is None:
        from claude_agent_sdk import query as run_agent  # the real harness
    ids = required_ids(spec)
    brief = BRIEF.format(screens=len(spec.screens), stories=len(ids["story_ids"]), steps=len(ids["step_ids"]), messages=len(spec.messages))
    write_trace({"event": "start", "project_id": project_id, "design_version": design_version, "model": report.model,
                 "max_turns": report.max_turns, "max_cost_usd": report.max_cost_usd, "folder": str(out_dir)}, trace_path)
    started = time.monotonic()
    try:
        asyncio.run(_drive(run_agent(prompt=brief, options=options), report, trace_path))
    except Exception as exc:  # the harness crashed or lost its connection: report it, and still check what was written
        report.outcome, report.error = "error", f"{type(exc).__name__}: {exc}"[:500]
    report.duration_s = round(time.monotonic() - started, 1)
    _fill_from_turns(report)
    report.denied = [DeniedCall(tool=d.tool, reason=d.reason, detail=d.detail) for d in denials]
    for d in report.denied:
        write_trace({"event": "denied", **d.model_dump()}, trace_path)
    report.checks = run_checks(spec, out_dir, run_command)
    report.files = sorted(read_sources(out_dir))
    write_trace({"event": "checks", "passed": report.checks_passed, "total": len(report.checks),
                 "failed": [c.name for c in report.checks if not c.passed]}, trace_path)
    return report
