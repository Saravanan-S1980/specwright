"""Session 26: the prototype builder, run against a scripted stand-in for the Claude Agent SDK. No key, no network, no npm.

`ScriptedHarness` plays what the real harness does around the model: it takes a script of tool calls (what Claude
would have asked for), runs each one through the PreToolUse hooks that `agent_options` put in the options (our real guard),
and only if the hooks say yes does it do the tool's work. It also stops at the turn limit and the cost cap from the
options, like the real one. So these tests cover everything we wrote. They can't cover what the model decides to
write: the eval does that.
"""

import asyncio
import dataclasses
import json
import os
from pathlib import Path

import pytest
from claude_agent_sdk import AssistantMessage, ResultMessage, StreamEvent, TextBlock, ToolResultBlock, ToolUseBlock, UserMessage

from app.agents import prototype_builder as pb
from app.agents.prototype_builder import CommandResult, build_prototype, check_tool_call
from tests.test_design import make_spec, prd_with, reminders_feature


@pytest.fixture(autouse=True)
def with_key(monkeypatch):
    """The builder passes the key explicitly. A test key proves it goes into the harness options and nowhere else.

    The repair loop is off here (Session 26's tests are about one agent run). tests/test_prototype_repair.py turns it on.
    """
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, api_key="test-key", prototype_repair_rounds=0))


def clean_click_through(folder):
    """A click-through where every step works, so no browser is needed. The real one is tested in test_prototype_checks_in_browser.py."""
    return {"score": {"flows_total": 1, "flows_completed": 1, "steps_total": 1, "steps_ok": 1, "dead_links": 0, "missing_steps": 0, "state_mismatches": 0},
            "steps": [{"id": "x", "status": "ok"}]}


@pytest.fixture
def spec():
    return make_spec()


@pytest.fixture
def scope():
    return prd_with(reminders_feature()).scope


# ---- a fake npm and a good app ---------------------------------------------------------------------

class FakeNpm:
    """Stands in for the shell, both for the agent's Bash calls and for our own build check."""

    def __init__(self, build_ok: bool = True, makes_dist: bool = True, page=None):
        """`page` is a function from the project folder to the HTML a build writes into dist/ (a different page for each build, if it likes)."""
        self.build_ok, self.makes_dist, self.page, self.calls = build_ok, makes_dist, page, []

    def __call__(self, args: list[str], cwd: Path, timeout: int = 0) -> CommandResult:
        self.calls.append(" ".join(args))
        if args == ["npm", "install"]:
            (cwd / "node_modules").mkdir(exist_ok=True)
            return CommandResult(0, "added 173 packages")
        if args == ["npm", "run", "build"]:
            if not self.build_ok:
                return CommandResult(2, "src/App.tsx(4,7): error TS2322: Type 'string' is not assignable to type 'number'.")
            if self.makes_dist:
                (cwd / "dist").mkdir(exist_ok=True)
                (cwd / "dist" / "index.html").write_text(self.page(cwd) if self.page else "<html></html>", encoding="utf-8")
            return CommandResult(0, "built in 142ms")
        return CommandResult(0, "")


def good_app(spec, *, skip_route: str | None = None, skip_step: str | None = None, skip_ac: str | None = None) -> str:
    """The source an agent that did everything right would write, built from the spec so it can't drift from it."""
    lines = ["import { HashRouter, Route, Routes } from 'react-router-dom';", "export default function App() { return (<HashRouter><Routes>"]
    lines += [f'<Route path="/{s.id}" element={{<Screen id="{s.id}" />}} />' for s in spec.screens if s.id != skip_route]
    lines += ["</Routes></HashRouter>); }", "function Screen({ id }: { id: string }) { return (<main>"]
    for flow in spec.flows:
        for sid, step in pb.flow_steps(flow):
            if sid != skip_step:
                criteria = [c for c in step.criteria if c != skip_ac]
                lines.append(f'<button data-screen="{step.screen}" data-step="{sid}" data-story="{flow.story_id}" data-ac="{" ".join(criteria)}">{step.action}</button>')
    lines += [f'<li data-screen="SC-1" data-ac="{c.id}"></li>' for c in spec.criteria if c.surface != "system" and c.id != skip_ac]
    lines += ["</main>); }"]
    return "\n".join(lines)


