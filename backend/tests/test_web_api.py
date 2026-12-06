"""Session 24: the routes the web app needs. Project names, saved duplicate pairs, saved critic verdicts.

No model and no network: the duplicate check uses the fake embeddings from conftest, and the critic is replaced
by a function that returns finished Critique objects (the critic loop has its own tests in test_critic.py).
"""

import time

from fastapi.testclient import TestClient

from app import main
from app.agents.critic import Critique, Decision, Verdict
from app.main import PROBLEMS, app
from app.schemas import Evidence, Kind, Problem, Severity, SourceType

client = TestClient(app)

TICKETS = b"ticket_id,subject,body\nT-1,Late,The SMS reminder arrived after my appointment\nT-2,Twice,I was charged twice for one visit\n"
COPY = b"ticket_id,subject,body\nX-100,Charged twice,I was charged twice for one visit\nX-101,Other,Tiny font on the booking page makes it hard to read\n"


def upload(project, name, raw):
    r = client.post(f"/projects/{project}/tickets", files={"file": (name, raw, "text/csv")})
    assert r.status_code == 200, r.text
    return r.json()


# ---- projects --------------------------------------------------------------------------

def test_a_new_project_has_a_name_an_id_made_from_it_and_no_files():
    r = client.post("/projects", json={"name": "  Clinic   app, Q1! "})
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == "clinic-app-q1" and body["name"] == "Clinic app, Q1!" and body["files"] == 0
    assert client.get("/projects").json()[0]["id"] == "clinic-app-q1"


def test_two_projects_with_one_name_get_different_ids():
    ids = [client.post("/projects", json={"name": "Demo"}).json()["id"] for _ in range(3)]
    assert ids == ["demo", "demo-2", "demo-3"]


def test_a_name_that_is_empty_or_too_long_is_refused_with_a_message():
    assert client.post("/projects", json={"name": "   "}).status_code == 422
    r = client.post("/projects", json={"name": "x" * 81})
    assert r.status_code == 422 and "80" in r.json()["detail"]


def test_a_project_made_by_uploading_is_listed_under_its_id_with_its_file_count():
    upload("from-upload", "a.csv", TICKETS)
    listed = {p["id"]: p for p in client.get("/projects").json()}
    assert listed["from-upload"]["name"] == "from-upload" and listed["from-upload"]["files"] == 1


def test_a_named_project_keeps_its_name_when_files_arrive():
    pid = client.post("/projects", json={"name": "Clinic"}).json()["id"]
    upload(pid, "a.csv", TICKETS)
    [p] = [p for p in client.get("/projects").json() if p["id"] == pid]
    assert p["name"] == "Clinic" and p["files"] == 1


def test_the_most_recently_changed_project_is_listed_first():
    a = client.post("/projects", json={"name": "Alpha"}).json()["id"]
    b = client.post("/projects", json={"name": "Beta"}).json()["id"]
    assert [p["id"] for p in client.get("/projects").json()] == [b, a]
    time.sleep(0.01)  # timestamps have to differ
    upload(a, "a.csv", TICKETS)
    listing = client.get("/projects").json()
    assert [p["id"] for p in listing] == [a, b]
    assert listing[0]["updated_at"] > listing[0]["created_at"]


def test_an_edit_moves_the_project_to_the_top():
    a = client.post("/projects", json={"name": "Alpha"}).json()["id"]
    b = client.post("/projects", json={"name": "Beta"}).json()["id"]
    upload(a, "a.csv", TICKETS)
    time.sleep(0.01)
    PROBLEMS.replace(b, [Problem(title="t", description="d", persona="p", severity=Severity.low, evidence_ids=["T-1"])])
    assert client.get("/projects").json()[0]["id"] == b


# ---- duplicate pairs on GET /files ------------------------------------------------------

def test_duplicate_pairs_are_kept_and_listed_with_the_file_on_every_visit():
    upload("p", "a.csv", TICKETS)
    upload("p", "b.csv", COPY)
    first, second = client.get("/projects/p/files").json()
    assert first["duplicate_count"] == 0 and first["duplicates"] == []
    assert second["duplicate_count"] == 1
    assert [(d["id"], d["duplicate_of"]) for d in second["duplicates"]] == [("X-100", "T-2")]
    assert second["duplicates"][0]["similarity"] >= 0.9
    assert client.get("/projects/p/files").json()[1]["duplicates"] == second["duplicates"]  # still there on the next visit


