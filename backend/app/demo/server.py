"""The public demo API: Specwright in read-only replay mode. Session 30, ADR 0044.

    SPECWRIGHT_PUBLIC_DEMO=1 python -m app.demo.server          (Render runs exactly this; it reads $PORT)

It is the real FastAPI app with the scripted models of app/demo/replay.py, started on a fresh database that it fills
from saved eval runs, and then fenced so that nothing can change and nothing can cost money:

1. It refuses to start if any API key is set. The demo is meant to hold no secrets, so a key on the host is a mistake.
2. While it fills the database, every model, Voyage and builder call is answered from a saved run. When it is done,
   each of those entry points is swapped for one that raises, so a call that slipped past the next fence still can't spend.
3. Only GET, HEAD and OPTIONS get through. POST, PUT, PATCH and DELETE are answered with the "run it locally"
   message before any route sees them. So are the search route (it needs live Voyage embeddings) and websockets.

What it holds: CareSlot end to end (inputs, problems with the critic's verdicts, features, PRD, design, prototype) and
Ledgerly as far as it has saved runs: inputs and problems. Ledgerly never went through define, PRD or design, so there is
nothing saved to show for those tabs, and showing them would take live calls.
"""

import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

from app.demo import replay
from app.demo.scripted_server import install_scripted

