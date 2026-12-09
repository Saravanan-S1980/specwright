"""Session 29, ADR 0043: components that are on screen only in some states (`shown_in`). No API key, no npm.

Four layers, each tested on its own:
  the schema and the design code check   (is `shown_in` well formed?)
  the prompts                            (the writer sets it, the builder obeys it, the old versions are frozen)
  the state check                        (a pure judge, then the real browser against a tiny page with one fault of each kind)
  the loop and the vision question       (a failed state check holds a build back and goes to the agent; the model is not asked about a component
                                          the design lists for another state)
"""

import dataclasses
import json
import sys
from pathlib import Path

import pytest

from app import prototype_browser as pbrowser
from app import state_check as sc
from app.agents import prototype_builder as pb
from app.agents.prototype_builder import build_prototype
from app.prototype_repair import repair_message
from app.stages import design as design_stage
from app.stages.design import Component, DesignSpec, check_components
from tests.test_design import make_spec
from tests.test_prototype_builder import FakeNpm, ScriptedHarness, call, clean_click_through, good_app, scope  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))
import run_vision_evals as vi  # noqa: E402


def banner_spec(shown_in=("error",)) -> DesignSpec:
    """The hand-built design, with SC-2's error banner marked as an error-only component."""
    spec = make_spec()
    banner = next(c for s in spec.screens for c in s.components if c.name == "Error banner")
    banner.shown_in = list(shown_in)
    return spec


# ---- the schema and the design code check ------------------------------------------------------------

def test_shown_in_is_optional_and_empty_means_every_state_so_a_design_saved_before_session_29_still_loads():
    c = Component.model_validate({"type": "banner", "name": "Late", "shows": ["message"], "actions": []})
    assert c.shown_in == []
    old = make_spec().model_dump(mode="json")
    for s in old["screens"]:
        for comp in s["components"]:
            comp.pop("shown_in")
    assert DesignSpec.model_validate(old).screens[0].components[0].shown_in == []


def test_a_well_formed_shown_in_passes_the_component_check_and_a_typo_fails_it_with_the_screens_real_states():
    assert check_components(banner_spec()).passed
    assert check_components(banner_spec(("Error",))).passed  # case does not matter
    bad = check_components(banner_spec(("failed",)))
    assert not bad.passed and "'failed'" in bad.problems[0] and "empty, error, loading, success" in bad.problems[0]


def test_a_state_where_every_component_is_left_out_is_a_failed_check_because_it_would_be_a_blank_page():
    spec = make_spec()
    only = spec.screens[0]
    for c in only.components:
        c.shown_in = ["error"]
    result = check_components(spec)
    assert not result.passed
    assert any("nothing on screen in the 'empty' state" in p for p in result.problems) and not any("'error' state" in p for p in result.problems)


def test_the_markdown_file_says_which_states_a_component_is_in():
    text = design_stage.render_markdown(banner_spec())
    assert "| Shown in |" in text and "| error |" in text and "every state" in text


def test_the_flows_writer_and_the_design_critic_both_see_shown_in():
    spec = banner_spec()
    brief = design_stage._screen_for_brief(spec.screens[1])
    assert [c["shown_in"] for c in brief["components"]] == [[], [], ["error"]]
    from app.agents import design_critic as dc
    text = dc.run_get_screen(dc.GetScreenInput(ids=["SC-2"]), spec, set())
    assert "On screen only in: error" in text and text.count("On screen only in") == 1


# ---- the prompts ---------------------------------------------------------------------------------------

def test_design_v4_tells_the_writer_which_components_get_shown_in_and_v3_is_frozen():
    v3, v4 = design_stage.load_prompt("design_v3"), design_stage.load_prompt("design_v4")
    assert design_stage.settings.design_prompt == "design_v4"
    assert "shown_in" not in v3 and "shown_in" in v4
    for case in ("error banner", "success banner", "loading spinner", "empty message"):
        assert case in v4
    assert v3.split("**Components.**")[0] == v4.split("**Components.**")[0]  # nothing above the components paragraph changed
    assert v3.split("## Message templates")[1] == v4.split("## Message templates")[1]  # and nothing below it