def test_a_pair_drops_out_when_either_file_is_deleted():
    upload("p", "a.csv", TICKETS)
    upload("p", "b.csv", COPY)
    client.delete("/projects/p/files/1")  # the file holding the original item T-2
    assert client.get("/projects/p/files").json()[0]["duplicate_count"] == 0


def test_retyping_a_file_forgets_its_pairs_because_its_ids_changed():
    upload("p", "a.csv", TICKETS)
    upload("p", "b.csv", COPY)
    assert main.EVIDENCE.duplicates("p")[2][0]["id"] == "X-100"
    # A re-parse that gives the file new IDs, as re-typing does.
    renamed = [Evidence(id="Z-1", source_type=SourceType.idea, text="Charged twice for a visit")]
    main.EVIDENCE.replace_file("p", 2, renamed, SourceType.idea)
    assert main.EVIDENCE.duplicates("p") == {}
    assert client.get("/projects/p/files").json()[1]["duplicate_count"] == 0


# ---- critic verdicts saved and served -----------------------------------------------------

def problem(title, ids):
    return Problem(title=title, description="d", persona="p", severity=Severity.medium, evidence_ids=ids, kind=Kind.voiced)


def finished(number, p, decision=Decision.keep, reason="Checked the items."):
    return Critique(problem_number=number, problem_title=p.title, original_evidence_ids=p.evidence_ids, outcome="verdict",
                    verdict=Verdict(decision=decision, reason=reason, evidence_ids=p.evidence_ids[:1]))


def test_problems_have_no_verdict_until_the_critic_runs_then_keep_it(monkeypatch):
    upload("p", "a.csv", TICKETS)
    stored = PROBLEMS.replace("p", [problem("Late reminders", ["T-1"]), problem("Double charge", ["T-2"])])
    assert [x["critique"] for x in client.get("/projects/p/problems").json()] == [None, None]

    seen = {}

    def fake_critic(problems, evidence, search, **kwargs):
        seen["titles"] = [p.title for p in problems]
        return [finished(1, problems[0]), finished(2, problems[1], Decision.drop, "One ticket, and it is about something else.")]

    monkeypatch.setattr(main, "critique_problems", fake_critic)
    r = client.post("/projects/p/problems/critique")
    assert r.status_code == 200
    assert seen["titles"] == ["Late reminders", "Double charge"]
    assert [x["critique"]["decision"] for x in r.json()] == ["keep", "drop"]
    again = client.get("/projects/p/problems").json()  # a later visit reads the saved verdicts
    assert again[1]["critique"]["reason"] == "One ticket, and it is about something else."
    assert "steps" not in again[0]["critique"]  # the trajectory stays in the database
    assert again[0]["id"] == stored[0].id == "PR-1"


def test_critiquing_with_no_problems_says_what_to_do_first():
    r = client.post("/projects/empty/problems/critique")
    assert r.status_code == 409 and "synthesize" in r.json()["detail"]


# ---- one evidence item for the side panel ---------------------------------------------------

INTERVIEW = (b"Interviewer: Do you use the waitlist?\nAnanya: Yes, every week.\n"
             b"Interviewer: Anything else?\nAnanya: No.\n")


def test_an_answer_comes_with_its_question_and_a_plain_place():
    r = client.post("/projects/p/documents", files={"file": ("01_interview_ananya.txt", INTERVIEW, "text/plain")},
                    data={"source_type": "interview"})
    assert r.status_code == 200, r.text
    items = client.get("/projects/p/evidence").json()
    answer = next(e for e in items if e["text"].startswith("Yes, every week"))
    body = client.get(f"/projects/p/evidence/{answer['id']}").json()
    assert body["evidence"]["id"] == answer["id"]
    assert body["question"]["text"] == "Do you use the waitlist?"
    assert body["filename"] == "01_interview_ananya.txt" and body["file_index"] == 1
    assert body["where"].startswith("Ananya, 01_interview_ananya.txt, turn ")


def test_a_ticket_has_no_question_and_an_unknown_id_is_a_404():
    upload("p", "a.csv", TICKETS)
    body = client.get("/projects/p/evidence/T-1").json()
    assert body["question"] is None and body["where"] == "a.csv"
    assert client.get("/projects/p/evidence/NOPE").status_code == 404
