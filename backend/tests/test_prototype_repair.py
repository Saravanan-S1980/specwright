"""Session 28: the repair loop, the gate, and the keep-or-restore rule. No API key and no npm.

The pure rules (`judge_round`, `repair_message`, `build_status`) are tested directly. The loop is tested against the scripted harness
from Session 26: each call to the harness (the first build, then each resumed repair round) plays its own script of tool calls. The
click-through is a stand-in function in most tests, and the REAL click-through in a real browser in the last group, against a page
with dead links planted in it (like Session 27's). Those tests skip where Playwright's Chromium isn't installed.
"""

import dataclasses
import json
from pathlib import Path

import pytest

from app import prototype_browser as pbrowser
from app.agents import prototype_builder as pb
from app.agents.prototype_builder import build_prototype
from app.prototype_repair import ClickThroughSummary, Failure, build_status, judge_round, repair_message
from tests.test_prototype_builder import FakeNpm, ScriptedHarness, call, clean_click_through, good_app, scope, spec  # noqa: F401  (fixtures)


@pytest.fixture(autouse=True)
def loop_on(monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, api_key="test-key", prototype_repair_rounds=2, prototype_max_turns=40,
                                                            prototype_max_cost_usd=3.0, prototype_repair_min_budget_usd=0.5, prototype_repair_min_turns=4))


def F(key: str, kind: str = "criterion_untagged", detail: str = "") -> Failure:
    return Failure(key=key, kind=kind, id=key.split(":", 1)[-1], detail=detail)


# ---- keep or restore ------------------------------------------------------------------------------

def test_a_round_is_kept_when_failures_drop_and_nothing_new_breaks():
    keep, why = judge_round([F("criterion:A"), F("criterion:B"), F("step:S1", "dead_link")], [F("criterion:B")])
    assert keep and "from 3 to 1" in why


def test_a_round_that_changes_nothing_is_restored():
    keep, why = judge_round([F("criterion:A")], [F("criterion:A")])
    assert not keep and "did not drop" in why


def test_a_round_that_fixes_three_and_breaks_one_is_restored_even_though_the_total_dropped():
    keep, why = judge_round([F("criterion:A"), F("criterion:B"), F("criterion:C")], [F("route:SC-9", "route"), F("criterion:C")])
    assert not keep and "route:SC-9" in why and "fine now fail" in why


def test_a_step_that_goes_from_untagged_to_dead_is_still_one_failing_step_not_a_new_failure():
    keep, _ = judge_round([F("step:S1", "step_untagged"), F("criterion:A")], [F("step:S1", "dead_link")])
    assert keep


def test_a_build_that_passes_now_is_kept_even_though_the_click_through_finds_failures_it_could_not_look_for_before():
    before = [F("build", "build")]
    after = [F("step:S1", "dead_link"), F("step:S2", "dead_link"), F("criterion:A")]
    keep, why = judge_round(before, after)
    assert keep and "build passes now" in why
    assert not judge_round([F("criterion:A")], [F("build", "build"), F("criterion:A")])[0]  # but a build that BREAKS is restored


# ---- the gate -------------------------------------------------------------------------------------

def test_a_build_is_ready_only_with_a_passing_build_passing_checks_and_zero_dead_links():
    clean = ClickThroughSummary(flows_total=3, flows_completed=3, steps_total=9, steps_ok=9)
    assert build_status(True, True, clean) == "ready"
    assert build_status(False, True, clean) == "needs_review"
    assert build_status(True, False, clean) == "needs_review"
    assert build_status(True, True, clean.model_copy(update={"dead_links": 1})) == "needs_review"
    assert build_status(True, True, None) == "needs_review"  # never clicked: not ready
    assert build_status(True, True, ClickThroughSummary(ran=False, error="no browser")) == "needs_review"


def test_the_report_status_is_the_gate(spec, scope, tmp_path):
    harness = ScriptedHarness([[call("Write", file_path="src/App.tsx", content=good_app(spec))], [call("Bash", command="npm run build")]], FakeNpm())
    report = build_prototype(spec, scope, tmp_path / "p", run_agent=harness, run_command=harness.npm, run_click_through=clean_click_through, trace_path=tmp_path / "t.jsonl")
    assert report.status == "ready" and report.failures == [] and report.rounds[0].round == 0 and len(report.rounds) == 1
    assert report.model_dump(mode="json")["status"] == "ready"  # it is saved with the report


