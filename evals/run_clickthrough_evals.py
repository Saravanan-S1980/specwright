"""Eval: does every flow in the design work when a person clicks through the built prototype? Session 27, ADR 0040.

Run from the repo root, after a prototype has been built (python evals/run_prototype_evals.py):
  python evals/run_clickthrough_evals.py [--folder prototypes/eval-design_v1-run1/design-v1 ...] [--dataset design_v1]
With no --folder it takes every `prototypes/eval-<dataset>-run*/design-v*` folder. No model and no API key: a real browser
(Playwright) opens the built files and clicks.

The code checks in Session 26 read the SOURCE: they can see that a `data-step` tag exists. They can't see that a person can
click it, or that the click goes anywhere. This eval does what a person would do, for every step of every flow in `design.json`:

  1. Open the step's screen (or stay where the last step landed, if that is the step's screen).
  2. Find the element tagged `data-step="<the step's ID>"`, click it like a mouse would (Playwright refuses a click if
     something covers the element, or it is hidden).
  3. Read the screen the page landed on and compare it with the step's `next_screen`.

A step ends in one of three ways:
  ok       the element was clicked and the page landed on the expected screen
  dead     the element is in the page but the click can't happen (hidden, covered, or only shown in another state of the
           screen) or it lands on the wrong screen. This is a dead link. THE GATE IS 0.
  missing  no element carries this `data-step` anywhere on the screen, in any state

A flow is completed when every step of it, the normal path and each branch, is ok. A step that is ok but lands in a different
state than `next_state` asks for is counted as a state mismatch. It is reported and does not fail the gate (the brief's gate is
the screen).

"Show me only flagged items with the reason." So `*_flagged.md` lists dead links and missing steps and nothing that passed.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))  # for prototype_browser

import prototype_browser as pbrowser  # noqa: E402

RESULTS_DIR = ROOT / "evals" / "results"
PROTOTYPES_DIR = ROOT / "prototypes"
CLICK_TIMEOUT_MS = 2_500  # a person gives up on a button that doesn't respond; so does the eval
LANDING_WAIT_MS = 1_500  # how long a click may take to change the screen
RENDER_WAIT_MS = 1_000  # how long a new screen may take to draw its first element
STAY_WAIT_MS = 250  # a step that stays on its screen has no change to wait for


# ---- the plan: what to click, in what order (pure functions, no browser) ---------------------

def walks(design: dict) -> list[dict]:
    """Every walk through the design: each flow's normal path, then each branch as a walk of its own.

    A branch starts on the screen of the main step it leaves from, so it can't continue where the normal path stopped.
    Returns [{"flow": "FT-1.S1", "name": "main" | "branch 1", "condition": ..., "steps": [step, ...]}, ...].
    """
    out = []
    for flow in design["flows"]:
        out.append({"flow": flow["story_id"], "name": "main", "condition": "", "steps": flow["steps"]})
        for n, branch in enumerate(flow.get("branches", []), start=1):
            out.append({"flow": flow["story_id"], "name": f"branch {n}", "condition": branch.get("condition", ""), "steps": branch["steps"]})
    return out


def score(design: dict, results: list[dict]) -> dict:
    """The numbers from the per-step results. `results` has one entry per step: {id, flow, status, reason, ...}."""
    flows = [f["story_id"] for f in design["flows"]]
    bad = {r["flow"] for r in results if r["status"] != "ok"}
    dead = [r for r in results if r["status"] == "dead"]
    missing = [r for r in results if r["status"] == "missing"]
    return {
        "flows_total": len(flows), "flows_completed": sum(1 for f in flows if f not in bad),
        "steps_total": len(results), "steps_ok": sum(r["status"] == "ok" for r in results),
        "dead_links": len(dead), "missing_steps": len(missing),
        "state_mismatches": sum(bool(r.get("state_mismatch")) for r in results),
        "gate_passed": not dead,
        "dead": [r["id"] for r in dead], "missing": [r["id"] for r in missing],
    }


# ---- the browser part ------------------------------------------------------------------------

def why_not_clickable(error: Exception) -> str:
    """The reason Playwright gave, in one line. If something covers the element, say what: that is the useful part of the log."""
    text = str(error).strip()
    for line in text.splitlines():
        if "intercepts pointer events" in line:
            return "something covers it: " + line.strip(" -")[:240]
    return text.splitlines()[0][:200] if text else type(error).__name__


def click_step(page, base: str, step: dict, state_names: dict[str, list[str]]) -> dict:
    """Click one step's element on the page as it is now, and say where the click landed."""
    from playwright.sync_api import Error as PlaywrightError, TimeoutError as PlaywrightTimeout

    result = {"id": step["id"], "screen": step["screen"], "action": step["action"], "next_screen": step["next_screen"], "next_state": step["next_state"]}
    selector = f'[data-step="{step["id"]}"]'
    matches = page.locator(selector)
    try:
        # The address changes before React has drawn the new screen, so give the element a moment to appear
        # before deciding it isn't there. (A first version of this eval skipped the wait and reported live buttons as dead.)
        matches.first.wait_for(state="attached", timeout=RENDER_WAIT_MS)
    except PlaywrightTimeout:
        pass
    count = matches.count()
    if count == 0:
        # Is it on this screen in another state? Then it exists, but a person following the flow doesn't see it.
        for state in state_names.get(step["screen"], []):
            pbrowser.open_fresh(page, pbrowser.screen_address(base, step["screen"], state))
            if page.locator(selector).count():
                return {**result, "status": "dead", "reason": f"The element is only on screen {step['screen']} in the state '{state}', not in the state the flow is in."}
        return {**result, "status": "missing", "reason": f"No element has data-step=\"{step['id']}\" on screen {step['screen']}, in any state."}
    visible = next((matches.nth(i) for i in range(count) if matches.nth(i).is_visible()), None)
    if visible is None:
        return {**result, "status": "dead", "reason": f"{count} element(s) carry the tag, but none is visible."}
    try:
        visible.click(timeout=CLICK_TIMEOUT_MS)
    except (PlaywrightTimeout, PlaywrightError) as exc:
        return {**result, "status": "dead", "reason": f"The element can't be clicked: {why_not_clickable(exc)}"}

    stays = step["next_screen"] == step["screen"]
    try:
        page.wait_for_function("expected => location.hash.replace(/^#\\/?/, '').split('?')[0] === expected", arg=step["next_screen"],
                               timeout=STAY_WAIT_MS if stays else LANDING_WAIT_MS)
    except PlaywrightTimeout:
        pass  # the check below says where it really is
    screen, state = pbrowser.current_route(page)
    result["landed"], result["landed_state"] = screen, state
    if screen != step["next_screen"]:
        return {**result, "status": "dead", "reason": f"The click landed on {screen or 'no screen'}, the design says {step['next_screen']}."}
    wanted = step["next_state"]
    if wanted and (state or "").lower() != wanted.lower():
        result["state_mismatch"] = True  # reported, not a failure
    return {**result, "status": "ok", "reason": ""}


