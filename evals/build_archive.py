"""Save a scored prototype build as one small file, and unpack it again. Session 28.

The prototype evals build into `prototypes/` (gitignored, and gone when a cloud container is). A later check (the click-through, the
vision check, the code checks) should run on the EXACT build that was scored, not on a new build that happens to be like it. So after
each scored build the eval saves the built site (`dist/`), the `design.json` it was built for and the agent's source (`src/`) as one
`.tar.gz` under `evals/results/`. The click-through and vision checks read dist/ and design.json; the code checks (routes, tags, no
network calls) read src/. Session 27's archives (Session 28's first two) have no src/; from the second Session 28 eval on, they do.
`node_modules/` and the fixed project files are not saved: the scaffold is in code.

    python evals/build_archive.py unpack evals/results/<name>_build.tar.gz prototypes/restored/design-v1
    python evals/run_clickthrough_evals.py --folder prototypes/restored/design-v1
"""

import argparse
import sys
import tarfile
from pathlib import Path

KEEP = ("dist", "design.json", "src")


def pack(folder: Path, archive: Path) -> Path:
    """Compress `dist/`, `design.json` and `src/` of a built prototype folder into `archive`. Raises if there is no dist/index.html."""
    if not (folder / "dist" / "index.html").is_file():
        raise FileNotFoundError(f"{folder} has no dist/index.html: nothing built to save.")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "w:gz") as tar:
        for name in KEEP:
            if (folder / name).exists():
                tar.add(folder / name, arcname=name)
    return archive


def unpack(archive: Path, dest: Path) -> Path:
    """Unpack into `dest` (made if needed). Only `dist/`, `design.json` and `src/` are taken, and only plain files and folders.

    `filter="data"` refuses absolute paths, `..`, links and device files, so a doctored archive can't write outside `dest`.
    """
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        members = [m for m in tar.getmembers() if m.name.split("/")[0] in KEEP]
        tar.extractall(dest, members=members, filter="data")
    return dest


def main() -> None:
    p = argparse.ArgumentParser(description="Unpack a saved prototype build so the click-through or vision eval can run on it.")
    p.add_argument("command", choices=["unpack"])
    p.add_argument("archive", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    unpack(args.archive, args.dest)
    print(f"Unpacked {args.archive} into {args.dest}. Run: python evals/run_clickthrough_evals.py --folder {args.dest}")


if __name__ == "__main__":
    sys.exit(main())
