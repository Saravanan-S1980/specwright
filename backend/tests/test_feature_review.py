"""Session 20: features are saved records a PM can edit, accept or reject, with a history and a stale flag.

Every model call is scripted (tests/test_define.py has the fakes) and every test has its own database.
"""

import pytest
from fastapi.testclient import TestClient

from app.agents.feature_critic import FeatureReview
from app.features import (
    FeatureNotFoundError, FeaturePatch, NoAcceptedFeaturesError, define_and_save, feature_id_for,
)
from app.main import EVIDENCE, FEATURES, PROBLEMS, app
from app.schemas import AcceptanceCriterion, FeatureStatus, Rice, SourceType, UserStory
from app.stages.define import Feature, ProblemReview
from tests.test_define import draft, make_problem, opus, search_stub, sonnet  # noqa: F401 (fixtures)

client = TestClient(app)

TICKETS = "ticket_id,subject,body\nT-1,Late,Reminder came late\nT-2,Late again,Reminder came late again\n"
MEETING = b"Asha: Support saw double bookings again this week.\nDev: I'll check the booking queue tonight.\n"


def make_feature(number=1, cites=("T-1", "T-2"), problem_id=None) -> Feature:
    """A feature as define would hand it over: a draft, Reach 3 x Impact 2 x Confidence 0.8, no Effort."""
    return Feature(
        id=f"FT-{number}", title="Send reminders on time", problem_ids=[problem_id or f"PR-{number}"],
        user_stories=[UserStory(story="As a patient, I want a reminder, so that I arrive.", evidence_ids=list(cites))],
        acceptance_criteria=[AcceptanceCriterion(given="a booking at 10:00", when="it is 08:00",
                                                 then="an SMS arrives within 5 minutes")],
        edge_cases=["booking made 10 minutes before the visit"], out_of_scope=["email reminders"],
        rice=Rice(reach=3, impact=2.0, confidence=0.8, notes=["Reach 3: ..."]),
        problem_review=ProblemReview(outcome="verdict"), review=FeatureReview(outcome="review"))


@pytest.fixture
def project():
    """Project "demo": a ticket file (T-1, T-2) as file 1, and one saved draft feature, FT-1, citing both tickets."""
    assert client.post("/projects/demo/tickets", files={"file": ("t.csv", TICKETS)}).status_code == 200
    PROBLEMS.replace("demo", [make_problem(ids=("T-1", "T-2"))])
    FEATURES.save_defined("demo", [make_feature()], list_version=1)


def patch(body, fid="FT-1", project="demo"):
    return client.patch(f"/projects/{project}/features/{fid}", json=body)


def history(fid="FT-1"):
    return client.get(f"/projects/demo/features/{fid}/history").json()


# ---- reading --------------------------------------------------------------------------------

def test_the_list_shows_status_stale_flag_and_rice(project):
    features = client.get("/projects/demo/features").json()
    assert len(features) == 1
    f = features[0]
    assert (f["id"], f["status"], f["stale"], f["reject_reason"]) == ("FT-1", "draft", False, None)
    assert f["rice"]["reach"] == 3 and f["rice"]["effort"] is None and f["rice"]["score"] is None


def test_an_unknown_project_has_an_empty_list_and_an_unknown_feature_is_404(project):
    assert client.get("/projects/nobody/features").json() == []
    assert patch({"title": "x"}, fid="FT-99").status_code == 404
    assert client.get("/projects/demo/features/FT-99/history").status_code == 404


# ---- editing and history --------------------------------------------------------------------

def test_editing_the_title_changes_it_and_writes_one_history_row(project):
    r = patch({"title": "  Remind patients on time  ", "changed_by": "maya"})
    assert r.status_code == 200 and r.json()["title"] == "Remind patients on time"
    assert client.get("/projects/demo/features").json()[0]["title"] == "Remind patients on time"  # saved, not just echoed

    rows = history()
    assert len(rows) == 1
    row = rows[0]
    assert (row["field"], row["old_value"], row["new_value"], row["changed_by"]) == (
        "title", "Send reminders on time", "Remind patients on time", "maya")
    assert row["changed_at"].endswith("Z") or "+00:00" in row["changed_at"]  # a UTC time


