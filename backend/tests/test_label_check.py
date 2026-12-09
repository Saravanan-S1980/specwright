"""Session 29, ADR 0043: the label check. Can a person read every button and link? No API key.

The judge is a plain function. The browser part runs against a tiny page with one fault of each kind planted in it, and, where the
saved Session 29 builds are in `evals/results/`, against the real build that had four buttons drawn white on white (skipped if
Chromium isn't installed). The loop tests use a stand-in for the browser, like the other builder tests.
"""

import dataclasses
import json
import sys
from pathlib import Path

import pytest

from app import label_check as lc
from app import prototype_browser as pbrowser
from app.agents import prototype_builder as pb
from app.agents.prototype_builder import build_prototype
from app.prototype_repair import repair_message
from tests.test_design import make_spec
from tests.test_prototype_builder import FakeNpm, ScriptedHarness, call, clean_click_through, good_app, scope  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))
import build_archive  # noqa: E402

RESULTS = ROOT / "evals" / "results"


def control(text="Save", aria="", contrast=9.0, tag="button", step=""):
    return {"tag": tag, "text": text, "aria": aria, "contrast": contrast, "step": step}


# ---- the judge ------------------------------------------------------------------------------------

def test_a_control_needs_an_aria_label_or_text_a_person_can_read():
    assert lc.judge(control()) is None
    assert lc.judge(control(text="", aria="Close")) is None  # an icon button with an aria-label is labelled
    assert "no text and no aria-label" in lc.judge(control(text=""))
    assert "same colour as what is behind it (contrast 1.0:1" in lc.judge(control(contrast=1.0))
    assert lc.judge(control(contrast=1.5)) is None and lc.judge(control(contrast=2.6)) is None  # pale grey is not "unreadable"
    assert lc.judge(control(contrast=1.0, aria="Pay")) is None  # an aria-label is a label even if the words on the button are lost


def test_a_problem_names_the_control_by_its_words_then_its_step_then_its_tag():
    assert lc.name_of(control(text="Pay")) == "Pay"
    assert lc.name_of(control(text="", step="FT-1.S1:2")) == "FT-1.S1:2"
    assert lc.name_of(control(text="", tag="a")) == "an unnamed a"


# ---- the loop -------------------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def loop_off_with_key(monkeypatch):
    monkeypatch.setattr(pb, "settings", dataclasses.replace(pb.settings, api_key="test-key", prototype_repair_rounds=0))


def build(scope, tmp_path, label_check):
    spec = make_spec()
    harness = ScriptedHarness([[call("Write", file_path="src/App.tsx", content=good_app(spec))], [call("Bash", command="npm run build")]], FakeNpm())
    return build_prototype(spec, scope, tmp_path / "p", run_agent=harness, run_command=harness.npm, run_click_through=clean_click_through,
                           run_label_check_=label_check, trace_path=tmp_path / "t.jsonl")


PROBLEM = {"screen": "SC-1", "control": "Find a doctor", "states": ["empty", "error"],
           "reason": "'Find a doctor' its text is the same colour as what is behind it (contrast 1:1, under 1.5:1)"}


def test_a_clean_label_check_is_one_more_check_and_the_build_is_ready(scope, tmp_path):
    report = build(scope, tmp_path, lambda folder: {"screens": 3, "problems": []})
    assert [c.name for c in report.checks][-1] == "labels" and report.checks_passed == 6 and report.status == "ready"


def test_an_unreadable_button_fails_the_check_holds_the_build_back_and_is_listed_for_the_agent(scope, tmp_path):
    report = build(scope, tmp_path, lambda folder: {"screens": 3, "problems": [PROBLEM]})
    assert report.status == "needs_review" and not report.all_checks_passed
    failure = next(f for f in report.failures if f.kind == "unlabeled_control")
    assert failure.key == "label:SC-1:Find a doctor" and "empty, error" in failure.detail and failure in [f for f in report.failures if f.kind in pb.FIXABLE]
    text = repair_message([failure], round_no=1, rounds_allowed=2)
    assert "Buttons and links a person cannot read" in text and "SC-1 Find a doctor" in text and "bg-white" in text


def test_a_label_check_that_cannot_run_is_a_failed_check_and_not_something_the_agent_is_asked_to_fix(scope, tmp_path):
    def no_browser(folder):
        raise RuntimeError("no chromium")

    report = build(scope, tmp_path, no_browser)
    assert report.status == "needs_review"
    failure = next(f for f in report.failures if f.kind == "label_check_unavailable")
    assert "no chromium" in failure.detail and failure not in [f for f in report.failures if f.kind in pb.FIXABLE]


