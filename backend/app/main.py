from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.hardware.seed import seed_hardware_catalogue
from app.models import db_models as _models  # noqa: F401 — ensure tables registered
from app.services.supabase_sync import sync_catalogue

settings = get_settings()
configure_logging(settings.DEBUG)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure schema exists for local dev/SQLite and seed verified hardware catalogue idempotently
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_hardware_catalogue(db)
    finally:
        db.close()
    # Mirror verified boards & components to Supabase REST tables when configured
    sync_catalogue()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-powered hardware engineering platform transforming natural-language prompts into complete, validated, downloadable electronics projects.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "api": "/api/v1/system/health",
    }


@app.get("/health", tags=["health"])
def health_ping():
    """Lightweight ping endpoint for Render health checks and UptimeRobot keep-alive pings."""
    return {"status": "ok", "service": "prompt-to-circuit-ai"}
