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
