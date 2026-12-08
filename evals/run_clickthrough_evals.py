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
sys.path.insert(0, str(ROOT / "backend"))

from app import clickthrough  # noqa: E402
from app import prototype_browser as pbrowser  # noqa: E402
from app.clickthrough import score, walks, why_not_clickable  # noqa: E402,F401  (the tests and this script use them from here)

RESULTS_DIR = ROOT / "evals" / "results"
PROTOTYPES_DIR = ROOT / "prototypes"


def run_folder(browser, folder: Path) -> dict:
    """The click-through of one built prototype, with the folder's name for the report. `folder` is `prototypes/<project>/design-vN`."""
    run = clickthrough.run_folder(browser, folder)
    return {"folder": str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder), **run}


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