def test_history_defaults_to_api_as_the_author_and_has_one_row_per_changed_field(project):
    patch({"title": "New title", "effort": 2, "status": "accepted"})
    rows = history()
    assert [r["field"] for r in rows] == ["title", "effort", "status"]
    assert {r["changed_by"] for r in rows} == {"api"}
    assert [r["seq"] for r in rows] == sorted(r["seq"] for r in rows)  # oldest first


def test_stories_and_criteria_can_be_replaced_and_the_old_ones_are_in_the_history(project):
    story = {"story": "As a patient, I want an SMS, so that I arrive.", "evidence_ids": ["T-1"]}
    criterion = {"given": "a booking at 09:00", "when": "it is 08:00", "then": "an SMS arrives"}
    r = patch({"user_stories": [story], "acceptance_criteria": [criterion]})
    assert r.status_code == 200
    f = r.json()
    assert f["user_stories"][0]["story"].endswith("so that I arrive.") and f["user_stories"][0]["evidence_ids"] == ["T-1"]
    assert f["acceptance_criteria"][0]["given"] == "a booking at 09:00"
    by_field = {r["field"]: r for r in history()}
    assert by_field["user_stories"]["old_value"][0]["evidence_ids"] == ["T-1", "T-2"]
    assert by_field["acceptance_criteria"]["new_value"][0]["then"] == "an SMS arrives"


def test_a_story_may_only_cite_evidence_that_exists(project):
    story = {"story": "As a patient, I want an SMS, so that I arrive.", "evidence_ids": ["T-1", "T-404"]}
    r = patch({"user_stories": [story]})
    assert r.status_code == 422 and "T-404" in r.json()["detail"]
    assert history() == []  # nothing was saved
    assert client.get("/projects/demo/features").json()[0]["user_stories"][0]["evidence_ids"] == ["T-1", "T-2"]


def test_an_edit_that_changes_nothing_writes_no_history(project):
    assert patch({"title": "Send reminders on time", "status": "draft"}).status_code == 200
    assert history() == []


def test_a_bad_edit_is_a_422_and_changes_nothing(project):
    assert patch({}).status_code == 422  # nothing to change
    assert patch({"changed_by": "maya"}).status_code == 422  # still nothing to change
    assert patch({"stories": []}).status_code == 422  # a typo'd field name is refused, not ignored
    assert patch({"rice": {"reach": 999}}).status_code == 422  # computed fields can't be set by hand
    assert patch({"user_stories": []}).status_code == 422
    assert patch({"title": "   "}).status_code == 422
    assert patch({"status": "done"}).status_code == 422
    assert history() == []


# ---- RICE and effort -------------------------------------------------------------------------

def test_setting_effort_recomputes_the_rice_score_each_time(project):
    assert patch({"effort": 2}).json()["rice"]["score"] == 2.4  # 3 x 2 x 0.8 / 2
    again = patch({"effort": 4}).json()
    assert again["rice"]["effort"] == 4 and again["rice"]["score"] == 1.2
    assert client.get("/projects/demo/features").json()[0]["rice"]["score"] == 1.2  # and it is saved
    assert [(r["old_value"], r["new_value"]) for r in history()] == [(None, 2.0), (2.0, 4.0)]


def test_effort_leaves_a_note_saying_who_set_it_and_replaces_the_earlier_note(project):
    patch({"effort": 2, "changed_by": "maya"})
    notes = patch({"effort": 3, "changed_by": "raj"}).json()["rice"]["notes"]
    assert notes[0] == "Reach 3: ..."  # the computed notes stay
    assert [n for n in notes if n.startswith("Effort")] == ["Effort 3 person-months, set by raj."]


