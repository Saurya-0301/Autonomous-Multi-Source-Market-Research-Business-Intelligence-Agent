"""Database construction and request-scoped SQLAlchemy sessions."""

from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def build_database(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    """Build an engine that is safe for local FastAPI and isolated test clients."""
    engine_options: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        engine_options["connect_args"] = {"check_same_thread": False}
        if database_url == "sqlite://":
            engine_options["poolclass"] = StaticPool

    engine = create_engine(database_url, **engine_options)
    return engine, sessionmaker(bind=engine, autocommit=False, autoflush=False)


async def get_db(request: Request) -> AsyncGenerator[Session, None]:
    """Supply one transaction boundary per API request."""
    session_local: sessionmaker[Session] = request.app.state.session_local
    database_session = session_local()
    try:
        yield database_session
    finally:
        database_session.close()
