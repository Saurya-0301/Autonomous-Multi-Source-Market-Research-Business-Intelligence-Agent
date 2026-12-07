"""Database engine construction, health probing, and request-scoped sessions."""

from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def build_database(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    """Build an engine safe for PostgreSQL production and SQLite local/test runs."""
    engine_options: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        engine_options["connect_args"] = {"check_same_thread": False}
        if database_url in {"sqlite://", "sqlite:///:memory:"}:
            engine_options["poolclass"] = StaticPool
    else:
        engine_options["pool_pre_ping"] = True

    engine = create_engine(database_url, **engine_options)
    return engine, sessionmaker(bind=engine, autocommit=False, autoflush=False)


def check_database_health(engine: Engine) -> bool:
    """Verify live relational database connectivity with a lightweight SELECT 1 probe."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def get_db(request: Request) -> AsyncGenerator[Session, None]:
    """Supply one transaction boundary per API request."""
    session_local: sessionmaker[Session] = request.app.state.session_local
    database_session = session_local()
    try:
        yield database_session
    finally:
        database_session.close()

