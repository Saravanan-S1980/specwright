"""Session 30: the public demo can't reach a live model, Voyage or the prototype builder, and can't change anything.

The demo (app/demo/server.py) is the real API answering from saved runs. These tests are the proof that "read-only,
no keys, no cost" holds. They build the demo with every live entry point set to a trap, then send a request to every
route the real API has, so a route added later is covered without anyone remembering to add it here.
"""

import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from app import llm, main, prototypes
from app.agents import prototype_builder
from app.retrieval import embed
from app.demo import server as demo_server

KEYS = demo_server.KEY_VARS


# ---- the start-up guard ----

def test_it_refuses_to_start_without_the_flag():
    with pytest.raises(SystemExit) as stop:
        demo_server.check_allowed({})
    assert demo_server.FLAG in str(stop.value)


@pytest.mark.parametrize("value", ["", "0", "true", "yes"])
def test_only_the_exact_value_1_counts(value):
    with pytest.raises(SystemExit):
        demo_server.check_allowed({demo_server.FLAG: value})


@pytest.mark.parametrize("key", KEYS)
def test_it_refuses_to_start_when_any_key_is_on_the_host(key):
    """No secrets on the demo host. If one is there by mistake, the demo says so and stays down."""
    with pytest.raises(SystemExit) as stop:
        demo_server.check_allowed({demo_server.FLAG: "1", key: "sk-whatever"})
    assert key in str(stop.value)


def test_the_flag_with_no_keys_lets_it_start():
    demo_server.check_allowed({demo_server.FLAG: "1"})


# ---- the built demo ----

@pytest.fixture
def traps(monkeypatch):
    """Every way a live call starts, set to record that it was reached. The demo is built and walked with these in place."""
    reached: list[str] = []

    def trap(name):
        def reached_it(*args, **kwargs):
            reached.append(name)
            raise AssertionError(f"The demo reached {name}")
        return reached_it

    import claude_agent_sdk
    import voyageai

    monkeypatch.setattr(llm, "Anthropic", trap("anthropic.Anthropic"))  # every model call starts by building one
    monkeypatch.setattr(voyageai, "Client", trap("voyageai.Client"))  # so does every embedding and rerank call
    monkeypatch.setattr(claude_agent_sdk, "query", trap("claude_agent_sdk.query"))  # the builder's harness
    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", trap("claude_agent_sdk.ClaudeSDKClient"))
    monkeypatch.setattr(subprocess, "run", trap("subprocess.run"))  # the builder's npm and browser commands
    monkeypatch.setattr(subprocess, "Popen", trap("subprocess.Popen"))
    return reached


@pytest.fixture
def demo(tmp_path, monkeypatch, traps):
    app, locked = demo_server.build_app(tmp_path, monkeypatch.setattr)
    return TestClient(app), locked


def _fill(path: str) -> str:
    """A real-looking URL for a route's path template."""
    values = {"project_id": "careslot", "feature_id": "FT-1", "file_index": "1", "version": "1", "evidence_id": "I01-R001", "file_path": ""}
    return re.sub(r"\{(\w+)(?::path)?\}", lambda m: values[m.group(1)], path)


def _routes(methods: set[str]) -> list[tuple[str, str]]:
    return sorted((m, r.path) for r in main.app.routes if hasattr(r, "methods") for m in r.methods & methods
                  if r.path not in ("/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"))


def test_the_route_walk_is_not_empty():
    """Guards the two tests below: if the route table can't be read, they would pass on nothing."""
    assert len(_routes({"GET"})) >= 10 and len(_routes({"POST", "PUT", "PATCH", "DELETE"})) >= 10


def test_every_write_route_is_refused_with_the_run_locally_message(demo, traps):
    client, _ = demo
    wrong = []
    for method, path in _routes({"POST", "PUT", "PATCH", "DELETE"}):  # one demo build for the whole walk: building it takes seconds
        r = client.request(method, _fill(path))
        if r.status_code != 403 or r.json() != {"detail": demo_server.MESSAGE, "demo": True, "readme": demo_server.README_URL}:
            wrong.append((method, path, r.status_code))
    assert wrong == []
    assert traps == []


def test_every_read_route_answers_without_touching_a_live_call(demo, traps):
    client, _ = demo
    wrong = []
    for method, path in _routes({"GET"}):
        r = client.get(_fill(path), params={"q": "reminders"})
        # 404: nothing saved there (Ledgerly has no PRD). 403: search only, see the test below.
        if r.status_code not in (200, 403, 404):
            wrong.append((path, r.status_code, r.text[:100]))
    assert wrong == []
    assert traps == []


