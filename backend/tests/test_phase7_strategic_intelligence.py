from fastapi.testclient import TestClient

from app.main import create_app


def test_phase7_strategic_decision_synthesis_opportunities_risks_scenarios_and_recommendations() -> None:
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

        # Run one autonomous cycle (Acquire -> Build Knowledge -> Recalculate -> EVALUATING)
        client.post(f"/api/v1/research/{session_id}/continue", json={"max_cycles": 1, "max_tasks_per_cycle": 2})

        # Synthesize Strategic Decisions
        synth = client.post(f"/api/v1/research/{session_id}/synthesize")
        assert synth.status_code == 200
        s_body = synth.json()
        assert s_body["state"] == "COMPLETED"
        assert s_body["opportunities_created"] >= 1
        assert s_body["risks_created"] == 5
        assert s_body["recommendations_created"] == 2
        assert s_body["scenarios_created"] == 3
        assert s_body["is_data_limited"] is True  # mock_mode=True -> explicitly flagged data-limited!

        opps_resp = client.get(f"/api/v1/research/{session_id}/opportunities")
        assert opps_resp.status_code == 200
        opps_body = opps_resp.json()
        assert opps_body["total_opportunities"] >= 1
        assert opps_body["total_risks"] == 5
        first_opp = opps_body["opportunities"][0]
        assert 0.15 <= first_opp["overall_score"] <= 0.95
        assert first_opp["is_data_limited"] is True
        assert "Directional Score Only" in first_opp["score_explanation"]

        risk_categories = {r["category"] for r in opps_body["risks"]}
        assert {"competitive", "regulatory", "adoption", "technology", "financial"} <= risk_categories

        recs_resp = client.get(f"/api/v1/research/{session_id}/recommendations")
        assert recs_resp.status_code == 200
        recs_body = recs_resp.json()
        assert recs_body["total_recommendations"] == 2
        assert recs_body["total_scenarios"] == 3
        scenario_types = {sc["scenario_type"] for sc in recs_body["scenarios"]}
        assert scenario_types == {"optimistic", "base", "pessimistic"}
        assert all(len(sc["assumptions"]) >= 3 for sc in recs_body["scenarios"])