def test_effort_must_be_above_zero(project):
    for bad in (0, -1):
        assert patch({"effort": bad}).status_code == 422
    assert client.get("/projects/demo/features").json()[0]["rice"]["effort"] is None


# ---- accept and reject -----------------------------------------------------------------------

def test_accepting_a_feature_is_saved_and_recorded(project):
    r = patch({"status": "accepted", "changed_by": "maya"})
    assert r.json()["status"] == "accepted"
    assert [(x["field"], x["old_value"], x["new_value"]) for x in history()] == [("status", "draft", "accepted")]


def test_a_rejected_feature_needs_a_one_line_reason(project):
    r = patch({"status": "rejected"})
    assert r.status_code == 422 and "one-line reason" in r.json()["detail"]
    assert patch({"status": "rejected", "reason": "   "}).status_code == 422
    assert patch({"status": "rejected", "reason": "line one\nline two"}).status_code == 422
    assert patch({"status": "rejected", "reason": "x" * 301}).status_code == 422
    assert client.get("/projects/demo/features").json()[0]["status"] == "draft"  # every try changed nothing

    ok = patch({"status": "rejected", "reason": "Support already handles this by phone."})
    assert ok.status_code == 200 and ok.json()["status"] == "rejected"
    assert ok.json()["reject_reason"] == "Support already handles this by phone."
    assert [x["field"] for x in history()] == ["status", "reject_reason"]


def test_a_reason_is_refused_unless_the_feature_is_being_rejected(project):
    r = patch({"status": "accepted", "reason": "looks good"})
    assert r.status_code == 422 and "only goes with status rejected" in r.json()["detail"]
    assert patch({"reason": "no status, and the feature isn't rejected"}).status_code == 422


def test_a_rejected_feature_keeps_its_reason_through_other_edits_and_loses_it_when_reopened(project):
    patch({"status": "rejected", "reason": "Out of scope this quarter."})
    assert patch({"effort": 1}).json()["reject_reason"] == "Out of scope this quarter."  # still rejected, still explained
    assert patch({"reason": "Duplicate of the parking work."}).json()["reject_reason"] == "Duplicate of the parking work."
    reopened = patch({"status": "draft"}).json()
    assert reopened["status"] == "draft" and reopened["reject_reason"] is None
    last = history()[-1]
    assert (last["field"], last["old_value"], last["new_value"]) == ("reject_reason", "Duplicate of the parking work.", None)


# ---- stale: a file is deleted or re-typed ------------------------------------------------------

def upload_idea():
    r = client.post("/projects/demo/documents", data={"source_type": "idea"}, files={"file": ("i.txt", b"an idea")})
    assert r.status_code == 200
    return r.json()["file_index"]


def test_deleting_a_file_marks_what_cited_it_stale_and_leaves_the_rest(project):
    idea_file = upload_idea()  # file 2: nothing cites it
    FEATURES.save_defined("demo", [make_feature(2, cites=("I02",))], list_version=1)  # FT-2 cites the idea

    r = client.delete(f"/projects/demo/files/{idea_file}")
    assert r.json() == {"removed": 1, "stale_problems": [], "stale_features": ["FT-2"]}
    by_id = {f["id"]: f for f in client.get("/projects/demo/features").json()}
    assert by_id["FT-2"]["stale"] is True and "File 2 (i.txt) was deleted" in by_id["FT-2"]["stale_reason"]
    assert by_id["FT-1"]["stale"] is False  # it cites file 1

    r = client.delete("/projects/demo/files/1")
    assert r.json()["stale_features"] == ["FT-1"] and r.json()["stale_problems"] == ["PR-1"]
    problem = client.get("/projects/demo/problems").json()[0]
    assert problem["stale"] is True and "File 1 (t.csv) was deleted" in problem["stale_reason"]


def test_marking_a_feature_stale_is_written_to_its_history_by_the_system(project):
    client.delete("/projects/demo/files/1")
    assert [(r["field"], r["old_value"], r["new_value"], r["changed_by"]) for r in history()][0] == (
        "stale", False, True, "system")
    assert history()[1]["field"] == "stale_reason"