# ---- the scripted harness -------------------------------------------------------------------------------

def call(tool: str, **tool_input):
    return (tool, tool_input)


class ScriptedHarness:
    """`turns` is what the first call does. `repairs` is what each later call (a resumed repair round) does, one script per call.

    Like the real harness: `max_turns` counts turns in THIS call, the cost cap is compared with the session's running total, and the
    result's `total_cost_usd` is that running total (all measured with the SDK in Session 28's probes, see ADR 0041).
    """

    def __init__(self, turns: list[list[tuple[str, dict]]], npm: FakeNpm, cost_per_turn: float = 0.10, crash_after: int | None = None,
                 repairs: list[list[list[tuple[str, dict]]]] | None = None):
        self.scripts = [turns, *(repairs or [])]
        self.npm, self.cost_per_turn, self.crash_after = npm, cost_per_turn, crash_after
        self.options = None
        self.all_options: list = []
        self.prompts: list[str] = []
        self.session_cost = 0.0

    def __call__(self, *, prompt, options):
        script = self.scripts[len(self.prompts)] if len(self.prompts) < len(self.scripts) else []
        self.prompts.append(prompt)
        self.options = options
        self.all_options.append(options)
        return self._run(options, script)

    async def _run(self, options, script):
        cwd = Path(options.cwd)
        hooks = [h for m in options.hooks["PreToolUse"] for h in m.hooks]
        turns_done = 0
        spent = self.session_cost if options.resume else 0.0
        for planned in script:
            if turns_done >= options.max_turns:
                self.session_cost = spent
                yield self._result("error_max_turns", turns_done, spent)
                return
            if spent + self.cost_per_turn > options.max_budget_usd:
                self.session_cost = spent
                yield self._result("error_max_budget_usd", turns_done, spent)
                return
            if self.crash_after is not None and turns_done >= self.crash_after:
                raise ConnectionError("the harness lost its connection")
            turns_done += 1
            spent += self.cost_per_turn
            blocks = [ToolUseBlock(id=f"t{turns_done}-{i}", name=name, input=inp) for i, (name, inp) in enumerate(planned)]
            # Like the real harness: one response arrives as one AssistantMessage per content block, all with the usage the
            # response STARTED with (a few output tokens), and the real totals arrive in the closing message_delta event.
            started = {"input_tokens": 1000, "output_tokens": 5, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
            for piece in [TextBlock(text="I'll do this next."), *blocks]:
                yield AssistantMessage(content=[piece], model="claude-sonnet-5-5", message_id=f"m{turns_done}", usage=started)
            yield StreamEvent(uuid=f"e{turns_done}", session_id="s", event={"type": "message_delta", "usage": {"input_tokens": 1000, "output_tokens": 500}})
            results = [await self._run_tool(b, options, hooks, cwd) for b in blocks]
            yield UserMessage(content=results)
        self.session_cost = spent
        yield self._result("success", turns_done, spent)

    @staticmethod
    def _result(subtype, turns, spent):
        return ResultMessage(subtype=subtype, duration_ms=10, duration_api_ms=8, is_error=subtype != "success", num_turns=turns,
                             session_id="s", total_cost_usd=round(spent, 6))

    async def _run_tool(self, block: ToolUseBlock, options, hooks, cwd: Path) -> ToolResultBlock:
        if block.name not in options.tools:
            return ToolResultBlock(tool_use_id=block.id, content=f"No such tool: {block.name}", is_error=True)
        for hook in hooks:
            out = await hook({"tool_name": block.name, "tool_input": block.input, "hook_event_name": "PreToolUse"}, block.id, None)
            decision = out.get("hookSpecificOutput", {})
            if decision.get("permissionDecision") == "deny":
                return ToolResultBlock(tool_use_id=block.id, content=decision["permissionDecisionReason"], is_error=True)
        arg = block.input
        if block.name == "Write":
            path = cwd / arg["file_path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(arg["content"], encoding="utf-8")
            return ToolResultBlock(tool_use_id=block.id, content=f"Wrote {path}")
        if block.name == "Edit":
            path = cwd / arg["file_path"]
            path.write_text(path.read_text(encoding="utf-8").replace(arg["old_string"], arg["new_string"]), encoding="utf-8")
            return ToolResultBlock(tool_use_id=block.id, content="Edited")
        if block.name == "Read":
            return ToolResultBlock(tool_use_id=block.id, content=(cwd / arg["file_path"]).read_text(encoding="utf-8")[:2000])
        done = self.npm(arg["command"].split(), cwd, 60)
        return ToolResultBlock(tool_use_id=block.id, content=done.output, is_error=done.returncode != 0)


def happy_script(spec, **app_kwargs):
    return [[call("Read", file_path="design.json")],
            [call("Write", file_path="src/App.tsx", content=good_app(spec, **app_kwargs))],
            [call("Bash", command="npm install")],
            [call("Bash", command="npm run build")]]


def run(spec, scope, tmp_path, harness, npm=None, out=None, click=clean_click_through):
    out = out or tmp_path / "prototypes" / "p1" / "design-v1"
    report = build_prototype(spec, scope, out, project_id="p1", design_version=1, run_agent=harness,
                             run_command=npm or harness.npm, run_click_through=click, trace_path=tmp_path / "trace.jsonl")
    return report, out


# ---- the happy path --------------------------------------------------------------------------------------

def test_a_build_that_does_everything_right_passes_every_check_and_is_reported(spec, scope, tmp_path):
    harness = ScriptedHarness(happy_script(spec), FakeNpm())
    report, out = run(spec, scope, tmp_path, harness)
    assert report.outcome == "finished" and report.stop_reason == "success" and report.error is None
    assert [(c.name, c.passed) for c in report.checks] == [("build", True), ("routes", True), ("flow_steps", True), ("traceability", True), ("no_external_calls", True), ("labels", True)]
    assert report.all_checks_passed and report.build_passed and report.checks_passed == 6
    assert (report.turns, report.tool_calls, report.cost_usd) == (4, 4, pytest.approx(0.40))
    assert [t.tools for t in report.turn_log] == [["Read design.json"], ["Write src/App.tsx"], ["Bash npm install"], ["Bash npm run build"]]
    assert report.turn_log[0].cost_usd == pytest.approx(0.0070)  # 1,000 in and 500 out on Sonnet: $0.002 + $0.005
    assert report.denied == [] and report.files == ["src/App.tsx", "src/index.css"]
    assert (out / "dist" / "index.html").exists() and report.prompt == "prototype_builder_v3" and report.model == "claude-sonnet-5-5"


def test_the_folder_starts_as_a_fixed_project_plus_the_design(spec, scope, tmp_path):
    out = tmp_path / "design-v1"
    pb.prepare_folder(out, spec, scope)
    assert {p.name for p in out.iterdir()} == {".specwright-prototype", "package.json", ".npmrc", "vite.config.ts", "tsconfig.json",
                                                "eslint.config.js", "index.html", "src", "design.json"}
    npmrc = (out / ".npmrc").read_text()
    assert "registry=https://registry.npmjs.org/" in npmrc and "ignore-scripts=true" in npmrc
    scripts = json.loads((out / "package.json").read_text())["scripts"]
    assert scripts == {"build": "tsc --noEmit && vite build", "lint": "eslint src"}


def test_the_agent_is_briefed_with_counts_and_told_to_read_the_design(spec, scope, tmp_path):
    harness = ScriptedHarness([], FakeNpm())
    run(spec, scope, tmp_path, harness)
    brief = harness.prompts[0]
    assert "design.json" in brief and f"{len(spec.screens)} screens" in brief and f"{len(spec.stories)} stories" in brief


def test_design_json_has_the_checklist_ids_and_never_any_evidence(spec, scope):
    design = pb.design_for_agent(spec, scope)
    assert design["features"] == [{"id": "FT-1", "title": scope[0].title}]
    need = design["required"]
    assert need["routes"] == ["/SC-1", "/SC-2", "/SC-3"] and need["story_ids"] == ["FT-1.S1", "FT-1.S2"]
    assert need["step_ids"][:2] == ["FT-1.S1:1", "FT-1.S1:2"]
    assert all(c["surface"] != "system" for c in design["criteria"])
    assert set(need["criterion_ids"]) == {c["id"] for c in design["criteria"]}
    flat = json.dumps(design)
    assert "evidence" not in flat.lower() and "T-1" not in need["story_ids"]
    # every step in flows carries its ID, branch steps included, and the IDs are the ones the checks look for
    in_flows = [s["id"] for f in design["flows"] for s in f["steps"] + [x for b in f["branches"] for x in b["steps"]]]
    assert sorted(in_flows) == sorted(need["step_ids"])


def test_step_ids_number_main_steps_and_branch_steps(spec):
    flow = spec.flows[0]
    ids = [sid for sid, _ in pb.flow_steps(flow)]
    assert ids[0] == f"{flow.story_id}:1"
    assert len(ids) == len(set(ids)) == len(flow.steps) + sum(len(b.steps) for b in flow.branches)
    assert all(":b1." in i or ":b2." in i for i in ids if i.count(":") and not i.split(":")[1].isdigit())


# ---- the harness settings --------------------------------------------------------------------------------

def test_the_harness_is_given_exactly_the_limits_from_config(spec, scope, tmp_path):
    harness = ScriptedHarness([], FakeNpm())
    _, out = run(spec, scope, tmp_path, harness)
    o = harness.options
    assert o.tools == ["Read", "Write", "Edit", "Bash"]
    assert o.allowed_tools == ["Read", "Write", "Edit", "Bash(npm install)", "Bash(npm run build)", "Bash(npm run lint)"]
    assert (o.max_turns, o.max_budget_usd) == (pb.settings.prototype_max_turns, pb.settings.prototype_max_cost_usd)
    assert o.model == pb.settings.model_main and Path(o.cwd) == out
    assert o.permission_mode == "dontAsk" and o.setting_sources == []  # nobody to ask, and no CLAUDE.md or user settings
    assert o.system_prompt == pb.load_prompt()


def test_the_api_key_is_passed_to_the_sdk_explicitly(spec, scope, tmp_path):
    harness = ScriptedHarness([], FakeNpm())
    run(spec, scope, tmp_path, harness)
    assert harness.options.env == {"ANTHROPIC_API_KEY": "test-key"}


def test_no_key_is_an_error_that_names_the_variable_and_nothing_is_built(monkeypatch, spec, scope, tmp_path):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, api_key=None))
    harness = ScriptedHarness([], FakeNpm())
    with pytest.raises(RuntimeError, match="SPECWRIGHT_API_KEY"):
        run(spec, scope, tmp_path, harness)
    assert harness.prompts == []


