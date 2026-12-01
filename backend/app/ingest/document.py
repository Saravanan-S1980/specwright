"""Parse requirements docs and SOPs into Evidence, one per paragraph or step.

Plain code, no AI. IDs look like D02-P007: paragraph 7 of the second file.
Each item carries the nearest heading above it, so a citation can say
"Step 4 under 'Check-in'" and not just "somewhere in the SOP".

Formats: .md, .txt, .docx (python-docx) and .pdf (pypdf).
"""

import io
import re

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

from app.schemas import Evidence, SourceType

_STEP = re.compile(r"^\s*(\d+[.)]|[-*•])\s+")
_MD_HEADING = re.compile(r"^#{1,6}\s+(.*)$")


class DocumentParseError(ValueError):
    pass


def _looks_like_heading(line: str, buf: list[str]) -> bool:
    if len(line) > 60 or _STEP.match(line) or line.endswith((".", "?", "!", ":", ",", ";")):
        return False
    # mid-paragraph (previous line didn't finish a sentence) means it's a wrapped line
    return not buf or buf[-1].endswith((".", "?", "!", ":"))


def _split_text(text: str, *, markdown: bool) -> list[tuple[str | None, str]]:
    """Split plain text into (heading, paragraph) pairs.

    Paragraphs are blank-line separated. A numbered or bulleted line always
    starts a new item, because each SOP step should be citable on its own.
    """
    items: list[tuple[str | None, str]] = []
    heading: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if buf:
            items.append((heading, " ".join(buf)))
            buf.clear()

    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n"))
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        for line in lines:
            m = _MD_HEADING.match(line)
            if m:
                flush()
                heading = m[1].strip()
            elif not markdown and _looks_like_heading(line, buf):
                # .txt and .pdf have no # syntax (and PDFs lose blank lines), so
                # we guess: a short line with no end punctuation, sitting where
                # a paragraph just ended, is a heading.
                flush()
                heading = line
            elif _STEP.match(line):
                flush()
                buf.append(line)
            else:
                buf.append(line)  # wrapped line: join into the current paragraph
        flush()
    return items


def _is_heading(paragraph: Paragraph) -> bool:
    style = (paragraph.style.name or "") if paragraph.style is not None else ""
    return style.startswith("Heading") or style == "Title"


def table_rows(table: Table) -> list[str]:
    """One text line per table row, so each row is one citable item.

    The first row is the header when there are two or more rows, and every other
    row reads "Header: value; Header: value". A one-row table has no header, so
    its cells are joined with " | ". Empty cells and empty rows are skipped, and
    a merged cell (which python-docx returns once per column it spans) counts once.
    """
    grid: list[list[str]] = []
    for row in table.rows:
        cells: list[str] = []
        previous = None
        for cell in row.cells:
            if previous is not None and cell._tc is previous:
                continue  # same merged cell again
            previous = cell._tc
            cells.append(" ".join(cell.text.split()))
        grid.append(cells)
    if len(grid) < 2:
        return [" | ".join(c for c in row if c) for row in grid if any(row)]
    header, body = grid[0], grid[1:]
    rows = []
    for cells in body:
        pairs = [f"{header[i]}: {c}" if i < len(header) and header[i] else c
                 for i, c in enumerate(cells) if c]
        if pairs:
            rows.append("; ".join(pairs))
    return rows


def _docx_blocks(doc) -> list[Paragraph | Table]:
    """Paragraphs and tables in the order they appear on the page."""
    return list(doc.iter_inner_content())


def _docx_items(data: bytes) -> list[tuple[str | None, str]]:
    doc = Document(io.BytesIO(data))
    items: list[tuple[str | None, str]] = []
    heading: str | None = None
    for block in _docx_blocks(doc):
        if isinstance(block, Table):
            items += [(heading, row) for row in table_rows(block)]
            continue
        text = block.text.strip()
        if not text:
            continue
        if _is_heading(block):
            heading = text
        else:
            items.append((heading, text))
    return items


def _pdf_text(data: bytes, page_sep: str = "\n\n") -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        text = page_sep.join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:  # pypdf raises several error types for bad files
        raise DocumentParseError(f"Could not read PDF: {exc}") from exc
    if not text.strip():
        # scanned PDFs have no text layer; OCR is out of scope for now
        raise DocumentParseError("PDF has no extractable text (is it a scan?)")
    return text


def _pdf_items(data: bytes) -> list[tuple[str | None, str]]:
    return _split_text(_pdf_text(data), markdown=False)


def extract_text(filename: str, data: bytes) -> str:
    """Get the plain text out of any text-like file: .txt, .md, .vtt, .docx or .pdf.

    The transcript parser uses this so a meeting saved from Word or as a PDF
    becomes speaker turns exactly like a .txt file does.
    """
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "docx":
        try:
            # A blank line between paragraphs keeps each Word paragraph its own turn.
            # Headings ("Product sync, 12 March") are labels, not things anyone said.
            # A table (an action-item grid, say) contributes one paragraph per row.
            parts: list[str] = []
            for block in _docx_blocks(Document(io.BytesIO(data))):
                if isinstance(block, Table):
                    parts += table_rows(block)
                elif block.text.strip() and not _is_heading(block):
                    parts.append(block.text)
            return "\n\n".join(parts)
        except Exception as exc:
            raise DocumentParseError(f"Could not read .docx: {exc}") from exc
    if ext == "pdf":
        # pages join with a single newline: a speaker's turn can run across a page break
        return _pdf_text(data, page_sep="\n")
    return data.decode("utf-8-sig")


def parse_document(
    data: bytes,
    *,
    file_index: int,
    filename: str,
    source_type: SourceType = SourceType.sop,
) -> list[Evidence]:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "docx":
        try:
            items = _docx_items(data)
        except Exception as exc:
            raise DocumentParseError(f"Could not read .docx: {exc}") from exc
    elif ext == "pdf":
        items = _pdf_items(data)
    elif ext in ("md", "txt"):
        items = _split_text(data.decode("utf-8-sig"), markdown=ext == "md")
    else:
        raise DocumentParseError(f"Unsupported document type: .{ext}")

    return [
        Evidence(
            id=f"D{file_index:02d}-P{n:03d}",
            source_type=source_type,
            text=text,
            metadata={"source": filename, **({"heading": heading} if heading else {})},
        )
        for n, (heading, text) in enumerate(items, start=1)
    ]
