"""Session 24: the scripted server only starts on purpose and only on localhost."""

import pytest

from app.demo import scripted_server


def test_it_refuses_to_start_without_the_flag():
    with pytest.raises(SystemExit) as stop:
        scripted_server.check_allowed({})
    assert scripted_server.FLAG in str(stop.value)


@pytest.mark.parametrize("value", ["", "0", "true", "yes"])
def test_only_the_exact_value_1_counts(value):
    with pytest.raises(SystemExit):
        scripted_server.check_allowed({scripted_server.FLAG: value})


def test_the_flag_lets_it_start():
    scripted_server.check_allowed({scripted_server.FLAG: "1"})


def test_it_listens_on_localhost_and_has_no_way_to_change_that(monkeypatch):
    assert scripted_server.HOST == "127.0.0.1"
    monkeypatch.setenv(scripted_server.FLAG, "1")
    with pytest.raises(SystemExit):  # argparse: --host isn't an option
        scripted_server.main_cli(["--host", "0.0.0.0"])


def test_the_scripted_app_answers_from_a_fresh_database(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    # conftest has already pointed the database at a temp file and set the fakes. Build the app the way the launcher does.
    app = scripted_server.build_app(tmp_path, monkeypatch.setattr)
    client = TestClient(app)
    assert client.get("/projects").json() == []
    made = client.post("/projects", json={"name": "Scripted"}).json()
    assert made["id"] == "scripted"


def test_the_flag_switch_is_on_the_wrapper_not_the_real_app(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app as real_app

    client = TestClient(scripted_server.build_app(tmp_path, monkeypatch.setattr))
    assert client.post("/__replay/flag-prd", json={"on": True}).json() == {"flag_prd": True}
    assert "/__replay/flag-prd" not in {r.path for r in real_app.routes}
    assert client.post("/__replay/flag-prd", json={"on": "maybe"}).status_code == 422
