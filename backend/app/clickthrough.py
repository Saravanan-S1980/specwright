"""The click-through: open a built prototype in a real browser and click every flow step. Session 27 wrote it as an eval; Session 28 moved
it here so the builder's repair loop can run it after every round (ADR 0041). The eval (evals/run_clickthrough_evals.py) uses the same code.

The code checks read the SOURCE: they can see that a `data-step` tag exists. They can't see that a person can click it, or that
the click goes anywhere. This does what a person would, for every step of every flow in `design.json`:

  1. Open the step's screen (or stay where the last step landed, if that is the step's screen).
  2. Find the element tagged `data-step="<the step's ID>"` and click it like a mouse would (Playwright refuses a click if
     something covers the element, or it is hidden).
  3. Read the screen the page landed on and compare it with the step's `next_screen`.

A step ends in one of three ways:
  ok       the element was clicked and the page landed on the expected screen
  dead     the element is in the page but the click can't happen (hidden, covered, or only shown in another state of the
           screen) or it lands on the wrong screen. This is a dead link. THE GATE IS 0.
  missing  no element carries this `data-step` anywhere on the screen, in any state

A flow is completed when every step of it, the normal path and each branch, is ok. A step that is ok but lands in a different
state than `next_state` asks for is counted as a state mismatch. It is reported and does not fail the gate.
No model and no API key.
"""

from pathlib import Path

from app import prototype_browser as pbrowser

CLICK_TIMEOUT_MS = 2_500  # a person gives up on a button that doesn't respond; so does the check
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


def run_folder(browser, folder: Path) -> dict:
    """Click through one built prototype (`<folder>/dist` and `<folder>/design.json`) in an open browser."""
    design = pbrowser.load_design(folder)
    with pbrowser.serve(folder / "dist") as base:
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        try:
            results = walk_design(page, base, design)
        finally:
            page.close()
    return {"score": score(design, results), "steps": results}


def click_through(folder: Path) -> dict:
    """Open a browser of our own, click through one built prototype, close it. Raises if there is no browser or no dist/."""
    with pbrowser.browser() as browser:
        return run_folder(browser, folder)