def test_a_feature_that_is_stale_keeps_its_status(project):
    patch({"status": "accepted"})
    client.delete("/projects/demo/files/1")
    f = client.get("/projects/demo/features").json()[0]
    assert f["status"] == "accepted" and f["stale"] is True  # the flag sits next to the status, not instead of it


def test_a_second_deleted_file_adds_to_the_reason_instead_of_replacing_it(project):
    other = upload_idea()
    FEATURES.save_defined("demo", [make_feature(2, cites=("T-1", "I02"))], list_version=1)
    client.delete(f"/projects/demo/files/{other}")
    client.delete("/projects/demo/files/1")
    reason = FEATURES.get("demo", "FT-2").stale_reason
    assert "File 2 (i.txt) was deleted" in reason and "File 1 (t.csv) was deleted" in reason


def test_retyping_a_file_marks_what_cited_its_old_ids_stale():
    client.post("/projects/p/documents", data={"source_type": "sop"}, files={"file": ("huddle.md", MEETING)})
    assert [e.id for e in EVIDENCE["p"]] == ["D01-P001"]
    PROBLEMS.replace("p", [make_problem(ids=("D01-P001",))])
    FEATURES.save_defined("p", [make_feature(cites=("D01-P001",))], list_version=1)

    r = client.patch("/projects/p/files/1", json={"source_type": "transcript"})
    assert r.status_code == 200
    assert r.json()["stale_features"] == ["FT-1"] and r.json()["stale_problems"] == ["PR-1"]
    f = FEATURES.get("p", "FT-1")
    assert f.stale and "re-typed from sop to transcript" in f.stale_reason and "D01-P001" in f.stale_reason


def test_retyping_that_keeps_the_cited_ids_marks_nothing(project):
    client.post("/projects/p/documents", data={"source_type": "idea"}, files={"file": ("a.txt", b"one idea")})
    PROBLEMS.replace("p", [make_problem(ids=("I01",))])
    FEATURES.save_defined("p", [make_feature(cites=("I01",))], list_version=1)
    # Not a real change of type: the same file parsed the same way keeps its IDs.
    EVIDENCE.replace_file("p", 1, EVIDENCE["p"], SourceType.idea)
    assert FEATURES.get("p", "FT-1").stale is False


def test_fixing_the_stories_clears_the_stale_flag(project):
    client.delete("/projects/demo/files/1")
    upload_idea()  # file 2 brings I02, which exists
    assert FEATURES.get("demo", "FT-1").stale
    story = {"story": "As a patient, I want an SMS, so that I arrive.", "evidence_ids": ["I02"]}
    fixed = patch({"user_stories": [story]}).json()
    assert fixed["stale"] is False and fixed["stale_reason"] is None
    assert [r["field"] for r in history()[-3:]] == ["user_stories", "stale", "stale_reason"]


# ---- the approval gate -----------------------------------------------------------------------

def test_the_gate_refuses_with_a_clear_message_until_a_feature_is_accepted(project):
    FEATURES.save_defined("demo", [make_feature(2, problem_id="PR-2")], list_version=1)
    patch({"status": "rejected", "reason": "Not now."}, fid="FT-2")
    with pytest.raises(NoAcceptedFeaturesError) as exc:
        FEATURES.require_accepted("demo")
    message = str(exc.value)
    assert "No accepted features" in message and "1 draft and 1 rejected" in message
    assert "status \"accepted\"" in message and "review_feature" in message

    patch({"status": "accepted"})
    assert [f.id for f in FEATURES.require_accepted("demo")] == ["FT-1"]  # the rejected one stays out
    assert [f.id for f in FEATURES.accepted("demo")] == ["FT-1"]


def test_the_gate_says_what_to_do_when_there_are_no_features_at_all():
    with pytest.raises(NoAcceptedFeaturesError, match="no features yet. Run define first"):
        FEATURES.require_accepted("empty")


# ---- define saves drafts, and never overwrites a person's work ---------------------------------