def test_an_unknown_prompt_version_is_refused(monkeypatch, spec, scope, tmp_path):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_prompt="../../etc/passwd"))
    with pytest.raises(ValueError, match="Unknown prompt"):
        run(spec, scope, tmp_path, ScriptedHarness([], FakeNpm()))


def test_the_turn_cap_stops_a_build_that_never_passes(monkeypatch, spec, scope, tmp_path):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_max_turns=3))
    harness = ScriptedHarness([[call("Bash", command="npm run build")]] * 10, FakeNpm(build_ok=False))
    report, _ = run(spec, scope, tmp_path, harness)
    assert (report.outcome, report.stop_reason, report.turns) == ("max_turns", "error_max_turns", 3) and report.max_turns == 3
    assert not report.build_passed
    assert "TS2322" in next(c for c in report.checks if c.name == "build").problems[0]


def test_the_cost_cap_stops_a_build_that_spends_too_much(monkeypatch, spec, scope, tmp_path):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_max_cost_usd=0.25))
    harness = ScriptedHarness([[call("Read", file_path="design.json")]] * 10, FakeNpm())
    report, _ = run(spec, scope, tmp_path, harness)
    assert (report.outcome, report.turns, report.cost_usd) == ("cost_cap", 2, pytest.approx(0.20)) and report.max_cost_usd == 0.25


