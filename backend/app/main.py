"""FastAPI application.

Exposes:
  GET /health  -> used by the Docker/Compose healthcheck and the landing page.
"""

import os
import time

from fastapi import FastAPI

# Everything is configurable through the .env file (passed in by Docker Compose).
APP_NAME = os.getenv("APP_NAME", "My Awesome App")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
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
