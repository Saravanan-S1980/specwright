"""Session 24: the whole path (upload to design) with the scripted models in app/demo/replay.py. No key, no network.

This is the same replay the web app's browser tests run against, so a break in it shows up here in seconds
instead of in a browser.
"""

import pytest
from fastapi.testclient import TestClient

from app.agents import citation_checker, critic, design_critic, feature_critic
from app.main import app
from app.demo import replay

client = TestClient(app)
P = "careslot"


@pytest.fixture(autouse=True)
def scripted(monkeypatch, tmp_path):
    # The agents write a trace file for each step. Keep them out of the repo.
    for module, name in ((critic, "CRITIC_TRACE_PATH"), (feature_critic, "TRACE_PATH"),
                         (citation_checker, "TRACE_PATH"), (design_critic, "TRACE_PATH")):
        monkeypatch.setattr(module, name, tmp_path / f"{module.__name__}.jsonl")
    return replay.install(monkeypatch.setattr)


def upload_dataset(project=P):
    for path in replay.dataset_files():
        r = client.post(f"/projects/{project}/documents", files={"file": (path.name, path.read_bytes())})
        assert r.status_code == 200, (path.name, r.text)


def test_the_replayed_models_carry_careslot_from_upload_to_design():
    upload_dataset()
    files = client.get(f"/projects/{P}/files").json()
    assert [f["source_type"] for f in files] == ["interview"] * 4 + ["idea"] * 2 + ["transcript"] * 2 + ["requirement", "sop", "ticket"]
    assert len(client.get(f"/projects/{P}/evidence").json()) == 350

    assert client.post(f"/projects/{P}/synthesize").status_code == 200
    problems = client.get(f"/projects/{P}/problems").json()
    assert [p["id"] for p in problems] == [f"PR-{n}" for n in range(1, 14)]
    assert problems[0]["critique"] is None

    reviewed = client.post(f"/projects/{P}/problems/critique").json()
    assert all(p["critique"]["decision"] == "keep" for p in reviewed)
    assert reviewed[1]["critique"]["evidence_removed"] == ["D10-P014"]  # the saved run's verdict on PR-2

    ids = [a.replace("FT-", "PR-") for a in replay.ACCEPTED]
    defined = client.post(f"/projects/{P}/features", json={"problem_ids": ids})
    assert defined.status_code == 200, defined.text
    assert [f["id"] for f in defined.json()["features"]] == replay.ACCEPTED and defined.json()["skipped"] == []
    for feature_id in replay.ACCEPTED:
        assert client.patch(f"/projects/{P}/features/{feature_id}", json={"status": "accepted"}).status_code == 200

    assert client.post(f"/projects/{P}/prd").status_code == 409  # the second gate: no accepted feature has an accepted spec yet
    for feature_id in replay.ACCEPTED:
        spec = client.post(f"/projects/{P}/features/{feature_id}/spec")
        assert spec.status_code == 200, spec.text
        assert spec.json()["code_checks_passed"], [c for c in spec.json()["code_checks"] if not c["passed"]]
        replay.review_and_accept_spec(client, P, feature_id, spec.json())

    prd = client.post(f"/projects/{P}/prd")
    assert prd.status_code == 200, prd.text
    body = prd.json()
    assert body["code_checks_passed"], [c for c in body["code_checks"] if not c["passed"]]
    assert [f["feature_id"] for f in body["prd"]["functional_spec"]] == replay.ACCEPTED and "## Functional specification" in body["markdown"]
    assert [f for f in body["citations"]["findings"] if not f["supported"]] == []
    assert client.post(f"/projects/{P}/prd/1/accept").status_code == 200

    design = client.post(f"/projects/{P}/design")
    assert design.status_code == 200, design.text
    d = design.json()
    assert d["code_checks_passed"], [c for c in d["code_checks"] if not c["passed"]]
    assert d["review"]["flagged"] == [] and len(d["spec"]["screens"]) == 11
    assert "```mermaid" in d["markdown"]


def test_an_unknown_file_is_read_as_an_idea_so_a_person_can_correct_it():
    r = client.post("/projects/x/documents", files={"file": ("notes.txt", b"Interviewer: Hi?\nAnanya: Hello.\n")})
    assert r.status_code == 200 and r.json()["source_type"] == "idea"
    fixed = client.patch("/projects/x/files/1", json={"source_type": "interview"})
    assert fixed.status_code == 200 and fixed.json()["source_type"] == "interview"


def test_flagged_mode_gives_one_unresolved_flag_that_blocks_accepting(scripted):
    upload_dataset()
    client.post(f"/projects/{P}/synthesize")
    ids = [a.replace("FT-", "PR-") for a in replay.ACCEPTED]
    client.post(f"/projects/{P}/features", json={"problem_ids": ids})
    for feature_id in replay.ACCEPTED:
        client.patch(f"/projects/{P}/features/{feature_id}", json={"status": "accepted"})

    for feature_id in replay.ACCEPTED:
        replay.review_and_accept_spec(client, P, feature_id, client.post(f"/projects/{P}/features/{feature_id}/spec").json())
    scripted.flag_prd = True
    body = client.post(f"/projects/{P}/prd").json()
    flagged = [f for f in body["citations"]["findings"] if not f["supported"]]
    assert [f["ref"] for f in flagged] == ["summary.3"]
    assert flagged[0]["text"].startswith("The support log shows about one in five reminders")
    assert "SMS provider logs, not a support log" in flagged[0]["reason"]  # the real checker's words
    assert body["history"][0]["sentences_unsupported"] == 1 and body["history"][0]["fix_rounds"] == 0  # loop off in this mode
    refused = client.post(f"/projects/{P}/prd/1/accept")
    assert refused.status_code == 409 and "Unresolved checker flag on summary.3" in refused.json()["detail"]

    scripted.flag_prd = False  # the next version is clean again, and can be accepted
    clean = client.post(f"/projects/{P}/prd").json()
    assert [f for f in clean["citations"]["findings"] if not f["supported"]] == []
    assert client.post(f"/projects/{P}/prd/{clean['version']}/accept").status_code == 200


def test_the_replayed_spec_is_the_saved_one_and_the_checker_rejects_the_lines_it_really_rejected():
    upload_dataset()
    client.post(f"/projects/{P}/synthesize")
    client.post(f"/projects/{P}/features", json={"problem_ids": ["PR-1"]})
    client.patch(f"/projects/{P}/features/FT-1", json={"status": "accepted"})
    spec = client.post(f"/projects/{P}/features/FT-1/spec").json()
    assert spec["spec"]["title"] and [s for s in ("problem_statement", "scope", "solution_overview", "solution_details", "evals", "open_items")
                                      if s in spec["spec"]] == ["problem_statement", "scope", "solution_overview", "solution_details", "evals", "open_items"]
    checks = [l for l in spec["lines"] if l["weight"] == "check"]
    assert len(checks) >= 1 and all(l["basis"] == "proposed" and l["rationale"] for l in checks)  # the real checker's reasons, kept as rationales
    assert not any(c["name"] != "sections_present" and not c["passed"] for c in spec["code_checks"]) or spec["code_checks_passed"]
    assert spec["code_checks_passed"] and spec["pending"]["decision"] >= 1
    assert client.post(f"/projects/{P}/features/FT-1/spec/1/accept").status_code == 409  # it still needs a person
