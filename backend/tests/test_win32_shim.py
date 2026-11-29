"""The Windows pywin32 workaround, tested on any OS with a fake importer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp_server import win32_shim  # noqa: E402


def _blocked(name):
    raise ImportError("DLL load failed: An Application Control policy has blocked this file.")


def test_does_nothing_off_windows():
    assert win32_shim.install(platform="linux", importer=_blocked) is False


def test_does_nothing_when_pywin32_loads():
    assert win32_shim.install(platform="win32", importer=lambda name: object()) is False


def test_installs_stubs_when_pywin32_is_blocked(monkeypatch):
    for name in win32_shim.PYWIN32_MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    assert win32_shim.install(platform="win32", importer=_blocked) is True
    for name in win32_shim.PYWIN32_MODULES:
        assert name in sys.modules