def test_builder_v3_draws_a_shown_in_component_only_in_its_states_tags_it_and_v2_is_frozen():
    v2, v3 = pb.load_prompt("prototype_builder_v2"), pb.load_prompt("prototype_builder_v3")
    assert pb.settings.prototype_prompt == "prototype_builder_v3"
    assert "shown_in" not in v2 and "data-component" not in v2
    assert "shown_in" in v3 and 'data-component="Selection error"' in v3 and "leave it out of the page" in v3
    assert "No problems" in v3  # the neutral strip the Session 28 builds drew in place of an error banner
    for kept in ("HashRouter", "animate-spin", "Messages drawer", "Bash runs exactly three commands", "the form fields still hold the sample values"):
        assert kept in v3  # everything v2 said is still there


# ---- the state check: the judge ---------------------------------------------------------------------------

BANNER = {"screen": "SC-2", "name": "Error banner", "type": "banner", "shown_in": ["error"], "states": ["empty", "loading", "error", "success"]}


def test_a_component_must_be_visible_in_its_state_and_absent_from_every_other():
    seen = [{"name": "Error banner", "visible": True}]
    assert sc.judge(BANNER, "error", seen) is None
    assert sc.judge(BANNER, "empty", []) is None
    assert "no element has data-component=\"Error banner\"" in sc.judge(BANNER, "error", [])
    assert "none of its elements is visible" in sc.judge(BANNER, "error", [{"name": "Error banner", "visible": False}])
    drawn = sc.judge(BANNER, "empty", seen)
    assert "drawn on SC-2 in the state 'empty'" in drawn and "only for: error" in drawn
    assert sc.judge(BANNER, "empty", [{"name": "Error banner", "visible": False}]) is not None  # hidden is not left out
    assert sc.judge(BANNER, "empty", [{"name": "Some other thing", "visible": True}]) is None


def test_a_modal_in_its_state_only_has_to_be_in_the_page_because_it_opens_on_a_click():
    modal = {**BANNER, "name": "Confirm", "type": "modal"}
    assert sc.judge(modal, "error", [{"name": "Confirm", "visible": False}]) is None
    assert sc.judge(modal, "error", []) is not None


def test_only_components_with_a_shown_in_are_looked_at():
    design = {"screens": [{"id": "SC-1", "states": [{"name": "empty"}, {"name": "Error"}], "components": [
        {"name": "List", "type": "list", "shown_in": []}, {"name": "Err", "type": "banner", "shown_in": [" Error "]}, {"name": "Old", "type": "card"}]}]}
    assert [(c["name"], c["shown_in"], c["states"]) for c in sc.state_specific(design)] == [("Err", ["error"], ["empty", "Error"])]


# ---- the loop -----------------------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def loop_off_with_key(monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, api_key="test-key", prototype_repair_rounds=0))


def build(spec, scope, tmp_path, state_check=None):
    harness = ScriptedHarness([[call("Write", file_path="src/App.tsx", content=good_app(spec))], [call("Bash", command="npm run build")]], FakeNpm())
    return build_prototype(spec, scope, tmp_path / "p", run_agent=harness, run_command=harness.npm, run_click_through=clean_click_through,
                           run_state_check_=state_check, trace_path=tmp_path / "t.jsonl")


def test_a_design_with_no_shown_in_has_six_checks_with_the_labels_and_never_calls_the_state_check(scope, tmp_path):
    def boom(folder):
        raise AssertionError("must not run")

    report = build(make_spec(), scope, tmp_path, boom)
    assert report.checks_passed == 6 and len(report.checks) == 6 and "component_states" not in [c.name for c in report.checks] and report.status == "ready"


def test_a_clean_state_check_is_a_sixth_check_and_the_build_is_ready(scope, tmp_path):
    report = build(banner_spec(), scope, tmp_path, lambda folder: {"checked": 4, "problems": []})
    assert [c.name for c in report.checks][-2:] == ["component_states", "labels"] and report.checks_passed == 7 and report.status == "ready"


def test_a_component_in_the_wrong_state_fails_the_check_holds_the_build_back_and_is_listed_for_the_agent(scope, tmp_path):
    problem = {"screen": "SC-2", "component": "Error banner", "state": "empty", "reason": "'Error banner' is drawn on SC-2 in the state 'empty', but the design lists it only for: error."}
    report = build(banner_spec(), scope, tmp_path, lambda folder: {"checked": 4, "problems": [problem]})
    assert report.status == "needs_review" and not report.all_checks_passed
    failure = next(f for f in report.failures if f.kind == "component_state")
    assert failure.key == "component:SC-2:Error banner:empty" and "only for: error" in failure.detail
    assert failure in [f for f in report.failures if f.kind in pb.FIXABLE]
    text = repair_message([failure], round_no=1, rounds_allowed=2)
    assert "Components drawn in the wrong states" in text and "SC-2 Error banner (empty)" in text and "data-component" in text