# ---- the browser, against a tiny page with one fault of each kind ---------------------------------------
# Last in the file: Playwright's sync browser leaves an event loop running in the thread, and the loop tests above call asyncio.run.

PAGE = """<!doctype html><html><body style="background:#fff"><div id="root"></div><script>
function draw() {
  const [screen, query] = location.hash.replace(/^#\\/?/, "").split("?");
  const state = new URLSearchParams(query || "").get("state") || "empty";
  let html = "<h1>" + screen + "</h1>";
  html += '<button>Fine button</button>';
  html += '<button style="background:#fff;color:#fff">White on white</button>';                       // the Session 29 fault
  html += '<div style="background:#1e3a8a"><button style="background:transparent;color:#fff">White on blue</button></div>';  // readable: the colour behind it is the blue
  html += '<button style="background:#fff;color:#f3f4f6">Palest grey</button>';                        // 1.1:1: also unreadable
  html += '<button aria-label="Close"></button> <button></button> <a href="#/SC-2" style="display:inline-block;width:20px;height:20px"></a>';              // labelled by aria / empty / empty link
  html += '<button style="display:none"></button>';                                                  // hidden: not a control a person meets
  if (state === "error") html += '<a href="#/SC-2" style="color:#fff;background:#fff">Only in error</a>';
  document.getElementById("root").innerHTML = html;
}
window.addEventListener("hashchange", draw); draw();
</script></body></html>
"""


def page_design() -> dict:
    return {"screens": [{"id": "SC-1", "states": [{"name": "empty"}, {"name": "error"}], "components": []}], "flows": []}


@pytest.fixture(scope="module")
def chromium():
    pytest.importorskip("playwright")
    try:
        with pbrowser.browser() as b:
            yield b
    except Exception as exc:
        pytest.skip(f"No browser available: {str(exc).splitlines()[0][:120]}")


def test_the_real_browser_finds_white_on_white_and_empty_controls_and_passes_readable_ones(chromium, tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text(PAGE, encoding="utf-8")
    with pbrowser.serve(tmp_path / "dist") as base:
        page = chromium.new_page(viewport={"width": 1280, "height": 800})
        problems = lc.check_design(page, base, page_design())
        page.close()
    found = {p["control"]: (p["states"], p["reason"]) for p in problems}
    assert set(found) == {"White on white", "Palest grey", "an unnamed button", "an unnamed a", "Only in error"}
    assert found["White on white"][0] == ["empty", "error"] and "contrast 1:1" in found["White on white"][1]  # one problem, both states
    assert found["Only in error"][0] == ["error"] and found["an unnamed button"][0] == ["empty", "error"]
    assert "Fine button" not in found and "White on blue" not in found and "Close" not in found


ARCHIVES = sorted(RESULTS.glob("2026-12-09T02-45-44Z_prototype_design_v2_*_run*_build.tar.gz"))


@pytest.mark.skipif(len(ARCHIVES) != 2, reason="the saved Session 29 builds are not in evals/results")
def test_on_the_saved_session_29_builds_run_2_has_eleven_unreadable_buttons_and_run_1_has_none(chromium, tmp_path):
    results = {}
    for archive in ARCHIVES:
        run = "run1" if "_run1_" in archive.name else "run2"
        folder = build_archive.unpack(archive, tmp_path / run / "design-v1")
        with pbrowser.serve(folder / "dist") as base:  # the module's browser, not check_folder: a second sync Playwright can't start in the same thread
            page = chromium.new_page(viewport={"width": 1280, "height": 800})
            results[run] = {"problems": lc.check_design(page, base, pbrowser.load_design(folder))}
            page.close()
    assert results["run1"]["problems"] == []
    names = sorted((p["screen"], p["control"]) for p in results["run2"]["problems"])
    assert len(names) == 11 and ("SC-1", "Find a doctor") in names and ("SC-6", "Pay button") in names and ("SC-12", "Doctor waitlist") in names
    assert all("contrast 1:1" in p["reason"] for p in results["run2"]["problems"]) and {p["screen"] for p in results["run2"]["problems"]} == {
        "SC-1", "SC-2", "SC-3", "SC-6", "SC-8", "SC-12"}  # the same six screens the vision check flagged
