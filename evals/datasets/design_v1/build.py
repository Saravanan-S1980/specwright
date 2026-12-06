"""Build design_v1's prd.json: a fixed PRD for the design eval, with the owner's surface rulings saved on its features.

Run from the repo root:  python evals/datasets/design_v1/build.py

The design stage starts from an accepted PRD. This one is the PRD that run 1 of the last PRD eval wrote and
fixed (94 of 94 sentences supported after two rounds), for the five features of `prd_v1/accepted_features.json`
(FT-1, FT-4, FT-5, FT-8, FT-13). It is copied from the saved run, so a change in the PRD stage can't move the
design numbers. The design stage reads its scope (20 stories, 39 acceptance criteria), target users and
non-goals.

Surfaces (ADR 0032). The owner ruled on six criteria (`surface_rulings.json`). They are saved the way a person
would save them: the accepted features go into a throwaway database, `FeatureStore.set_surfaces` edits them as "owner"
(one history row per feature), and the PRD scope below takes its criteria from the edited features. That models a PRD
written after the edit. The compact edit log goes to `surface_edits.json`. The other 31 criteria have no surface,
so the design stage classifies them. Nothing here calls a model.
"""

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.db import Database, FeatureRow  # noqa: E402
from app.features import FeatureStore  # noqa: E402
from app.schemas import FeatureStatus  # noqa: E402

SOURCE_RUN = HERE.parents[1] / "results" / "2026-12-06T14-29-56Z_prd_v1_prd_v1_claude-sonnet-5-5.json"
FEATURES = HERE.parent / "prd_v1" / "accepted_features.json"
RULINGS = HERE / "surface_rulings.json"
PROJECT = "design_v1"


def save_rulings() -> tuple[dict[str, dict], list[dict]]:
    """Save the rulings on the accepted features. Returns (the edited features by ID, the compact edit log)."""
    rulings = json.loads(RULINGS.read_text(encoding="utf-8"))
    store = FeatureStore(Database(f"sqlite:///{tempfile.mkdtemp(prefix='specwright_design_build_')}/build.db"))
    with store.db.begin() as s:
        for f in json.loads(FEATURES.read_text(encoding="utf-8"))["features"]:
            fid = f["id"]
            s.add(FeatureRow(project_id=PROJECT, id=fid, list_version=1, status=FeatureStatus.accepted.value, data=f))
    store.set_surfaces(PROJECT, rulings["surfaces"], changed_by=rulings["ruled_by"])
    edited = {f.id: f.model_dump(mode="json") for f in store.list_features(PROJECT)}
    log = []
    for fid in edited:
        for h in store.history(PROJECT, fid):
            changes = {f"{fid}.AC{n}": {"from": a.get("surface"), "to": b.get("surface")}
                       for n, (a, b) in enumerate(zip(h.old_value, h.new_value), start=1) if a.get("surface") != b.get("surface")}
            log.append({"feature": fid, "field": h.field, "changed_by": h.changed_by, "ruled_on": rulings["ruled_on"], "criteria": changes})
    return edited, log


def build() -> dict:
    run = json.loads(SOURCE_RUN.read_text(encoding="utf-8"))["runs"][0]
    prd = run["prd"]
    edited, _ = save_rulings()
    for item in prd["scope"]:  # the scope is a copy of the accepted features, so it takes their criteria
        item["acceptance_criteria"] = edited[item["feature_id"]]["acceptance_criteria"]
    return {"source_run": SOURCE_RUN.name, "source_run_number": 1, "surface_rulings": RULINGS.name, "prd": prd}


if __name__ == "__main__":
    (HERE / "prd.json").write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "surface_edits.json").write_text(json.dumps(save_rulings()[1], indent=2) + "\n", encoding="utf-8")
    print("wrote prd.json and surface_edits.json")
