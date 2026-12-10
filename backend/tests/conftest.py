"""Keep every test offline, and give every test its own empty database.

The app wires a real search index (Voyage embeddings, Haiku context lines) into
every upload. Without this fixture, any test that uploads a file would call the
real services whenever a key is set, and fail without one. So each test gets a
search index backed by the fakes in app/demo/fakes.py.
"""

import pytest

from app import llm, main
from app.db import database
from app.retrieval.contextualize import Contextualizer
from app.retrieval.embed import Embedder
from app.retrieval.projects import ProjectSearch
from app.demo.fakes import FakeVoyage, fake_context_call


@pytest.fixture(autouse=True)
def no_real_model_calls(monkeypatch):
    """A test that forgets to script a model call fails here instead of spending money.

    It happened in Session 22: a new model call went unmocked and, with SPECWRIGHT_API_KEY set,
    a test called the real API. Tests that exercise llm.py itself replace `_get_client` or `Anthropic` with their own fake.
    """
    def refuse(*args, **kwargs):
        raise AssertionError("This test tried to call the real Anthropic API. Script the model call (see tests/test_prd_api.py).")

    monkeypatch.setattr(llm, "Anthropic", refuse)  # the SDK class: every real call starts by building one


@pytest.fixture
def fake_voyage() -> FakeVoyage:
    return FakeVoyage()


@pytest.fixture(autouse=True)
def temp_database(tmp_path):
    """Point the app's database at a fresh file, so tests never touch the real one and never see each other's data."""
    database.configure(f"sqlite:///{tmp_path / 'specwright_test.db'}")
    yield database
    database.configure(None)  # closes the connection and goes back to the configured URL


@pytest.fixture(autouse=True)
def offline_search(monkeypatch, fake_voyage) -> ProjectSearch:
    """Replace the app's search index with one that uses the fakes. Returned so tests can inspect it."""
    search = ProjectSearch(
        main.EVIDENCE,
        embedder_factory=lambda: Embedder(model="test-embed", rerank_model="test-rerank",
                                          cache_dir=None, client=fake_voyage),
        contextualizer_factory=lambda: Contextualizer(model="test", cache_dir=None,
                                                      call=fake_context_call),
        chunking="contextual", mode="hybrid_rerank", duplicate_threshold=0.9,
    )
    monkeypatch.setattr(main, "SEARCH", search)
    return search


@pytest.fixture(autouse=True)
def no_real_browser_for_the_label_check(monkeypatch):
    """The builder's label check opens a real browser, like the click-through. Every test that builds passes its own click-through stand-in; this is the same for the
    label check, so a test that doesn't care about labels doesn't need Chromium. tests/test_label_check.py tests the real one."""
    from app.agents import prototype_builder

    monkeypatch.setattr(prototype_builder, "default_label_check", lambda folder: {"screens": 0, "problems": []})


@pytest.fixture
def claude_project():
    """Make a project (ID "claude") and make it the active one, for tests that call the MCP tools.

    The tools refuse to run with no active project (Session 37, ADR 0051), so a test of, say, write_prd needs one first.
    The ID "claude" is the one the MCP server used before it had projects, which many tests write their data under.
    """
    from app.active_project import ActiveProject

    return ActiveProject().create("Claude")
