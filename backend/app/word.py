"""Word copies of a spec and a PRD. Session 38, ADR 0052. This file holds what both exports share.

A person who reviews 50 lines wants a document: something to read on paper, to mark up, to send. So the tools write a .docx
into the data folder, under `exports/<project>/`, and give back its path.

What is here:
- where files go, and a name that never replaces an earlier file (a person may have marked it up),
- a **stamp** hidden in the file's properties (project, feature, version), so an import knows which spec a table belongs to,
- `add_markdown`, a small converter for the PRD (its Markdown uses headings, bullets, numbers, bold, italics and one kind of
  diagram, and nothing else, so a full Markdown parser would be more code than the job).

The spec's own layout and its review table are in spec_word.py.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.shared import Pt

from app.config import BACKEND_DIR, DATA_DIR
from app.stages.specify import EDGE_LINE, NODE_LINE

STAMP_KEY = "specwright"  # the `keywords` property of every file we write. Import refuses a file without it.


def data_dir() -> Path:
    """The folder the database lives in: SPECWRIGHT_DATA_DIR, or the default folder next to the backend. A function so tests can move it."""
    return DATA_DIR or BACKEND_DIR / ".data"


def exports_folder(project_id: str) -> Path:
    """`<data folder>/exports/<project>/`, made if needed. A project ID is a lower-case slug, and is cleaned again here so it can't leave the folder."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "-", project_id).strip(".") or "project"
    folder = data_dir() / "exports" / safe
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def unused_path(folder: Path, stem: str) -> Path:
    """`stem.docx`, or `stem-2.docx`, `stem-3.docx`... Never an existing file: a person may have written their calls into it."""
    path = folder / f"{stem}.docx"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"{stem}-{n}.docx"
    return path


# ---- the stamp -----------------------------------------------------------------------------

def stamp(document, **fields) -> None:
    """Hide where this file came from in its properties. Word keeps them when a person saves the file."""
    props = document.core_properties
    props.keywords = STAMP_KEY
    props.comments = json.dumps(fields, sort_keys=True)
    props.author = "Specwright"


def read_stamp(document) -> dict | None:
    """What `stamp` wrote, or None if this isn't one of our files (or its properties were cleared)."""
    props = document.core_properties
    if props.keywords != STAMP_KEY:
        return None
    try:
        data = json.loads(props.comments or "")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def new_document() -> Document:
    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)
    return document


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---- Markdown to Word, for the PRD ---------------------------------------------------------

_INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def add_runs(paragraph, text: str) -> None:
    """Add `text` to a paragraph, turning **bold** and *italic* into Word bold and italic."""
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def _flow_steps(code: list[str]) -> list[str]:
    """A Mermaid flowchart (the PRD's process flow) as plain lines, "Start -> Next (yes)". Word can't draw Mermaid."""
    labels = {m.group(1): m.group(3) for line in code if (m := NODE_LINE.match(line))}
    steps = []
    for line in code:
        if m := EDGE_LINE.match(line):
            steps.append(f"{labels.get(m.group(1), m.group(1))} \u2192 {labels.get(m.group(3), m.group(3))}" + (f" ({m.group(2)})" if m.group(2) else ""))
    return steps


def add_markdown(document, markdown: str, *, skip_title: bool = False) -> None:
    """Write Markdown into a document. Handles what the PRD uses: #..#### headings, "- " bullets, "1. " numbers, **bold**, *italic* and a mermaid block.

    Numbers are written as text ("1. ") because Word's numbered-list style carries its count from one list into the next.
    """
    lines = markdown.splitlines()
    n = 0
    while n < len(lines):
        line = lines[n]
        n += 1
        if line.startswith("```"):
            code = []
            while n < len(lines) and not lines[n].startswith("```"):
                code.append(lines[n])
                n += 1
            n += 1  # the closing fence
            steps = _flow_steps(code) if line.strip() == "```mermaid" else []
            if steps:
                document.add_paragraph("The diagram is in the web app. The same flow, step by step:").runs[0].italic = True
                for step in steps:
                    document.add_paragraph(step, style="List Bullet")
            else:
                document.add_paragraph("\n".join(code))
            continue
        heading = re.match(r"^(#{1,4}) (.*)$", line)
        if heading:
            if skip_title and len(heading.group(1)) == 1:
                continue
            # With the title left out (it is the document's Title), "##" is the top level and "###" the next one.
            level = max(1, len(heading.group(1)) - (1 if skip_title else 0))
            document.add_heading(heading.group(2).strip(), level=level)
        elif line.startswith("- "):
            add_runs(document.add_paragraph(style="List Bullet"), line[2:])
        elif re.match(r"^\d+\. ", line):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.left_indent = Pt(18)
            paragraph.paragraph_format.first_line_indent = Pt(-18)
            add_runs(paragraph, line)
        elif line.strip():
            add_runs(document.add_paragraph(), line)


def write_prd_docx(record, project_name: str, project_id: str) -> Path:
    """Write the PRD (`record` is a prds.PrdRecord) as a .docx and return its path. It is the same text the web app shows, with its evidence IDs."""
    document = new_document()
    stamp(document, kind="prd", project_id=project_id, version=record.version)
    title = next((l[2:].strip() for l in record.markdown.splitlines() if l.startswith("# ")), f"PRD version {record.version}")
    document.add_heading(title, level=0)
    status = f"accepted by {record.accepted_by}" if record.accepted else "not accepted yet"
    document.add_paragraph(f"Project: {project_name}. Version {record.version}, {status}. Exported {today()}. "
                           "Every sentence ends with the IDs of the evidence it rests on.").runs[0].italic = True
    add_markdown(document, record.markdown, skip_title=True)
    path = unused_path(exports_folder(project_id), f"prd-v{record.version}")
    document.save(path)
    return path
