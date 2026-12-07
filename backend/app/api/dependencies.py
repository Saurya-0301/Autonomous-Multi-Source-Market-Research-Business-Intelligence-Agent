"""Shared FastAPI dependencies for database access, configuration, and security."""

from fastapi import Depends

from app.core.config import Settings, settings
from app.core.security import verify_api_key
from app.database.session import get_db


def get_app_settings() -> Settings:
    """Return the active server-side settings object."""
    return settings


__all__ = ["Depends", "get_app_settings", "get_db", "verify_api_key"]