# ---- the message the agent is resumed with --------------------------------------------------------------

def test_the_repair_message_lists_every_dead_step_with_its_cover_and_every_untagged_story_and_criterion():
    failures = [
        F("step:FT-1.S1:3", "dead_link", 'on SC-2, "Tap Confirm", should go to SC-3. The element can\'t be clicked: something covers it: <div class="fixed inset-0"> intercepts pointer events'),
        F("story:FT-2.S1", "story_untagged"), F("criterion:FT-1.AC4", "criterion_untagged"), F("criterion:FT-1.AC5", "criterion_untagged"),
        F("step:FT-1.S1:9", "missing_step", 'on SC-1, "Open", should go to SC-2. No element has the tag.'), F("route:SC-7", "route"),
        F("build", "build", "src/App.tsx(4,7): error TS2322"), F("network:x", "network", "src/a.tsx uses fetch(...)"),
    ]
    text = repair_message(failures, round_no=1, rounds_allowed=2)
    assert "Repair round 1 of 2" in text and "8 thing(s) failed" in text
    assert "`FT-1.S1:3`" in text and "something covers it: <div class=\"fixed inset-0\">" in text and "Tap Confirm" in text
    assert "FT-2.S1" in text and "FT-1.AC4, FT-1.AC5" in text and "FT-1.S1:9" in text and "SC-7" in text
    assert "error TS2322" in text and "fetch(...)" in text and "do not remove tags" in text


def test_the_message_says_so_when_the_last_round_was_undone_and_caps_long_lists():
    many = [F(f"criterion:AC{n}") for n in range(100)]
    text = repair_message(many, round_no=2, rounds_allowed=2, restored="Your last round was undone.")
    assert "Your last round was undone." in text and "and 60 more" in text and "AC39" in text and "AC40" not in text


# ---- the loop, with the scripted harness -----------------------------------------------------------

def first_criterion(spec) -> str:
    return next(c.id for c in spec.criteria if c.surface != "system")


def first_script(spec, **kw):
    return [[call("Write", file_path="src/App.tsx", content=good_app(spec, **kw))], [call("Bash", command="npm install")], [call("Bash", command="npm run build")]]


def run_loop(spec, scope, tmp_path, harness, click=clean_click_through, npm=None):
    out = tmp_path / "prototypes" / "p1" / "design-v1"
    report = build_prototype(spec, scope, out, project_id="p1", design_version=1, run_agent=harness, run_command=npm or harness.npm,
                             run_click_through=click, trace_path=tmp_path / "trace.jsonl")
    return report, out


def test_a_build_with_nothing_wrong_is_never_resumed(spec, scope, tmp_path):
    harness = ScriptedHarness(first_script(spec), FakeNpm())
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert len(harness.prompts) == 1 and report.status == "ready" and report.repair_skipped == ""


def test_an_untagged_criterion_is_sent_back_and_the_fixed_build_is_kept_and_ready(spec, scope, tmp_path):
    missing = first_criterion(spec)
    fixed = [[call("Write", file_path="src/App.tsx", content=good_app(spec))], [call("Bash", command="npm run build")]]
    harness = ScriptedHarness(first_script(spec, skip_ac=missing), FakeNpm(), repairs=[fixed])
    report, out = run_loop(spec, scope, tmp_path, harness)

    assert len(harness.prompts) == 2
    assert missing in harness.prompts[1] and "Repair round 1 of 2" in harness.prompts[1]  # the exact criterion, in the words the agent gets
    assert harness.all_options[1].resume == "s"  # the same harness session, so the agent remembers what it wrote
    assert harness.all_options[1].max_turns == 40 - 3  # the turns that are left, not a fresh 40
    assert harness.all_options[1].max_budget_usd == 3.0  # the harness compares this with the session's running total: one cap for every round
    assert (out / "src" / "App.tsx").read_text() == good_app(spec)

    first, repair = report.rounds
    assert (first.round, first.before, first.kept, first.turns) == (0, None, True, 3)
    assert (first.after.failures, first.after.checks_passed, first.after.checks_total) == (1, 5, 6)
    assert (repair.round, repair.kept, repair.before.failures, repair.after.failures, repair.failures_sent) == (1, True, 1, 0, 1)
    assert repair.turns == 2 and repair.cost_usd == pytest.approx(0.20) and "from 1 to 0" in repair.reason
    assert (report.turns, report.cost_usd, report.tool_calls) == (5, pytest.approx(0.50), 5)  # totals add up: 3 turns and 2 turns
    assert [t.turn for t in report.turn_log] == [1, 2, 3, 4, 5]  # turn numbers go on from round to round
    assert report.status == "ready" and report.failures == [] and report.checks_passed == 6


