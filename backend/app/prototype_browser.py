"""Serve a built prototype and drive it in a real browser. Used by the click-through (in the repair loop and in the eval) and the vision eval.

Session 27 wrote this under evals/. Session 28 moved it into the app, because the builder's repair loop now clicks through its own build (ADR 0041).

A built prototype is a folder of static files (`dist/`). A browser won't run its module script from a `file://` address, so
we serve the folder from a tiny web server on 127.0.0.1, in a thread, on a free port. Nothing else can reach it.

The prototype keeps its screen in the URL hash (HashRouter), so a screen in a state is `index.html#/SC-3?state=error`.
That address is how both evals open "screen X in state Y" without clicking through to it.

The browser is Playwright's Chromium. Where the Chromium that came with the Python package isn't installed (this
repo's cloud sessions have another version), set SPECWRIGHT_CHROMIUM to a Chromium binary and it is used instead.
"""

import contextlib
import functools
import http.server
import json
import os
import threading
from collections.abc import Iterator
from pathlib import Path

NAVIGATION_TIMEOUT_MS = 15_000


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:  # a request log line per file would bury the eval's own output
        pass


@contextlib.contextmanager
def serve(dist: Path) -> Iterator[str]:
    """Serve `dist` and give its base address, like `http://127.0.0.1:41233/`. Stops when the block ends."""
    if not (dist / "index.html").is_file():
        raise FileNotFoundError(f"{dist} has no index.html. Build the prototype first.")
    handler = functools.partial(_QuietHandler, directory=str(dist))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)  # port 0: the system picks a free one
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


@contextlib.contextmanager
def browser(headless: bool = True) -> Iterator:
    """A Chromium browser. Imported here so the pure scoring code (and its tests) load without Playwright."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        binary = os.environ.get("SPECWRIGHT_CHROMIUM")
        b = p.chromium.launch(headless=headless, **({"executable_path": binary, "args": ["--no-sandbox"]} if binary else {}))
        try:
            yield b
        finally:
            b.close()


def screen_address(base: str, screen_id: str, state: str | None = None) -> str:
    """The address of a screen, optionally in one of its states: `http://.../#/SC-3?state=error`."""
    return f"{base}#/{screen_id}" + (f"?state={state}" if state else "")


def open_fresh(page, address: str) -> None:
    """Load an address as if the page had just been opened (about:blank first, so no state from the last screen survives)."""
    page.goto("about:blank")
    page.goto(address, wait_until="load", timeout=NAVIGATION_TIMEOUT_MS)
    page.wait_for_selector("#root > *", timeout=NAVIGATION_TIMEOUT_MS)  # React has drawn something


def current_route(page) -> tuple[str, str | None]:
    """Where the page is: (screen ID, state) from the hash, like ("SC-3", "error"). ("", None) if the hash isn't a screen."""
    from urllib.parse import parse_qs

    fragment = page.evaluate("location.hash").lstrip("#")  # "/SC-3?state=error"
    path, _, query = fragment.partition("?")
    state = parse_qs(query).get("state", [None])[0]
    return path.strip("/"), state


def load_design(folder: Path) -> dict:
    """`design.json` as the builder wrote it for the agent (screens with their states and components, flows with step IDs)."""
    return json.loads((folder / "design.json").read_text(encoding="utf-8"))
