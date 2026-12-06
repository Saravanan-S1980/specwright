"""Build design_v1's prd.json: a fixed PRD for the design eval.

Run from the repo root:  python evals/datasets/design_v1/build.py

The design stage starts from an accepted PRD. This one is the PRD that run 1 of the last PRD eval wrote and
fixed (94 of 94 sentences supported after two rounds), for the five features of `prd_v1/accepted_features.json`
(FT-1, FT-4, FT-5, FT-8, FT-13). It is copied from the saved run, so a change in the PRD stage can't move the
design numbers. The design stage reads its scope (20 stories, 39 acceptance criteria), target users and
non-goals. Nothing here calls a model.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_RUN = HERE.parents[1] / "results" / "2026-12-06T14-29-56Z_prd_v1_prd_v1_claude-sonnet-5-5.json"


def build() -> dict:
    run = json.loads(SOURCE_RUN.read_text(encoding="utf-8"))["runs"][0]
    return {"source_run": SOURCE_RUN.name, "source_run_number": 1, "prd": run["prd"]}


if __name__ == "__main__":
    (HERE / "prd.json").write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote prd.json")
