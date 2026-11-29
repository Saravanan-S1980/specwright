"""One prompt choice, in config. Every entry point must follow it.

If someone hard-codes a prompt name in the API route, the MCP server or the
eval runner, these tests fail. They run with the model mocked, so no API key.
"""

import importlib
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evals"))

import run_evals  # noqa: E402
from app import config  # noqa: E402
from app.main import EVIDENCE, app  # noqa: E402
from app.schemas import ProblemList  # noqa: E402
from app.stages import synthesize as stage  # noqa: E402
from mcp_server import server  # noqa: E402

CSV = "ticket_id,subject,body\nT-1,Late,Reminder came late\n"
# Not the default, so a hard-coded v4 can't pass by accident.
CONFIGURED = "synthesize_v2"


def configure_prompt(monkeypatch) -> dict:
    """Point config at CONFIGURED and record which system prompt reaches the model."""
    changed = replace(config.settings, synthesize_prompt=CONFIGURED)
    monkeypatch.setattr(stage, "settings", changed)
    monkeypatch.setattr(run_evals, "settings", changed)
    seen = {}

    def stub(model, system, user, output_model):
        seen["system"] = system
        return ProblemList(problems=[])

    monkeypatch.setattr(stage, "call_structured", stub)
    return seen


def test_default_prompt_is_v4():
    assert config.settings.synthesize_prompt == "synthesize_v4"


def test_env_var_overrides_the_default(monkeypatch):
    monkeypatch.setenv("SPECWRIGHT_SYNTHESIZE_PROMPT", CONFIGURED)
    try:
        assert importlib.reload(config).settings.synthesize_prompt == CONFIGURED
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_api_route_uses_the_configured_prompt(monkeypatch):
    seen = configure_prompt(monkeypatch)
    EVIDENCE.clear()
    client = TestClient(app)
    client.post("/projects/p/tickets", files={"file": ("t.csv", CSV.encode(), "text/csv")})
    assert client.post("/projects/p/synthesize").status_code == 200
    assert seen["system"] == stage.load_prompt(CONFIGURED)


def test_mcp_server_uses_the_configured_prompt(monkeypatch):
    seen = configure_prompt(monkeypatch)
    server.synthesize_tickets(CSV)
    assert seen["system"] == stage.load_prompt(CONFIGURED)


def test_eval_runner_defaults_to_the_configured_prompt(monkeypatch):
    configure_prompt(monkeypatch)
    assert run_evals.build_parser().parse_args([]).prompt == CONFIGURED
