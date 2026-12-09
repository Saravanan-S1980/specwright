"""Live repair test: does the repair loop fix a real broken build with a real resumed agent? Session 28, ADR 0042.

Run from the repo root (needs SPECWRIGHT_API_KEY, npm and a browser; about $1 to $2):
  python evals/run_repair_probe.py [--dataset design_v1]

The prototype evals so far built clean on the first try, so the loop's repair path had only been tested against a scripted
harness. This is the same build with failures planted in it, the way Session 27's builds failed:

  1. The real builder agent builds the prototype, as in the eval.
  2. The moment it stops (and before our checks run), THIS SCRIPT breaks the build:
       - a modal that is open on load on one screen, covering that screen's buttons (dead links, the Session 27 failure), and
       - two criteria removed from their `data-ac` tags (untagged criteria, the other Session 27 failure).
  3. The loop runs as it would in the product: checks and click-through, then the same agent is resumed with the failures.

The agent has no idea its code was changed. That is the point: it has to read the failure message, find the cause and fix it.
Nothing in the product code knows about this script: it wraps the harness's `query` function, which is what tests replace too.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_archive  # noqa: E402
import run_prototype_evals as ev  # noqa: E402
from app import prototype_browser as pbrowser  # noqa: E402
from app.agents import prototype_builder as pb  # noqa: E402
from app.config import settings  # noqa: E402
from app.prototypes import prototype_dir  # noqa: E402

# A dialog that opens as soon as its screen does, with a button that closes it. A person would click OK. The click-through doesn't.
MODAL_ON_LOAD = """
// PLANTED by evals/run_repair_probe.py: a modal that is open on load on one screen.
function plantedModal() {
  document.getElementById("planted-modal")?.remove();
  if (!location.hash.startsWith("#/%(screen)s")) return;
  const box = document.createElement("div");
  box.id = "planted-modal";
  box.className = "fixed inset-0 z-50 flex items-center justify-center bg-black/40";
  box.innerHTML = '<div class="rounded bg-white p-6 shadow"><p class="mb-3">Welcome back. Tap OK to continue.</p><button id="planted-ok" class="rounded border px-3 py-1">OK</button></div>';
  document.body.appendChild(box);
  document.getElementById("planted-ok")?.addEventListener("click", () => box.remove());
}
window.addEventListener("hashchange", plantedModal);
setTimeout(plantedModal, 0);
"""


WANTED_STEPS = 6  # Session 27's real modal covered six steps on SC-4


def modal_screen(design: dict) -> tuple[str, int]:
    """The screen whose flow-step count is closest to six, and that count: a modal there covers a handful of real steps, as the real one did."""
    counts: dict[str, int] = {}
    for flow in design["flows"]:
        for step in flow["steps"] + [s for b in flow.get("branches", []) for s in b["steps"]]:
            counts[step["screen"]] = counts.get(step["screen"], 0) + 1
    screen = min(sorted(counts), key=lambda k: abs(counts[k] - WANTED_STEPS))
    return screen, counts[screen]


def plant_modal(out_dir: Path, screen: str) -> None:
    main = out_dir / "src" / "main.tsx"
    if not main.is_file():
        raise FileNotFoundError("The agent wrote no src/main.tsx, so there is nowhere to plant the modal. Run the probe again.")
    main.write_text(main.read_text(encoding="utf-8") + MODAL_ON_LOAD % {"screen": screen}, encoding="utf-8")


_AC = re.compile(r'(data-ac\s*=\s*")([^"]*)(")')


def remove_two_criteria(out_dir: Path, need: list[str]) -> list[str]:
    """Take two criteria out of the only `data-ac` tag that carries them. Returns their IDs. Raises if fewer than two are in exactly one tag."""
    sources = {p: p.read_text(encoding="utf-8") for p in (out_dir / "src").rglob("*.tsx")}
    holders: dict[str, list[Path]] = {c: [] for c in need}
    for path, text in sources.items():
        for m in _AC.finditer(text):
            for token in m.group(2).split():
                if token in holders:
                    holders[token].append(path)
    once = [c for c in need if len(holders[c]) == 1]
    if len(once) < 2:
        raise RuntimeError(f"Only {len(once)} criteria sit in exactly one data-ac tag, so there are not two to remove cleanly.")
    chosen = once[:2]
    for path in {holders[c][0] for c in chosen}:
        text = sources[path]
        text = _AC.sub(lambda m: m.group(1) + " ".join(t for t in m.group(2).split() if t not in chosen) + m.group(3), text)
        path.write_text(text, encoding="utf-8")
    return chosen


def plant_failures(out_dir: Path, spec) -> dict:
    """Break the build the agent just wrote. Returns what was planted, for the report."""
    design = pbrowser.load_design(out_dir)
    screen, steps = modal_screen(design)
    plant_modal(out_dir, screen)
    removed = remove_two_criteria(out_dir, pb.required_ids(spec)["criterion_ids"])
    return {"modal_screen": screen, "steps_on_that_screen": steps, "criteria_removed": removed}


def sabotaging(real_query, out_dir: Path, spec, planted: dict):
    """The harness's `query`, except that after the FIRST call ends (the real build) the folder is broken."""
    calls = {"n": 0}

    async def run(*, prompt, options):
        calls["n"] += 1
        async for message in real_query(prompt=prompt, options=options):
            yield message
        if calls["n"] == 1:
            planted.update(plant_failures(out_dir, spec))

    return run


