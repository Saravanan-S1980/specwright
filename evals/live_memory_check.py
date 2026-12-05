"""Live check of project memory (Session 22, Part B, ADR 0029): reject a feature, regenerate, does it come back?

Run from the repo root:
  python evals/live_memory_check.py [--problem 7] [--reason "..."]
It uses the real models (Opus critics, Sonnet writer) and the real search index, so it needs SPECWRIGHT_API_KEY
and VOYAGE_API_KEY and costs about a dollar. It writes into a temporary database, never the product's.

What it does, in the order a PM would:
 1. Define one problem from the 13 real problems in evals/datasets/define_v1. A draft feature appears.
 2. Reject that feature with a one-line reason (the PM's decision).
 3. Regenerate: a new synthesize run finds the same problem again (list 2), and define runs on it.
    This is the real way a rejected feature can come back, because define skips a feature that was
    reviewed under the same ID, but a new list makes a new ID.
 4. Control: define the same problem again with the memory switched off, to show what it would have done.

It passes if step 3 saves no feature and says why. It is one run on one problem, so it shows the design
works once. It doesn't measure how often.
"""

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

from app import llm  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Database  # noqa: E402
from app.decisions import DecisionLog  # noqa: E402
from app.features import FeaturePatch, FeatureStore, define_and_save  # noqa: E402
from app.schemas import ProblemList  # noqa: E402
from app.stages.define import define_for_project  # noqa: E402
from app.store import ProblemStore  # noqa: E402
from run_critic_evals import load_evidence_and_search  # noqa: E402
from run_evals import read_trace_since, usage_and_cost  # noqa: E402

DATASETS_DIR = ROOT / "evals" / "datasets"
RESULTS_DIR = ROOT / "evals" / "results"
PROJECT = "memory-check"
DEFAULT_REASON = "We won't build this ourselves: the vendor's app redesign ships it next quarter."


def main() -> None:
    p = argparse.ArgumentParser(description="Reject a feature, regenerate, check it stays rejected.")
    p.add_argument("--problem", type=int, default=7, help="which of the 13 problems (default 7: app text too small)")
    p.add_argument("--reason", default=DEFAULT_REASON)
    args = p.parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY and VOYAGE_API_KEY first. This check calls the real models and the real search.")

    problems_list = ProblemList.model_validate_json((DATASETS_DIR / "define_v1" / "problems.json").read_text(encoding="utf-8")).problems
    pid = f"PR-{args.problem}"
    db = Database(f"sqlite:///{tempfile.mkdtemp(prefix='specwright_memory_')}/memory.db")
    problems, features, log = ProblemStore(db), FeatureStore(db), DecisionLog(db)
    evidence, search = load_evidence_and_search("clinic_mixed_v1.1")
    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    out: list[str] = []

    def say(line: str = "") -> None:
        print(line)
        out.append(line)

    # 1. define
    problems.replace(PROJECT, problems_list)
    first = define_and_save(problems, features, PROJECT, [pid], evidence, search)
    if not first.features:
        sys.exit(f"Step 1 produced no feature for {pid}: {[s.reason for s in first.skipped]}. Try another --problem.")
    feature = first.features[0]
    say(f"1. Defined {pid}: {feature.id} {feature.title!r} ({len(feature.user_stories)} stories)")

    # 2. reject
    features.edit(PROJECT, feature.id, FeaturePatch(status="rejected", reason=args.reason, changed_by="live-check"))
    past = log.past(PROJECT)
    say(f"2. Rejected {feature.id}. Reason: {args.reason}")
    say(f"   The log now holds: {past.items[0].id}: {past.items[0].text}")

    # 3. regenerate and define again, with the memory on (what the product does)
    problems.replace(PROJECT, problems_list)  # a new synthesize run: list 2, the same problems
    again = define_and_save(problems, features, PROJECT, [pid], evidence, search)
    saved = [f.id for f in features.list_features(PROJECT)]
    say(f"3. Regenerated (list {problems.version(PROJECT)}) and defined {pid} again, memory on.")
    say(f"   Features saved by this step: {[f.id for f in again.features] or 'none'}. Skipped: {[(s.problem_id, s.reason) for s in again.skipped] or 'none'}")
    say(f"   All features in the project now: {saved}")
    kept = [f for f in again.features if f.respected_decisions]
    for f in kept:
        say(f"   {f.id} says it respected: {[(d.decision_id, d.how) for d in f.respected_decisions]}")
    came_back = bool(again.features) and not any(f.respected_decisions for f in again.features)

    # 4. control: the same call with no memory
    control = define_for_project(problems, PROJECT, [pid], evidence, search, decisions=None)
    say(f"4. Control, memory off: features written: {[(f.id, f.title) for f in control.features] or 'none'}")

    usage = usage_and_cost(read_trace_since(offset))
    passed = not again.features and any("bring back" in s.reason or "rejected" in s.reason for s in again.skipped)
    say("")
    say(f"Result: {'PASS, the rejected feature did not come back' if passed else 'FAIL or unclear, read steps 3 and 4'}. "
        f"Cost ${usage['cost_usd']:.2f}, {usage['api_calls']} model calls.")
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = RESULTS_DIR / f"{stamp}_live_memory_check.md"
    path.write_text(f"# Live memory check: reject {pid}, regenerate\n\n- Define prompt `{settings.define_prompt}`, writer {settings.model_main}\n\n"
                    + "\n".join(f"{l}" for l in out) + "\n", encoding="utf-8")
    (RESULTS_DIR / f"{stamp}_live_memory_check.json").write_text(json.dumps({
        "problem": pid, "reason": args.reason, "passed": passed, "came_back_without_respect": came_back,
        "saved_by_regeneration": [f.id for f in again.features], "skipped": [s.model_dump() for s in again.skipped],
        "control_features": [f.title for f in control.features], "usage": usage}, indent=2), encoding="utf-8")
    print(f"Saved to {path}")


if __name__ == "__main__":
    main()
