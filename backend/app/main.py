"""FastAPI application factory, observability middleware, and versioned API entry point."""

import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.research import router as research_router
from app.api.routes.health import HealthResponse, health_payload, router as health_router
from app.api.routes.research import router as marketmind_research_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.limits import RateLimitPolicy, SlidingWindowRateLimiter
from app.core.logging import configure_logging, get_logger, request_id_context
from app.core.observability import RuntimeMetricsCollector
from app.database.base import Base
from app.database.session import build_database

# Ensure all ORM tables are registered with Base.metadata before create_all.
from app.db import models as _legacy_models  # noqa: F401
from app.models import intelligence as _marketmind_intelligence_models  # noqa: F401
from app.models import knowledge as _marketmind_knowledge_models  # noqa: F401
from app.models import reports as _marketmind_report_models  # noqa: F401
from app.models import research as _marketmind_models  # noqa: F401
from app.models import sources as _marketmind_source_models  # noqa: F401
from app.models import strategic as _marketmind_strategic_models  # noqa: F401

logger = get_logger(__name__)


def create_app(database_url: str | None = None) -> FastAPI:
    """Create a MarketMind AI FastAPI app with injectable database for tests and local dev."""
    configure_logging(level=settings.log_level, json_format=settings.log_json)
    engine, session_local = build_database(database_url or settings.database_url)
    rate_limiter = SlidingWindowRateLimiter(
        RateLimitPolicy(requests_per_minute=settings.rate_limit_requests_per_minute)
    )
    metrics_collector = RuntimeMetricsCollector()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        Base.metadata.create_all(bind=engine)
        logger.info(
            "MarketMind AI started (env=%s, db=%s, mock_mode=%s)",
            settings.environment,
            settings.database_backend,
            settings.effective_mock_mode,
        )
        yield
        engine.dispose()
        logger.info("MarketMind AI shut down cleanly")

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="MarketMind AI — Autonomous Market Intelligence & Strategic Decision Platform.",
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_local = session_local
    application.state.rate_limiter = rate_limiter
    application.state.metrics = metrics_collector

    register_exception_handlers(application)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition", "X-Report-ID", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        token = request_id_context.set(request_id)
        started = time.perf_counter()
        try:
            client_ip = request.client.host if request.client else "unknown"
            if not request.url.path.endswith("/health") and not rate_limiter.allow(client_ip):
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "rate_limited",
                            "message": "Rate limit exceeded. Retry shortly.",
                            "request_id": request_id,
                        }
                    },
                    headers={"X-Request-ID": request_id},
                )
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - started) * 1000
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            metrics_collector.record(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=elapsed_ms,
            )
            logger.info("%s %s -> %s (%.1fms)", request.method, request.url.path, response.status_code, elapsed_ms)
            return response
        finally:
            request_id_context.reset(token)

    application.include_router(health_router, prefix=settings.api_v1_prefix)
    application.include_router(marketmind_research_router, prefix=settings.api_v1_prefix)
    application.include_router(research_router, prefix=settings.api_v1_prefix)
    return application


app = create_app()

__all__ = ["HealthResponse", "app", "create_app", "health_payload"]
