"""The search route, near-duplicate flags and index upkeep, through the real FastAPI app.

conftest.py swaps Voyage and the model for fakes, so nothing here needs a key.
The fake embeds a text as a bag of words: texts that share words are similar.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import EVIDENCE, app

client = TestClient(app)

TICKETS = (b"ticket_id,subject,body\n"
           b"T-1,Late reminder,The SMS reminder arrived after my appointment\n"
           b"T-2,Charged twice,I was charged twice for one visit\n"
           b"T-3,Promo,Promo code WELCOME10 was rejected at checkout\n")


def setup_function():
    EVIDENCE.clear()


def upload(project, name, raw, source_type="ticket"):
    r = client.post(f"/projects/{project}/documents", data={"source_type": source_type},
                    files={"file": (name, raw, "text/plain")})
    assert r.status_code == 200, r.text
    return r.json()


def search(project, q, k=10):
    return client.get(f"/projects/{project}/search", params={"q": q, "k": k})


# ---- search ----

def test_search_returns_ranked_evidence_with_scores():
    upload("p", "t.csv", TICKETS)
    r = search("p", "charged twice for a visit")
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "hybrid_rerank" and body["chunking"] == "contextual"
    assert [x["rank"] for x in body["results"]] == [1, 2, 3]
    assert body["results"][0]["evidence"]["id"] == "T-2"
    scores = [x["score"] for x in body["results"]]
    assert scores == sorted(scores, reverse=True)


def test_k_limits_the_results():
    upload("p", "t.csv", TICKETS)
    assert len(search("p", "reminder", k=2).json()["results"]) == 2


def test_search_needs_a_query_and_a_sane_k():
    upload("p", "t.csv", TICKETS)
    assert client.get("/projects/p/search").status_code == 422
    assert search("p", "", k=5).status_code == 422
    assert search("p", "reminder", k=0).status_code == 422
    assert search("p", "reminder", k=51).status_code == 422


def test_search_on_an_empty_project_is_404():
    assert search("nobody", "anything").status_code == 404


def test_each_file_is_searchable_after_its_own_upload():
    upload("p", "t.csv", TICKETS)
    upload("p", "ideas.txt", b"Idea: add a waitlist so patients can join a queue for a booked-out doctor.",
           "idea")
    ids = [x["evidence"]["id"] for x in search("p", "waitlist queue").json()["results"]]
    assert any(i.startswith("I02") for i in ids)  # the new file's item is found
    assert "T-1" in ids  # and the first file's items are still there


def test_a_deleted_file_never_comes_back_in_results():
    upload("p", "a.csv", TICKETS)
    upload("p", "b.csv", b"ticket_id,body\nT-9,Charged twice again by the app\n")
    assert client.delete("/projects/p/files/2").status_code == 200
    ids = [x["evidence"]["id"] for x in search("p", "charged twice").json()["results"]]
    assert "T-9" not in ids and "T-2" in ids


def test_deleting_every_file_leaves_nothing_to_search():
    upload("p", "a.csv", TICKETS)
    search("p", "reminder")  # make sure the index is built
    client.delete("/projects/p/files/1")
    assert search("p", "reminder").status_code == 404


def test_results_carry_no_trace_of_a_file_that_was_cleared_and_replaced():
    upload("p", "a.csv", TICKETS)
    search("p", "reminder")
    EVIDENCE.clear()  # file number 1 is free again
    upload("p", "other.csv", b"ticket_id,body\nZ-1,Font is too small for my father\n")
    ids = [x["evidence"]["id"] for x in search("p", "font").json()["results"]]
    assert ids == ["Z-1"]


def test_voyage_failing_on_search_is_503_and_the_next_search_recovers(fake_voyage):
    upload("p", "t.csv", TICKETS)
    real_rerank = fake_voyage.rerank

    def broken(*args, **kwargs):
        raise ConnectionError("voyage is down")

    fake_voyage.rerank = broken
    r = search("p", "reminder")
    assert r.status_code == 503 and "voyage is down" in r.json()["detail"]
    fake_voyage.rerank = real_rerank
    assert search("p", "reminder").status_code == 200


def test_upload_survives_voyage_being_down_and_search_heals_it(fake_voyage):
    real_embed = fake_voyage.embed

    def broken(*args, **kwargs):
        raise ConnectionError("voyage is down")

    fake_voyage.embed = broken
    body = upload("p", "t.csv", TICKETS)  # stored anyway
    assert body["added"] == 3 and body["near_duplicate_error"] is None  # first file: nothing to compare
    assert search("p", "reminder").status_code == 503  # index can't be built yet
    fake_voyage.embed = real_embed
    assert search("p", "reminder").status_code == 200  # retried, and it worked


def test_the_index_is_built_after_the_response_not_during_it(fake_voyage, offline_search):
    # The test client runs background tasks before returning, so by now it is built.
    upload("p", "t.csv", TICKETS)
    embedded = sum(len(call) for call in fake_voyage.embed_calls)
    assert embedded >= 3
    search("p", "reminder")
    assert sum(len(c) for c in fake_voyage.embed_calls) == embedded + 1  # only the query was new


# ---- near-duplicates ----

def test_first_upload_has_nothing_to_duplicate():
    body = upload("p", "t.csv", TICKETS)
    assert body["near_duplicates"] == [] and body["near_duplicate_count"] == 0
    assert body["near_duplicate_threshold"] == 0.9  # the value conftest sets


def test_a_copy_with_a_new_id_is_flagged_but_still_stored():
    upload("p", "a.csv", TICKETS)
    copy = (b"ticket_id,subject,body\nX-100,Charged twice,I was charged twice for one visit\n"
            b"X-101,Other,Tiny font on the booking page makes it hard to read\n")
    body = upload("p", "b.csv", copy)
    assert body["added"] == 2  # flagged, never rejected
    flagged = body["near_duplicates"]
    assert [(d["id"], d["duplicate_of"]) for d in flagged] == [("X-100", "T-2")]
    assert flagged[0]["similarity"] >= 0.9
    assert {e["id"] for e in client.get("/projects/p/evidence").json()} >= {"X-100", "X-101"}


def test_a_lightly_edited_copy_is_flagged():
    upload("p", "a.csv", TICKETS)
    edited = b"ticket_id,body\nX-1,charged TWICE for one visit!!\n"
    assert client.post("/projects/p/tickets", files={"file": ("b.csv", edited, "text/csv")}).json()[
        "near_duplicates"][0]["duplicate_of"] == "T-2"


def test_a_different_ticket_on_the_same_topic_is_not_flagged():
    upload("p", "a.csv", TICKETS)
    other = b"ticket_id,body\nX-1,Card was declined and then the clinic billed me again\n"
    assert upload("p", "b.csv", other)["near_duplicates"] == []


def test_repeats_inside_one_file_are_not_flagged():
    # Forty people reporting the same thing is signal, not a duplicate upload.
    twice = (b"ticket_id,body\nA-1,Reminder arrived after my visit\nA-2,Reminder arrived after my visit\n")
    assert upload("p", "a.csv", twice)["near_duplicates"] == []


def test_a_failed_duplicate_check_does_not_fail_the_upload(fake_voyage):
    upload("p", "a.csv", TICKETS)

    def broken(*args, **kwargs):
        raise ConnectionError("voyage is down")

    fake_voyage.embed = broken
    body = upload("p", "b.csv", b"ticket_id,body\nB-1,Something new entirely\n")
    assert body["added"] == 1 and body["near_duplicates"] == []
    assert "voyage is down" in body["near_duplicate_error"]


def test_interviewer_turns_and_one_word_answers_are_never_flagged():
    talk = b"Interviewer: How do you book?\nMaya: No.\n"
    upload("p", "a.txt", talk, "interview")
    again = b"Interviewer: How do you book?\nSam: No.\n"
    assert upload("p", "b.txt", again, "interview")["near_duplicates"] == []


def test_the_listed_duplicates_are_capped_but_the_count_is_complete(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "MAX_LISTED_DUPLICATES", 2)
    upload("p", "a.csv", TICKETS)
    body = upload("p", "b.csv", b"ticket_id,subject,body\nB-1,Charged twice,I was charged twice for one visit\n"
                  b"B-2,Late reminder,The SMS reminder arrived after my appointment\n"
                  b"B-3,Promo,Promo code WELCOME10 was rejected at checkout\n")
    assert body["near_duplicate_count"] == 3 and len(body["near_duplicates"]) == 2


@pytest.mark.parametrize("route", ["tickets", "documents"])
def test_both_upload_routes_report_near_duplicates(route):
    upload("p", "a.csv", TICKETS)
    r = client.post(f"/projects/p/{route}", data={"source_type": "ticket"} if route == "documents" else None,
                    files={"file": ("b.csv", b"ticket_id,body\nB-1,I was charged twice for one visit\n",
                                    "text/csv")})
    assert r.json()["near_duplicate_count"] == 1
