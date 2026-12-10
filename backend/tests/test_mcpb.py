"""The Claude Desktop extension (Session 36, ADR 0050): what goes in the bundle, what stays out, and how it starts.

None of these tests needs Node, the mcpb tool, the internet or an API key. The CI job runs `mcpb validate` and `mcpb pack` for real.
"""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # so `mcp_server` imports when this file runs alone
_spec = importlib.util.spec_from_file_location("build_mcpb", ROOT / "scripts" / "build_mcpb.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

MANIFEST = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
CLEAN_ENV = {k: v for k, v in os.environ.items() if k not in ("SPECWRIGHT_API_KEY", "ANTHROPIC_API_KEY", "VOYAGE_API_KEY", "PYTHONPATH")}


@pytest.fixture(autouse=True)
def no_bytecode(monkeypatch):
    # Loading the launcher inside pytest must not write .pyc files into the bundle: that is what the bundle tests check for.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)


@pytest.fixture(scope="module")
def bundle(tmp_path_factory) -> Path:
    return build.stage(tmp_path_factory.mktemp("dist"))


# ---- the manifest ----

def test_manifest_follows_the_brief():
    assert MANIFEST["manifest_version"] == "0.3"
    assert MANIFEST["version"] == "0.2.0"
    config = MANIFEST["user_config"]
    for key in ("anthropic_api_key", "voyage_api_key"):
        assert config[key]["sensitive"] is True and config[key]["required"] is True  # sensitive: Claude Desktop keeps it in the OS keychain
    assert config["data_dir"]["type"] == "directory" and config["data_dir"]["default"] == "${HOME}/Specwright"


def test_manifest_version_matches_pyproject():
    pyproject = tomllib.loads((ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == MANIFEST["version"]


def test_every_setting_that_writes_somewhere_points_into_the_data_folder():
    env = MANIFEST["server"]["mcp_config"]["env"]
    assert env["SPECWRIGHT_API_KEY"] == "${user_config.anthropic_api_key}"
    assert env["VOYAGE_API_KEY"] == "${user_config.voyage_api_key}"
    for name in ("SPECWRIGHT_DATABASE_URL", "SPECWRIGHT_EMBED_CACHE", "SPECWRIGHT_CONTEXT_CACHE", "SPECWRIGHT_DATA_DIR"):
        assert "${user_config.data_dir}" in env[name], name


def test_manifest_lists_the_tools_the_extension_really_has():
    from mcp_server import server
    live = {t.name for t in asyncio.run(server.mcp.list_tools())} - {"build_prototype"}
    assert {t["name"] for t in MANIFEST["tools"]} == live


# ---- what goes in the bundle ----

def test_prototype_builder_packages_are_not_installed_by_the_extension(bundle):
    names = {build.requirement_name(r) for r in (bundle / "requirements.txt").read_text().split()}
    assert not names & {"claude-agent-sdk", "playwright"}
    assert {"mcp", "anthropic", "voyageai", "sqlalchemy"} <= names


def test_bundle_has_the_code_the_server_needs_and_nothing_scripted(bundle):
    for needed in ("manifest.json", "server/launcher.py", "mcp_server/server.py", "mcp_server/keys.py", "app/prompts/synthesize_v5.md",
                   "evals/datasets/clinic_mixed_v1.1/manifest.json", "LICENSE"):
        assert (bundle / needed).exists(), needed
    assert not (bundle / "app" / "demo").exists()
    assert not list(bundle.rglob("__pycache__"))


def test_the_bundle_runs_on_its_own_and_hides_build_prototype(bundle):
    """Import the server from the bundle alone: not from backend/, and with the builder packages made unimportable."""
    code = (
        "import sys, asyncio; sys.modules['claude_agent_sdk'] = None; sys.modules['playwright'] = None\n"
        "import app, mcp_server.server as s\n"
        "print(app.__file__)\n"
        "print(sorted(t.name for t in asyncio.run(s.mcp.list_tools())))\n"
    )
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=bundle, env={**CLEAN_ENV, "PYTHONPATH": str(bundle)}, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    first, second = done.stdout.splitlines()[:2]
    assert Path(first).is_relative_to(bundle)
    assert "build_prototype" not in second and "write_prd" in second
    assert not list(bundle.rglob("__pycache__")), "importing the bundle wrote files next to the code"


# ---- safety: no key, .env file or database in the bundle ----

def test_a_clean_bundle_and_its_zip_pass_the_scan(bundle, tmp_path):
    assert build.scan_for_secrets(bundle) == []
    packed = tmp_path / "specwright.mcpb"
    with zipfile.ZipFile(packed, "w") as z:
        for file in bundle.rglob("*"):
            if file.is_file():
                z.write(file, file.relative_to(bundle))
    assert build.scan_for_secrets(packed) == []


@pytest.mark.parametrize("name, content", [
    (".env", b"SPECWRIGHT_API_KEY=x\n"),
    ("server/.env.local", b"x"),
    ("app/specwright.db", b"anything"),
    ("app/notes.txt", b"key: sk-ant-api03-abcdefghijklmnopqrstuvwxyz0123456789"),
    ("app/notes2.txt", b"key: pa-abcdefghijklmnopqrstuvwxyz0123456789ABCD"),
    ("app/data.bin", b"SQLite format 3\x00 more bytes"),
])
def test_the_scan_fails_when_a_secret_gets_in(bundle, tmp_path, name, content):
    planted = tmp_path / "planted"
    planted.mkdir()
    (planted / "manifest.json").write_text("{}")
    target = planted / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    assert build.scan_for_secrets(planted), f"{name} was not caught"
    packed = tmp_path / "bad.mcpb"
    with zipfile.ZipFile(packed, "w") as z:
        z.write(target, name)
    assert build.scan_for_secrets(packed), f"{name} was not caught in the zip"


def test_the_scan_catches_the_key_that_is_set_in_this_shell(tmp_path, monkeypatch):
    monkeypatch.setenv("VOYAGE_API_KEY", "some-odd-looking-key-value")
    folder = tmp_path / "b"
    folder.mkdir()
    (folder / "a.txt").write_text("hello some-odd-looking-key-value")
    assert build.scan_for_secrets(folder)


# ---- how it starts ----

def run_launcher(bundle: Path, data: Path, **env) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(bundle / "server" / "launcher.py")], cwd=bundle, input="", capture_output=True, text=True,
                          env={**CLEAN_ENV, "SPECWRIGHT_DATA_DIR": str(data), **env}, timeout=120)


def test_launcher_refuses_without_keys_names_them_and_touches_nothing(bundle, tmp_path):
    data = tmp_path / "Specwright"
    both = run_launcher(bundle, data)
    assert both.returncode != 0 and "Anthropic API key" in both.stderr and "Voyage API key" in both.stderr
    only_anthropic = run_launcher(bundle, data, SPECWRIGHT_API_KEY="sk-ant-x")
    assert "Voyage API key" in only_anthropic.stderr and "Anthropic" not in only_anthropic.stderr
    assert both.stdout == "" and only_anthropic.stdout == ""  # stdout is the protocol
    assert not data.exists(), "a refused start must not create the data folder or install anything"


def test_launcher_runs_the_server_from_the_data_folder_and_writes_nothing_next_to_the_code(bundle, tmp_path):
    """Packages are marked installed here, so no pip runs. The launcher must then chdir to the data folder (traces are written
    to a relative traces/ folder) and hand over to the server. A stand-in for the server prints where it is running."""
    data = tmp_path / "Specwright"
    sys.path.insert(0, str(bundle))
    try:
        spec = importlib.util.spec_from_file_location("launcher_under_test", bundle / "server" / "launcher.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        packages = launcher.packages_folder(data)
        packages.mkdir(parents=True)
        (packages / ".installed").write_text("ok")
        seen = {}
        before = os.getcwd()
        env = {"SPECWRIGHT_API_KEY": "sk-ant-x", "VOYAGE_API_KEY": "pa-x", "SPECWRIGHT_DATA_DIR": str(data)}
        with pytest.MonkeyPatch.context() as mp:
            for k, v in env.items():
                mp.setenv(k, v)
            mp.setattr(launcher.runpy, "run_module", lambda name, run_name: seen.update(module=name, cwd=os.getcwd(), path0=sys.path[0]))
            try:
                launcher.main()
            finally:
                os.chdir(before)
        assert seen["module"] == "mcp_server.server"
        assert Path(seen["cwd"]).resolve() == data.resolve()
        assert Path(seen["path0"]) == packages
    finally:
        sys.path.remove(str(bundle))
        sys.modules.pop("mcp_server.keys", None)
    assert not list(bundle.rglob("__pycache__"))


def test_a_changed_requirements_file_means_a_new_package_folder(bundle, tmp_path):
    spec = importlib.util.spec_from_file_location("launcher_for_folder", bundle / "server" / "launcher.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    before = launcher.packages_folder(tmp_path)
    changed = tmp_path / "b"
    changed.mkdir()
    (changed / "requirements.txt").write_text("something-else\n")
    launcher.BUNDLE = changed
    assert launcher.packages_folder(tmp_path) != before
