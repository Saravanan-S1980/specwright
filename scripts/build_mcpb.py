"""Build specwright.mcpb, the Claude Desktop extension (Session 36, ADR 0050).

    python scripts/build_mcpb.py             stage the bundle, scan it for secrets, run `mcpb validate` and `mcpb pack`
    python scripts/build_mcpb.py --no-pack   stage and scan only (no Node needed)

Output goes to dist/ (gitignored): dist/mcpb-bundle/ is what gets zipped, dist/specwright.mcpb is the extension.
The same scan runs on the finished .mcpb, so what a person downloads is what was checked.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCPB_VERSION = "2.1.2"  # the @anthropic-ai/mcpb CLI. Pinned so a CI run next year packs the same way.

# Left out of the bundle. claude-agent-sdk and playwright are the prototype builder (the extension has none, ADR 0050).
# fastapi, uvicorn and python-multipart are the web API, which the MCP server never imports.
NOT_IN_EXTENSION = {"claude-agent-sdk", "playwright", "fastapi", "uvicorn", "python-multipart"}

# A key, a .env file or a database must never be in the bundle. These are what the scan looks for.
FORBIDDEN_NAMES = (".env", ".db", ".sqlite", ".sqlite3", ".pem", ".p12")
KEY_PATTERNS = {
    "an Anthropic key": re.compile(rb"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "a Voyage key": re.compile(rb"\bpa-[A-Za-z0-9_\-]{30,}"),
}
SECRET_ENV_NAMES = ("SPECWRIGHT_API_KEY", "ANTHROPIC_API_KEY", "VOYAGE_API_KEY")


def requirement_name(requirement: str) -> str:
    return re.split(r"[<>=!~\[; ]", requirement, maxsplit=1)[0].lower().replace("_", "-")


def runtime_requirements() -> list[str]:
    """The packages the extension installs: pyproject's dependencies, minus what the extension leaves out, plus `mcp`.
    One list in pyproject.toml, so the extension can't drift from the backend."""
    pyproject = tomllib.loads((ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    deps = [d for d in pyproject["dependencies"] if requirement_name(d) not in NOT_IN_EXTENSION]
    return deps + pyproject["optional-dependencies"]["mcp"]


def _copy_tree(src: Path, dest: Path) -> None:
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".cache", ".data", "traces"))


def stage(out: Path) -> Path:
    """Lay the bundle out in out/mcpb-bundle/ and return that folder."""
    bundle = out / "mcpb-bundle"
    shutil.rmtree(bundle, ignore_errors=True)
    bundle.mkdir(parents=True)
    shutil.copy(ROOT / "extension" / "manifest.json", bundle / "manifest.json")
    (bundle / "server").mkdir()
    shutil.copy(ROOT / "extension" / "launcher.py", bundle / "server" / "launcher.py")
    shutil.copy(ROOT / "LICENSE", bundle / "LICENSE")
    (bundle / "requirements.txt").write_text("\n".join(runtime_requirements()) + "\n", encoding="utf-8")
    # The code, laid out as the server expects: app/ and mcp_server/ side by side, evals/datasets two levels up from server.py.
    # app/demo is the scripted models for tests and the public demo. Nothing in the product imports it.
    shutil.copytree(ROOT / "backend" / "app", bundle / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "demo"))
    (bundle / "mcp_server").mkdir()
    for name in ("__init__.py", "server.py", "keys.py", "win32_shim.py"):
        shutil.copy(ROOT / "mcp_server" / name, bundle / "mcp_server" / name)
    # Only the datasets list_datasets and load_dataset can use: a folder with a manifest, or a tickets file.
    datasets = ROOT / "evals" / "datasets"
    for folder in sorted(datasets.iterdir()):
        if (folder / "manifest.json").exists() or (folder / "tickets.csv").exists():
            _copy_tree(folder, bundle / "evals" / "datasets" / folder.name)
    return bundle


def _secret_values() -> list[bytes]:
    # A key set in this shell must not appear anywhere in the bundle, whatever it looks like.
    return [os.environ[n].encode() for n in SECRET_ENV_NAMES if len(os.environ.get(n, "")) >= 8]


def _scan_one(label: str, name: str, data: bytes, secrets: list[bytes]) -> list[str]:
    problems = []
    base = Path(name).name.lower()
    if base.startswith(".env") or base.endswith(FORBIDDEN_NAMES[1:]):
        problems.append(f"{label}: {name} is a file that must never be in the bundle")
    for what, pattern in KEY_PATTERNS.items():
        if pattern.search(data):
            problems.append(f"{label}: {name} contains what looks like {what}")
    if any(s in data for s in secrets):
        problems.append(f"{label}: {name} contains a key that is set in this environment")
    if data.startswith(b"SQLite format 3\x00"):
        problems.append(f"{label}: {name} is a SQLite database")
    return problems


def scan_for_secrets(path: Path) -> list[str]:
    """Look in a staged folder or a .mcpb file for keys, .env files and databases. Returns what it found (empty is good)."""
    secrets = _secret_values()
    problems: list[str] = []
    if path.is_dir():
        for file in sorted(p for p in path.rglob("*") if p.is_file()):
            problems += _scan_one(path.name, str(file.relative_to(path)), file.read_bytes(), secrets)
    else:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if not info.is_dir():
                    problems += _scan_one(path.name, info.filename, z.read(info), secrets)
    return problems


def mcpb(*args: str) -> None:
    command = os.environ.get("MCPB_CLI")  # a path to an installed mcpb, if there is one
    cmd = [command] if command else ["npx", "--yes", f"@anthropic-ai/mcpb@{MCPB_VERSION}"]
    subprocess.run([*cmd, *args], check=True, shell=(os.name == "nt"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--no-pack", action="store_true", help="stage and scan only")
    args = parser.parse_args()

    bundle = stage(args.out)
    found = scan_for_secrets(bundle)
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    print(f"staged {bundle}")
    if args.no_pack:
        return 0

    output = args.out / "specwright.mcpb"
    output.unlink(missing_ok=True)
    mcpb("validate", str(bundle / "manifest.json"))
    mcpb("pack", str(bundle), str(output))
    found = scan_for_secrets(output)
    if found:
        output.unlink()
        print("\n".join(found), file=sys.stderr)
        return 1
    print(f"built {output} ({output.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
