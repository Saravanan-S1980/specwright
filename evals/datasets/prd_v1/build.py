"""Build prd_v1's accepted_features.json: a fixed set of accepted features for the PRD eval.

Run from the repo root:  python evals/datasets/prd_v1/build.py

The features are five of the 13 that `define_v2` wrote on the real problems from the v4 synthesis run
(`define_v1/problems.json`), copied from one saved run and marked `accepted`, as a PM would after review.
They are fixed on purpose: the PRD eval then measures the PRD stage, and a change in the define stage
can't move its numbers. Nothing here calls a model.

Why these five: FT-1 (profiles, 18 cited items) and FT-4 (reminders, 13) have the most evidence, FT-5 (waitlist)
comes from an idea file as well as tickets, FT-8 (duplicate charges) has few items and a number in them,
and FT-13 (insurance pre-fill) rests on a single SOP item. Each story set holds one labelled assumption,
so every PRD has open questions to carry over. The evidence is the 350 items of clinic_mixed_v1.1.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_RUN = (HERE.parents[1] / "results" / "2026-12-02T02-13-28Z_define_v1_define_v2_claude-sonnet-5-5.json")
FEATURES = ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"]


def build() -> dict:
    features = {f["id"]: f for f in json.loads(SOURCE_RUN.read_text(encoding="utf-8"))["features_full"]}
    out = []
    for fid in FEATURES:
        f = dict(features[fid])
        f["status"], f["reject_reason"], f["stale"], f["stale_reason"] = "accepted", None, False, None
        f["review"] = {**f["review"], "steps": []}  # the critic's trajectory isn't needed, and it is long
        out.append(f)
    return {"source_run": SOURCE_RUN.name, "evidence_dataset": "clinic_mixed_v1.1", "features": out}


if __name__ == "__main__":
    (HERE / "accepted_features.json").write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote accepted_features.json")