@pytest.fixture
def defined(project, opus, sonnet):  # noqa: F811
    fake = opus()
    sonnet()  # the project fixture already saved the problem list (PR-1 cites T-1 and T-2)
    return fake


def run_define():
    r = client.post("/projects/demo/features", json={"problem_ids": ["PR-1"]})
    assert r.status_code == 200, r.text
    return r.json()


def test_define_saves_its_features_as_drafts(project, defined):
    out = run_define()
    assert out["features"][0]["status"] == "draft" and out["features"][0]["id"] == "FT-1"
    saved = client.get("/projects/demo/features").json()
    assert [f["id"] for f in saved] == ["FT-1"] and saved[0]["title"] == "Send reminders on time"


def test_defining_again_rewrites_a_draft_nobody_touched(project, defined):
    run_define()
    run_define()
    assert [f["id"] for f in client.get("/projects/demo/features").json()] == ["FT-1"]  # one row, not two


def test_defining_again_does_not_overwrite_a_feature_a_person_reviewed(project, defined):
    patch({"title": "Mine"})
    calls = len(defined.calls)
    out = run_define()
    assert out["features"] == [] and out["skipped"][0]["problem_id"] == "PR-1"
    assert "FT-1 already exists" in out["skipped"][0]["reason"] and "PATCH" in out["skipped"][0]["reason"]
    assert len(defined.calls) == calls  # the critics weren't paid for
    assert client.get("/projects/demo/features").json()[0]["title"] == "Mine"


def test_an_accepted_feature_is_protected_too(project, defined):
    patch({"status": "accepted"})
    assert run_define()["features"] == []
    assert FEATURES.get("demo", "FT-1").status is FeatureStatus.accepted


def test_a_stale_mark_alone_does_not_protect_a_draft(project):
    assert FEATURES.protected("demo", 1, ["PR-1"]) == {}
    client.delete("/projects/demo/files/1")  # writes "system" history rows and sets the stale flag
    assert FEATURES.get("demo", "FT-1").stale
    assert FEATURES.protected("demo", 1, ["PR-1"]) == {}  # still a draft nobody touched, so define may rewrite it
    patch({"title": "Mine"})
    assert list(FEATURES.protected("demo", 1, ["PR-1"])) == ["PR-1"]  # a person's edit does protect it


def test_a_new_synthesize_run_gives_its_features_new_ids_and_keeps_the_old_ones(project, defined):
    run_define()
    patch({"status": "accepted"})
    PROBLEMS.replace("demo", [make_problem("A different problem", ids=("T-1", "T-2"))])  # run 2: PR-1 means something else now
    out = run_define()
    assert out["features"][0]["id"] == "FT-1-r2"
    assert [(f["id"], f["status"]) for f in client.get("/projects/demo/features").json()] == [
        ("FT-1", "accepted"), ("FT-1-r2", "draft")]


def test_feature_ids_carry_the_list_they_came_from():
    assert feature_id_for("PR-3", 1) == "FT-3" and feature_id_for("PR-3", 2) == "FT-3-r2"
    assert feature_id_for("PR-12", 0) == "FT-12"


def test_define_and_save_with_every_problem_protected_makes_no_calls(project, opus, sonnet):  # noqa: F811
    fake = opus()
    sonnet()
    run_define()
    patch({"status": "accepted"})
    calls = len(fake.calls)
    result = define_and_save(PROBLEMS, FEATURES, "demo", ["PR-1"], EVIDENCE["demo"], search_stub)
    assert result.features == [] and len(result.skipped) == 1 and len(fake.calls) == calls and result.cost_usd == 0


# ---- the store, without the API ---------------------------------------------------------------

def test_unknown_feature_is_a_not_found_error_not_a_crash(project):
    with pytest.raises(FeatureNotFoundError):
        FEATURES.edit("demo", "FT-99", FeaturePatch(title="x"))
    with pytest.raises(FeatureNotFoundError):
        FEATURES.history("demo", "FT-99")
