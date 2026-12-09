"""The label check: can a person read every button and link? Session 29, ADR 0043.

The click-through proves a button can be clicked, and the code checks prove it is tagged. Neither asks whether a person can tell
what it is. In the Session 29 builds, one prototype drew its four main buttons as white text on a white background. The text was
in the page (a screen reader reads it, `innerText` has it), so every other check passed, and only the vision check saw four empty
boxes. A page can fail this in two ways, and this finds both. It opens every screen in every state in a real browser and, for each
visible button, link, `role=button` and `role=tab`, asks:

  1. does it have an `aria-label`?   then it has a label, and it passes.
  2. else, does it have text?        no  ->  "no label": an icon-only button, or an empty one.
  3. else, can the text be read?     the text colour against the colour behind it (the first ancestor with a solid background)
                                     has a contrast ratio under 1.5  ->  "the text is the same colour as its background".

1.5 is far looser than the accessibility guideline (4.5 for body text), on purpose: this is a gate on "nobody can read this", and a
grey that is merely pale must not fail a build. White on white is 1.0.

A control that is unreadable on a screen in several states is ONE problem, found in the states listed, so one fix repairs it. No model, no key.
"""

from pathlib import Path

from app import prototype_browser as pbrowser

SETTLE_MS = 300
MIN_CONTRAST = 1.5

# For every visible control: its text, its aria-label, and the contrast between its text colour and what is behind it.
# A colour can be written in any CSS form (Tailwind 4 uses oklch), so a 1x1 canvas turns it into plain red, green, blue and alpha.
_CONTROLS_JS = """() => {
  const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (css) => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1); return [...ctx.getImageData(0, 0, 1, 1).data]; };
  const lum = ([r, g, b]) => [r, g, b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const behind = (el) => { for (let n = el; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor); if (c[3] >= 128) return c; } return [255, 255, 255, 255]; };
  return [...document.querySelectorAll('button, a, [role=button], [role=tab]')].filter(el => {
    const box = el.getBoundingClientRect(), style = getComputedStyle(el);
    return box.width > 0 && box.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
  }).map(el => {
    const text = (el.innerText || '').trim(), fg = rgba(getComputedStyle(el).color), bg = behind(el);
    const hi = Math.max(lum(fg), lum(bg)), lo = Math.min(lum(fg), lum(bg));
    return {tag: el.tagName.toLowerCase(), text: text.slice(0, 60), aria: (el.getAttribute('aria-label') || '').trim(),
            step: el.getAttribute('data-step') || '', contrast: Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100};
  });
}"""


def judge(control: dict) -> str | None:
    """Why a person can't tell what this control is, or None. `control` is {tag, text, aria, step, contrast}."""
    if control["aria"]:
        return None
    if not control["text"]:
        return "has no text and no aria-label"
    if control["contrast"] < MIN_CONTRAST:
        return f"its text is the same colour as what is behind it (contrast {control['contrast']}:1, under {MIN_CONTRAST}:1)"
    return None


def name_of(control: dict) -> str:
    """How a problem names its control: the words on it, or else the flow step it carries, or else just its tag."""
    return control["text"] or control["step"] or f"an unnamed {control['tag']}"


def check_design(page, base: str, design: dict) -> list[dict]:
    """Open every screen in every state and judge every visible control. One problem per control and screen, with the states it was found in.

    Returns [{"screen", "control", "states": [...], "reason"}]. A control is the same one across states when its words (or step) are the same.
    """
    found: dict[tuple[str, str, str], dict] = {}
    for screen in design["screens"]:
        for state in screen["states"]:
            pbrowser.open_fresh(page, pbrowser.screen_address(base, screen["id"], state["name"]))
            page.wait_for_timeout(SETTLE_MS)
            for control in page.evaluate(_CONTROLS_JS):
                reason = judge(control)
                if reason:
                    key = (screen["id"], name_of(control), reason.split(" (")[0])
                    problem = found.setdefault(key, {"screen": screen["id"], "control": name_of(control), "states": [], "reason": f"{name_of(control)!r} {reason}"})
                    if state["name"] not in problem["states"]:
                        problem["states"].append(state["name"])
    return list(found.values())


def check_folder(folder: Path) -> dict:
    """Open a browser of our own, check one built prototype (`<folder>/dist`, `<folder>/design.json`), close it.

    Returns {"screens": n, "problems": [...]}. Raises if there is no browser or no dist/.
    """
    design = pbrowser.load_design(folder)
    with pbrowser.browser() as browser, pbrowser.serve(folder / "dist") as base:
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        try:
            problems = check_design(page, base, design)
        finally:
            page.close()
    return {"screens": len(design["screens"]), "problems": problems}
