# 0008: The MCP server is a thin wrapper over the backend

Date: 2026-11-29

## Context
We want Claude Desktop and Claude Code to call Specwright directly. That needs an MCP server. The pipeline already exists behind FastAPI routes, so the risk is writing the logic twice.

## Decision
`mcp_server/server.py` uses FastMCP from the official `mcp` SDK and exposes two tools, `synthesize_tickets` and `list_datasets`. It imports `parse_tickets_csv` and `synthesize` from `backend/app` and adds only what the new door needs: a size cap, clean error messages, and JSON output. Injection defence stays in `synthesize()` (escaping and `<ticket>` tags), so both doors get it for free.

The server uses stdio, because Claude Desktop and Claude Code both start local servers that way. The CSV travels as text in the tool call, since the server can't assume it shares a disk with the client.

We pin `mcp>=1.2,<2`. Version 2 renamed `FastMCP` to `MCPServer`, and the task and most docs use the FastMCP name.

## Alternatives considered
- Wrap the FastAPI app over HTTP: needs a running web server and auth for a local tool.
- Copy the pipeline into the server: two places to fix every bug.
- Accept a file path instead of CSV text: the model could point it at any file on the laptop, which is a bigger trust risk.

## Consequences
One pipeline, two doors. A prompt or schema change shows up in both with no extra work.

Each call costs real API money (about $0.07 for 200 tickets), and the key comes from `SPECWRIGHT_API_KEY` in the server's environment. Tool calls are long (about 25 seconds), which clients may time out on for large files. We'd revisit with progress reporting if that bites.
