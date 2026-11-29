"""Ideas become Evidence.

A short free-text idea is one item (ID I01, I02, ...). An idea backlog in a CSV or
Excel file is one item per row (ID I03-R012: file 3, row 12).
"""

import csv
import io

from app.ingest.spreadsheet import find_column, read_sheets, rows_as_dicts
from app.schemas import Evidence, SourceType


def parse_idea(raw: str, *, file_index: int = 1, filename: str = "idea") -> list[Evidence]:
    text = " ".join(raw.split())  # collapse newlines and runs of spaces
    if not text:
        return []
    return [
        Evidence(
            id=f"I{file_index:02d}",
            source_type=SourceType.idea,
            text=text,
            metadata={"source": filename},
        )
    ]


# ---- idea backlogs: a spreadsheet or CSV with one idea per row ----

TEXT_ALIASES = ("idea", "description", "summary", "title")
TITLE_ALIASES = ("title",)
# Optional columns we keep as metadata: (metadata key, accepted header)
META_COLUMNS = ("submitted_by", "votes", "date")


class IdeaParseError(ValueError):
    pass


def _ideas_from_rows(
    rows: list[list[str]], *, file_index: int, filename: str, sheet: str | None = None
) -> list[Evidence] | None:
    """Turn a table (header row first) into ideas. None means no idea column was found."""
    headers, body = rows_as_dicts(rows)
    text_cols = [c for a in TEXT_ALIASES if (c := find_column(headers, (a,)))]
    if not text_cols:
        return None
    # A row can carry both a title and a longer description. The model only reads
    # `text` and `title`, so keep both rather than dropping the title.
    title_col = find_column(headers, TITLE_ALIASES)
    cols = {k: find_column(headers, (k,)) for k in META_COLUMNS}

    evidence: list[Evidence] = []
    for row in body:
        # Prefer idea, then description, then summary, then title: the first one with words.
        text = next((" ".join(row[c].split()) for c in text_cols if row.get(c, "").strip()), "")
        if not text:
            continue
        title = (row.get(title_col) or "").strip() if title_col else ""
        if title == text:
            title = ""  # a title-only row: don't show the same words twice
        meta = {"source": filename, **({"sheet": sheet} if sheet else {})}
        meta.update({k: row[c] for k, c in cols.items() if c and row.get(c)})
        evidence.append(
            Evidence(
                # numbered after blank rows are dropped, so IDs have no gaps
                id=f"I{file_index:02d}-R{len(evidence) + 1:03d}",
                source_type=SourceType.idea,
                text=text,
                title=title or None,
                metadata=meta,
            )
        )
    return evidence


def _single_cell(rows: list[list[str]]) -> str | None:
    """A sheet with exactly one filled cell and no header is one idea."""
    cells = [c for r in rows for c in r if c.strip()]
    return cells[0] if len(cells) == 1 else None


def _ideas_from_table(rows, *, file_index, filename, sheet=None) -> list[Evidence] | None:
    found = _ideas_from_rows(rows, file_index=file_index, filename=filename, sheet=sheet)
    if found is not None:
        return found
    lone = _single_cell(rows)
    if lone is None:
        return None
    return [
        Evidence(
            id=f"I{file_index:02d}-R001",
            source_type=SourceType.idea,
            text=" ".join(lone.split()),
            metadata={"source": filename, **({"sheet": sheet} if sheet else {})},
        )
    ]


def _no_idea_column(where: str) -> IdeaParseError:
    return IdeaParseError(
        f"{where} needs an idea column ({', '.join(TEXT_ALIASES)}), or a single cell holding one idea."
    )


def parse_ideas_csv(raw: str, *, file_index: int = 1, filename: str = "ideas.csv") -> list[Evidence]:
    rows = [r for r in csv.reader(io.StringIO(raw)) if any(c.strip() for c in r)]
    if not rows:
        return []
    found = _ideas_from_table(rows, file_index=file_index, filename=filename)
    if found is None:
        raise _no_idea_column("CSV")
    return found


def parse_ideas_xlsx(data: bytes, *, file_index: int = 1, filename: str = "ideas.xlsx") -> list[Evidence]:
    """Use the first sheet that has an idea column; fall back to a one-cell sheet."""
    sheets = [(n, r) for n, r in read_sheets(data) if r]
    for name, rows in sheets:
        found = _ideas_from_rows(rows, file_index=file_index, filename=filename, sheet=name)
        if found is not None:
            return found
    for name, rows in sheets:  # second pass, so a real backlog always beats a stray cell
        found = _ideas_from_table(rows, file_index=file_index, filename=filename, sheet=name)
        if found is not None:
            return found
    if not sheets:
        return []
    raise _no_idea_column("Workbook")
