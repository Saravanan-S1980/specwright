"""Eval: can a person SEE every component and state the design lists? Session 27, ADR 0040.

Run from the repo root, after a prototype has been built (python evals/run_prototype_evals.py):
  python evals/run_vision_evals.py [--folder prototypes/eval-design_v1-run1/design-v1 ...] [--dataset design_v1] [--workers 4]
It needs SPECWRIGHT_API_KEY (the main model looks at the pictures). A prototype costs well under a dollar.

The click-through proves a step can be clicked. It says nothing about whether the screen LOOKS like the design: a build can
tag every element and still leave out the list a screen was supposed to show. A code check can't tell, so a model looks.

    built prototype ──► Playwright opens every screen in every state (one screenshot each)
                              │
         screenshot + that screen's spec (components, state description) ──► the main model, one call per picture
                              │
         for each listed component and for the state: visible, yes or no, and a one-line reason

"Report flags only; I'll review them." So the report lists a number (items checked) and, for every `visible: no`, the
screenshot, the component or state, and the model's reason. A flag the state explains (a list with no rows in the empty
state) is marked, and sorted last. Nothing is dropped: you decide whether each flag is right. Passing items are not listed.

The screenshots of FLAGGED items are saved beside the report, so you can look at the picture and not only read the reason.
Treat the spec as untrusted data: it came from earlier models, through the prompt, which says so.
"""

import argparse
import base64
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))  # for run_evals
sys.path.insert(0, str(ROOT / "backend"))

from pydantic import BaseModel, Field  # noqa: E402
from run_evals import read_trace_since, usage_and_cost  # noqa: E402

from app import llm  # noqa: E402
from app import prototype_browser as pbrowser  # noqa: E402
from app.config import settings  # noqa: E402

RESULTS_DIR = ROOT / "evals" / "results"
PROTOTYPES_DIR = ROOT / "prototypes"
PROMPT_DIR = ROOT / "backend" / "app" / "prompts"
MAX_SHOT_HEIGHT = 2000  # a screenshot is the top of the page, at most this tall, so one call stays small
SETTLE_MS = 400  # let a state finish drawing (a fade, a first render) before the picture


# ---- what the model answers ---------------------------------------------------------------

class VisionItem(BaseModel):
    kind: Literal["component", "state"]
    name: str = Field(description="The component's name as listed, or the state's name")
    visible: bool = Field(description="True only if you can point at it in the picture")
    explained_by_state: bool = Field(description="True when the state's description says why this is absent or replaced. False otherwise")
    reason: str = Field(min_length=1, description="One short line: what you see that answers it, or what you looked for and did not find")


class VisionVerdict(BaseModel):
    items: list[VisionItem]


def load_prompt(version: str | None = None) -> str:
    version = version or settings.prototype_vision_prompt
    known = sorted(p.stem for p in PROMPT_DIR.glob("prototype_vision_v*.md"))
    if version not in known:  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {known}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- the question for one picture (pure functions, no browser, no model) -------------------------

def in_state(component: dict, state: dict) -> bool:
    """Is the component on screen in this state? An empty `shown_in` means every state (Session 29, ADR 0043).

    The model is only asked about components that belong in the picture. A component the design lists for another state
    (an error banner, in the empty state) is not expected here, so its absence is not a flag. That the builder really leaves it out
    is the state check's job (app/state_check.py): code can answer that for sure and the model can't.
    """
    shown_in = [n.strip().lower() for n in component.get("shown_in") or []]  # a design saved before Session 29 has no such key
    return not shown_in or state["name"].strip().lower() in shown_in


def expected_items(screen: dict, state: dict) -> list[tuple[str, str]]:
    """What the model must answer for this picture: (kind, name) for each component listed for this state, then the state."""
    return [("component", c["name"]) for c in screen["components"] if in_state(c, state)] + [("state", state["name"])]


def build_question(screen: dict, state: dict, pictures: int = 1) -> str:
    """The screen's spec and the state, as text. Escaped, because the words came from uploads, through earlier stages."""
    here = [c for c in screen["components"] if in_state(c, state)]
    spec = {"id": screen["id"], "name": screen["name"], "purpose": screen["purpose"],
            "components": [{"type": c["type"], "name": c["name"], "shows": c["shows"], "actions": c["actions"]} for c in here]}
    left_out = len(screen["components"]) - len(here)
    return (f"<screen>\n{escape(json.dumps(spec, indent=1, ensure_ascii=False), quote=False)}\n</screen>\n\n"
            + (f"The design lists {left_out} more component(s) for this screen, but only in other states, so they are not on this list: do not look for them.\n\n" if left_out else "")
            + f"<state name=\"{escape(state['name'])}\">\n{escape(state['description'], quote=False)}\n</state>\n\n"
            + ("The screenshot is above. " if pictures == 1 else f"The {pictures} pictures are above: all the same screen in the same state, the first as it opens and the others after one click. ")
            + "Answer for every listed component and for the state.")


