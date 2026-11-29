"""Parse a support-ticket export (CSV or Excel) into Evidence.

Help desks name their columns differently, so we accept a few common aliases.
Only an ID column and a body column are required.
"""

import csv
import io

from app.ingest.spreadsheet import find_column, read_sheets, rows_as_dicts
from app.schemas import Evidence, SourceType

ID_ALIASES = ("ticket_id", "id", "ticket", "case_id", "number")
BODY_ALIASES = ("body", "description", "message", "text", "content")
TITLE_ALIASES = ("subject", "title", "summary")


class TicketParseError(ValueError):
    pass


def tickets_from_rows(headers: list[str], rows: list[dict[str, str]]) -> list[Evidence]:
    """The shared part: find the columns, then build one Evidence per row.

    The CSV and Excel parsers both end up here, so the column aliases and the
    skip-empty rule live in one place.
    """
    id_col = find_column(headers, ID_ALIASES)
    body_col = find_column(headers, BODY_ALIASES)
    title_col = find_column(headers, TITLE_ALIASES)
    if not id_col or not body_col:
        raise TicketParseError(_missing_columns("File", headers))

    used = {id_col, body_col, title_col}
    evidence: list[Evidence] = []
    for row in rows:
        body = (row.get(body_col) or "").strip()
        if not body:
            continue  # empty tickets carry no evidence
        evidence.append(
            Evidence(
                id=row[id_col].strip(),
                source_type=SourceType.ticket,
                text=body,
                title=(row.get(title_col) or "").strip() or None if title_col else None,
                # keep every other column (priority, channel, date) as metadata
                metadata={k: v for k, v in row.items() if k not in used and v},
            )
        )
    return evidence


def _missing_columns(kind: str, headers: list[str]) -> str:
    return (
        f"{kind} needs an ID column ({', '.join(ID_ALIASES)}) and a body column "
        f"({', '.join(BODY_ALIASES)}). Found: {', '.join(headers) or 'none'}"
    )


def parse_tickets_csv(raw: str) -> list[Evidence]:
    reader = csv.DictReader(io.StringIO(raw))
    headers = reader.fieldnames or []
    if not find_column(headers, ID_ALIASES) or not find_column(headers, BODY_ALIASES):
        raise TicketParseError(_missing_columns("CSV", headers))
    return tickets_from_rows(headers, list(reader))


def parse_tickets_xlsx(data: bytes) -> list[Evidence]:
    """Use the first sheet that has an ID column and a body column."""
    sheets = read_sheets(data)
    for name, rows in sheets:
        if not rows:
            continue
        headers, body = rows_as_dicts(rows)
        if find_column(headers, ID_ALIASES) and find_column(headers, BODY_ALIASES):
            evidence = tickets_from_rows(headers, body)
            # which sheet a ticket came from is part of citing it
            for e in evidence:
                e.metadata["sheet"] = name
            return evidence
    raise TicketParseError(
        f"No sheet in this workbook has an ID column ({', '.join(ID_ALIASES)}) and a body "
        f"column ({', '.join(BODY_ALIASES)}). Sheets checked: "
        f"{', '.join(n for n, _ in sheets) or 'none'}"
    )
