"""A spec as a Word file, with a review table, and the table read back. Session 38, ADR 0052.

    export_spec ──► FT-1-spec-v2.docx: the six sections, then a Review table
                          │   a person writes Confirm, Reject or new wording in the "My call" column
                          ▼
    import_spec_review ──► reads the table, applies each row as "via chat", reports what it did and what it couldn't read

The rule that matters most: **never guess at an unreadable row.** A row is applied only when all of these hold, and otherwise it is
listed with the reason and nothing happens to that line:

- its number is a proposal of the spec version the file was made from, and the Kind and Line cells still say what the spec says
  (so a table pasted into another file, or a spec written again since, can't land on the wrong line),
- the line is still open (it wasn't reviewed since the export),
- the "My call" cell is exactly Confirm or Reject (a trailing full stop is fine), or new wording of at least three words.

Why three words? "looks good" and "ok" are a person's yes, not a replacement for a spec line. Treating them as wording would
overwrite the line with them. A cell that starts with Confirm or Reject but says more is unclear too ("Confirm, but 48 hours"),
so it is listed for the person to settle. A blank cell means "not yet": the line stays open.
"""

from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

from app.config import settings
from app.spec_review import OpenLine, proposals, review_by_number, review_items
from app.specs import PART_NAMES, SpecRecord, SpecReviewError, SpecStore
from app.stages.specify import SECTIONS, TITLES
from app.word import exports_folder, new_document, read_stamp, stamp, today, unused_path

COLUMNS = ("No.", "Kind", "Line", "Reason", "My call")
WIDTHS_CM = (1.2, 2.2, 9.6, 6.2, 5.2)  # 24.4 cm: a landscape A4 page has 24.6 cm between its default margins
MIN_WORDS_FOR_NEW_WORDING = 3
EXTRA_PART_NAMES = {"flow": "Process flow", "metrics": "Metrics"}


def _flat(text: str) -> str:
    return " ".join(text.split())


# ---- writing the file ----------------------------------------------------------------------

def _who(by: str) -> str:
    """"by asha" or "via chat": the chat tools record how, not who, so "by via chat" would read wrongly."""
    return by if by.startswith("via ") else f"by {by}"


def _mark(line, number: int | None) -> str:
    """What follows a line, as in the Markdown: evidence ends with its IDs, a proposal says its number, kind and why."""
    if line.basis == "evidence":
        return f" [{', '.join(dict.fromkeys(line.evidence_ids))}]"
    if line.basis == "feature":
        return f" (Accepted feature: {', '.join(dict.fromkeys(line.feature_refs))}.)"
    where = f"line {number}, {line.weight}"
    done = f" {line.review.action.capitalize()} {_who(line.review.reviewed_by)}." if line.review else ""
    return f" (Proposed, {where}. Why: {line.rationale.strip()}{'' if line.rationale.strip().endswith('.') else '.'}{done})"


def _add_flow(document, record: SpecRecord, mark: str) -> None:
    """The process flow as a short list, one bullet for each step from one node to the next. Word can't draw the Mermaid diagram."""
    flow = record.spec.solution_overview.flow
    labels = {n.id: n.label for n in flow.nodes}
    document.add_paragraph(f"The web app draws this as a diagram. Here it is step by step.{mark}").runs[0].italic = True
    for edge in flow.edges:
        step = f"{labels.get(edge.source, edge.source)} \u2192 {labels.get(edge.target, edge.target)}"
        document.add_paragraph(step + (f" ({edge.label})" if edge.label else ""), style="List Bullet")


def _shade(cell, fill: str) -> None:
    props = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    props.append(shading)


def _repeat_header(row) -> None:
    """Ask Word to repeat this row at the top of every page the table spans."""
    props = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    props.append(header)


def _add_review_table(document, items: list[OpenLine]) -> None:
    section = document.add_section(WD_SECTION.NEW_PAGE)  # its own landscape page: five columns need the width
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    document.add_heading("Review table", level=1)
    document.add_paragraph(
        f"{len(items)} {'line needs' if len(items) == 1 else 'lines need'} your call. In the My call column write Confirm, Reject, or your own "
        "wording of at least three words. Leave a row blank to decide later. Don't change the other columns. When you are done, "
        "save the file and ask Claude to import it.")
    table = document.add_table(rows=1, cols=len(COLUMNS))
    table.style = "Table Grid"
    table.autofit = False
    for cell, name, width in zip(table.rows[0].cells, COLUMNS, WIDTHS_CM):
        cell.text = ""
        cell.paragraphs[0].add_run(name).bold = True
        cell.width = Cm(width)
        _shade(cell, "D9E2F3")
    for column, width in zip(table.columns, WIDTHS_CM):
        column.width = Cm(width)  # the table grid: Word and LibreOffice both read it, and ignore cell widths alone
    _repeat_header(table.rows[0])
    for item in items:
        row = table.add_row()
        # A flow is one long sentence. A line break after each ";" lets it wrap by step. Import flattens line breaks, so it still matches the spec's text.
        line = item.text.replace("; ", ";\n") if item.ref == "solution_overview.flow" else item.text
        values = (str(item.number), item.kind, line, item.reason, "")
        for cell, value, width in zip(row.cells, values, WIDTHS_CM):
            cell.text = value
            cell.width = Cm(width)
        _shade(row.cells[-1], "FFF8DC")  # the one cell to fill in