def flags_for(screen: dict, state: dict, verdict: VisionVerdict | None, error: str | None = None) -> list[dict]:
    """Every item that is NOT visibly there, plus any item the model never answered (counted, never silently passed)."""
    if verdict is None:
        return [{"kind": "call", "name": "(whole picture)", "reason": f"The model returned no valid answer: {error}", "explained_by_state": False}]
    answered = {(i.kind, i.name): i for i in verdict.items}
    out = []
    for kind, name in expected_items(screen, state):
        item = answered.get((kind, name))
        if item is None:
            out.append({"kind": kind, "name": name, "reason": "The model gave no answer for this item.", "explained_by_state": False})
        elif not item.visible:
            out.append({"kind": kind, "name": name, "reason": item.reason, "explained_by_state": item.explained_by_state})
    return out


def summarize(pictures: list[dict]) -> dict:
    flags = [f for p in pictures for f in p["flags"]]
    return {
        "screens": len({p["screen"] for p in pictures}), "pictures": len(pictures),
        "items_checked": sum(p["items_checked"] for p in pictures), "flags": len(flags),
        "flags_explained_by_state": sum(f["explained_by_state"] for f in flags), "flags_unexplained": sum(not f["explained_by_state"] for f in flags),
        "pictures_with_flags": sum(bool(p["flags"]) for p in pictures),
    }


# ---- the browser and the model ---------------------------------------------------------------

MAX_CLICKS = 40  # buttons tried on one screen in one state, looking for the one that opens a dialog
MAX_VARIANTS = 4  # extra pictures for one screen in one state (tabs and dialogs), so one call stays small
SHELL_BUTTONS = {"messages"}  # the app shell's own drawer is on every screen. It is not part of any screen's design

# Every visible line of text on the page. A dialog is whatever new text a click brings, drawn as a fixed overlay or as a plain box in the page.
_LINES_JS = "() => document.body.innerText.split('\\n').map(l => l.trim()).filter(Boolean)"


def snap(page, path: Path) -> None:
    page.evaluate("document.activeElement && document.activeElement.blur()")  # a clicked button keeps a focus ring, which would make "the same picture" differ
    page.mouse.move(0, 0)
    page.wait_for_timeout(60)
    height = min(page.evaluate("document.documentElement.scrollHeight"), MAX_SHOT_HEIGHT)
    page.screenshot(path=str(path), type="jpeg", quality=70, full_page=True, clip={"x": 0, "y": 0, "width": 1280, "height": height})


def tab_labels(screen: dict) -> list[str]:
    """The tab names a screen's tabs component lists, in order."""
    return [label for c in screen["components"] if c["type"] == "tabs" for label in c["shows"]]


def has_modal(screen: dict) -> bool:
    return any(c["type"] == "modal" for c in screen["components"])


