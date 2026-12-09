"""Ask the builder container to build the prototype, instead of building it in this process. Session 30, ADR 0044.

The prototype builder runs code a model wrote (npm scripts, a browser). Inside docker compose that happens in its own
container, which has no network but the npm registry and the model API. This is the API's side of that: it sends the design
and the scope over HTTP and gets the report back. The built files don't travel in the reply: both containers mount the same
prototypes folder, and the API only reads it.

It has the same shape as `build_prototype`, so `prototypes.run_build` can use either one.
"""

import httpx

from app.agents.prototype_builder import BuildReport
from app.config import settings
from app.stages.design import DesignSpec
from app.stages.prd import ScopeItem

# A build takes minutes, and the reply only comes at the end. Waiting is the job, so there is no read timeout.
# A builder that isn't there should fail fast, though.
TIMEOUT = httpx.Timeout(None, connect=10)


def remote_build_prototype(
    spec: DesignSpec, scope: list[ScopeItem], out_dir, *, project_id: str = "", design_version: int = 0, http: httpx.Client | None = None,
) -> BuildReport:
    """Build on the builder service at `settings.builder_url` and return its report.

    `out_dir` is ignored: the builder works out the same folder from the same settings (they share one mounted volume).
    `http` is for tests, so the service can be called in-process. Raises RuntimeError if the builder refuses or fails.
    """
    body = {"project_id": project_id, "design_version": design_version,
            "spec": spec.model_dump(mode="json"), "scope": [s.model_dump(mode="json") for s in scope]}
    client = http or httpx.Client(base_url=settings.builder_url, timeout=TIMEOUT)
    try:
        reply = client.post("/build", json=body)
    finally:
        if http is None:
            client.close()
    if reply.status_code != 200:
        try:
            detail = reply.json().get("detail", reply.text)
        except ValueError:
            detail = reply.text
        raise RuntimeError(f"The builder service answered {reply.status_code}: {detail}")
    return BuildReport.model_validate(reply.json())
