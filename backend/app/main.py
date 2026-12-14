"""FastAPI application.

Exposes:
  GET /health  -> used by the Docker/Compose healthcheck and the landing page.
"""

import os
import time
import tomllib
from pathlib import Path

from fastapi import FastAPI

# Everything is configurable through the .env file (passed in by Docker Compose).
APP_NAME = os.getenv("APP_NAME", "My Awesome App")
# Version comes from pyproject.toml (single source of truth, ships with the
# code on every deploy) instead of a server-side .env value that goes stale.
APP_VERSION = tomllib.loads(
    (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text()
)["project"]["version"]
STARTED_AT = time.time()

app = FastAPI(title=APP_NAME, version=APP_VERSION)


@app.get("/health")
def health() -> dict:
    """Health endpoint for Docker, Compose, the reverse proxy and the UI."""
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "uptime_seconds": round(time.time() - STARTED_AT, 1),
    }


@app.get("/api/info")
def info() -> dict:
    """Small example API route (proxied under /api/* by Caddy)."""
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "python": os.getenv("PYTHON_VERSION", "unknown"),
        "docs": "/docs",
    }
