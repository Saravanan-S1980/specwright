"""Build define_v1's problems.json: the 13 real problems from the v4 synthesis run.

Run from the repo root:  python evals/datasets/define_v1/build.py

These are the same 13 problems the critic eval starts from (before it injects
faults), so the define eval runs on real synthesis output. Nothing here calls a model.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_RUN = (HERE.parents[1] / "results"
              / "2026-11-29T15-26-15Z_clinic_mixed_v1.1_synthesize_v4_claude-sonnet-5-5_run1.json")


def build() -> dict:
    base = json.loads(SOURCE_RUN.read_text(encoding="utf-8"))["problems"]
    return {"problems": base}


if __name__ == "__main__":
    (HERE / "problems.json").write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote problems.json")
