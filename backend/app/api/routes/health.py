"""Health, liveness, readiness, and operational metrics probes for MarketMind AI."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.config import settings
from app.database.session import check_database_health
from app.models.knowledge import ClaimModel
from app.models.reports import ReportModel
from app.models.research import ResearchSessionModel
from app.models.sources import SourceModel

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    status: str
    service: str
    api_version: str


class LivenessResponse(BaseModel):
    status: str
    service: str
    environment: str
    version: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    status: str
    service: str
    environment: str
    version: str
    database_backend: str
    database_connected: bool
    mock_mode: bool
    integrations: dict[str, bool]


def health_payload() -> HealthResponse:
    """Return the stable v1 health payload."""
    return HealthResponse(status="ok", service="market-research-bi-agent", api_version="v1")


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Basic availability check."""
    return health_payload()


@router.get("/health/live", response_model=LivenessResponse)
async def liveness_check() -> LivenessResponse:
    """Process liveness check for container orchestration."""
    return LivenessResponse(
        status="alive",
        service="marketmind-ai",
        environment=settings.environment,
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc),
    )


class RouteMetricItem(BaseModel):
    route: str
    count: int
    errors: int
    avg_latency_ms: float


class MetricsResponse(BaseModel):
    service: str
    version: str
    environment: str
    started_at: datetime
    uptime_seconds: float
    total_requests: int
    error_requests: int
    avg_latency_ms: float
    requests_by_status_class: dict[str, int]
    top_routes: list[RouteMetricItem]
    database_counts: dict[str, int]
    security_posture: dict[str, bool | int]


@router.get("/health/ready", response_model=ReadinessResponse)
async def readiness_check(request: Request) -> ReadinessResponse | JSONResponse:
    """Verify relational database connectivity and report safe subsystem readiness."""
    db_ok = check_database_health(request.app.state.engine)
    payload = ReadinessResponse(
        status="ready" if db_ok else "degraded",
        service="marketmind-ai",
        environment=settings.environment,
        version=settings.app_version,
        database_backend=settings.database_backend,
        database_connected=db_ok,
        mock_mode=settings.effective_mock_mode,
        integrations=settings.configured_integrations(),
    )
    if not db_ok:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload.model_dump(mode="json"))
    return payload


@router.get("/health/metrics", response_model=MetricsResponse)
async def operational_metrics(
    request: Request,
    db: Session = Depends(get_db),
) -> MetricsResponse:
    """Expose runtime telemetry, entity counts, and security posture for observability."""
    snap = request.app.state.metrics.snapshot()
    db_counts = {
        "sessions": int(db.scalar(select(func.count()).select_from(ResearchSessionModel)) or 0),
        "sources": int(db.scalar(select(func.count()).select_from(SourceModel)) or 0),
        "claims": int(db.scalar(select(func.count()).select_from(ClaimModel)) or 0),
        "reports": int(db.scalar(select(func.count()).select_from(ReportModel)) or 0),
    }
    return MetricsResponse(
        service="marketmind-ai",
        version=settings.app_version,
        environment=settings.environment,
        started_at=snap["started_at"],
        uptime_seconds=snap["uptime_seconds"],
        total_requests=snap["total_requests"],
        error_requests=snap["error_requests"],
        avg_latency_ms=snap["avg_latency_ms"],
        requests_by_status_class=snap["requests_by_status_class"],
        top_routes=[RouteMetricItem(**item) for item in snap["top_routes"]],
        database_counts=db_counts,
        security_posture={
            "api_auth_enabled": bool(settings.api_auth_key),
            "rate_limit_rpm": settings.rate_limit_requests_per_minute,
            "mock_mode": settings.effective_mock_mode,
        },
    )