def test_a_round_that_makes_things_worse_is_undone_and_the_agent_is_told(spec, scope, tmp_path):
    first = first_script(spec, skip_ac=first_criterion(spec))
    broke = [[call("Write", file_path="src/App.tsx", content=good_app(spec, skip_route="SC-1", skip_ac=first_criterion(spec)))], [call("Bash", command="npm run build")]]
    unchanged = [[call("Bash", command="npm run build")]]
    harness = ScriptedHarness(first, FakeNpm(), repairs=[broke, unchanged])
    report, out = run_loop(spec, scope, tmp_path, harness)

    assert [r.kept for r in report.rounds] == [True, False, False]
    assert "fine now fail" in report.rounds[1].reason and "route:SC-1" in report.rounds[1].reason
    assert "did not drop" in report.rounds[2].reason
    assert "Your last round was undone" in harness.prompts[2]  # the second repair is told the first was thrown away
    assert (out / "src" / "App.tsx").read_text() == good_app(spec, skip_ac=first_criterion(spec))  # the files are back
    assert report.status == "needs_review" and [f.kind for f in report.failures] == ["criterion_untagged"]  # what remains is listed
    assert report.rounds[1].after.failures == 2 and report.rounds[1].before.failures == 1  # the round's own numbers are kept, though it was undone
    assert report.turns == 3 + 2 + 1 and (out / "dist" / "index.html").exists()


def test_dist_goes_back_with_src_so_the_restored_build_is_the_one_that_was_checked(spec, scope, tmp_path):
    pages = {"calls": 0}

    def page(cwd: Path) -> str:
        pages["calls"] += 1
        return f"<html>build number {pages['calls']}</html>"

    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm(page=page), repairs=[[[call("Bash", command="npm run build")]]])
    report, out = run_loop(spec, scope, tmp_path, harness)
    assert [r.kept for r in report.rounds[:2]] == [True, False]
    # Build 1 is the agent's own, build 2 is our check of it (the one that was judged). The undone round made builds 3 and 4.
    assert (out / "dist" / "index.html").read_text() == "<html>build number 2</html>"
    assert not list(out.parent.glob(".repair-backup-*"))  # the snapshot is cleaned up


def test_dead_links_from_the_click_through_are_sent_back_and_fixing_them_is_kept(spec, scope, tmp_path):
    sid = "FT-1.S1:1"
    state = {"dead": True}

    def click(folder):
        src = (folder / "src" / "App.tsx").read_text()
        dead = "// FIXED" not in src
        problem = {"id": sid, "screen": "SC-1", "action": "Tap Confirm", "next_screen": "SC-2", "status": "dead", "reason": "something covers it: <div> intercepts pointer events"}
        return {"score": {"flows_total": 2, "flows_completed": 1 if dead else 2, "steps_total": 9, "steps_ok": 8 if dead else 9, "dead_links": int(dead), "missing_steps": 0, "state_mismatches": 0},
                "steps": [problem] if dead else []}

    harness = ScriptedHarness(first_script(spec), FakeNpm(), repairs=[[[call("Write", file_path="src/App.tsx", content=good_app(spec) + "\n// FIXED")], [call("Bash", command="npm run build")]]])
    report, _ = run_loop(spec, scope, tmp_path, harness, click=click)
    assert "Dead links" in harness.prompts[1] and sid in harness.prompts[1] and "something covers it" in harness.prompts[1]
    first, repair = report.rounds
    assert (first.after.dead_links, first.after.flows_completed, first.after.failures) == (1, 1, 1)
    assert (repair.kept, repair.after.dead_links, repair.after.flows_completed) == (True, 0, 2)
    assert report.status == "ready" and report.click_through.dead_links == 0 and report.click_through.flows_completed == 2