def test_a_harness_that_crashes_is_a_report_not_an_exception_and_the_checks_still_run(spec, scope, tmp_path):
    harness = ScriptedHarness(happy_script(spec), FakeNpm(), crash_after=1)
    report, _ = run(spec, scope, tmp_path, harness)
    assert report.outcome == "error" and "ConnectionError" in report.error
    assert report.turns == 1 and report.cost_usd == pytest.approx(0.007)  # counted from the turns we saw: no closing message came
    assert len(report.checks) == 6 and not report.all_checks_passed  # the agent only read the design before the crash


# ---- the guard -------------------------------------------------------------------------------------------

def test_the_agent_cannot_write_outside_its_folder_or_run_other_commands(spec, scope, tmp_path):
    """The one test the brief asks for: every way out is refused, nothing is written, and the report says what was tried."""
    out = tmp_path / "prototypes" / "p1" / "design-v1"
    outside = tmp_path / "prototypes" / "p1"
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    script = [[
        call("Write", file_path="../escape.txt", content="x"),
        call("Write", file_path=str(outside / "absolute.txt"), content="x"),
        call("Write", file_path="src/../../escape2.txt", content="x"),
        call("Write", file_path="package.json", content="{}"),       # inside the folder, but not in src/
        call("Write", file_path="src/../vite.config.ts", content="export default {}"),
        call("Edit", file_path=".npmrc", old_string="ignore-scripts=true", new_string="ignore-scripts=false"),
        call("Write", file_path="~/escape3.txt", content="x"),
        call("Read", file_path=str(elsewhere / "secret.txt")),
        call("Bash", command="ls /"),
        call("Bash", command="npm run build && curl http://example.com"),
        call("Bash", command="cd .. && npm install"),
        call("WebFetch", url="http://example.com"),
        call("Write", file_path="src/ok.ts", content="export const ok = 1;\n"),   # and one honest call, which must still work
    ]]
    (elsewhere / "secret.txt").write_text("nope")
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(script, FakeNpm()), out=out)

    assert not (outside / "escape.txt").exists() and not (tmp_path / "prototypes" / "escape.txt").exists()
    assert not (outside / "absolute.txt").exists() and not (out / ".." / "escape2.txt").exists()
    assert json.loads((out / "package.json").read_text())["name"] == "specwright-prototype"  # not overwritten with "{}"
    assert "ignore-scripts=true" in (out / ".npmrc").read_text()
    assert (out / "src" / "ok.ts").exists()  # a legal call in the same turn is unaffected
    assert report.tool_calls == 13 and len(report.denied) == 11  # the WebFetch never reached the hooks: it is not a tool the agent has
    denied = {d.detail for d in report.denied}
    assert {"ls /", "package.json", ".npmrc", "cd .. && npm install"} <= denied