FLAG = "SPECWRIGHT_PUBLIC_DEMO"
# Any of these on the host means someone could pay for a call. The demo stores no secrets, so it won't start with one.
KEY_VARS = ("SPECWRIGHT_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "VOYAGE_API_KEY")

MESSAGE = "Run Specwright locally to try this with your own inputs"
README_URL = "https://github.com/Saravanan-S1980/specwright#run-it-yourself"

# Said on a project's pages, so a visitor isn't left wondering why a tab is empty. The web app shows whatever is here.
PROJECT_NOTES = {
    "ledgerly": "Ledgerly stops at Problems in this demo. Only its synthesis runs were ever saved, so the tabs after Problems are empty.",
}

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

LEDGERLY = replay.REPO / "evals/datasets/expense_mixed_v1.1"
# The synthesis run the Ledgerly project shows: run 1 of the first v5 run on dataset v1.1 (10 of 10 found).
LEDGERLY_RUN = replay.REPO / "evals/results/2026-12-07T01-35-50Z_expense_mixed_v1.1_synthesize_v5_claude-sonnet-5-5_run1.json"


class DemoRefusal(RuntimeError):
    """Raised by every live entry point once the demo has been filled. A model, Voyage or the builder was asked for."""


def refuse(*args, **kwargs):
    raise DemoRefusal(f"The public demo can't make this call. {MESSAGE}.")


def check_allowed(env: dict[str, str]) -> None:
    """Exit with a message unless the demo flag is 1 and no API key is present."""
    if env.get(FLAG) != "1":
        sys.exit(f"Refusing to start. This server answers from saved eval runs and is meant for the public demo. Set {FLAG}=1.")
    present = [name for name in KEY_VARS if env.get(name)]
    if present:
        sys.exit(f"Refusing to start: {', '.join(present)} is set. The public demo must hold no keys. Remove it from this host.")


class _Recorder:
    """Passed where `setattr` goes, so we learn which entry points the replay took over, without keeping a second list of them."""

    def __init__(self, real: Callable) -> None:
        self.real, self.calls = real, []

    def __call__(self, obj, name, value):
        self.calls.append((obj, name))
        self.real(obj, name, value)


# The names the replay swaps that reach a model or the builder. (The others are trace paths and settings.)
LIVE_NAMES = {"call_structured", "call_with_tools", "build_prototype"}


def lock(recorded: list, setattr: Callable) -> list[str]:
    """Swap every live entry point for `refuse`. Returns what was locked, as "module.name", so a test can list them."""
    from app import llm
    from app.agents import prototype_builder
    from app.retrieval import embed

    locked = []
    for obj, name in recorded:
        if name in LIVE_NAMES:
            setattr(obj, name, refuse)
            locked.append(f"{obj.__name__}.{name}")
    # The same names where they are defined, in case something imports them straight from there.
    for module, names in ((llm, ("call_structured", "call_with_tools", "call_text_with_document", "_get_client", "Anthropic")),
                          (embed, ("_get_client",)), (prototype_builder, ("build_prototype",))):
        for name in names:
            setattr(module, name, refuse)
            locked.append(f"{module.__name__}.{name}")
    return locked


def _wait_for_index(client, project: str, timeout: float = 60) -> None:
    """Uploads are indexed in the background. The Inputs tab shows "indexing" until that is done, so wait for "ready"."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if all(f["status"] != "indexing" for f in client.get(f"/projects/{project}/files").json()):
            return
        time.sleep(0.05)
    raise RuntimeError(f"Project {project!r} was still indexing after {timeout} seconds")


def _upload(client, project: str, files: list[Path]) -> None:
    for path in files:
        r = client.post(f"/projects/{project}/documents", files={"file": (path.name, path.read_bytes())})
        assert r.status_code == 200, (path.name, r.text)
    _wait_for_index(client, project)


def seed_careslot(client, scripted) -> None:
    """The whole CareSlot path, through the real routes, answered by the saved runs (the same path test_replay_pipeline.py walks)."""
    client.post("/projects", json={"name": "CareSlot"}).raise_for_status()
    _upload(client, "careslot", replay.dataset_files())
    assert client.post("/projects/careslot/synthesize").status_code == 200
    assert client.post("/projects/careslot/problems/critique").status_code == 200
    ids = [a.replace("FT-", "PR-") for a in replay.ACCEPTED]
    assert client.post("/projects/careslot/features", json={"problem_ids": ids}).status_code == 200
    for feature_id in replay.ACCEPTED:
        assert client.patch(f"/projects/careslot/features/{feature_id}", json={"status": "accepted"}).status_code == 200
    # The second gate: every accepted feature needs an accepted spec before the PRD. Reviewed through the same routes the Spec tab uses.
    for feature_id in replay.ACCEPTED:
        spec = client.post(f"/projects/careslot/features/{feature_id}/spec")
        assert spec.status_code == 200, spec.text
        replay.review_and_accept_spec(client, "careslot", feature_id, spec.json())
    assert client.post("/projects/careslot/prd").status_code == 200
    assert client.post("/projects/careslot/prd/1/accept").status_code == 200
    assert client.post("/projects/careslot/design").status_code == 200
    assert client.post("/projects/careslot/design/1/accept").status_code == 200
    assert client.post("/projects/careslot/prototype").status_code == 202  # the replay copies a saved real build; the background task has finished when this returns


def seed_ledgerly(client, scripted) -> None:
    """Ledgerly's inputs and the problems the saved v5 synthesis run found. That run is all there is: nothing was ever defined from it."""
    import json

    from app.schemas import Problem

    manifest = json.loads((LEDGERLY / "manifest.json").read_text(encoding="utf-8"))["files"]
    clinic = scripted.manifest, scripted.problems  # the replay answers for CareSlot; put it back when we are done
    scripted.manifest = {f["file"]: f["source_type"] for f in manifest}
    scripted.problems = [Problem(**p).model_dump() for p in json.loads(LEDGERLY_RUN.read_text(encoding="utf-8"))["problems"]]
    try:
        client.post("/projects", json={"name": "Ledgerly"}).raise_for_status()
        _upload(client, "ledgerly", [LEDGERLY / "files" / f["file"] for f in manifest])  # manifest order: file numbers are part of the evidence IDs
        assert client.post("/projects/ledgerly/synthesize").status_code == 200
    finally:
        scripted.manifest, scripted.problems = clinic


class ReadOnly:
    """Answer anything but a plain read with the demo message, before the app sees it. Plain ASGI, so no route can be missed."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        if scope["type"] == "http" and (scope["method"] not in SAFE_METHODS or scope["path"].endswith("/search")):
            from fastapi.responses import JSONResponse

            await JSONResponse({"detail": MESSAGE, "demo": True, "readme": README_URL}, status_code=403)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def build_app(workdir: Path, setattr=setattr):
    """The demo: the real API, filled from saved runs, locked, and read-only. Returns `(app, locked)`.

    `setattr` is the builtin for the launcher and `monkeypatch.setattr` in a test, like scripted_server.build_app.
    """
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    recorder = _Recorder(setattr)
    api, scripted = install_scripted(workdir, recorder)
    with TestClient(api) as client:  # `with` runs the app's startup, which indexes in the background like the real server
        seed_ledgerly(client, scripted)
        seed_careslot(client, scripted)  # last, so the project list (newest change first) opens on the full demo
    locked = lock(recorder.calls, setattr)

    outer = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @outer.get("/demo")
    def demo() -> dict:
        """Tells the web app this is the public demo, and what to say when a button can't work."""
        return {"demo": True, "message": MESSAGE, "readme": README_URL, "project_notes": PROJECT_NOTES}

    outer.mount("/", api)  # everything else is the real API
    return ReadOnly(outer), locked


def main_cli() -> None:
    check_allowed(dict(os.environ))
    import uvicorn

    with tempfile.TemporaryDirectory(prefix="specwright-demo-") as tmp:
        app, _ = build_app(Path(tmp))
        # 0.0.0.0 because Render reaches the service from outside the container. The fences above are what make that safe.
        uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), log_level="warning")


if __name__ == "__main__":
    main_cli()
