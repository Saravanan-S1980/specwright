from fastapi.testclient import TestClient

from app.main import EVIDENCE, app

client = TestClient(app)


def setup_function():
    EVIDENCE.clear()


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_tickets_and_list():
    csv = b"ticket_id,subject,body\nT-1,Late reminder,Reminder came after my visit\n"
    r = client.post("/projects/demo/tickets", files={"file": ("t.csv", csv, "text/csv")})
    assert r.status_code == 200
    assert r.json()["added"] == 1

    listed = client.get("/projects/demo/evidence").json()
    assert listed[0]["id"] == "T-1"


def test_upload_bad_csv_returns_422():
    r = client.post("/projects/demo/tickets", files={"file": ("t.csv", b"foo\nbar\n", "text/csv")})
    assert r.status_code == 422


CSV = b"ticket_id,subject,body\nT-1,Late reminder,Reminder came after my visit\n"


def test_same_file_twice_is_409_and_names_the_first_file():
    client.post("/projects/dup/tickets", files={"file": ("a.csv", CSV, "text/csv")})
    # Different file name, same bytes: still a repeat.
    r = client.post("/projects/dup/tickets", files={"file": ("renamed.csv", CSV, "text/csv")})
    assert r.status_code == 409
    assert "file 1" in r.json()["detail"]
    assert len(EVIDENCE["dup"]) == 1  # nothing was double-counted


def test_repeat_on_documents_route_skips_the_classifier():
    note = b"Maya: The reminder came late.\nSam: Same for me.\n"
    first = client.post("/projects/dup2/documents", data={"source_type": "interview"},
                        files={"file": ("n.txt", note, "text/plain")})
    assert first.status_code == 200
    # No source_type and no model mock: if this reached classify() it would fail differently.
    r = client.post("/projects/dup2/documents", files={"file": ("n_copy.txt", note, "text/plain")})
    assert r.status_code == 409
    assert "file 1" in r.json()["detail"]


def test_edited_file_is_not_a_repeat_and_deleted_file_can_return():
    client.post("/projects/dup3/tickets", files={"file": ("a.csv", CSV, "text/csv")})
    edited = CSV + b"T-2,Other,Something else broke\n"
    assert client.post("/projects/dup3/tickets",
                       files={"file": ("a.csv", edited, "text/csv")}).status_code == 200
    client.delete("/projects/dup3/files/1")
    again = client.post("/projects/dup3/tickets", files={"file": ("a.csv", CSV, "text/csv")})
    assert again.status_code == 200
    assert again.json()["file_index"] == 3  # numbers are never reused