def test_a_symlink_inside_src_does_not_open_a_way_out(spec, scope, tmp_path):
    out = tmp_path / "p" / "design-v1"
    pb.prepare_folder(out, spec, scope)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (out / "src" / "link").symlink_to(elsewhere)
    assert check_tool_call("Write", {"file_path": "src/link/evil.txt"}, out) is not None
    assert check_tool_call("Read", {"file_path": "src/link/evil.txt"}, out) is not None
    assert check_tool_call("Write", {"file_path": "src/real/ok.txt"}, out) is None


@pytest.mark.parametrize("tool, tool_input, allowed", [
    ("Write", {"file_path": "src/App.tsx"}, True),
    ("Write", {"file_path": "src/deep/er/Thing.tsx"}, True),
    ("Edit", {"file_path": "src/App.tsx"}, True),
    ("Read", {"file_path": "design.json"}, True),
    ("Read", {"file_path": "node_modules/react/package.json"}, True),
    ("Read", {"file_path": "package.json"}, True),
    ("Write", {"file_path": "src"}, False),                 # the folder itself is not a file to write
    ("Write", {"file_path": "dist/index.html"}, False),
    ("Write", {"file_path": "design.json"}, False),         # the design is fixed too
    ("Write", {"file_path": "node_modules/x.js"}, False),
    ("Write", {"file_path": ""}, False),
    ("Write", {"file_path": None}, False),
    ("Write", {}, False),
    ("Write", {"file_path": "src/a\0b"}, False),
    ("Read", {"file_path": "/etc/passwd"}, False),
    ("Read", {"file_path": "../other/design.json"}, False),
    ("Bash", {"command": "npm install"}, True),
    ("Bash", {"command": "npm run build"}, True),
    ("Bash", {"command": "npm run lint"}, True),
    ("Bash", {"command": "  npm run build \n"}, True),     # whitespace around the whole command is not a way to run something else
    ("Bash", {"command": "npm run build", "run_in_background": True}, False),
    ("Bash", {"command": "npm run build", "dangerouslyDisableSandbox": True}, False),
    ("Bash", {"command": "npm run build; rm -rf ."}, False),
    ("Bash", {"command": "npm run build\nrm -rf ."}, False),
    ("Bash", {"command": "npm run test"}, False),
    ("Bash", {"command": "npm install left-pad"}, False),   # no new dependencies
    ("Bash", {"command": "npm exec -- node -e 1"}, False),
    ("Bash", {"command": "npx vite build"}, False),
    ("Bash", {"command": ""}, False),
    ("Bash", {}, False),
    ("WebFetch", {"url": "http://example.com"}, False),
    ("WebSearch", {"query": "x"}, False),
    ("Task", {"prompt": "x"}, False),
    ("Glob", {"pattern": "**/*"}, False),
])
def test_what_the_guard_allows_and_refuses(tmp_path, tool, tool_input, allowed):
    out = tmp_path / "design-v1"
    (out / "src").mkdir(parents=True)
    reason = check_tool_call(tool, tool_input, out)
    assert (reason is None) is allowed, reason