def write_spec_docx(record: SpecRecord, project_name: str, project_id: str) -> tuple[Path, list[OpenLine]]:
    """Write the spec as a .docx and return (its path, the lines in its review table). The table lists the lines still open."""
    document = new_document()
    stamp(document, kind="spec", project_id=project_id, feature_id=record.feature_id, version=record.version)
    numbers = {l.ref: n for n, l in enumerate(proposals(record), start=1)}
    items = review_items(record)

    document.add_heading(f"{record.feature_id}: {record.spec.title}", level=0)
    document.add_paragraph(f"Project: {project_name}. Spec version {record.version}"
                           + (f", accepted by {record.accepted_by}" if record.accepted else ", not accepted yet")
                           + f". Exported {today()}. {len(items)} {'line needs' if len(items) == 1 else 'lines need'} a call: see the Review table on the last page."
                           ).runs[0].italic = True
    for number, key in enumerate(SECTIONS, start=1):
        document.add_heading(f"{number}. {TITLES[key]}", level=1)
        part = None
        for line in (l for l in record.lines if l.section == key):
            if line.part != part:
                part = line.part
                document.add_heading(EXTRA_PART_NAMES.get(part) or PART_NAMES.get(part, part), level=2)
            if line.part == "flow":
                _add_flow(document, record, _mark(line, numbers.get(line.ref)))
                continue
            paragraph = document.add_paragraph(style="List Bullet")
            paragraph.add_run(f"{line.label}: " if line.part in ("metrics",) and line.label else "")
            paragraph.add_run(line.text)
            paragraph.add_run(_mark(line, numbers.get(line.ref))).italic = line.basis != "evidence"
        if key == "solution_details":
            document.add_heading("Acceptance criteria", level=2)
            document.add_paragraph("Copied from the accepted feature. They are not reviewed here.").runs[0].italic = True
            for n, c in enumerate(record.spec.solution_details.acceptance_criteria, start=1):
                document.add_paragraph(f"{n}. Given {c.given}, when {c.when}, then {c.then}")
    if items:
        _add_review_table(document, items)
    else:
        document.add_heading("Review table", level=1)
        document.add_paragraph("Nothing needs your call: every proposal in this version has a review.")
    path = unused_path(exports_folder(project_id), f"{record.feature_id}-spec-v{record.version}")
    document.save(path)
    return path, items


# ---- reading it back -----------------------------------------------------------------------

@dataclass
class TableRow:
    position: int  # 1 for the first row under the header
    number: str  # as typed
    kind: str
    line: str
    call: str  # the My call cell, whitespace flattened


@dataclass
class Reading:
    stamp: dict
    rows: list[TableRow]
    unreadable: list[dict]  # rows that don't even have five cells


class WordFileError(ValueError):
    """The file can't be used at all (not there, not Word, not ours, no table). The message says what to do."""


def open_word_file(path: str) -> Document:
    """Open a .docx a person points at. Refuses anything else, and says why, before reading it."""
    file = Path(str(path).strip().strip('"')).expanduser()
    if file.suffix.lower() != ".docx":
        raise WordFileError(f"{file.name!r} isn't a .docx file. Give the path of the Word file export_spec wrote.")
    if not file.is_file():
        raise WordFileError(f"No file at {str(file)!r}. Give the full path export_spec returned, or where you saved it.")
    if file.stat().st_size > settings.max_upload_bytes:
        raise WordFileError("That file is over 5 MB, which is far more than a spec. It isn't one of ours.")
    try:
        return Document(str(file))
    except Exception as exc:  # python-docx raises several unrelated types for a damaged or non-Word file
        raise WordFileError(f"{file.name!r} can't be opened as a Word file ({type(exc).__name__}). Save it as .docx and try again.") from exc


