"""FastAPI application factory and versioned API entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api.research import router as research_router
from app.config import settings
from app.db.database import build_database
from app.db.models import Base


class HealthResponse(BaseModel):
    status: str
    service: str
    api_version: str


def health_payload() -> HealthResponse:
    return HealthResponse(status="ok", service="market-research-bi-agent", api_version="v1")


def create_app(database_url: str | None = None) -> FastAPI:
    """Create an app with an injectable database for tests and local development."""
    engine, session_local = build_database(database_url or settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Evidence-first research workflow API.",
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_local = session_local
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get(f"{settings.api_v1_prefix}/health", response_model=HealthResponse, tags=["system"])
    async def health_check() -> HealthResponse:
        return health_payload()

    application.include_router(research_router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
