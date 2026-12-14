# ---- FastAPI backend (uv-powered) ----
FROM python:3.12-slim

# uv binary from the official Astral image (pinned for reproducible builds)
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

# Keep the virtualenv OUTSIDE /app so the source bind-mount never hides it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# 1) Install dependencies first -> this layer is cached and only rebuilds
#    when pyproject.toml / uv.lock change.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

# 2) Copy the source (the image works standalone too, but at runtime the
#    host ./backend directory is bind-mounted over /app for live edits).
COPY . .

EXPOSE 8000

# Re-sync on start (picks up dependency changes from the bind mount),
# then serve. --reload auto-restarts on Python code changes -> no rebuild,
# no restart needed for backend edits.
CMD ["sh", "-c", "uv sync && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"]