def test_search_is_refused_because_it_needs_live_embeddings(demo):
    client, _ = demo
    r = client.get("/projects/careslot/search", params={"q": "reminders"})
    assert r.status_code == 403 and r.json()["detail"] == demo_server.MESSAGE


def test_a_write_to_a_path_the_app_does_not_have_is_refused_too(demo):
    """The fence is in front of the router, so it doesn't depend on a route existing."""
    client, _ = demo
    assert client.post("/projects/careslot/anything-new").status_code == 403
    assert client.delete("/projects/careslot").status_code == 403


def test_the_test_only_switch_of_the_scripted_server_is_not_in_the_demo(demo):
    client, _ = demo
    r = client.post("/__replay/flag-prd", json={"on": True})
    assert r.status_code == 403  # the fence, not a route: there is no such route to find


def test_the_building_and_seeding_reached_no_live_call(demo, traps):
    """Filling the demo ran the whole pipeline. Every step was answered from a saved run."""
    assert traps == []


def test_every_live_entry_point_raises_once_the_demo_is_built(demo):
    from app.stages import synthesize

    _, locked = demo
    for call in (lambda: synthesize.call_structured(model="m", system="s", user="u", output_model=object),
                 lambda: prototypes.build_prototype(None, None, None, project_id="p", design_version=1),
                 lambda: prototype_builder.build_prototype(None, None, None, project_id="p", design_version=1),
                 lambda: llm.call_with_tools("m", "s", [], []),
                 lambda: llm._get_client(),
                 lambda: embed._get_client()):
        with pytest.raises(demo_server.DemoRefusal):
            call()
    assert "app.prototypes.build_prototype" in locked and "app.stages.prd.call_structured" in locked


def test_it_serves_what_the_saved_runs_hold(demo):
    client, _ = demo
    assert client.get("/demo").json() == {"demo": True, "message": demo_server.MESSAGE, "readme": demo_server.README_URL,
                                          "project_notes": demo_server.PROJECT_NOTES}
    assert [p["id"] for p in client.get("/projects").json()] == ["careslot", "ledgerly"]  # CareSlot first: it has every tab
    assert len(client.get("/projects/careslot/problems").json()) == 13
    assert len(client.get("/projects/careslot/features").json()) == 5
    assert client.get("/projects/careslot/prd").json()["accepted"]
    specs = client.get("/projects/careslot/specs").json()  # Session 33: the demo shows the Spec tab with every spec reviewed and accepted
    assert len(specs) == 5 and all(s["accepted"] for s in specs)
    assert len(client.get("/projects/careslot/design").json()["spec"]["screens"]) == 11
    built = client.get("/projects/careslot/prototype").json()
    assert built["status"] == "ready" and built["url"]
    assert client.get(built["url"]).status_code == 200
    # Ledgerly stops where its saved runs stop.
    assert len(client.get("/projects/ledgerly/problems").json()) == 10
    assert client.get("/projects/ledgerly/features").json() == []
    assert client.get("/projects/ledgerly/prd").status_code == 404
    assert client.get("/projects/ledgerly/design").status_code == 404


def test_an_evidence_citation_opens(demo):
    client, _ = demo
    first = client.get("/projects/careslot/problems").json()[0]["problem"]["evidence_ids"][0]
    r = client.get(f"/projects/careslot/evidence/{first}")
    assert r.status_code == 200 and r.json()["evidence"]["id"] == first


def test_the_prototype_trace_panel_answers(demo):
    client, _ = demo
    r = client.get("/projects/careslot/prototype/trace", params={"story": "FT-1.S1", "ac": "FT-1.AC1"})
    assert r.status_code == 200 and r.json()["stories"]


def test_the_hosting_files_hold_no_secrets():
    """Render's blueprint is read by anyone who reads the repo. It names no key, and asks for none to be filled in."""
    from app.demo.replay import REPO

    blueprint = (REPO / "render.yaml").read_text(encoding="utf-8")
    assert "sync: false" not in blueprint and "value: sk-" not in blueprint
    assert not re.search(r"key:\s*\S*(API_KEY|TOKEN|SECRET)", blueprint, re.I)
    assert "SPECWRIGHT_PUBLIC_DEMO" in blueprint
