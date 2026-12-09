"""The state check: is each state-specific component on screen in its states, and only in those? Session 29, ADR 0043.

A component in the design may list the states it is in (`shown_in`): an error banner is `["error"]`. The vision check (a model) can't
settle this for sure, and the code checks that read source can't see which state draws what. So, like the click-through, this opens the
built prototype in a real browser, once for every screen in every state, and reads the page:

  for each component that has a `shown_in`, in each state of its screen
     listed state      the page has an element tagged data-component="<its name>" and it is visible
                       (a modal is only required to be in the page: it opens on a click)
     any other state   the page has NO element with that tag. Hidden does not count as left out: the design said not drawn.

A component with an empty `shown_in` is in every state and is not checked here (the vision check looks for it).
The builder prompt (v3) tells the agent to write the tag as a literal. No model and no API key.
"""

from pathlib import Path

from app import prototype_browser as pbrowser

SETTLE_MS = 300  # let a state finish drawing before reading the page

# Every tagged component on the page now: its name and whether a person could see it.
_TAGGED_JS = """() => [...document.querySelectorAll('[data-component]')].map(el => {
  const box = el.getBoundingClientRect(), style = getComputedStyle(el);
  return {name: el.getAttribute('data-component'), visible: box.width > 0 && box.height > 0 && style.visibility !== 'hidden' && style.display !== 'none'};
})"""


def state_specific(design: dict) -> list[dict]:
    """Every component with a `shown_in`: {screen, name, type, shown_in (lower case), states (every state name of its screen)}."""
    return [{"screen": s["id"], "name": c["name"], "type": c["type"], "shown_in": [n.strip().lower() for n in c["shown_in"]],
             "states": [st["name"] for st in s["states"]]}
            for s in design["screens"] for c in s["components"] if c.get("shown_in")]


def judge(component: dict, state: str, tagged: list[dict]) -> str | None:
    """Why a component is wrong in one state, or None if it is right. `tagged` is what the page has: [{name, visible}]."""
    mine = [t for t in tagged if t["name"] == component["name"]]
    should_show = state.strip().lower() in component["shown_in"]
    where = f"{component['screen']} in the state '{state}'"
    if should_show and component["type"] == "modal":
        return None if mine else f"{component['name']!r} is listed for {where} but no element has data-component=\"{component['name']}\"."
    if should_show:
        if not mine:
            return f"{component['name']!r} is listed for {where} but no element has data-component=\"{component['name']}\"."
        if not any(t["visible"] for t in mine):
            return f"{component['name']!r} is in the page for {where} but none of its elements is visible."
        return None
    if mine:
        return (f"{component['name']!r} is drawn on {where}, but the design lists it only for: "
                f"{', '.join(component['shown_in'])}. Leave it out of the page in every other state.")
    return None


def check_design(page, base: str, design: dict) -> list[dict]:
    """Open every screen that has a state-specific component in every state, and judge each such component. Returns one dict per problem."""
    components = state_specific(design)
    problems = []
    for screen in {c["screen"] for c in components}:
        mine = [c for c in components if c["screen"] == screen]
        for state in mine[0]["states"]:
            pbrowser.open_fresh(page, pbrowser.screen_address(base, screen, state))
            page.wait_for_timeout(SETTLE_MS)
            tagged = page.evaluate(_TAGGED_JS)
            for c in mine:
                reason = judge(c, state, tagged)
                if reason:
                    problems.append({"screen": screen, "component": c["name"], "state": state, "reason": reason})
    return problems


def check_folder(folder: Path) -> dict:
    """Open a browser of our own, check one built prototype (`<folder>/dist`, `<folder>/design.json`), close it.

    Returns {"checked": number of (component, state) pairs, "problems": [...]}. Raises if there is no browser or no dist/.
    """
    design = pbrowser.load_design(folder)
    components = state_specific(design)
    if not components:
        return {"checked": 0, "problems": []}
    checked = sum(len(c["states"]) for c in components)
    with pbrowser.browser() as browser, pbrowser.serve(folder / "dist") as base:
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        try:
            problems = check_design(page, base, design)
        finally:
            page.close()
    return {"checked": checked, "problems": problems}