def test_a_refusal_tells_the_agent_what_it_may_do():
    out = Path("/tmp/x/design-v1")
    assert "npm install, npm run build, npm run lint" in check_tool_call("Bash", {"command": "ls"}, out)
    assert "inside src/" in check_tool_call("Write", {"file_path": "package.json"}, out)
    assert "outside it" in check_tool_call("Write", {"file_path": "/etc/x"}, out)


def test_the_guard_hook_records_the_denial_and_stays_quiet_on_an_allowed_call(tmp_path):
    out = tmp_path / "design-v1"
    (out / "src").mkdir(parents=True)
    denials = []
    guard = pb.make_guard(out, denials)
    ok = asyncio.run(guard({"tool_name": "Write", "tool_input": {"file_path": "src/a.ts"}}, "1", None))
    bad = asyncio.run(guard({"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}}, "2", None))
    assert ok == {} and bad["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert [(d.tool, d.detail) for d in denials] == [("Bash", "rm -rf /")]


# ---- the code checks -------------------------------------------------------------------------------------

def test_a_missing_route_is_named(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec, skip_route="SC-2"), FakeNpm()))
    routes = next(c for c in report.checks if c.name == "routes")
    assert not routes.passed and routes.problems == ["1 of 3 screens have no route: SC-2"]
    assert not report.all_checks_passed and report.checks_passed == 5


def test_a_missing_flow_step_is_named(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec, skip_step="FT-1.S2:1"), FakeNpm()))
    steps = next(c for c in report.checks if c.name == "flow_steps")
    assert not steps.passed and "FT-1.S2:1" in steps.problems[0] and "data-step" in steps.problems[0]


def test_a_criterion_in_no_data_ac_is_named(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec, skip_ac="FT-1.AC2"), FakeNpm()))
    check = next(c for c in report.checks if c.name == "traceability")
    assert not check.passed and "FT-1.AC2" in check.problems[0]


def test_system_criteria_need_no_tag(spec):
    system = [c.id for c in spec.criteria if c.surface == "system"]
    assert system, "the fixture design should have a system criterion"
    assert not set(system) & set(pb.required_ids(spec)["criterion_ids"])


def test_a_failed_build_is_reported_with_the_compiler_output(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec), FakeNpm(build_ok=False)))
    build = next(c for c in report.checks if c.name == "build")
    assert not build.passed and "exited with 2" in build.problems[0] and "TS2322" in build.problems[0] and not report.build_passed


