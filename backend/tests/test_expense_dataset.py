"""Guard expense_mixed_v1, the Ledgerly dataset (Session 25, ADR 0035). No API key needed.

It is the second domain: a fictional B2B expense-approval app, written without reading the new
prompts. These tests keep its shape equal to clinic_mixed_v1.1 and keep clinic words out of it.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "evals" / "datasets" / "expense_mixed_v1"
sys.path.insert(0, str(ROOT / "evals"))

from run_evals import dataset_description, dataset_tag, load_evidence  # noqa: E402


def key() -> dict:
    return json.loads((DATASET / "planted_problems.json").read_text(encoding="utf-8"))


def test_the_dataset_has_the_same_inputs_as_the_clinic_one():
    manifest = json.loads((DATASET / "manifest.json").read_text(encoding="utf-8"))["files"]
    assert Counter(f["source_type"] for f in manifest) == {
        "interview": 4, "transcript": 2, "sop": 1, "requirement": 1, "idea": 2, "ticket": 1}
    evidence = load_evidence(DATASET)
    assert Counter(e.source_type.value for e in evidence)["ticket"] == 60
    turns = Counter(e.id.split("-")[0] for e in evidence if e.source_type.value == "interview")
    assert len(turns) == 4 and all(30 <= n <= 60 for n in turns.values()), turns


def test_the_answer_key_has_ten_problems_and_two_red_herrings():
    k = key()
    problems = k["problems"]
    assert len(problems) == 10 and len(k["red_herrings"]) == 2
    single = [set(p["source_types"]) for p in problems if len(p["source_types"]) == 1]
    wide = [p for p in problems if len(p["source_types"]) >= 3]
    assert {"interview"} in single and {"sop"} in single and {"ticket"} in single
    assert len(wide) >= 3
    assert any(p["id"] == "P7" for p in problems)  # the latent SOP-only problem is planted


def test_key_ids_exist_and_red_herrings_stay_out_of_problems():
    k = key()
    ids = {e.id for e in load_evidence(DATASET)}
    planted = {i for p in k["problems"] for i in p["evidence_ids"]}
    herring = {i for r in k["red_herrings"] for i in r["evidence_ids"]}
    assert planted <= ids and herring <= ids and not planted & herring
    assert k["total_evidence"] == len(ids)
    for r in k["red_herrings"]:  # loud in one meeting, supported nowhere else
        assert len({i.split("-")[0] for i in r["evidence_ids"]}) == 1


def test_no_leftover_answer_tags_and_no_clinic_words():
    for path in (DATASET / "files").iterdir():
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\{(P|RH)\d+", text), path.name
        assert not re.search(r"\b(careslot|clinic|patient|appointment|doctor)", text, re.IGNORECASE), path.name


def test_tickets_are_not_template_clones():
    bodies = [e.text for e in load_evidence(DATASET) if e.source_type.value == "ticket"]
    assert len(set(bodies)) == len(bodies) == 60


def test_judges_get_a_one_line_description_from_the_manifest():
    ledgerly = dataset_description(DATASET)
    assert "Ledgerly" in ledgerly and "\n" not in ledgerly
    clinic = dataset_description(ROOT / "evals" / "datasets" / "clinic_mixed_v1.1")
    assert "CareSlot" in clinic and "\n" not in clinic
    assert dataset_description(ROOT / "evals" / "datasets" / "clinic_tickets_v2") == ""  # no manifest, no line
    assert dataset_tag(ledgerly).startswith("<dataset>") and dataset_tag("") == ""
    assert dataset_tag("a <b> & c") == "<dataset>a &lt;b&gt; &amp; c</dataset>\n\n"  # a description is data, so it is escaped


# ---- expense_mixed_v1.1: the owner's rulings on the flagged items (ADR 0036) ----

V11 = ROOT / "evals" / "datasets" / "expense_mixed_v1.1"
RULED_IN = {
    "P1": ["M07-T002", "M07-T003", "M08-T006"], "P2": ["M08-T002"], "P3": ["M07-T013", "D09-P005"],
    "P5": ["M04-T016"], "P9": ["D10-P008"], "P10": ["M07-T025", "M07-T026", "M07-T027"],
}


def test_v1_1_has_the_same_files_and_v1_is_unchanged():
    for a in (DATASET / "files").iterdir():
        assert (V11 / "files" / a.name).read_bytes() == a.read_bytes()
    assert sorted(x.name for x in (V11 / "files").iterdir()) == sorted(x.name for x in (DATASET / "files").iterdir())
    v1 = {p["id"]: p for p in key()["problems"]}
    assert len(v1["P1"]["evidence_ids"]) == 23 and "M07-T002" not in v1["P1"]["evidence_ids"]  # v1 key stays as it was


def test_v1_1_adds_exactly_the_ruled_items_and_leaves_the_rest_out():
    old = {p["id"]: p for p in key()["problems"]}
    new_key = json.loads((V11 / "planted_problems.json").read_text(encoding="utf-8"))
    ids = {e.id for e in load_evidence(V11)}
    for p in new_key["problems"]:
        added = [i for i in p["evidence_ids"] if i not in old[p["id"]]["evidence_ids"]]
        assert added == RULED_IN.get(p["id"], []), p["id"]
        assert p["expected_count"] == len(p["evidence_ids"]) and set(p["evidence_ids"]) <= ids
    assert {r["id"] for r in new_key["reviewed_not_added"]} == {"D10-P005", "M02-T004"}
    planted = {i for p in new_key["problems"] for i in p["evidence_ids"]}
    assert not planted & {"D10-P005", "M02-T004"}  # reviewed and ruled out
    herring = {i for r in new_key["red_herrings"] for i in r["evidence_ids"]}
    assert not planted & herring
