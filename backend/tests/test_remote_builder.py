"""Session 30: the prototype builder as its own service (app/builder_service.py) and the API's client for it (agents/remote_builder.py).

No agent runs here. The service's `build_prototype` is replaced by a fake, and the client talks to the service in-process
(Starlette's test client is an httpx client, so it can be handed to the real client function).
"""

import dataclasses
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import builder_service, prototypes
from app.agents import remote_builder
from app.agents.prototype_builder import BuildReport
from app.stages.prd import ScopeItem
from tests.test_design import make_spec


class FakeBuild:
    def __init__(self):
        self.calls = []

    def __call__(self, spec, scope, out_dir, *, project_id, design_version):
        self.calls.append({"spec": spec, "scope": scope, "out_dir": out_dir, "project_id": project_id, "design_version": design_version})
        return BuildReport(project_id=project_id, design_version=design_version, outcome="finished", stop_reason="success", turns=7, cost_usd=0.5, output="done")


@pytest.fixture
def service(monkeypatch, tmp_path):
    fake = FakeBuild()
    monkeypatch.setattr(builder_service, "build_prototype", fake)
    monkeypatch.setattr(builder_service, "prototype_dir", lambda project_id, version: prototypes.prototype_dir(project_id, version))
    monkeypatch.setattr(prototypes, "settings", dataclasses.replace(prototypes.settings, prototypes_dir=str(tmp_path / "prototypes")))
    return TestClient(builder_service.app, base_url="http://builder:9000"), fake


def scope_of(spec) -> list[ScopeItem]:
    return [ScopeItem(feature_id="FT-1", title="Reminders", user_stories=[], acceptance_criteria=[])]


def test_the_client_sends_the_design_and_gets_the_report_back(service):
    http, fake = service
    spec = make_spec()
    report = remote_builder.remote_build_prototype(spec, scope_of(spec), "ignored", project_id="careslot", design_version=2, http=http)
    assert report.turns == 7 and report.cost_usd == 0.5 and report.project_id == "careslot" and report.design_version == 2
    (call,) = fake.calls
    assert call["spec"] == spec and call["scope"] == scope_of(spec)  # the same design arrived, field for field
    assert str(call["out_dir"]).endswith("prototypes/careslot/design-v2")  # the builder picks the folder from its own settings


def test_an_unsafe_project_id_is_refused_by_the_builder(service):
    http, fake = service
    spec = make_spec()
    with pytest.raises(RuntimeError, match="answered 400.*can't be used as a folder name"):
        remote_builder.remote_build_prototype(spec, scope_of(spec), "ignored", project_id="../etc", design_version=1, http=http)
    assert fake.calls == []


def test_a_second_build_hears_busy_and_the_first_is_not_disturbed(service):
    http, fake = service
    spec = make_spec()
    assert builder_service._one_build_at_a_time.acquire(blocking=False)  # a build is running
    try:
        with pytest.raises(RuntimeError, match="answered 409.*already building"):
            remote_builder.remote_build_prototype(spec, scope_of(spec), "ignored", project_id="careslot", design_version=1, http=http)
    finally:
        builder_service._one_build_at_a_time.release()
    assert fake.calls == []
    remote_builder.remote_build_prototype(spec, scope_of(spec), "ignored", project_id="careslot", design_version=1, http=http)  # free again
    assert len(fake.calls) == 1


def test_the_lock_is_released_when_a_build_crashes(service, monkeypatch):
    http, _ = service
    spec = make_spec()

    def crash(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(builder_service, "build_prototype", crash)
    with pytest.raises(Exception):
        TestClient(builder_service.app, raise_server_exceptions=True).post(
            "/build", json={"project_id": "p", "design_version": 1, "spec": spec.model_dump(mode="json"), "scope": []})
    assert builder_service._one_build_at_a_time.acquire(blocking=False)  # not stuck "busy" for ever
    builder_service._one_build_at_a_time.release()


def test_a_bad_request_body_is_a_422(service):
    http, _ = service
    assert http.post("/build", json={"project_id": "p"}).status_code == 422
    assert http.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("url,expected", [(None, "local"), ("http://builder:9000", "remote")])
def test_run_build_uses_the_builder_service_only_when_a_url_is_set(monkeypatch, tmp_path, url, expected):
    """With no URL the build runs in this process, as it always has. With one, it goes to the builder container."""
    seen = []

    def stand_in(name):
        def build(spec, scope, out_dir, *, project_id, design_version):
            seen.append(name)
            return BuildReport(output="")
        return build

    monkeypatch.setattr(prototypes, "build_prototype", stand_in("local"))
    monkeypatch.setattr(prototypes, "remote_build_prototype", stand_in("remote"))
    monkeypatch.setattr(prototypes, "settings", dataclasses.replace(prototypes.settings, builder_url=url, prototypes_dir=str(tmp_path)))
    designs = SimpleNamespace(get=lambda project, version: SimpleNamespace(spec="spec", prd_version=1))
    prds = SimpleNamespace(get=lambda project, version: SimpleNamespace(prd=SimpleNamespace(scope=[])))
    row = SimpleNamespace(finish=lambda *a: seen.append("finished"), fail=lambda *a: seen.append(f"failed: {a}"))
    prototypes.run_build(designs, prds, row, "careslot", 1)
    assert seen == [expected, "finished"]
