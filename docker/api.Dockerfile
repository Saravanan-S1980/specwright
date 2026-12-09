# The API and the MCP server. They run the same code against the same database, so they share one image.
# The prototype builder is NOT run from here: the API sends builds to the builder container (docker/builder.Dockerfile).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/app

# The same layout as the repo, because the code finds its prompts and the golden datasets relative to itself.
WORKDIR /app
COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/app backend/app
COPY mcp_server mcp_server
COPY evals/datasets evals/datasets
RUN pip install -e "./backend[mcp]"

# A user that isn't root. /data holds the database and the search caches, and is a volume. /prototypes is a read-only
# mount here: the API serves the built prototypes, and the builder container writes them.
RUN useradd --uid 10001 --create-home specwright \
 && mkdir -p /data /prototypes /app/work \
 && chown specwright /data /app/work
USER specwright
WORKDIR /app/work

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
