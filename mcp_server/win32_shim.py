"""Let the MCP server start on Windows machines that block pywin32.

Why this exists: the `mcp` package imports pywin32 (pywintypes, win32api,
win32con, win32job) the moment you import anything from it, because its
stdio *client* uses Windows Job Objects. Our server never uses them.

Windows Smart App Control and other application-control policies block
pywin32's unsigned DLLs, so `import pywintypes` fails with "An Application
Control policy has blocked this file" and the server can't even start.

If that import fails, we register empty stand-in modules so the import chain
succeeds. That's safe for the server: only the client-side code that spawns
subprocesses touches these modules, and the server never runs it.
Call install() before importing anything from `mcp`.
"""

import importlib
import logging
import sys
import types

PYWIN32_MODULES = ("pywintypes", "win32api", "win32con", "win32job")

logger = logging.getLogger(__name__)


def install(platform: str = sys.platform, importer=importlib.import_module) -> bool:
    """Stub pywin32 if it can't load. Returns True if stubs were installed."""
    if platform != "win32":
        return False
    try:
        importer("pywintypes")
        return False  # pywin32 loads fine, nothing to do
    except ImportError as exc:  # a blocked DLL surfaces as ImportError
        logger.warning("pywin32 unavailable (%s); using stand-ins for the MCP server", exc)
        for name in PYWIN32_MODULES:
            sys.modules[name] = types.ModuleType(name)
        return True