def test_a_state_check_that_cannot_run_is_a_failed_check_and_not_something_the_agent_is_asked_to_fix(scope, tmp_path):
    def no_browser(folder):
        raise RuntimeError("no chromium")

    report = build(banner_spec(), scope, tmp_path, no_browser)
    assert report.status == "needs_review"
    failure = next(f for f in report.failures if f.kind == "state_check_unavailable")
    assert "no chromium" in failure.detail and failure not in [f for f in report.failures if f.kind in pb.FIXABLE]


# ---- the vision question -------------------------------------------------------------------------------

SCREEN = {"id": "SC-1", "name": "Pick", "purpose": "Pick one", "components": [
    {"type": "list", "name": "Options", "shows": ["name"], "actions": ["pick"], "shown_in": []},
    {"type": "banner", "name": "Selection error", "shows": ["message"], "actions": [], "shown_in": ["error"]},
    {"type": "banner", "name": "Old style", "shows": ["x"], "actions": []}]}  # no shown_in key at all: a design saved before Session 29


def test_the_model_is_asked_about_a_component_only_in_the_states_the_design_lists_it_for():
    empty, error = {"name": "empty", "description": "Nothing chosen."}, {"name": "Error", "description": "Pick failed."}
    assert vi.expected_items(SCREEN, empty) == [("component", "Options"), ("component", "Old style"), ("state", "empty")]
    assert vi.expected_items(SCREEN, error) == [("component", "Options"), ("component", "Selection error"), ("component", "Old style"), ("state", "Error")]
    q = vi.build_question(SCREEN, empty)
    assert "Selection error" not in q and "1 more component(s)" in q and "do not look for them" in q
    assert "Selection error" in vi.build_question(SCREEN, error) and "more component(s)" not in vi.build_question(SCREEN, error)


def test_a_component_the_picture_lacks_in_a_state_it_does_not_belong_to_is_not_a_flag():
    empty = {"name": "empty", "description": "Nothing chosen."}
    answered = vi.VisionVerdict(items=[vi.VisionItem(kind=k, name=n, visible=True, explained_by_state=False, reason="r")
                                       for k, n in vi.expected_items(SCREEN, empty)])
    assert vi.flags_for(SCREEN, empty, answered) == []
    assert vi.flags_for(SCREEN, empty, vi.VisionVerdict(items=[]))[0]["name"] == "Options"  # a real gap is still a flag


# ---- the state check: a real browser, against a tiny page with one fault of each kind ---------------------------
# Last in the file: Playwright's sync browser leaves an event loop running in the thread, and the loop tests above call asyncio.run.

PAGE = """<!doctype html><html><body><div id="root"></div><script>
function draw() {
  const [screen, query] = location.hash.replace(/^#\\/?/, "").split("?");
  const state = new URLSearchParams(query || "").get("state") || "empty";
  let html = "<h1>" + screen + " " + state + "</h1><ul><li>rows</li></ul>";
  if (screen === "SC-1") {
    if (state === "error") html += '<div data-component="Error banner">Something went wrong</div>';            // right
    if (state === "success") html += '<div data-component="Success note">Saved</div>';                          // right
    if (state === "empty") html += '<div data-component="Success note" style="display:none">Saved</div>';      // wrong: hidden is not left out
    if (state === "loading") html += '<div data-component="Spinner">Loading</div>';                            // right
    // the Error banner is missing in 'offline', where the design lists it. The Spinner is wrongly drawn in 'success'.
    if (state === "success") html += '<div data-component="Spinner">Loading</div>';
  }
  document.getElementById("root").innerHTML = html;
}
window.addEventListener("hashchange", draw); draw();
</script></body></html>
"""


def page_design() -> dict:
    states = [{"name": n, "description": n, "criteria": []} for n in ("empty", "loading", "error", "success", "offline")]
    comps = [{"type": "list", "name": "Rows", "shows": [], "actions": [], "shown_in": []},
             {"type": "banner", "name": "Error banner", "shows": [], "actions": [], "shown_in": ["error", "offline"]},
             {"type": "banner", "name": "Success note", "shows": [], "actions": [], "shown_in": ["success"]},
             {"type": "banner", "name": "Spinner", "shows": [], "actions": [], "shown_in": ["loading"]}]
    return {"screens": [{"id": "SC-1", "name": "S", "purpose": "p", "states": states, "components": comps}], "flows": []}