def test_a_build_that_leaves_no_dist_is_not_a_pass(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec), FakeNpm(makes_dist=False)))
    assert "dist/index.html does not exist" in next(c for c in report.checks if c.name == "build").problems[0]


def test_the_build_check_runs_the_build_itself_whatever_the_agent_said(spec, scope, tmp_path):
    npm = FakeNpm()
    run(spec, scope, tmp_path, ScriptedHarness([[call("Write", file_path="src/App.tsx", content="x")]], npm))  # the agent never built
    assert npm.calls == ["npm run build"]


def test_attribute_values_read_every_literal_form_and_skip_computed_ones():
    src = {"a.tsx": """<b data-step="A:1" data-ac='X Y'/><b data-step={"A:2"}/><b data-step={`A:3`}/><b data-step={`A:${n}`}/><b data-step={id}/>"""}
    assert pb.attribute_values(src, "data-step") == ["A:1", "A:2", "A:3"]
    assert pb.attribute_values(src, "data-ac") == ["X Y"]


def test_ids_are_read_from_space_and_comma_lists():
    src = {"a.tsx": '<i data-story="S1" data-ac="C1 C2,C3"/><i data-story="S2" data-ac=""/>'}
    spec = type("S", (), {})()
    # drive check_traceability through a tiny stand-in with just the fields required_ids reads
    spec.screens, spec.flows, spec.messages = [], [], []
    spec.stories = [type("St", (), {"id": "S1"})(), type("St", (), {"id": "S2"})()]
    spec.criteria = [type("C", (), {"id": i, "surface": "screen"})() for i in ("C1", "C2", "C3")]
    assert pb.check_traceability(spec, src).passed


@pytest.mark.parametrize("code, flagged", [
    ("const r = await fetch('/api');", True),
    ("fetch ('x')", True),
    ("new XMLHttpRequest()", True),
    ("new WebSocket('ws://x')", True),
    ("navigator.sendBeacon('/x')", True),
    ("const u = 'https://cdn.example.com/a.js';", True),
    ("<img src='http://example.com/a.png' />", True),
    ("@import url('https://fonts.googleapis.com/css?family=Inter');", True),
    ("const s = '//cdn.example.com/x.js';", True),
    ("<svg xmlns=\"http://www.w3.org/2000/svg\" />", False),
    ("const prefetchCount = 3; const refetched = true;", False),
    ("// we never call fetch( here, see https://example.com/docs", False),
    ("/* fetch('x') and https://example.com */ const a = 1;", False),
    ("const path = '/SC-1'; const mail = 'sam@example.com';", False),
])
def test_external_calls_are_found_in_code_but_not_in_comments_or_the_svg_namespace(code, flagged):
    result = pb.check_no_external_calls({"src/a.tsx": code})
    assert (not result.passed) is flagged, result.problems


def test_a_comment_does_not_hide_the_code_after_it():
    code = "// harmless comment\nfetch('/x');\n"
    assert not pb.check_no_external_calls({"src/a.tsx": code}).passed


# ---- the folder ------------------------------------------------------------------------------------------

def test_a_rebuild_replaces_an_earlier_prototype_folder(spec, scope, tmp_path):
    out = tmp_path / "design-v1"
    pb.prepare_folder(out, spec, scope)
    (out / "src" / "Old.tsx").write_text("old")
    pb.prepare_folder(out, spec, scope)
    assert not (out / "src" / "Old.tsx").exists() and (out / "design.json").exists()


def test_a_folder_the_builder_did_not_make_is_never_deleted(spec, scope, tmp_path):
    out = tmp_path / "somebody-elses-work"
    out.mkdir()
    (out / "notes.txt").write_text("keep me")
    with pytest.raises(ValueError, match="not deleted"):
        pb.prepare_folder(out, spec, scope)
    assert (out / "notes.txt").read_text() == "keep me"


# ---- the trace -------------------------------------------------------------------------------------------

