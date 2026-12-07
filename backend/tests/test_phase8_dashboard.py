from fastapi.testclient import TestClient

from app.main import create_app


def test_phase8_dashboard_overview_and_evidence_grounded_followup_qa() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        session_id = client.post(
            "/api/v1/research",
            json={
                "query": "Is the Indian EV market a good opportunity for a startup entering in 2027?",
                "industry": "electric_vehicles",
                "geography": "India",
                "time_horizon": "2027",
                "objectives": ["market_size", "regulatory_environment"],
                "competitors": ["Tata Motors", "Ola Electric"],
            },
        ).json()["id"]

        client.post(f"/api/v1/research/{session_id}/continue", json={"max_cycles": 1, "max_tasks_per_cycle": 2})
        client.post(f"/api/v1/research/{session_id}/synthesize")

        overview_resp = client.get(f"/api/v1/research/{session_id}/dashboard-overview")
        assert overview_resp.status_code == 200
        overview = overview_resp.json()
        assert overview["state"] == "COMPLETED"
        assert overview["industry"] == "electric_vehicles"
        assert overview["geography"] == "India"
        assert overview["sources_count"] == 6
        assert overview["total_claims_count"] > 0
        assert overview["opportunities_count"] >= 1
        assert overview["recommendations_count"] == 2
        assert len(overview["claim_status_distribution"]) >= 3
        assert len(overview["opportunity_factor_series"]) == 6
        assert len(overview["competitor_presence_series"]) == 2

        ask_resp = client.post(
            f"/api/v1/research/{session_id}/ask",
            json={"question": "What is the recommended entry strategy and biggest risks?"},
        )
        assert ask_resp.status_code == 200
        ask_body = ask_resp.json()
        assert ask_body["session_id"] == session_id
        assert len(ask_body["answer"]) > 30
        assert ask_body["is_data_limited"] is True
        assert len(ask_body["cited_sources"]) >= 1
        assert len(ask_body["matched_claims"]) >= 1

