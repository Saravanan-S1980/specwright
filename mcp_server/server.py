"""Specwright as an MCP server.

MCP (Model Context Protocol) is a standard way for an AI app, like Claude
Desktop or Claude Code, to discover and call tools that live in another
program. This file registers two tools. It holds no pipeline logic: it calls
the same backend functions the FastAPI routes call.

Run it:  python -m mcp_server.server   (talks over stdin/stdout, "stdio")
"""

import json
import logging
import sys
from pathlib import Path

# Repo root on the path, so `mcp_server` imports whether this file runs as a
# script (Claude Desktop) or as a module (tests).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Must run before any `mcp` import: works around Windows blocking pywin32.
from mcp_server import win32_shim  # noqa: E402

win32_shim.install()

from mcp.server.fastmcp import FastMCP  # noqa: E402

from app.config import settings
from app.ingest.tickets import TicketParseError, parse_tickets_csv
from app.llm import StructuredOutputError
from app.stages.synthesize import synthesize

# Why stderr? Over stdio, stdout carries the protocol messages. One stray
# print() to stdout would corrupt the conversation with the client.
logging.basicConfig(stream=sys.stderr, level=logging.INFO)

DATASETS_DIR = Path(__file__).resolve().parent.parent / "evals" / "datasets"

mcp = FastMCP("specwright")


@mcp.tool()
def synthesize_tickets(csv_text: str) -> dict:
    """Find the user problems in a support-ticket CSV and return them ranked.

    The CSV needs an ID column (ticket_id, id, ...) and a body column
    (body, description, ...). A subject column is optional. Problems come back
    most tickets first, each citing the ticket IDs that show it.
    """
    # Same size cap as the API upload route. The CSV is untrusted: it is
    # parsed into data, and synthesize() escapes it and wraps it in tags, so
    # text inside a ticket can't act as an instruction.
    if len(csv_text.encode("utf-8")) > settings.max_upload_bytes:
        raise ValueError("CSV too large (5 MB max)")
    try:
        evidence = parse_tickets_csv(csv_text)
    except TicketParseError as exc:
        raise ValueError(str(exc)) from exc
    if not evidence:
        raise ValueError("The CSV has no tickets with a body.")
    try:
        result = synthesize(evidence)
    except StructuredOutputError as exc:
        raise RuntimeError(f"The model didn't return a valid problem list: {exc}") from exc
    # mode="json" turns enums like Severity into plain strings.
    return result.model_dump(mode="json")


@mcp.tool()
def list_datasets() -> list[dict]:
    """List the golden datasets: name, ticket count and the planted problems."""
    datasets = []
    for truth_file in sorted(DATASETS_DIR.glob("*/planted_problems.json")):
        truth = json.loads(truth_file.read_text(encoding="utf-8"))
        datasets.append({
            "name": truth_file.parent.name,
            "total_tickets": truth.get("total_tickets"),
            "noise_tickets": truth.get("noise_tickets"),
            "planted_problems": [
                {"id": p["id"], "title": p["title"], "expected_count": p["expected_count"]}
                for p in truth["problems"]
            ],
            "csv_path": str(truth_file.parent / "tickets.csv"),
        })
    return datasets


if __name__ == "__main__":
    mcp.run()  # default transport is stdio