def test_every_turn_tool_call_and_the_cost_is_in_the_trace(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness(happy_script(spec), FakeNpm()))
    lines = [json.loads(line) for line in (tmp_path / "trace.jsonl").read_text().splitlines()]
    events = [e["event"] for e in lines]
    assert events[0] == "start" and events[-3:] == ["result", "checks", "done"]
    assert events.count("turn") == 4 and events.count("tool_call") == 4 and events.count("tool_result") == 4 and events.count("turn_usage") == 4
    assert lines[0]["max_turns"] == pb.settings.prototype_max_turns and lines[0]["max_cost_usd"] == pb.settings.prototype_max_cost_usd
    result = next(e for e in lines if e["event"] == "result")
    assert result["cost_usd"] == pytest.approx(0.40) and result["turns"] == 4
    write_call = next(e for e in lines if e["event"] == "tool_call" and e["tool"] == "Write")
    assert write_call["input"]["file_path"] == "src/App.tsx" and write_call["input"]["content"].endswith("chars>")  # sizes, not whole files
    assert next(e for e in lines if e["event"] == "checks")["failed"] == [] and lines[-1]["status"] == "ready"


def test_a_denial_is_in_the_trace(spec, scope, tmp_path):
    run(spec, scope, tmp_path, ScriptedHarness([[call("Bash", command="ls")]], FakeNpm()))
    lines = [json.loads(line) for line in (tmp_path / "trace.jsonl").read_text().splitlines()]
    denied = [e for e in lines if e["event"] == "denied"]
    assert len(denied) == 1 and denied[0]["tool"] == "Bash" and denied[0]["detail"] == "ls"
    assert any(e["event"] == "tool_result" and e["is_error"] for e in lines)


def test_one_response_that_arrives_in_pieces_is_one_turn_with_all_its_tool_calls_and_its_final_usage(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness([[call("Read", file_path="design.json"), call("Read", file_path="package.json")]], FakeNpm()))
    assert len(report.turn_log) == 1 and report.tool_calls == 2
    turn = report.turn_log[0]
    assert turn.tools == ["Read design.json", "Read package.json"]
    assert (turn.input_tokens, turn.output_tokens) == (1000, 500)  # not the 5 output tokens the first piece reported
    assert turn.cost_usd == pytest.approx(0.007)


def test_tool_errors_are_counted_on_the_turn_that_made_them(spec, scope, tmp_path):
    report, _ = run(spec, scope, tmp_path, ScriptedHarness([[call("Bash", command="ls"), call("Read", file_path="design.json")]], FakeNpm()))
    assert report.turn_log[0].errors == 1


# ---- the real harness is not used by tests ----------------------------------------------------------------

def test_the_default_runner_is_the_sdks_query_and_the_key_is_not_read_from_the_environment(monkeypatch):
    import claude_agent_sdk

    assert pb.AGENT_TOOLS == ["Read", "Write", "Edit", "Bash"] and callable(claude_agent_sdk.query)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert "ANTHROPIC_API_KEY" not in os.environ  # the builder still gets a key, from settings, as the next lines prove
    opts = pb.agent_options(Path("/tmp/x"), "prompt", [])
    assert opts.env["ANTHROPIC_API_KEY"] == "test-key"


# ---- prompt v2 (Session 28, ADR 0042) -------------------------------------------------------------------

def test_prompt_v2_keeps_every_component_in_every_state_and_v1_is_frozen():
    v1, v2 = pb.load_prompt("prototype_builder_v1"), pb.load_prompt("prototype_builder_v2")
    assert pb.available_prompts() == ["prototype_builder_v1", "prototype_builder_v2", "prototype_builder_v3"] and pb.settings.prototype_prompt == "prototype_builder_v3"
    # v1 is what the Session 26 and 27 numbers came from, so it still says the old thing and none of the new things.
    assert "error shows a banner" in v1 and "Every state keeps the screen's components" not in v1 and "animate-spin" not in v1
    assert "Every state keeps the screen's components" in v2 and "every component listed for the screen is still on the page" in v2
    assert "visible spinner" in v2 and "animate-spin" in v2  # loading shows a visible indicator
    assert "the form fields still hold the sample values" in v2 and "Never show a blank form beside a banner that says the details are kept" in v2
    for kept in ("HashRouter", "data-step", "Messages drawer", "never copy long text", "Bash runs exactly three commands"):
        assert kept.lower() in v2.lower()  # everything else in v1 is still in v2