def read_review_table(path: str) -> Reading:
    """Read the stamp and every row of the Review table. Nothing is applied here."""
    document = open_word_file(path)
    found = read_stamp(document)
    if not found or found.get("kind") != "spec":
        raise WordFileError("This isn't a spec file Specwright wrote (its hidden label is missing). Use the file export_spec made, "
                            "not a copy of its table in another document.")
    table = next((t for t in document.tables if tuple(_flat(c.text).lower() for c in t.rows[0].cells) == tuple(c.lower() for c in COLUMNS)), None)
    if table is None:
        raise WordFileError("There is no Review table in this file (a table headed " + ", ".join(COLUMNS) + "). "
                            "If every line was already reviewed, there is nothing to import.")
    rows, unreadable = [], []
    for position, row in enumerate(table.rows[1:], start=1):
        cells = [_flat(c.text) for c in row.cells]
        if len(cells) != len(COLUMNS) or len({id(c._tc) for c in row.cells}) != len(COLUMNS):
            unreadable.append({"row": position, "line": None, "reason": "The row doesn't have five separate cells (a merged or deleted cell)."})
        elif any(cells):  # a row nobody typed in at all is just spare space
            number, kind, line, _reason, call = cells  # the Reason column is for the reader: import never uses it
            rows.append(TableRow(position, number, kind, line, call))
    return Reading(found, rows, unreadable)


def parse_call(cell: str) -> tuple[str, str | None, str | None]:
    """Read one My call cell: ("blank" | "confirm" | "reject" | "edit" | "unreadable", new wording, why unreadable). Never guesses."""
    text = _flat(cell)
    if not text:
        return "blank", None, None
    bare = text.rstrip(".!").lower()
    if bare in ("confirm", "confirmed"):
        return "confirm", None, None
    if bare in ("reject", "rejected"):
        return "reject", None, None
    first = text.split(" ")[0].strip(".,;:!").lower()
    if first in ("confirm", "confirmed", "reject", "rejected"):
        return "unreadable", None, ("It starts with Confirm or Reject but says more, so it is unclear which you mean. Write only Confirm, or only Reject, "
                                   "or write the new wording without that first word.")
    if len(text.split(" ")) < MIN_WORDS_FOR_NEW_WORDING:
        return "unreadable", None, (f"Not Confirm, not Reject, and too short to be new wording (under {MIN_WORDS_FOR_NEW_WORDING} words). "
                                   "Write Confirm or Reject, or the full new line.")
    return "edit", text, None


# ---- applying it ---------------------------------------------------------------------------

def apply_table(specs: SpecStore, project_id: str, record: SpecRecord, reading: Reading) -> dict:
    """Apply every readable row to `record` (the newest version, which the caller checked is the file's) and say what happened.

    Each row stands alone: one row failing never stops the next. Returns a dict with `applied`, `left_blank` and `not_applied`.
    """
    by_number = {n: l for n, l in enumerate(proposals(record), start=1)}
    seen: dict[str, list[int]] = {}
    for row in reading.rows:
        seen.setdefault(row.number, []).append(row.position)
    applied, blank, skipped = [], [], list(reading.unreadable)

    def skip(row: TableRow, why: str) -> None:
        skipped.append({"row": row.position, "line": int(row.number) if row.number.isdigit() else None, "reason": why,
                        "cell": row.call[:120]})  # the cell is cut and is data from the file

    for row in reading.rows:
        if not row.number.isdigit() or int(row.number) not in by_number:
            skip(row, f"{row.number!r} isn't a line number of this spec version. Line numbers run 1 to {len(by_number)}.")
            continue
        if len(seen[row.number]) > 1:
            skip(row, f"Line {row.number} appears in rows {', '.join(map(str, seen[row.number]))}. Nothing was applied to it.")
            continue
        number, line = int(row.number), by_number[int(row.number)]
        if _flat(row.kind).lower() != line.weight or _flat(row.line) != _flat(line.text):
            skip(row, "The Kind or Line cell no longer matches the spec. If you meant to reword it, put the new wording in My call and leave the Line cell alone.")
            continue
        if line.status != "pending":
            skip(row, f"Line {number} was already {line.status} since this file was made, so it wasn't changed. Use review_spec_line to change it.")
            continue
        action, text, why = parse_call(row.call)
        if action == "blank":
            blank.append(number)
        elif action == "unreadable":
            skip(row, why)
        else:
            try:
                _, done = review_by_number(specs, project_id, record.feature_id, number, action, text)
            except SpecReviewError as exc:
                skip(row, str(exc))
                continue
            applied.append({"line": number, "kind": line.weight, "result": done.status, **({"new_text": text} if text else {})})
    return {"applied": applied, "left_blank": sorted(blank), "not_applied": sorted(skipped, key=lambda s: s["row"])}
