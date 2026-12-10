"""One data folder for chat and the web app (Session 37, ADR 0051).

SPECWRIGHT_DATA_DIR sets the database and both caches together. Settings are read when the program starts, so each check runs
in a fresh Python process with its own environment. No model is called.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from app.config import BACKEND_DIR

ROOT = BACKEND_DIR.parent
SETTING_NAMES = ("SPECWRIGHT_DATA_DIR", "SPECWRIGHT_DATABASE_URL", "SPECWRIGHT_EMBED_CACHE", "SPECWRIGHT_CONTEXT_CACHE")


def run(code: str, cwd: Path, **env) -> str:
    """Run `code` in a new Python with exactly these settings. Returns what it printed on its last line."""
    clean = {k: v for k, v in os.environ.items() if k not in SETTING_NAMES}
    clean["PYTHONPATH"] = os.pathsep.join([str(BACKEND_DIR), str(ROOT)])
    done = subprocess.run([sys.executable, "-c", code], cwd=cwd, env={**clean, **env}, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().splitlines()[-1]


SHOW_SETTINGS = "import json; from app.config import settings; print(json.dumps([settings.database_url, settings.embed_cache_dir, settings.context_cache_dir]))"


def test_one_setting_moves_the_database_and_both_caches(tmp_path):
    folder = tmp_path / "My Specwright"
    database, embed, context = json.loads(run(SHOW_SETTINGS, tmp_path, SPECWRIGHT_DATA_DIR=str(folder)))
    assert Path(database.removeprefix("sqlite:///")) == folder.resolve() / "specwright.db"
    assert Path(embed) == folder.resolve() / "cache" / "embeddings"
    assert Path(context) == folder.resolve() / "cache" / "contexts"


def test_without_the_setting_nothing_changes(tmp_path):
    database, embed, context = json.loads(run(SHOW_SETTINGS, tmp_path))
    assert Path(database.removeprefix("sqlite:///")) == BACKEND_DIR / ".data" / "specwright.db"
    assert Path(embed) == BACKEND_DIR / ".cache" / "embeddings" and Path(context) == BACKEND_DIR / ".cache" / "contexts"


def test_an_unfilled_claude_desktop_placeholder_counts_as_not_set(tmp_path):
    database, _, _ = json.loads(run(SHOW_SETTINGS, tmp_path, SPECWRIGHT_DATA_DIR="${user_config.data_dir}"))
    assert Path(database.removeprefix("sqlite:///")) == BACKEND_DIR / ".data" / "specwright.db"


def test_a_specific_setting_still_wins_over_the_data_folder(tmp_path):
    elsewhere = tmp_path / "elsewhere.db"
    database, embed, _ = json.loads(run(SHOW_SETTINGS, tmp_path, SPECWRIGHT_DATA_DIR=str(tmp_path / "data"),
                                        SPECWRIGHT_DATABASE_URL=f"sqlite:///{elsewhere}"))
    assert Path(database.removeprefix("sqlite:///")) == elsewhere
    assert Path(embed) == (tmp_path / "data").resolve() / "cache" / "embeddings"  # the others still follow the folder


def test_the_extension_settings_and_the_one_setting_agree(tmp_path):
    """The manifest still spells out each path. They must be the same places SPECWRIGHT_DATA_DIR gives, or chat and the web app would differ."""
    env = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))["server"]["mcp_config"]["env"]
    folder = tmp_path / "data"
    spelled_out = {k: v.replace("${user_config.data_dir}", str(folder)) for k, v in env.items() if "data_dir" in v}
    from_the_one_setting = json.loads(run(SHOW_SETTINGS, tmp_path, SPECWRIGHT_DATA_DIR=str(folder)))
    assert Path(spelled_out["SPECWRIGHT_DATABASE_URL"].removeprefix("sqlite:///")) == Path(from_the_one_setting[0].removeprefix("sqlite:///"))
    assert Path(spelled_out["SPECWRIGHT_EMBED_CACHE"]) == Path(from_the_one_setting[1])
    assert Path(spelled_out["SPECWRIGHT_CONTEXT_CACHE"]) == Path(from_the_one_setting[2])


CHAT = """
# What Claude Desktop does through the MCP server: make a project and load a file into it.
import json
from mcp_server import server
from app.schemas import SourceType

made = server.create_project("Refund requests")
server._load(server._project(), "maya.txt", b"Interviewer: Hi?\\nMaya: I type the insurance number twice.\\n", SourceType.interview)
print(json.dumps(made["project"]))
"""

WEB = """
# What the web app asks for when you open it: the list of projects, then the files in one.
import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
projects = client.get("/projects").json()
files = client.get(f"/projects/{projects[0]['id']}/files").json() if projects else None
print(json.dumps({"projects": projects, "files": files}))
"""


def test_a_project_made_in_chat_is_in_the_web_app(tmp_path):
    folder = tmp_path / "shared"
    # Two separate programs, each started from a different working folder, pointed at one data folder.
    chat_cwd, web_cwd = tmp_path / "chat", tmp_path / "web"
    chat_cwd.mkdir(), web_cwd.mkdir()
    made = json.loads(run(CHAT, chat_cwd, SPECWRIGHT_DATA_DIR=str(folder)))
    assert made == {"id": "refund-requests", "name": "Refund requests"}

    seen = json.loads(run(WEB, web_cwd, SPECWRIGHT_DATA_DIR=str(folder)))
    assert [(p["id"], p["name"], p["files"]) for p in seen["projects"]] == [("refund-requests", "Refund requests", 1)]
    assert [f["filename"] for f in seen["files"]] == ["maya.txt"]  # and the file chat loaded is listed
    assert (folder / "specwright.db").exists()
    assert list(web_cwd.iterdir()) == [] and list(chat_cwd.iterdir()) == []  # neither program wrote into the folder it started in


def test_without_the_shared_folder_the_web_app_does_not_see_chats_projects(tmp_path):
    """The failure the brief describes: chat wrote to its own folder, so the web app saw nothing."""
    made = json.loads(run(CHAT, tmp_path, SPECWRIGHT_DATA_DIR=str(tmp_path / "chat-data")))
    assert made["id"] == "refund-requests"
    other = json.loads(run(WEB, tmp_path, SPECWRIGHT_DATA_DIR=str(tmp_path / "web-data")))
    assert other["projects"] == []
