"""The default cache folders are fixed paths inside backend/, so the server works from any folder.

Claude Desktop starts the MCP server from a folder we don't control. Before this, the caches defaulted to a
relative path (".cache/embeddings"), so the server wrote them, and looked for them, wherever it was started.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from app.config import BACKEND_DIR, DEFAULT_CONTEXT_CACHE, DEFAULT_EMBED_CACHE

# What a server started from a different folder runs. It builds the real app, answers two requests, and reports
# where its two caches would go. Nothing here calls a model: /health and /projects never do.
PROBE = """
import json
from fastapi.testclient import TestClient
from app.main import app
from app.retrieval.contextualize import Contextualizer
from app.retrieval.embed import Embedder

client = TestClient(app)
print(json.dumps({
    "health": client.get("/health").json(),
    "projects": client.get("/projects").status_code,
    "embed": str(Embedder()._cache_path("x", "document")),
    "context": str(Contextualizer()._cache_path("doc", "chunk")),
}))
"""


def test_cache_defaults_are_absolute_paths_inside_backend():
    for default in (DEFAULT_EMBED_CACHE, DEFAULT_CONTEXT_CACHE):
        assert Path(default).is_absolute()
        assert Path(default).is_relative_to(BACKEND_DIR / ".cache")
    assert DEFAULT_EMBED_CACHE.endswith(os.path.join(".cache", "embeddings"))
    assert DEFAULT_CONTEXT_CACHE.endswith(os.path.join(".cache", "contexts"))


def test_the_server_works_when_started_from_another_folder(tmp_path):
    elsewhere = tmp_path / "somewhere_else"
    elsewhere.mkdir()
    # Start from the real defaults: drop the two cache overrides, and give the run its own empty database.
    env = {k: v for k, v in os.environ.items() if k not in ("SPECWRIGHT_EMBED_CACHE", "SPECWRIGHT_CONTEXT_CACHE")}
    env["SPECWRIGHT_DATABASE_URL"] = f"sqlite:///{tmp_path / 'probe.db'}"
    env["PYTHONPATH"] = str(BACKEND_DIR)  # find `app` without being inside backend/

    run = subprocess.run([sys.executable, "-c", PROBE], cwd=elsewhere, env=env, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr
    out = json.loads(run.stdout.strip().splitlines()[-1])

    assert out["health"] == {"status": "ok"} and out["projects"] == 200
    assert Path(out["embed"]).is_relative_to(BACKEND_DIR / ".cache" / "embeddings")
    assert Path(out["context"]).is_relative_to(BACKEND_DIR / ".cache" / "contexts")
    assert list(elsewhere.iterdir()) == []  # it left nothing behind in the folder it was started from
