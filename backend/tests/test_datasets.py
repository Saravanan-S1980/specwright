"""Guard the golden datasets. No API key needed.

v2 exists because v1's noise repeated (15 templates, 88 tickets), which made
"noise" look like real problems. These tests make that bug impossible to
reintroduce quietly.
"""

import csv
import importlib.util
import json
import re
from pathlib import Path

DATASETS = Path(__file__).resolve().parents[2] / "evals" / "datasets"
V2 = DATASETS / "clinic_tickets_v2"


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_v2", V2 / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def noise_rows() -> list[dict]:
    truth = json.loads((V2 / "planted_problems.json").read_text(encoding="utf-8"))
    planted = {t for p in truth["problems"] for t in p["ticket_ids"]}
    with (V2 / "tickets.csv").open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["ticket_id"] not in planted]


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z']+", text.lower()))


def test_noise_subjects_are_unique_in_the_csv():
    subjects = [r["subject"] for r in noise_rows()]
    assert len(subjects) == 88
    assert len(set(subjects)) == len(subjects)


def test_generator_uses_each_noise_pair_once():
    noise = load_generator().NOISE
    assert len(noise) == 88
    assert len({s for s, _ in noise}) == 88
    assert len({b for _, b in noise}) == 88


def test_noise_bodies_do_not_nearly_repeat():
    # Cheap guard against reworded duplicates: no two bodies share most of their words.
    bodies = [words(r["body"]) for r in noise_rows()]
    for i, a in enumerate(bodies):
        for b in bodies[i + 1:]:
            assert len(a & b) / len(a | b) < 0.6


def test_v2_keeps_the_same_planted_problems_as_v1():
    def counts(name):
        data = json.loads((DATASETS / name / "planted_problems.json").read_text(encoding="utf-8"))
        return [(p["id"], p["title"], p["expected_count"], p["severity"]) for p in data["problems"]]

    assert counts("clinic_tickets_v2") == counts("clinic_tickets_v1")


# --- clinic_mixed_v1 and doc_types_hard_v1 ------------------------------------------------

import sys  # noqa: E402

sys.path.insert(0, str(DATASETS.parent))  # so `evals/run_evals.py` imports as run_evals

from app.ingest.router import SUPPORTED_EXTENSIONS, _ext  # noqa: E402
from app.schemas import SourceType  # noqa: E402

MIXED = DATASETS / "clinic_mixed_v1"
HARD = DATASETS / "doc_types_hard_v1"


def mixed_key() -> dict:
    return json.loads((MIXED / "planted_problems.json").read_text(encoding="utf-8"))


def mixed_evidence():
    from run_evals import load_evidence
    return load_evidence(MIXED)


def test_mixed_has_the_promised_inputs():
    from collections import Counter
    counts = Counter(e.source_type.value for e in mixed_evidence())
    assert counts["ticket"] == 60
    assert counts["idea"] == 2
    manifest = json.loads((MIXED / "manifest.json").read_text(encoding="utf-8"))["files"]
    assert Counter(f["source_type"] for f in manifest) == {
        "interview": 4, "transcript": 2, "sop": 1, "requirement": 1, "idea": 2, "ticket": 1}


def test_each_interview_has_30_to_60_turns():
    from collections import Counter
    turns = Counter(e.id.split("-")[0] for e in mixed_evidence() if e.source_type.value == "interview")
    assert len(turns) == 4
    assert all(30 <= n <= 60 for n in turns.values()), turns


def test_mixed_answer_key_shape():
    key = mixed_key()
    problems = key["problems"]
    assert len(problems) == 10
    single = [p for p in problems if len(p["source_types"]) == 1]
    wide = [p for p in problems if len(p["source_types"]) >= 3]
    assert len(single) >= 3 and len(wide) >= 3
    assert {"interview"} in [set(p["source_types"]) for p in single]
    assert {"sop"} in [set(p["source_types"]) for p in single]
    assert len(key["red_herrings"]) == 2


def test_mixed_key_ids_exist_and_red_herrings_stay_out_of_problems():
    key = mixed_key()
    ids = {e.id for e in mixed_evidence()}
    planted = {i for p in key["problems"] for i in p["evidence_ids"]}
    herring = {i for r in key["red_herrings"] for i in r["evidence_ids"]}
    assert planted <= ids and herring <= ids
    assert not planted & herring
    # A red herring is loud in ONE meeting: every item comes from a single file.
    for r in key["red_herrings"]:
        assert len({i.split("-")[0] for i in r["evidence_ids"]}) == 1


def test_mixed_files_have_no_leftover_answer_tags():
    for path in (MIXED / "files").iterdir():
        assert not re.search(r"\{(P|RH)\d+", path.read_text(encoding="utf-8")), path.name


def test_mixed_tickets_are_not_template_clones():
    bodies = [e.text for e in mixed_evidence() if e.source_type.value == "ticket"]
    assert len(set(bodies)) == len(bodies) == 60


def test_hard_set_has_15_labelled_supported_files():
    data = json.loads((HARD / "labels.json").read_text(encoding="utf-8"))
    assert len(data["labels"]) == 15
    for name, label in data["labels"].items():
        assert (HARD / "files" / name).exists()
        assert SourceType(label)
        assert _ext(name) in SUPPORTED_EXTENSIONS or _ext(name) == ".csv"
    assert set(data["labels"].values()) == {t.value for t in SourceType}


# --- clinic_mixed_v1.1: v1 plus the human-reviewed P11 ---------------------------------

MIXED_11 = DATASETS / "clinic_mixed_v1.1"


def test_v1_1_is_v1_plus_p11_and_v1_is_untouched():
    v1 = mixed_key()
    v11 = json.loads((MIXED_11 / "planted_problems.json").read_text(encoding="utf-8"))
    assert len(v1["problems"]) == 10  # v1 never changes
    assert v11["problems"][:10] == v1["problems"]
    assert v11["red_herrings"] == v1["red_herrings"]
    p11 = v11["problems"][10]
    assert (p11["id"], p11["severity"], p11["kind"]) == ("P11", "low", "latent")
    assert p11["evidence_ids"] == ["D10-P003", "D10-P015"]
    assert p11["expected_count"] == 2 and p11["source_types"] == ["sop"]


def test_v1_1_has_the_same_files_and_its_ids_exist():
    for name in ("files", "manifest.json"):
        a, b = MIXED / name, MIXED_11 / name
        if a.is_dir():
            assert sorted(x.name for x in a.iterdir()) == sorted(x.name for x in b.iterdir())
            assert all((a / x.name).read_bytes() == x.read_bytes() for x in b.iterdir())
        else:
            assert json.loads(a.read_text())["files"] == json.loads(b.read_text())["files"]
    from run_evals import load_evidence
    ids = {e.id for e in load_evidence(MIXED_11)}
    key = json.loads((MIXED_11 / "planted_problems.json").read_text(encoding="utf-8"))
    assert {i for p in key["problems"] for i in p["evidence_ids"]} <= ids


def test_the_default_eval_dataset_is_v1_1():
    import run_evals
    assert run_evals.DEFAULT_DATASET == "clinic_mixed_v1.1"