def test_a_build_that_still_has_a_dead_link_after_both_rounds_is_needs_review_with_the_link_listed(spec, scope, tmp_path):
    problem = {"id": "FT-1.S1:1", "screen": "SC-1", "action": "Tap", "next_screen": "SC-2", "status": "dead", "reason": "something covers it"}
    click = lambda folder: {"score": {"flows_total": 1, "flows_completed": 0, "steps_total": 1, "steps_ok": 0, "dead_links": 1, "missing_steps": 0, "state_mismatches": 0}, "steps": [problem]}  # noqa: E731
    harness = ScriptedHarness(first_script(spec), FakeNpm(), repairs=[[[call("Bash", command="npm run build")]], [[call("Bash", command="npm run build")]]])
    report, _ = run_loop(spec, scope, tmp_path, harness, click=click)
    assert report.all_checks_passed and report.build_passed  # the code checks alone would have called this fine
    assert report.status == "needs_review" and len(report.rounds) == 3 and len(harness.prompts) == 3
    assert [(f.kind, f.id) for f in report.failures] == [("dead_link", "FT-1.S1:1")]


def test_a_build_that_never_passes_is_needs_review_and_the_click_through_never_ran(spec, scope, tmp_path):
    ran = []
    harness = ScriptedHarness(first_script(spec), FakeNpm(build_ok=False), repairs=[[[call("Bash", command="npm run build")]]])
    report, _ = run_loop(spec, scope, tmp_path, harness, click=lambda f: ran.append(f))
    assert ran == [] and report.status == "needs_review" and not report.build_passed
    assert report.click_through.ran is False and report.failures[0].kind == "build" and "TS2322" in report.failures[0].detail
    assert "The build fails" in harness.prompts[1] and "TS2322" in harness.prompts[1]


def test_a_click_through_that_cannot_run_is_never_ready_and_is_not_sent_to_the_agent(spec, scope, tmp_path):
    def no_browser(folder):
        raise RuntimeError("Executable doesn't exist")

    harness = ScriptedHarness(first_script(spec), FakeNpm())
    report, _ = run_loop(spec, scope, tmp_path, harness, click=no_browser)
    assert len(harness.prompts) == 1  # nothing the agent could fix
    assert report.status == "needs_review" and report.click_through.ran is False and "Executable doesn't exist" in report.click_through.error
    assert [f.kind for f in report.failures] == ["click_through_unavailable"]


# ---- the limits cover the whole build -----------------------------------------------------------------

def test_no_repair_round_starts_when_too_little_of_the_cost_cap_is_left(spec, scope, tmp_path):
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm(), cost_per_turn=0.85)  # 3 turns: $2.55 of $3.00
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert len(harness.prompts) == 1 and len(report.rounds) == 1
    assert "cost cap is left" in report.repair_skipped and report.status == "needs_review"


def test_the_running_total_stays_inside_the_cost_cap_even_when_a_repair_round_runs_into_it(spec, scope, tmp_path, monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_max_cost_usd=1.0, prototype_repair_min_budget_usd=0.2))
    long_round = [[call("Read", file_path="design.json")]] * 5
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)) + [[call("Bash", command="npm run build")]], FakeNpm(), cost_per_turn=0.2, repairs=[long_round])
    report, _ = run_loop(spec, scope, tmp_path, harness)  # first run: 4 turns = $0.80; 0.20 is left, which is the margin
    repair = report.rounds[1]
    assert repair.stop_reason == "error_max_budget_usd" and repair.cost_usd == pytest.approx(0.20) and report.cost_usd == pytest.approx(1.0) and report.cost_usd <= 1.0 + 1e-9
    assert repair.kept is False  # it ran out before fixing anything, so it did not help


def test_no_repair_round_starts_when_too_few_turns_are_left(spec, scope, tmp_path, monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_max_turns=5))
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm())  # 3 turns used, 2 left, 4 needed
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert len(harness.prompts) == 1 and "turns are left" in report.repair_skipped


def test_with_no_session_to_resume_the_loop_says_so_and_does_not_start(spec, scope, tmp_path):
    harness = ScriptedHarness([[call("Read", file_path="design.json")], [call("Read", file_path="design.json")]], FakeNpm(), crash_after=1)  # dies before it sends its result
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert report.outcome == "error" and report.session_id == "" and len(harness.prompts) == 1
    assert "no session to resume" in report.repair_skipped


def test_the_repair_rounds_setting_turns_the_loop_off(spec, scope, tmp_path, monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, prototype_repair_rounds=0))
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm())
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert len(harness.prompts) == 1 and report.status == "needs_review" and len(report.failures) == 1


