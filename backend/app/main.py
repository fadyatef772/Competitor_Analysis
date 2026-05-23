"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    unhandled_exception_handler,
)
from app.core.logging import configure_logging, get_logger
from app.middleware.logging import RequestLoggingMiddleware
from app.routers import auth, brands, collections, competitor, health, instagram, jobs, niche, personas, prompts, trends, viral


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    configure_logging()
    logger = get_logger("startup")
    settings = get_settings()
    logger.info(
        "app_starting",
        environment=settings.environment,
        version="1.0.0",
        ai_insights=settings.use_ai_insights,
    )

    # ── Eager browser pool ────────────────────────────────────────────────
    # Launch Chromium once at startup so every scraping request reuses the
    # same browser via fresh BrowserContexts (~50ms vs ~1-3s cold launch).
    # Falls open if playwright is unavailable — the facade then drops back
    # to instaloader/mock automatically.
    from app.services.scraping.browser_pool import browser_pool
    try:
        await browser_pool.start()
    except Exception as exc:  # pragma: no cover — pool already fails open
        logger.warning("browser_pool_start_skipped", error=str(exc))

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────
    try:
        await browser_pool.stop()
    except Exception as exc:  # pragma: no cover
        logger.warning("browser_pool_stop_error", error=str(exc))
    logger.info("app_stopping")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Competitor Intelligence API",
        description="Instagram fashion competitor analysis for Egyptian brands",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["x-request-id"],
    )

    # ── Rate limiting ───────────────────────────────────────────────────────
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[f"{settings.rate_limit_per_minute}/minute"],
    )
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ── Request logging ─────────────────────────────────────────────────────
    app.add_middleware(RequestLoggingMiddleware)

    # ── Exception handlers ──────────────────────────────────────────────────
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # ── Routers ─────────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(jobs.router)
    app.include_router(brands.router)
    app.include_router(competitor.router)
    # v2 — viral intelligence
    app.include_router(viral.router)
    app.include_router(trends.router)
    app.include_router(personas.router)
    app.include_router(collections.router)
    app.include_router(niche.router)
    app.include_router(prompts.router)
    app.include_router(instagram.router)

    @app.get("/")
    async def root():
        return {"name": "Competitor Intelligence API", "docs": "/docs"}

    return app


app = create_app()
