"""Start the real Specwright API with scripted models, for the web app's browser tests. Session 24.

    SPECWRIGHT_TEST_ONLY_SCRIPTED_MODELS=1 python -m app.demo.scripted_server --port 8765

Every model call and every Voyage call is replaced (app/demo/replay.py, app/demo/fakes.py), and the database is a
fresh temporary file. That makes this server unfit for real use, so it is fenced two ways:

1. It refuses to start unless the flag above is set. Nobody gets it by accident.
2. It listens on 127.0.0.1 only. There is no option to change that.
"""

import argparse
import dataclasses
import os
import sys
import tempfile
from pathlib import Path

FLAG = "SPECWRIGHT_TEST_ONLY_SCRIPTED_MODELS"
HOST = "127.0.0.1"  # localhost only, on purpose. No --host option exists.


def check_allowed(env: dict[str, str]) -> None:
    """Exit with a message unless the test-only flag is set to 1."""
    if env.get(FLAG) != "1":
        sys.exit(f"Refusing to start. This server answers from saved eval runs, not from models. Set {FLAG}=1 if this is a test run.")


def install_scripted(workdir: Path, setattr=setattr):
    """The real FastAPI app, with scripted models, fake embeddings and an empty database in `workdir`.

    Returns `(app, replay)`. The public demo (demo_server.py) starts from here too, and adds its own fence.

    `setattr` is the builtin for the launcher (the patches stay for the life of the process) and `monkeypatch.setattr`
    in a test (they are undone when it ends).
    """
    # Imports are here so that importing this module (to test the guard) loads no app code.
    from app import main
    from app.agents import citation_checker, critic, design_critic, feature_critic
    from app.db import database
    from app.retrieval.contextualize import Contextualizer
    from app.retrieval.embed import Embedder
    from app.retrieval.projects import ProjectSearch
    from app.demo import replay
    from app.demo.fakes import FakeVoyage, fake_context_call

    database.configure(f"sqlite:///{workdir / 'specwright_scripted.db'}")
    # The agents append a trace line per step. Keep those out of the repo.
    for module, name in ((critic, "CRITIC_TRACE_PATH"), (feature_critic, "TRACE_PATH"),
                         (citation_checker, "TRACE_PATH"), (design_critic, "TRACE_PATH")):
        setattr(module, name, workdir / f"{module.__name__}.jsonl")
    scripted = replay.install(setattr)
    # Built prototypes go in the work folder too, never in the repo's prototypes/.
    from app import prototypes

    setattr(prototypes, "settings", dataclasses.replace(prototypes.settings, prototypes_dir=str(workdir / "prototypes")))
    voyage = FakeVoyage()
    scripted_search = ProjectSearch(
        main.EVIDENCE,
        embedder_factory=lambda: Embedder(model="test-embed", rerank_model="test-rerank", cache_dir=None, client=voyage),
        contextualizer_factory=lambda: Contextualizer(model="test", cache_dir=None, call=fake_context_call),
        chunking="contextual", mode="hybrid_rerank", duplicate_threshold=0.9)
    setattr(main, "SEARCH", scripted_search)
    return main.app, scripted


def build_app(workdir: Path, setattr=setattr):
    """The scripted API plus the one test-only switch (see `with_controls`)."""
    api, scripted = install_scripted(workdir, setattr)
    return with_controls(api, scripted)


def with_controls(api, scripted):
    """Wrap the API in a thin app that adds one test-only switch: POST /__replay/flag-prd {"on": true}.

    While it is on, the next PRDs come out with one sentence the checker flags (app/demo/replay.py, "flagged mode").
    The switch lives on the wrapper, not on the real app, so it can't leak into the real routes.
    """
    from fastapi import FastAPI
    from pydantic import BaseModel

    class Switch(BaseModel):
        on: bool

    outer = FastAPI()

    @outer.post("/__replay/flag-prd")
    def flag_prd(body: Switch) -> dict:
        scripted.flag_prd = body.on
        return {"flag_prd": scripted.flag_prd}

    outer.mount("/", api)  # everything else goes to the real API
    return outer


def main_cli(argv: list[str] | None = None) -> None:
    check_allowed(dict(os.environ))
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    import uvicorn

    with tempfile.TemporaryDirectory(prefix="specwright-scripted-") as tmp:
        uvicorn.run(build_app(Path(tmp)), host=HOST, port=args.port, log_level="warning")


if __name__ == "__main__":
    main_cli()