def extra_pictures(page, base: str, screen: dict, state: dict, path_stem: Path) -> list[dict]:
    """Pictures of what a person sees after one more click: each tab visited, and each dialog opened through the button that opens it.

    A tab or a modal is on a screen in the design but not on the picture the screen opens with, so judging only that
    first picture flags them as missing (the Session 28 vision flags, groups 2 and 3). Tabs come from the screen's tabs
    component. Dialogs are found by clicking every button on a screen that lists a modal, resetting the page after each,
    and keeping a picture when the click did not change the address and new text is now on screen. A dialog can be a
    fixed overlay or a plain box in the page, so the test is "new text", not "overlay".
    """
    address = pbrowser.screen_address(base, screen["id"], state["name"])
    first = path_stem.with_name(path_stem.name + "__0.jpg")
    snap(page, first)
    base_bytes = first.read_bytes()
    out: list[dict] = []

    def fresh() -> None:
        pbrowser.open_fresh(page, address)
        page.wait_for_timeout(SETTLE_MS)

    for label in tab_labels(screen):
        fresh()
        spot = page.get_by_role("tab", name=label, exact=True)
        spot = spot if spot.count() else page.get_by_text(label, exact=True)
        if not spot.count():
            continue
        try:
            spot.first.click(timeout=1500)
        except Exception:  # not clickable: nothing to show for it
            continue
        page.wait_for_timeout(200)
        path = path_stem.with_name(f"{path_stem.name}__{len(out) + 1}.jpg")
        snap(page, path)
        if path.read_bytes() == base_bytes:  # the tab that was already showing
            path.unlink()
            continue
        out.append({"caption": f"after clicking the tab \"{label}\"", "path": path})
    if has_modal(screen) and len(out) < MAX_VARIANTS:
        fresh()
        lines_before = set(page.evaluate(_LINES_JS))
        tabs = {label.lower() for label in tab_labels(screen)}
        clickable = page.locator("button:visible, [role=button]:visible, [role=tab]:visible, a:visible")
        total = min(clickable.count(), MAX_CLICKS)
        seen: set[frozenset] = set()
        for i in range(total):
            if len(out) >= MAX_VARIANTS:
                break
            fresh()
            spot = page.locator("button:visible, [role=button]:visible, [role=tab]:visible, a:visible").nth(i)
            label = (spot.inner_text() or spot.get_attribute("aria-label") or "").strip().replace("\n", " ")[:60]
            if label.lower() in SHELL_BUTTONS | tabs:  # a tab shows its own content, not a dialog
                continue
            address_before = page.evaluate("location.hash")
            try:
                spot.click(timeout=1000)
            except Exception:
                continue
            page.wait_for_timeout(200)
            if page.evaluate("location.hash") != address_before:  # a flow step or the state switcher: it went somewhere, it opened nothing
                continue
            new_lines = frozenset(set(page.evaluate(_LINES_JS)) - lines_before)
            if new_lines and new_lines not in seen:
                seen.add(new_lines)
                path = path_stem.with_name(f"{path_stem.name}__{len(out) + 1}.jpg")
                snap(page, path)
                out.append({"caption": f"after clicking \"{label}\" (a dialog opened)", "path": path})
    return [{"caption": "the screen as it opens", "path": first}, *out]


def take_pictures(browser, folder: Path, shots_dir: Path) -> tuple[dict, list[dict]]:
    """Pictures of every screen in every state: the screen as it opens, plus one per tab and per dialog it can show."""
    design = pbrowser.load_design(folder)
    shots_dir.mkdir(parents=True, exist_ok=True)
    pictures = []
    with pbrowser.serve(folder / "dist") as base:
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        try:
            for screen in design["screens"]:
                for state in screen["states"]:
                    pbrowser.open_fresh(page, pbrowser.screen_address(base, screen["id"], state["name"]))
                    page.wait_for_timeout(SETTLE_MS)
                    landed = pbrowser.current_route(page)
                    stem = shots_dir / f"{screen['id']}_{state['name'].replace(' ', '-')}"
                    shots = extra_pictures(page, base, screen, state, stem)
                    pictures.append({"screen": screen["id"], "state": state["name"], "shots": shots, "path": shots[0]["path"], "landed": landed})
        finally:
            page.close()
    return design, pictures


def ask_model(system: str, screen: dict, state: dict, shots) -> tuple[VisionVerdict | None, str | None]:
    """`shots` is a picture path, or a list of (caption, path) for the screen as it opens and what a click shows."""
    if isinstance(shots, Path):
        shots = [("the screen as it opens", shots)]
    content: list[dict] = []
    for n, (caption, path) in enumerate(shots, start=1):
        content.append({"type": "text", "text": f"Picture {n}: {caption}."})
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.standard_b64encode(path.read_bytes()).decode()}})
    content.append({"type": "text", "text": build_question(screen, state, len(shots))})
    try:
        return llm.call_structured(settings.model_main, system, content, VisionVerdict), None
    except llm.StructuredOutputError as exc:
        return None, str(exc)[:300]


def run_folder(browser, folder: Path, stem: Path, workers: int) -> dict:
    shots_dir = stem.with_name(stem.name + "_screens") / folder.parent.name
    design, pictures = take_pictures(browser, folder, shots_dir)
    screens = {s["id"]: s for s in design["screens"]}
    system = load_prompt()

    def check(picture: dict) -> dict:
        screen = screens[picture["screen"]]
        state = next(s for s in screen["states"] if s["name"] == picture["state"])
        verdict, error = ask_model(system, screen, state, [(s["caption"], s["path"]) for s in picture["shots"]])
        return {"screen": screen["id"], "screen_name": screen["name"], "state": state["name"], "state_description": state["description"],
                "items_checked": len(expected_items(screen, state)), "flags": flags_for(screen, state, verdict, error),
                "extra_pictures": [s["caption"] for s in picture["shots"][1:]],
                "picture": str(picture["path"].relative_to(ROOT)), "pictures": [str(s["path"].relative_to(ROOT)) for s in picture["shots"]]}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(check, pictures))
    for r, p in zip(results, pictures):
        if not r["flags"]:
            for shot in p["shots"]:
                shot["path"].unlink()  # only the pictures you need to review are kept
            r["picture"], r["pictures"] = "", []
    run = {"folder": str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder), "summary": summarize(results), "pictures": results}
    save_for_the_tab(folder, run)
    return run