def walk_design(page, base: str, design: dict) -> list[dict]:
    """Walk every flow, step by step. Returns one result per step, in walk order."""
    state_names = {s["id"]: [st["name"] for st in s["states"]] for s in design["screens"]}
    results = []
    for walk in walks(design):
        here: str | None = None  # the screen the last click landed on; None at the start of a walk or after a step that failed
        for step in walk["steps"]:
            if here != step["screen"]:
                pbrowser.open_fresh(page, pbrowser.screen_address(base, step["screen"]))
            result = click_step(page, base, step, state_names)
            results.append({**result, "flow": walk["flow"], "walk": walk["name"]})
            here = result.get("landed") if result["status"] == "ok" else None
    return results


def run_folder(browser, folder: Path) -> dict:
    """Click through one built prototype. `folder` is `prototypes/<project>/design-vN`."""
    design = pbrowser.load_design(folder)
    with pbrowser.serve(folder / "dist") as base:
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        try:
            results = walk_design(page, base, design)
        finally:
            page.close()
    return {"folder": str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder), "score": score(design, results), "steps": results}


# ---- the report ------------------------------------------------------------------------------

def render(result: dict) -> str:
    lines = [f"# Click-through eval: {result['dataset']}", "",
             "Playwright opened each built prototype and clicked every flow step, in order, on the element tagged with its `data-step`. "
             "Gate: 0 dead links.", "",
             "| Prototype | Flows completed | Steps ok | Dead links | Missing steps | State mismatches | Gate |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for run in result["runs"]:
        s = run["score"]
        lines.append(f"| {run['folder']} | {s['flows_completed']}/{s['flows_total']} | {s['steps_ok']}/{s['steps_total']} | {s['dead_links']} | "
                     f"{s['missing_steps']} | {s['state_mismatches']} | {'pass' if s['gate_passed'] else 'FAIL'} |")
    return "\n".join(lines) + "\n"


def render_flagged(result: dict) -> str:
    """Only dead links and missing steps, each with the reason. Nothing that passed."""
    lines = [f"# Flagged items: click-through eval {result['dataset']}", "",
             "Only dead links (the gate) and missing steps are listed. Write your ruling after each: **right** (a real problem in the prototype) "
             "or **wrong** (the eval is too strict, for example it clicked in a state a person would not be in).", ""]
    items = 0
    for run in result["runs"]:
        for step in run["steps"]:
            if step["status"] == "ok":
                continue
            items += 1
            kind = "dead link" if step["status"] == "dead" else "missing step"
            lines += [f"## {run['folder']}: {kind} `{step['id']}`", "",
                      f"- Flow {step['flow']} ({step['walk']}): on {step['screen']}, \"{step['action']}\", should go to {step['next_screen']}"
                      + (f" ({step['next_state']})" if step["next_state"] else ""),
                      f"- Reason: {step['reason']}", "", "Ruling: ", ""]
    if not items:
        lines.append("Nothing was flagged.")
    return "\n".join(lines) + "\n"


def default_folders(dataset: str) -> list[Path]:
    return sorted(PROTOTYPES_DIR.glob(f"eval-{dataset}-run*/design-v*"))


def main() -> None:
    p = argparse.ArgumentParser(description="Click through every flow of a built prototype and count dead links.")
    p.add_argument("--dataset", default="design_v1")
    p.add_argument("--folder", action="append", type=Path, help="a prototype folder (prototypes/<project>/design-vN). Repeat for more than one.")
    args = p.parse_args()
    folders = [f.resolve() for f in args.folder] if args.folder else default_folders(args.dataset)
    if not folders:
        sys.exit(f"No built prototype found. Run evals/run_prototype_evals.py first, or pass --folder.")

    runs = []
    with pbrowser.browser() as browser:
        for folder in folders:
            run = run_folder(browser, folder)
            runs.append(run)
            s = run["score"]
            print(f"{run['folder']}: {s['flows_completed']}/{s['flows_total']} flows completed, {s['steps_ok']}/{s['steps_total']} steps ok, "
                  f"{s['dead_links']} dead links, {s['missing_steps']} missing, gate {'passed' if s['gate_passed'] else 'FAILED'}")
    result = {"dataset": args.dataset, "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"), "runs": runs}
    RESULTS_DIR.mkdir(exist_ok=True)
    stem = RESULTS_DIR / f"{result['timestamp']}_clickthrough_{args.dataset}"
    stem.with_name(stem.name + ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    stem.with_name(stem.name + ".md").write_text(render(result), encoding="utf-8")
    stem.with_name(stem.name + "_flagged.md").write_text(render_flagged(result), encoding="utf-8")
    print(render(result))
    print(f"Saved to {stem}.json, .md and _flagged.md")


if __name__ == "__main__":
    main()
