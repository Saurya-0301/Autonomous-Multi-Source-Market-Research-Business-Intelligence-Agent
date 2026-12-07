import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import BudgetExceededError
from app.core.limits import RateLimitPolicy, ResearchBudget, SlidingWindowRateLimiter
from app.core.logging import SecretRedactionFilter
from app.core.security import mask_secret, validate_external_url
from app.main import create_app


def test_health_live_and_ready_endpoints() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json() == {
            "status": "ok",
            "service": "market-research-bi-agent",
            "api_version": "v1",
        }

        live = client.get("/api/v1/health/live")
        assert live.status_code == 200
        live_body = live.json()
        assert live_body["status"] == "alive"
        assert live_body["service"] == "marketmind-ai"
        assert "X-Request-ID" in live.headers

        ready = client.get("/api/v1/health/ready", headers={"X-Request-ID": "req-phase1-check"})
        assert ready.status_code == 200
        assert ready.headers["X-Request-ID"] == "req-phase1-check"
        ready_body = ready.json()
        assert ready_body["status"] == "ready"
        assert ready_body["database_backend"] == "sqlite"
        assert ready_body["database_connected"] is True
        assert isinstance(ready_body["integrations"], dict)


def test_readiness_returns_503_when_database_probe_fails(monkeypatch) -> None:
    app = create_app(database_url="sqlite://")
    monkeypatch.setattr("app.api.routes.health.check_database_health", lambda _: False)
    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["database_connected"] is False


def test_settings_redacts_integrations_and_computes_mock_mode() -> None:
    cfg = Settings(
        _env_file=None,
        gemini_api_key=None,
        tavily_api_key="secret-tavily",
        extra_cors_origins="https://app.example.com, http://localhost:3000",
    )
    assert cfg.effective_mock_mode is True
    assert cfg.cors_origins == ["http://localhost:3000", "https://app.example.com"]
    flags = cfg.configured_integrations()
    assert flags["gemini"] is False
    assert flags["tavily"] is True
    assert "secret-tavily" not in str(flags)


def test_research_budget_and_rate_limiter() -> None:
    budget = ResearchBudget(max_iterations=3, max_tasks=10, max_duration_seconds=120, max_tokens=5000)
    assert budget.has_remaining_capacity(iterations_used=2, tasks_created=5, elapsed_seconds=30, tokens_used=1000) is True
    assert budget.has_remaining_capacity(iterations_used=3, tasks_created=5, elapsed_seconds=30, tokens_used=1000) is False
    assert budget.has_remaining_capacity(iterations_used=1, tasks_created=10, elapsed_seconds=30, tokens_used=1000) is False

    limiter = SlidingWindowRateLimiter(RateLimitPolicy(requests_per_minute=2, window_seconds=60))
    assert limiter.allow("client-1", now=100.0) is True
    assert limiter.allow("client-1", now=110.0) is True
    assert limiter.allow("client-1", now=120.0) is False
    assert limiter.allow("client-1", now=161.0) is True


def test_security_masking_and_ssrf_url_validation() -> None:
    assert mask_secret(None) == "<unset>"
    assert mask_secret("abcd") == "****"
    assert mask_secret("sk-1234567890") == "sk-1*********"

    assert validate_external_url("https://example.gov.in/report") == "https://example.gov.in/report"
    for bad_url in [
        "file:///etc/passwd",
        "http://localhost:8000/api",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
    ]:
        with pytest.raises(ValueError):
            validate_external_url(bad_url)


def test_secret_redaction_filter_masks_credentials() -> None:
    log_filter = SecretRedactionFilter()
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "api_key=supersecretvalue token:abc123", (), None)
    assert log_filter.filter(record) is True
    assert "supersecretvalue" not in record.msg
    assert "abc123" not in record.msg
    assert "***REDACTED***" in record.msg


def test_domain_exception_handler_returns_structured_json() -> None:
    app = create_app(database_url="sqlite://")

    @app.get("/_test/budget-error")
    async def trigger_budget_error():
        raise BudgetExceededError("Iteration limit reached")

    with TestClient(app) as client:
        response = client.get("/_test/budget-error", headers={"X-Request-ID": "req-err-1"})
    assert response.status_code == 429
    assert response.json() == {
        "error": {
            "code": "budget_exceeded",
            "message": "Iteration limit reached",
            "request_id": "req-err-1",
        }
    }

