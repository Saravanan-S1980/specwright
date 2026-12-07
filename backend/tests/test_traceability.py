"""Session 27: a tag on a prototype element back to the story, the criterion and the evidence (traceability.py).

No model and no browser: the lookup is plain code over a saved design and its PRD.
"""


import pytest
from fastapi.testclient import TestClient

from app import prototypes
from app.main import DESIGNS, PRDS, app
from app.prototypes import PrototypeStore
from app.stages.design import run_code_checks
from app.traceability import TRACER_JS, TRACER_NAME, build_trace, with_tracer
from tests.test_design import make_spec
from tests.test_design_accept import review
from tests.test_design_api import save_prd
from tests.test_prototype_api import FakeBuilder, accepted_design, prototypes_folder  # noqa: F401  (the folder fixture is used by name)

client = TestClient(app)


def saved(project="demo"):
    """The design and the scope it was written from, the way the API reads them."""
    accepted_design(project)
    design = DESIGNS.get(project, 1)
    return design, PRDS.get(project, design.prd_version).prd.scope


def test_a_story_comes_back_with_its_text_and_the_evidence_the_prd_saved_on_it():
    design, scope = saved()
    trace = build_trace(design, scope, ["FT-1.S2"], [])
    assert [s.id for s in trace.stories] == ["FT-1.S2"] and "front desk staff" in trace.stories[0].text
    assert trace.stories[0].evidence_ids == ["T-2"] and trace.evidence_ids == ["T-2"] and trace.evidence_note == ""


def test_a_criterion_comes_back_with_its_given_when_then_and_its_surface():
    design, scope = saved()
    c = build_trace(design, scope, ["FT-1.S1"], ["FT-1.AC3"]).criteria[0]
    assert (c.id, c.surface, c.feature_id) == ("FT-1.AC3", "message", "FT-1")
    assert "an SMS arrives within 5 minutes" in c.then and c.given.startswith("a booking")


def test_a_criterion_alone_shows_its_features_evidence_and_says_whose_it_is():
    design, scope = saved()
    trace = build_trace(design, scope, [], ["FT-1.AC1"])
    assert trace.evidence_ids == ["T-1", "T-2"]  # both stories' evidence, once each
    assert "carries no citations of its own" in trace.evidence_note


def test_evidence_is_listed_once_in_the_order_it_is_cited():
    design, scope = saved()
    trace = build_trace(design, scope, ["FT-1.S2", "FT-1.S1", "FT-1.S2"], [])
    assert [s.id for s in trace.stories] == ["FT-1.S2", "FT-1.S1"] and trace.evidence_ids == ["T-2", "T-1"]


def test_ids_that_are_not_in_the_design_are_listed_and_nothing_is_invented():
    design, scope = saved()
    trace = build_trace(design, scope, ["FT-9.S1", "FT-1.S7"], ["FT-1.AC99"])
    assert trace.unknown == ["FT-9.S1", "FT-1.S7", "FT-1.AC99"]
    assert trace.stories == [] and trace.criteria == [] and trace.evidence_ids == []


# ---- the route and the tracer script -------------------------------------------------------------------------------

@pytest.fixture
def built(monkeypatch):
    monkeypatch.setattr(prototypes, "build_prototype", FakeBuilder())
    accepted_design()
    client.post("/projects/demo/prototype")


def test_the_trace_route_answers_from_the_design_the_prototype_was_built_from(built):
    r = client.get("/projects/demo/prototype/trace", params={"story": ["FT-1.S1"], "ac": ["FT-1.AC2"]})
    assert r.status_code == 200
    body = r.json()
    assert body["design_version"] == 1 and body["stories"][0]["evidence_ids"] == ["T-1"] and body["criteria"][0]["id"] == "FT-1.AC2"


def test_the_trace_route_needs_a_built_prototype_and_caps_the_ids(built):
    assert client.get("/projects/other/prototype/trace").status_code == 404
    assert client.get("/projects/demo/prototype/trace", params={"story": [f"FT-1.S{n}" for n in range(60)]}).status_code == 400


def test_index_html_gets_the_tracer_and_the_tracer_is_served(built):
    index = client.get("/projects/demo/prototype/files/")
    assert f'<script src="{TRACER_NAME}"></script>' in index.text
    js = client.get(f"/projects/demo/prototype/files/{TRACER_NAME}")
    assert js.status_code == 200 and js.headers["content-type"].startswith("text/javascript") and "postMessage" in js.text


def test_the_files_may_be_read_by_a_sandboxed_page_but_not_connect_anywhere(built):
    h = client.get("/projects/demo/prototype/files/assets/app.js").headers
    assert h["access-control-allow-origin"] == "*" and "connect-src 'none'" in h["content-security-policy"]


def test_the_tracer_reads_tags_and_posts_text_and_calls_no_url():
    assert "fetch" not in TRACER_JS and "XMLHttpRequest" not in TRACER_JS and "http" not in TRACER_JS.replace("// Added by", "")
    for attribute in ("data-story", "data-ac", "data-step", "data-screen"):
        assert attribute in TRACER_JS


def test_with_tracer_adds_the_script_once():
    html = "<html><head><title>x</title></head><body></body></html>"
    once = with_tracer(html)
    assert once.count(TRACER_NAME) == 1 and with_tracer(once) == once and once.index(TRACER_NAME) < once.index("</head>")
    assert TRACER_NAME in with_tracer("<body>no head</body>")
