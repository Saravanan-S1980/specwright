"""PATCH /projects/{id}/files/{n}: correct a detected type and re-parse the stored file."""

from fastapi.testclient import TestClient

from app.main import EVIDENCE, app

client = TestClient(app)

MEETING = (b"Asha: Support saw double bookings again this week.\n"
           b"Dev: I'll check the booking queue tonight.\n")
TICKETS = b"ticket_id,body\nT-1,Charged twice\n"


def setup_function():
    EVIDENCE.clear()


def upload(name, raw, source_type):
    r = client.post("/projects/p/documents", data={"source_type": source_type},
                    files={"file": (name, raw)})
    assert r.status_code == 200, r.text


def patch(n, source_type, project="p"):
    return client.patch(f"/projects/{project}/files/{n}", json={"source_type": source_type})


def test_a_wrong_type_is_corrected_and_the_file_is_parsed_again():
    upload("huddle.md", MEETING, "sop")  # the model called a meeting an SOP
    assert [e.id for e in EVIDENCE["p"]] == ["D01-P001"]  # one paragraph: not what we want
    r = patch(1, "transcript")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["source_type"] == "transcript" and body["added"] == 2
    assert [e.id for e in EVIDENCE["p"]] == ["M01-T001", "M01-T002"]
    assert EVIDENCE["p"][0].metadata["speaker"] == "Asha"
    assert EVIDENCE["p"][0].metadata["file_index"] == "1"  # still tagged with its file


def test_the_file_keeps_its_number_and_its_neighbours_stay_in_place():
    upload("t.csv", TICKETS, "ticket")
    upload("huddle.md", MEETING, "sop")
    upload("u.csv", b"ticket_id,body\nT-9,Font too small\n", "ticket")
    patch(2, "transcript")
    assert [e.id for e in EVIDENCE["p"]] == ["T-1", "M02-T001", "M02-T002", "T-9"]
    assert [(f["file_index"], f["source_type"]) for f in client.get("/projects/p/files").json()] == [
        (1, "ticket"), (2, "transcript"), (3, "ticket")]


def test_search_follows_the_correction():
    upload("huddle.md", MEETING, "sop")
    client.get("/projects/p/search", params={"q": "booking queue"})  # builds the index
    patch(1, "transcript")
    ids = [x["evidence"]["id"] for x in client.get(
        "/projects/p/search", params={"q": "double bookings"}).json()["results"]]
    assert ids[0] == "M01-T001" and "D01-P001" not in ids


def test_a_type_that_cannot_parse_the_file_changes_nothing():
    upload("huddle.md", MEETING, "sop")
    r = patch(1, "ticket")  # a .md file can't be a ticket export
    assert r.status_code == 422
    assert [e.id for e in EVIDENCE["p"]] == ["D01-P001"]
    assert client.get("/projects/p/files").json()[0]["source_type"] == "sop"


def test_unknown_file_and_unknown_type():
    upload("huddle.md", MEETING, "sop")
    assert patch(9, "transcript").status_code == 404
    assert patch(1, "poem").status_code == 422


def test_replace_file_refuses_an_id_that_another_file_owns():
    import pytest
    from app.schemas import Evidence, SourceType
    from app.store import DuplicateEvidenceError, EvidenceStore

    def ev(i):
        return Evidence(id=i, source_type=SourceType.ticket, text="x")

    store = EvidenceStore()
    store.add_file("p", [ev("A-1")], file_index=1, filename="a", source_type=SourceType.ticket)
    store.add_file("p", [ev("B-1")], file_index=2, filename="b", source_type=SourceType.ticket)
    with pytest.raises(DuplicateEvidenceError):
        store.replace_file("p", 2, [ev("A-1")], SourceType.idea)
    assert [e.id for e in store["p"]] == ["A-1", "B-1"]  # nothing changed
    store.replace_file("p", 2, [ev("B-1"), ev("B-2")], SourceType.idea)  # its own old ID is fine
    assert [e.id for e in store["p"]] == ["A-1", "B-1", "B-2"]
