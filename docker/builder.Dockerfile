# The prototype builder, on its own. It is the one part of Specwright that runs code a model wrote: it runs `npm`, builds
# the prototype and drives a browser. The network rules that fence it live in docker-compose.yml (ADR 0044).
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers

# Node, for the prototype's Vite build. Copied from the official image so the version is the one the scaffold was tested with (22).
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

WORKDIR /app
COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/app backend/app
RUN pip install -e ./backend && playwright install --with-deps chromium

# The click-through opens each build in Chromium. Pointing SPECWRIGHT_CHROMIUM at it makes the code add --no-sandbox, which a
# container needs anyway: Chromium's own sandbox wants kernel features that docker's default profile blocks. The container is the sandbox here.
RUN ln -s "$(find /opt/pw-browsers -name chrome -type f | head -n 1)" /usr/local/bin/chromium
ENV SPECWRIGHT_CHROMIUM=/usr/local/bin/chromium

# A user that isn't root, with a home for npm's cache and the agent's settings. The model harness would otherwise try to reach
# hosts the proxy refuses (updates, telemetry). None of it is needed to build.
RUN useradd --uid 10001 --create-home builder && mkdir -p /prototypes /app/work && chown builder /prototypes /app/work
ENV HOME=/home/builder DISABLE_AUTOUPDATER=1 DISABLE_TELEMETRY=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
USER builder
WORKDIR /app/work

EXPOSE 9000
CMD ["uvicorn", "app.builder_service:app", "--host", "0.0.0.0", "--port", "9000"]
