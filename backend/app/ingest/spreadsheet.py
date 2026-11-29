"""Read an .xlsx file into plain rows of text, so parsers don't care where a table came from.

Both the ticket parser and the idea parser need the same three things: open the
workbook, turn every cell into text, and find a column by its many possible names.
They live here once.
"""

import io
from datetime import date, datetime

from openpyxl import load_workbook


class SpreadsheetParseError(ValueError):
    pass


OLD_XLS_MESSAGE = (
    "Old .xls files aren't supported. In Excel choose File > Save As > "
    "Excel Workbook (.xlsx) and upload that."
)


def cell_text(value: object) -> str:
    """Turn any cell value into text.

    Excel stores dates and numbers as real types. A ticket number like 1001 comes
    back as the float 1001.0, and a date as a datetime. We want "1001" and
    "2026-03-04", never "1001.0" or "2026-03-04 00:00:00".
    """
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat(" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_sheets(data: bytes) -> list[tuple[str, list[list[str]]]]:
    """Return [(sheet name, rows)] for every visible sheet. Blank rows are dropped."""
    try:
        # data_only=True gives the last calculated value of a formula, not the formula text.
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises several error types on corrupt files
        raise SpreadsheetParseError(f"Could not read .xlsx file: {exc}") from exc
    sheets = []
    try:
        for sheet in book.worksheets:
            if sheet.sheet_state != "visible":
                continue
            rows = [[cell_text(c) for c in row] for row in sheet.iter_rows(values_only=True)]
            rows = [r for r in rows if any(r)]  # skip blank rows
            sheets.append((sheet.title, rows))
    finally:
        book.close()
    return sheets


def find_column(headers: list[str], aliases: tuple[str, ...]) -> str | None:
    """Return the header that matches the first alias found.

    Case, spaces and underscores don't matter: "Submitted by", "submitted_by" and
    "SUBMITTED BY" are the same column.
    """
    def norm(name: str) -> str:
        return name.strip().lower().replace(" ", "_")

    by_name = {norm(h): h for h in headers}
    for alias in aliases:
        if alias in by_name:
            return by_name[alias]
    return None


def rows_as_dicts(rows: list[list[str]]) -> tuple[list[str], list[dict[str, str]]]:
    """First row is the header. Columns with an empty header are ignored."""
    headers = rows[0]
    keep = [i for i, h in enumerate(headers) if h.strip()]
    names = [headers[i] for i in keep]
    body = [{headers[i]: (r[i] if i < len(r) else "") for i in keep} for r in rows[1:]]
    return names, body
