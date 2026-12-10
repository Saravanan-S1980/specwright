"""The two keys the MCP server needs, and the check that refuses to start without them.

Standard library only, on purpose: the extension's launcher (extension/launcher.py) runs this check BEFORE it installs
anything, so a missing key is reported in a second, not after a few minutes of downloading packages.

Each person uses their own keys, so every model call is billed to them and the author never sees a key.
"""

import os
from collections.abc import Mapping

# (what to call it for a person, the variables that can hold it, first one wins). The API key mirrors app/config.py:
# SPECWRIGHT_API_KEY first, then ANTHROPIC_API_KEY.
REQUIRED_KEYS = (
    ("Anthropic API key", ("SPECWRIGHT_API_KEY", "ANTHROPIC_API_KEY")),
    ("Voyage API key", ("VOYAGE_API_KEY",)),
)


def _has_value(value: str | None) -> bool:
    # An empty box, spaces, or a placeholder the app never filled in (it would still read "${user_config...}") all count as missing.
    return bool(value and value.strip() and not value.strip().startswith("${"))


def missing_keys(env: Mapping[str, str] = os.environ) -> list[str]:
    """One line per missing key, naming it and the variable it is read from."""
    return [f"the {label} ({names[0]})" for label, names in REQUIRED_KEYS if not any(_has_value(env.get(n)) for n in names)]


def require_keys(env: Mapping[str, str] = os.environ) -> None:
    """Stop with a message that names every missing key. SystemExit with text prints it to stderr and exits with code 1."""
    missing = missing_keys(env)
    if missing:
        raise SystemExit(
            "Specwright can't start: " + " and ".join(missing) + " is missing. "
            "In Claude Desktop, open Settings, Extensions, Specwright, and enter it. Each person uses their own keys."
        )