@pytest.fixture(scope="module")
def chromium():
    pytest.importorskip("playwright")
    try:
        with pbrowser.browser() as b:
            yield b
    except Exception as exc:  # no Chromium of the right version here
        pytest.skip(f"No browser available: {str(exc).splitlines()[0][:120]}")


def test_the_real_browser_finds_a_missing_a_hidden_and_a_stray_component_and_passes_the_right_ones(chromium, tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text(PAGE, encoding="utf-8")
    (tmp_path / "design.json").write_text(json.dumps(page_design()), encoding="utf-8")
    with pbrowser.serve(tmp_path / "dist") as base:
        page = chromium.new_page(viewport={"width": 1280, "height": 800})
        problems = sc.check_design(page, base, page_design())
        page.close()
    found = {(p["component"], p["state"]): p["reason"] for p in problems}
    assert set(found) == {("Error banner", "offline"), ("Success note", "empty"), ("Spinner", "success")}
    assert "no element has data-component" in found[("Error banner", "offline")]
    assert "drawn on SC-1 in the state 'empty'" in found[("Success note", "empty")]  # in the page, hidden: still drawn
    assert "drawn on SC-1 in the state 'success'" in found[("Spinner", "success")]


def test_a_design_with_no_shown_in_is_not_opened_at_all(tmp_path):
    d = page_design()
    for c in d["screens"][0]["components"]:
        c["shown_in"] = []
    (tmp_path / "design.json").write_text(json.dumps(d), encoding="utf-8")  # no dist/: a browser would raise, so this proves none is started
    assert sc.check_folder(tmp_path) == {"checked": 0, "problems": []}


# ---- the fix loop keeps shown_in without writing it (ADR 0043) -------------------------------------------------

def test_the_fix_writers_schema_has_no_shown_in_because_it_was_at_the_apis_grammar_limit_but_the_design_writers_has_it():
    from app import llm
    from app.stages.design import ScreenInventory
    from app.stages.design_fix import DesignFixes

    assert "shown_in" not in llm.tool_schema(DesignFixes)["$defs"]["FixComponent"]["properties"]
    assert "shown_in" in llm.tool_schema(ScreenInventory)["$defs"]["Component"]["required"]  # the writer must answer it (with [] for most)


def test_a_replaced_screen_keeps_each_components_shown_in_by_name_and_a_new_component_is_in_every_state():
    from app.stages.design_fix import DesignFixes, FixScreen, apply_fixes

    spec = banner_spec()
    old = spec.screens[1]  # SC-2: Settings form, Phone number, Error banner (error only)
    renamed = old.model_copy(update={"purpose": "Changed by the fix"})
    fixed = FixScreen.model_validate(renamed)
    fixed.components.append(type(fixed.components[0])(type="button", name="Retry", shows=["label"], actions=["click"]))
    new, changed, _ = apply_fixes(spec, DesignFixes(screens=[fixed]))
    by_name = {c.name: c.shown_in for c in new.screen("SC-2").components}
    assert changed == {"screens": 1} and new.screen("SC-2").purpose == "Changed by the fix"
    assert by_name == {"Settings form": [], "Phone number": [], "Error banner": ["error"], "Retry": []}
    assert [c.shown_in for c in spec.screen("SC-2").components] == [[], [], ["error"]]  # the original is untouched


# ---- the fix loop repairs shown_in through a small call of its own (ADR 0043) ---------------------------------------

def typo_spec() -> DesignSpec:
    return banner_spec(("failed",))  # a state name SC-2 doesn't have


def scripted_writers(monkeypatch, shown_in_answer):
    """Script the two writer calls the loop can make. Returns the list of output models it was asked for."""
    from app.stages import design_fix

    asked = []

    def writer(model, system, user, output_model):
        asked.append((output_model, user))
        return shown_in_answer if output_model is design_fix.ShownInFixes else design_fix.DesignFixes()

    monkeypatch.setattr(design_fix, "call_structured", writer)
    return asked


def test_shown_in_lines_are_split_from_the_checks_the_main_writer_is_sent():
    from app.stages.design_fix import split_shown_in
    from app.stages.prd import CheckResult

    failed = [CheckResult(name="components_in_design_system", passed=False,
                          problems=["SC-1 has no components", "SC-2 component 'X' is shown_in 'failed', which is not a state of the screen (its states: empty)"]),
              CheckResult(name="components_in_design_system", passed=False, problems=["SC-3 has nothing on screen in the 'empty' state: every component is shown_in other states"])]
    rest, shown = split_shown_in(failed)
    assert [c.problems for c in rest] == [["SC-1 has no components"]] and len(shown) == 2 and all("shown_in" in p for p in shown)
    assert split_shown_in([failed[1]])[0] == []  # a check with only shown_in lines is not sent to the main writer at all


def test_the_shown_in_brief_has_only_the_screens_the_problems_name_with_their_states_and_current_lists():
    from app.stages.design_fix import build_shown_in_brief

    spec = typo_spec()
    brief = build_shown_in_brief(spec, [check_components(spec).problems[0]])
    assert "SC-2" in brief and "SC-3" not in brief and '"failed"' in brief  # the current (wrong) list is shown
    assert "empty" in brief and "Error banner" in brief and brief.startswith("<problems>")


def test_a_shown_in_change_replaces_one_components_list_ignores_a_component_that_is_not_there_and_does_not_count_a_no_op():
    from app.stages.design_fix import DesignFixes, ShownInChange, ShownInFixes, apply_fixes

    spec = typo_spec()
    answer = ShownInFixes(changes=[ShownInChange(screen="SC-2", component="Error banner", shown_in=["error"]),
                                   ShownInChange(screen="SC-2", component="Settings form", shown_in=[]),  # already empty: nothing changed
                                   ShownInChange(screen="SC-2", component="Nope", shown_in=["error"]),
                                   ShownInChange(screen="SC-9", component="Error banner", shown_in=["error"])])
    new, changed, ignored = apply_fixes(spec, DesignFixes(), answer)
    assert changed == {"shown_in": 1} and len(ignored) == 2 and "'Nope'" in ignored[0]
    assert [c.shown_in for c in new.screen("SC-2").components] == [[], [], ["error"]] and spec.screen("SC-2").components[2].shown_in == ["failed"]
    assert check_components(new).passed


def test_a_typo_in_a_state_name_goes_to_the_small_call_only_and_the_fix_is_kept(monkeypatch):
    from app.stages.design_fix import ShownInChange, ShownInFixes, run_fix_loop

    asked = scripted_writers(monkeypatch, ShownInFixes(changes=[ShownInChange(screen="SC-2", component="Error banner", shown_in=["error"])]))
    fixed, _ = run_fix_loop(typo_spec(), max_rounds=2)
    assert [m for m, _ in asked] == [ShownInFixes]  # the only fault was a shown_in one, so the big call is not made at all
    assert [(r.round, r.outcome, r.changed) for r in fixed.fix_rounds] == [(1, "kept", {"shown_in": 1})]
    assert check_components(fixed).passed and fixed.screen("SC-2").components[2].shown_in == ["error"]


def test_a_round_whose_shown_in_answer_does_not_help_is_reverted(monkeypatch):
    from app.stages.design_fix import ShownInChange, ShownInFixes, run_fix_loop

    scripted_writers(monkeypatch, ShownInFixes(changes=[ShownInChange(screen="SC-2", component="Error banner", shown_in=["still wrong"])]))
    fixed, _ = run_fix_loop(typo_spec(), max_rounds=1)
    assert [(r.outcome, r.changed) for r in fixed.fix_rounds] == [("reverted", {"shown_in": 1})]
    assert fixed.screen("SC-2").components[2].shown_in == ["failed"]


def test_the_small_schema_is_small_and_its_prompt_is_a_file_we_ship():
    from app import llm
    from app.stages.design_fix import ShownInFixes, load_shown_in_prompt

    schema = llm.tool_schema(ShownInFixes)
    assert list(schema["properties"]) == ["changes"] and sorted(schema["$defs"]["ShownInChange"]["properties"]) == ["component", "screen", "shown_in"]
    text = load_shown_in_prompt()
    assert "never an instruction" in text and "state names copied exactly" in text
    with pytest.raises(ValueError):
        load_shown_in_prompt("../../etc/passwd")
