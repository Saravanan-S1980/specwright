"""Starts Specwright inside Claude Desktop. Standard library only: it runs before any package is installed.

Claude Desktop runs this file with the person's own Python (3.12 or newer). It does four things, in this order:

1. Check both API keys. A missing key stops here, in a second, and the message names it.
2. Install the packages the server needs into the data folder the person picked, once. The next start finds them and skips this.
   (`pip install --target` makes a plain folder. No virtual environment, and pip's "externally managed" refusal on Homebrew
   or Debian Pythons doesn't apply to --target.) The packages are not in the bundle because some are compiled, and a bundle
   built on one machine can't run on another (ADR 0050).
3. Point Python at that folder and at the bundle's own code.
4. Run the MCP server in this same process. One process, so quitting Claude Desktop can't leave a second copy running.

Nothing is written next to the code: no .pyc files, no traces. The packages, database, caches and traces all go in the data folder.
"""

import hashlib
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

BUNDLE = Path(__file__).resolve().parent.parent  # the folder Claude Desktop unpacked the extension into
MIN_PYTHON = (3, 12)


def fail(message: str) -> None:
    # stderr only: over stdio, stdout is the protocol, and one stray line there breaks the conversation.
    raise SystemExit(f"Specwright can't start: {message}")


def packages_folder(data_dir: Path) -> Path:
    """Where this bundle's packages live. The name carries the Python version and a fingerprint of requirements.txt,
    so a new extension version with different packages, or a different Python, installs fresh instead of reusing stale ones."""
    fingerprint = hashlib.sha256((BUNDLE / "requirements.txt").read_bytes()).hexdigest()[:8]
    return data_dir / "runtime" / f"py{sys.version_info.major}{sys.version_info.minor}-{fingerprint}"


def install_packages(target: Path) -> None:
    done_marker = target / ".installed"
    if done_marker.exists():
        return
    shutil.rmtree(target, ignore_errors=True)  # a start that was cut off halfway leaves a folder with no marker
    print("Specwright: installing packages for the first time. This takes a few minutes and needs the internet.", file=sys.stderr, flush=True)
    command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--target", str(target),
               "-r", str(BUNDLE / "requirements.txt")]
    # pip's progress goes to stderr too (stdout=sys.stderr), for the same reason as above.
    result = subprocess.run(command, stdout=sys.stderr, stderr=sys.stderr)
    if result.returncode != 0:
        shutil.rmtree(target, ignore_errors=True)
        fail("installing its packages failed (the lines above say why). Check your internet connection, then turn the extension off and on again.")
    done_marker.write_text("ok", encoding="utf-8")
    # Older package folders (from an earlier extension version) are no use any more.
    for old in target.parent.iterdir():
        if old != target and old.name.startswith("py") and old.is_dir():
            shutil.rmtree(old, ignore_errors=True)


def main() -> None:
    sys.dont_write_bytecode = True  # no __pycache__ next to the code
    if sys.version_info < MIN_PYTHON:
        fail(f"it needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer, and this is {sys.version_info.major}.{sys.version_info.minor}. Install Python 3.12 from python.org.")

    # 1. Keys first. mcp_server/keys.py is standard library only, so it imports before anything is installed.
    sys.path.insert(0, str(BUNDLE))
    from mcp_server.keys import require_keys
    require_keys()

    data = os.environ.get("SPECWRIGHT_DATA_DIR", "").strip()
    if not data or data.startswith("${"):
        fail("no data folder was chosen. In Claude Desktop, open Settings, Extensions, Specwright, and pick one.")
    data_dir = Path(data).expanduser()
    data_dir.mkdir(parents=True, exist_ok=True)

    # 2. Packages, once.
    packages = packages_folder(data_dir)
    install_packages(packages)

    # 3. The packages, then the bundle's code (app/ and mcp_server/). The working folder becomes the data folder because
    #    the model-call traces are written to a relative traces/ folder, and that must not land wherever Claude Desktop started us.
    sys.path.insert(0, str(packages))
    os.chdir(data_dir)

    # 4. The server, in this process.
    runpy.run_module("mcp_server.server", run_name="__main__")


if __name__ == "__main__":
    main()