def save_for_the_tab(folder: Path, run: dict) -> None:
    """The flags go in the build's folder as `vision.json`, which the Prototype tab shows. They are advice, never part of the gate (ADR 0042)."""
    flags = [{"screen": p["screen"], "screen_name": p["screen_name"], "state": p["state"], **f} for p in run["pictures"] for f in p["flags"]]
    flags.sort(key=lambda f: f["explained_by_state"])  # unexplained first
    saved = {"prompt": settings.prototype_vision_prompt, "model": settings.model_main, "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "summary": run["summary"], "flags": flags}
    (folder / "vision.json").write_text(json.dumps(saved, indent=1), encoding="utf-8")


# ---- the report ------------------------------------------------------------------------------

def render(result: dict) -> str:
    lines = [f"# Vision check: {result['dataset']}, {result['prompt']}, {result['model']}", "",
             "Playwright took a screenshot of every screen in every state. The main model saw each one with the screen's spec and said whether "
             "each listed component and the state are visibly there.", "",
             "| Prototype | Screens | Pictures | Items checked | Flags | Explained by the state | Unexplained |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for run in result["runs"]:
        s = run["summary"]
        lines.append(f"| {run['folder']} | {s['screens']} | {s['pictures']} | {s['items_checked']} | {s['flags']} | {s['flags_explained_by_state']} | {s['flags_unexplained']} |")
    u = result["usage"]
    lines += ["", f"{u['api_calls']} model calls, ${u['cost_usd']:.2f}.", ""]
    return "\n".join(lines)


def render_flagged(result: dict) -> str:
    """Only what the model could not see, with its reason. Unexplained flags first. Nothing that passed."""
    lines = [f"# Flagged items: vision check {result['dataset']}", "",
             "Only items the model could NOT see are listed. Write your ruling after each: **right** (really missing from the screen) "
             "or **wrong** (it is there, or the design doesn't ask for it in this state). The picture is saved next to each flag.", ""]
    items = 0
    for run in result["runs"]:
        flags = [(p, f) for p in run["pictures"] for f in p["flags"]]
        for p, f in sorted(flags, key=lambda pf: pf[1]["explained_by_state"]):
            items += 1
            note = " (the state's description explains it)" if f["explained_by_state"] else ""
            lines += [f"## {run['folder']}: {p['screen']} {p['screen_name']}, state `{p['state']}`: {f['kind']} `{f['name']}` not seen{note}", "",
                      f"- Model's reason: {f['reason']}", f"- State, as designed: {p['state_description']}",
                      f"- Pictures: " + ", ".join(f"`{x}`" for x in (p.get("pictures") or [p["picture"]])), "", "Ruling: ", ""]
    if not items:
        lines.append("Nothing was flagged.")
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="Screenshot every screen in every state and ask the model what is visibly there.")
    p.add_argument("--dataset", default="design_v1")
    p.add_argument("--folder", action="append", type=Path, help="a prototype folder (prototypes/<project>/design-vN). Repeat for more than one.")
    p.add_argument("--workers", type=int, default=4, help="model calls at once")
    args = p.parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This eval calls the real model.")
    folders = [f.resolve() for f in args.folder] if args.folder else sorted(PROTOTYPES_DIR.glob(f"eval-{args.dataset}-run*/design-v*"))
    if not folders:
        sys.exit("No built prototype found. Run evals/run_prototype_evals.py first, or pass --folder.")

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    stem = RESULTS_DIR / f"{timestamp}_vision_{args.dataset}"
    RESULTS_DIR.mkdir(exist_ok=True)
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    runs = []
    with pbrowser.browser() as browser:
        for folder in folders:
            run = run_folder(browser, folder, stem, args.workers)
            runs.append(run)
            s = run["summary"]
            print(f"{run['folder']}: {s['pictures']} pictures, {s['items_checked']} items, {s['flags']} flags ({s['flags_unexplained']} unexplained)")
    result = {"dataset": args.dataset, "prompt": settings.prototype_vision_prompt, "model": settings.model_main, "timestamp": timestamp,
              "usage": usage_and_cost(read_trace_since(offset)), "runs": runs}
    stem.with_name(stem.name + ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    stem.with_name(stem.name + ".md").write_text(render(result), encoding="utf-8")
    stem.with_name(stem.name + "_flagged.md").write_text(render_flagged(result), encoding="utf-8")
    print(render(result))
    print(f"Saved to {stem}.json, .md and _flagged.md")


if __name__ == "__main__":
    main()