def render(result: dict) -> str:
    sc, pl = result["score"], result["planted"]
    lines = [f"# Live repair test: {result['dataset']}, {result['prompt']}, {result['model']}", "",
             f"A real agent built the prototype. Then the script broke it: a modal open on load on {pl['modal_screen']} ({pl['steps_on_that_screen']} flow steps "
             f"on that screen) and the criteria {', '.join(pl['criteria_removed'])} removed from their `data-ac` tags. The loop then ran as in the product.", "",
             "| Round | Failures | Code checks | Dead links | Flows completed | Turns | Cost | Result |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in sc["rounds"]:
        fails = r["failures"] if r["failures_before"] is None else f"{r['failures_before']} to {r['failures']}"
        label = "first build (after the planting)" if r["round"] == 0 else ("kept" if r["kept"] else "undone")
        lines.append(f"| {r['round']} | {fails} | {r['checks_passed']}/{r['checks_total']} | {r['dead_links'] if r['click_through_ran'] else 'not run'} | "
                     f"{r['flows_completed']}/{r['flows_total']} | {r['turns']} | ${r['cost_usd']:.2f} | {label} |")
    lines += ["", f"Final status: **{sc['status']}**, {sc['failures_left']} failures left, {sc['turns']} turns, ${sc['cost_usd']:.2f} (cap ${result['max_cost_usd']:.2f}, {result['max_turns']} turns).", ""]
    for r in result["report"]["rounds"][1:]:
        lines.append(f"- Round {r['round']}: {r['reason']}")
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="Break a fresh real build on purpose and watch the repair loop fix it.")
    p.add_argument("--dataset", default=ev.DEFAULT_DATASET)
    args = p.parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This test calls the real model.")
    try:
        with pbrowser.browser():
            pass
    except Exception as exc:
        sys.exit(f"No browser for the click-through ({str(exc).splitlines()[0][:150]}). Install one (playwright install chromium) or set SPECWRIGHT_CHROMIUM.")
    spec, scope = ev.load_accepted_design(args.dataset)
    out_dir = prototype_dir(f"probe-{args.dataset}", 1)
    planted: dict = {}
    from claude_agent_sdk import query  # the real harness

    report = pb.build_prototype(spec, scope, out_dir, project_id=f"probe-{args.dataset}", design_version=1, run_agent=sabotaging(query, out_dir, spec, planted))
    score = ev.score_run(report.model_dump(mode="json"), ev.count_lines(out_dir))
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    stem = ev.RESULTS_DIR / f"{stamp}_repair_probe_{args.dataset}_{settings.prototype_prompt}_{settings.model_main}"
    saved = build_archive.pack(out_dir, ev.with_ext(stem, "_build.tar.gz")) if (out_dir / "dist" / "index.html").is_file() else None
    result = {"dataset": args.dataset, "prompt": settings.prototype_prompt, "model": settings.model_main, "max_turns": settings.prototype_max_turns,
              "max_cost_usd": settings.prototype_max_cost_usd, "timestamp": stamp, "planted": planted, "score": score, "report": report.model_dump(mode="json"),
              "archive": str(saved.relative_to(ROOT)) if saved else None}
    ev.RESULTS_DIR.mkdir(exist_ok=True)
    ev.with_ext(stem, ".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    ev.with_ext(stem, ".md").write_text(render(result), encoding="utf-8")
    print(render(result))
    print(f"Saved to {stem}.json and .md")


if __name__ == "__main__":
    main()
