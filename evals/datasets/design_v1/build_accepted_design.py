"""Build design_v1's accepted_design.json: the fixed design the prototype eval builds from.

Run from the repo root:  python evals/datasets/design_v1/build_accepted_design.py
Session 29 added two options, so a later design run can be turned into a dataset of its own without a copy of this script:
  python evals/datasets/design_v1/build_accepted_design.py --source evals/results/<design run>.json --out evals/datasets/design_v2/accepted_design.json

The prototype builder starts from an ACCEPTED design (ADR 0039). This is the design that run 1 of the 2026-12-07 02:00
design eval (design_v3, one run) wrote and fixed: all eight code checks pass and the design critic flagged nothing.
It is copied from the saved run, so a change in the design stage can't move the prototype numbers, the same way
`prd.json` fixes the PRD. The PRD scope next to it is the one that design was written from (`prd.json`).

`accepted_design.json` holds the spec, the critic's report without its step-by-step trajectories, and the scope. The
eval saves it in a throwaway database and accepts it through `DesignStore.accept`, so the same gate a PM meets decides.
Nothing here calls a model.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.agents.design_critic import DesignReport  # noqa: E402
from app.stages.design import DesignSpec, run_code_checks  # noqa: E402

SOURCE_RUN = HERE.parents[1] / "results" / "2026-12-07T02-00-01Z_design_v1_design_v3_claude-sonnet-5-5.json"
OUT = HERE / "accepted_design.json"


def build(source: Path = SOURCE_RUN) -> dict:
    run = json.loads(source.read_text(encoding="utf-8"))["runs"][0]
    spec = DesignSpec.model_validate(run["spec"])
    review = DesignReport.model_validate(run["review"])
    failed = [c.name for c in run_code_checks(spec) if not c.passed]
    if failed or review.flagged or review.unreviewed:
        sys.exit(f"The source run isn't an acceptable design: failed checks {failed}, flags {len(review.flagged)}, unreviewed {len(review.unreviewed)}")
    prd = json.loads((HERE / "prd.json").read_text(encoding="utf-8"))["prd"]
    return {"source_run": source.name, "source_run_number": 1, "prd_version": 1,
            "scope": prd["scope"], "spec": spec.model_dump(mode="json"), "review": review.model_dump(mode="json")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE_RUN, help="a design eval result (.json). Its first run is taken.")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(build(args.source), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.out.resolve().relative_to(ROOT)}")
