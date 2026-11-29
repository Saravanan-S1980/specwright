"""Get the first few characters of any supported file, as text, for the classifier.

The classifier only needs a taste of the file. Reading all of a big PDF just to
look at 2,000 characters would be slow, so we stop early.
"""

import csv
import io

from docx import Document
from pypdf import PdfReader

from app.ingest.document import DocumentParseError
from app.ingest.spreadsheet import read_sheets

HEAD_CHARS = 2000


def text_head(filename: str, data: bytes, limit: int = HEAD_CHARS) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    try:
        if ext == "docx":
            parts: list[str] = []
            size = 0
            for p in Document(io.BytesIO(data)).paragraphs:
                parts.append(p.text)
                size += len(p.text)
                if size >= limit:
                    break
            text = "\n".join(parts)
        elif ext == "pdf":
            parts, size = [], 0
            for page in PdfReader(io.BytesIO(data)).pages:
                parts.append(page.extract_text() or "")
                size += len(parts[-1])
                if size >= limit:
                    break
            text = "\n".join(parts)
        elif ext == "xlsx":
            # Show the sheet as CSV text, which is what a ticket or idea CSV looks like.
            # The classifier then sees the same shape whichever format the table came in.
            out = io.StringIO()
            writer = csv.writer(out)
            for _, rows in read_sheets(data):
                writer.writerows(rows)
                if out.tell() >= limit:
                    break
            text = out.getvalue()
        else:
            text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DocumentParseError("File isn't valid UTF-8 text") from exc
    except Exception as exc:  # python-docx, pypdf and openpyxl raise many error types on bad files
        raise DocumentParseError(f"Could not read .{ext} file: {exc}") from exc
    return text[:limit]
