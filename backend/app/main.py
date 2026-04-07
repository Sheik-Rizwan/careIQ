"""
CareIQ FastAPI Application -- main entry point.
"""
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Initialize Django ORM before anything else
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.django_settings")
import django
django.setup()

from app.config import get_settings
from app.middleware.tenant_context import TenantContextMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.routers import auth, residents, ai, voice, tracking, audit, backups, ml

logger = logging.getLogger("careiq")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("CareIQ API starting up...")
    yield
    logger.info("CareIQ API shutting down...")


app = FastAPI(
    title="CareIQ API",
    description="Multi-tenant healthcare SaaS platform for elderly care homes",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ── CORS ─────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Custom Middleware ────────────────────────────────────
app.add_middleware(TenantContextMiddleware)
app.add_middleware(RateLimitMiddleware)

# ── Routers ──────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/v1", tags=["Authentication"])
app.include_router(residents.router, prefix="/api/v1", tags=["Residents"])
app.include_router(ai.router, prefix="/api/v1", tags=["AI"])
app.include_router(voice.router, prefix="/api/v1", tags=["Voice"])
app.include_router(tracking.router, prefix="/api/v1", tags=["Tracking"])
app.include_router(audit.router, prefix="/api/v1", tags=["Audit"])
app.include_router(backups.router, prefix="/api/v1", tags=["Backups"])
app.include_router(ml.router, prefix="/api/v1", tags=["ML"])


@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    """Health check for Docker and load balancers."""
    return {
        "status": "healthy",
        "service": "careiq-api",
        "version": "1.0.0",
    }