def test_the_guard_still_applies_in_a_repair_round(spec, scope, tmp_path):
    escape = [[call("Write", file_path="../escape.txt", content="x")], [call("Bash", command="curl http://example.com")]]
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm(), repairs=[escape])
    report, _ = run_loop(spec, scope, tmp_path, harness)
    assert {d.tool for d in report.denied} == {"Write", "Bash"} and not (tmp_path / "prototypes" / "p1" / "escape.txt").exists()
    assert len(harness.all_options[1].hooks["PreToolUse"]) == 1  # the resumed session got the guard too, not just the first one


def test_every_round_is_in_the_trace(spec, scope, tmp_path):
    harness = ScriptedHarness(first_script(spec, skip_ac=first_criterion(spec)), FakeNpm(), repairs=[[[call("Write", file_path="src/App.tsx", content=good_app(spec))], [call("Bash", command="npm run build")]]])
    run_loop(spec, scope, tmp_path, harness)
    lines = [json.loads(x) for x in (tmp_path / "trace.jsonl").read_text().splitlines()]
    events = [e["event"] for e in lines]
    assert "round_start" in events and "round_end" in events and events[-1] == "done"
    assert {e["round"] for e in lines if e["event"] == "turn"} == {0, 1}
    end = next(e for e in lines if e["event"] == "round_end")
    assert end["kept"] is True and end["failures_before"] == 1 and end["failures_after"] == 0


# ---- the real click-through, in a real browser, on a page with dead links planted in it ----------------------

def planted_page(design: dict, covered: set[str]) -> str:
    """A page with one screen per route and a button for every flow step, like a real prototype. Steps in `covered` sit under an overlay."""
    return """<!doctype html><html><body><div id="root"></div><script>
const D = %s, COVERED = new Set(%s);
function draw() {
  const screen = location.hash.replace(/^#\\/?/, "").split("?")[0];
  let html = "<h1>" + screen + "</h1>";
  const walks = D.flows.flatMap(f => [f.steps, ...f.branches.map(b => b.steps)]);
  for (const steps of walks) for (const s of steps) if (s.screen === screen) {
    const b = `<button data-step="${s.id}" onclick="location.hash='#/${s.next_screen}'">${s.id}</button>`;
    html += COVERED.has(s.id) ? `<div style="position:relative;display:inline-block">${b}<div style="position:absolute;inset:0;background:rgba(0,0,0,.4)"></div></div>` : b;
  }
  document.getElementById("root").innerHTML = html;
}
window.addEventListener("hashchange", draw); draw();
</script></body></html>
""" % (json.dumps(design), json.dumps(sorted(covered)))


@pytest.fixture
def real_browser():
    pytest.importorskip("playwright")
    try:
        with pbrowser.browser():
            pass
    except Exception as exc:
        pytest.skip(f"No browser available: {str(exc).splitlines()[0][:120]}")


def test_the_real_click_through_finds_a_covered_button_and_the_repaired_build_has_none(real_browser, spec, scope, tmp_path):
    def page(cwd: Path) -> str:
        design = json.loads((cwd / "design.json").read_text())
        steps = [s["id"] for f in design["flows"] for s in f["steps"]]
        fixed = "// FIXED" in (cwd / "src" / "App.tsx").read_text()
        return planted_page(design, set() if fixed else {steps[0]})

    harness = ScriptedHarness(first_script(spec), FakeNpm(page=page),
                              repairs=[[[call("Write", file_path="src/App.tsx", content=good_app(spec) + "\n// FIXED")], [call("Bash", command="npm run build")]]])
    out = tmp_path / "prototypes" / "p1" / "design-v1"
    report = build_prototype(spec, scope, out, project_id="p1", design_version=1, run_agent=harness, run_command=harness.npm, trace_path=tmp_path / "trace.jsonl")  # real browser

    first_step = pb.required_ids(spec)["step_ids"][0]
    assert first_step in harness.prompts[1] and "something covers it" in harness.prompts[1]  # the browser's own words about what covers it
    first, repair = report.rounds
    assert first.after.dead_links == 1 and first.after.flows_completed < first.after.flows_total
    assert repair.kept and repair.after.dead_links == 0 and repair.after.flows_completed == repair.after.flows_total
    assert report.status == "ready" and report.click_through.ran and report.click_through.dead_links == 0
