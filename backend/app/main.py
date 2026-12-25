from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.repositories import supabase_repo as repo
from app.services.supabase_client import SupabaseError

settings = get_settings()
configure_logging(settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Phase 2: Never start production with default/missing secrets
    settings.validate_production_secrets()

    # Phase 1: Supabase is the sole persistence layer — seed public catalogue idempotently
    if settings.supabase_ready:
        try:
            repo.seed_catalogue_to_supabase()
        except SupabaseError as exc:
            logger.warning("Startup catalogue seed warning: %s", exc)

        # Phase 3: Mark any interrupted queued/running jobs from prior crash/restart as failed
        try:
            recovered = repo.recover_interrupted_jobs()
            if recovered:
                logger.info("Recovered %d interrupted job(s) on startup.", recovered)
        except SupabaseError as exc:
            logger.warning("Interrupted job recovery skipped (check migrations): %s", exc)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="AI-powered hardware engineering platform backed exclusively by Supabase.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Ensure unexpected errors return JSON with CORS headers instead of opaque browser CORS failures."""
    logger.exception("Unhandled server error on %s %s: %s", request.method, request.url.path, exc)
    origin = request.headers.get("origin", "").rstrip("/")
    headers = {}
    if origin and origin in settings.cors_origin_list:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
        headers["Vary"] = "Origin"
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {exc}"},
        headers=headers,
    )


app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "api": "/api/v1/system/health",
    }


@app.get("/health", tags=["health"])
def health_ping():
    """Lightweight ping endpoint for Render health checks and UptimeRobot keep-alive pings."""
    return {"status": "ok", "service": "prompt-to-circuit-ai"}
