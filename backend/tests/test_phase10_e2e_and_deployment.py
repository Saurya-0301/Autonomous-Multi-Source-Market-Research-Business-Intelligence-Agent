from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase10_multi_industry_end_to_end_pipeline_and_cross_session_memory() -> None:
    """Verify full autonomous lifecycle across 3 unrelated industries + cross-session semantic search."""
    app = create_app(database_url="sqlite://")
    scenarios = [
        {
            "query": "Is the Indian EV market a good opportunity for a startup entering in 2027?",
            "industry": "electric_vehicles",
            "geography": "India",
            "time_horizon": "2027",
            "competitors": ["Tata Motors", "Ola Electric"],
        },
        {
            "query": "Evaluate European B2B FinTech real-time payments compliance opportunities for 2028.",
            "industry": "fintech",
            "geography": "Europe",
            "time_horizon": "2028",
            "competitors": ["Stripe", "Adyen"],
        },
        {
            "query": "Should a venture enter US clinical Healthcare AI diagnostics in 2027?",
            "industry": "healthcare",
            "geography": "United States",
            "time_horizon": "2027",
            "competitors": ["Epic Systems", "Tempus"],
        },
    ]

    with TestClient(app) as client:
        session_ids: list[str] = []
        for payload in scenarios:
            created = client.post(
                "/api/v1/research",
                json={**payload, "objectives": ["market_size", "regulatory_environment"]},
            )
            assert created.status_code == 201
            session_id = created.json()["id"]
            session_ids.append(session_id)

            cont = client.post(
                f"/api/v1/research/{session_id}/continue",
                json={"max_cycles": 1, "max_tasks_per_cycle": 2},
            )
            assert cont.status_code == 200
            assert cont.json()["cycles_executed"] >= 1

            synth = client.post(f"/api/v1/research/{session_id}/synthesize")
            assert synth.status_code == 200
            assert synth.json()["state"] == "COMPLETED"

            overview = client.get(f"/api/v1/research/{session_id}/dashboard-overview")
            assert overview.status_code == 200
            ov_data = overview.json()
            assert ov_data["industry"] == payload["industry"]
            assert ov_data["geography"] == payload["geography"]
            assert ov_data["sources_count"] >= 1
            assert ov_data["recommendations_count"] >= 1

            ask = client.post(
                f"/api/v1/research/{session_id}/ask",
                json={"question": "What are the primary opportunities and risks?"},
            )
            assert ask.status_code == 200
            assert len(ask.json()["cited_sources"]) >= 1

            docx_resp = client.post(
                f"/api/v1/research/{session_id}/export",
                json={"format": "docx"},
            )
            assert docx_resp.status_code == 200
            assert docx_resp.content[:2] == b"PK"

            pdf_resp = client.post(
                f"/api/v1/research/{session_id}/export",
                json={"format": "pdf"},
            )
            assert pdf_resp.status_code == 200
            assert pdf_resp.content.startswith(b"%PDF-1.4")

        # Cross-session semantic knowledge search retrieves chunks across sessions
        cross_search = client.get(
            "/api/v1/research/knowledge/search",
            params={"q": "market growth regulatory opportunities", "top_k": 5},
        )
        assert cross_search.status_code == 200
        search_body = cross_search.json()
        assert search_body["total_hits"] >= 1
        assert len(session_ids) == 3

        # Metrics endpoint accurately aggregates database counts across all 3 sessions
        metrics = client.get("/api/v1/health/metrics")
        assert metrics.status_code == 200
        metrics_body = metrics.json()
        assert metrics_body["database_counts"]["sessions"] == 3
        assert metrics_body["database_counts"]["reports"] == 6
        assert metrics_body["database_counts"]["sources"] >= 3
        assert metrics_body["total_requests"] >= 15
        assert any("{id}" in item["route"] for item in metrics_body["top_routes"])


def test_phase10_persistence_survives_process_restart(tmp_path: Path) -> None:
    """Ensure full research session state and reports persist across app restarts."""
    db_file = tmp_path / "restart_check.db"
    db_url = f"sqlite:///{db_file}"

    app_v1 = create_app(database_url=db_url)
    with TestClient(app_v1) as client_v1:
        session_id = client_v1.post(
            "/api/v1/research",
            json={
                "query": "Assess India renewable energy grid storage market entry in 2027",
                "industry": "renewable_energy",
                "geography": "India",
                "time_horizon": "2027",
                "objectives": ["market_size"],
            },
        ).json()["id"]
        client_v1.post(
            f"/api/v1/research/{session_id}/continue",
            json={"max_cycles": 1, "max_tasks_per_cycle": 1},
        )
        client_v1.post(f"/api/v1/research/{session_id}/synthesize")
        client_v1.post(f"/api/v1/research/{session_id}/export", json={"format": "pdf"})

    # Simulate fresh process boot against the same SQLite database
    app_v2 = create_app(database_url=db_url)
    with TestClient(app_v2) as client_v2:
        detail = client_v2.get(f"/api/v1/research/{session_id}")
        assert detail.status_code == 200
        assert detail.json()["state"] == "COMPLETED"

        reports = client_v2.get(f"/api/v1/research/{session_id}/reports")
        assert reports.status_code == 200
        assert reports.json()["total"] == 1
        assert reports.json()["items"][0]["format"] == "pdf"


def test_phase10_security_headers_and_api_key_enforcement(monkeypatch) -> None:
    """Verify HTTP security headers and X-API-Key enforcement when API_AUTH_KEY is configured."""
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        health_resp = client.get("/api/v1/health/ready")
        assert health_resp.status_code == 200
        assert health_resp.headers.get("x-content-type-options") == "nosniff"
        assert health_resp.headers.get("x-frame-options") == "DENY"
        assert health_resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        assert health_resp.headers.get("x-request-id")

        monkeypatch.setattr(settings, "api_auth_key", "super-secret-phase10-key")

        unauth = client.post(
            "/api/v1/research",
            json={"query": "Is SaaS cybersecurity growing in 2027?"},
        )
        assert unauth.status_code == 401

        wrong_key = client.post(
            "/api/v1/research",
            headers={"X-API-Key": "wrong-key"},
            json={"query": "Is SaaS cybersecurity growing in 2027?"},
        )
        assert wrong_key.status_code == 401

        valid = client.post(
            "/api/v1/research",
            headers={"X-API-Key": "super-secret-phase10-key"},
            json={"query": "Is SaaS cybersecurity growing in 2027?"},
        )
        assert valid.status_code == 201


def test_phase10_deployment_artifacts_and_container_manifests() -> None:
    """Verify production container files, environment template, and deployment docs are present."""
    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    backend_df = (REPO_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    frontend_df = (REPO_ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    deployment_doc = (REPO_ROOT / "docs" / "DEPLOYMENT.md").read_text(encoding="utf-8")

    for svc in ("postgres:", "redis:", "neo4j:", "qdrant:", "backend:", "frontend:"):
        assert svc in compose
    assert "HEALTHCHECK" in backend_df
    assert "HEALTHCHECK" in frontend_df
    assert "API_AUTH_KEY=" in env_example
    assert "/api/v1/health/ready" in deployment_doc
    assert "/api/v1/health/metrics" in deployment_doc

