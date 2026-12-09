"""The prototype builder as a small web service of its own. Session 30, ADR 0044.

    uvicorn app.builder_service:app --host 0.0.0.0 --port 9000      (docker compose runs this, in the `builder` container)

The builder is the one part of Specwright that runs code a model wrote. ADR 0038 fenced it with a hook of our own, and
said what was missing: an OS-level wall. This service is how a self-hosted install gets one. It runs in a container that
has no route to the internet except through a proxy that allows the npm registry and the model API, and nothing else in
Specwright runs there. The API container only talks to it over HTTP (agents/remote_builder.py).

It has two routes and no state. It builds one prototype at a time, because the browser and `npm` are heavy and a second
caller should hear "busy" instead of slowing the first.

It trusts its caller, because docker compose puts it on a network only the API and the MCP server can reach and publishes no
port for it. Don't expose it more widely: anyone who can POST here can spend the model key it holds.
"""

import threading

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.agents.prototype_builder import BuildReport, build_prototype
from app.prototypes import UnsafeProjectIdError, prototype_dir
from app.stages.design import DesignSpec
from app.stages.prd import ScopeItem

app = FastAPI(title="Specwright builder", version="0.1.0")
_one_build_at_a_time = threading.Lock()


class BuildRequest(BaseModel):
    project_id: str
    design_version: int
    spec: DesignSpec
    scope: list[ScopeItem]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/build")
def build(request: BuildRequest) -> BuildReport:
    """Build the prototype for this design. Blocks for minutes, then returns the report (the files are on the shared volume)."""
    try:
        out_dir = prototype_dir(request.project_id, request.design_version)  # the ID came from a URL, so this checks it
    except UnsafeProjectIdError as exc:
        raise HTTPException(400, str(exc)) from exc
    if not _one_build_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "This builder is already building a prototype. Try again when it has finished.")
    try:
        return build_prototype(request.spec, request.scope, out_dir, project_id=request.project_id, design_version=request.design_version)
    finally:
        _one_build_at_a_time.release()
