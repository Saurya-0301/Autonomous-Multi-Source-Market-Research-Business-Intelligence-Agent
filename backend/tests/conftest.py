"""Pytest fixtures ensuring deterministic offline execution even when live keys exist in backend/.env."""

import pytest

from app.core.config import settings


@pytest.fixture(autouse=True)
def _force_offline_mock_mode_for_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent unit/integration tests from calling live external APIs when developer .env has keys."""
    monkeypatch.setattr(settings, "mock_mode", True)

