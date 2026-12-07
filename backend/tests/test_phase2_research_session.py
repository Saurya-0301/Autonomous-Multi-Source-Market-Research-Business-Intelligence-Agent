import pytest
from fastapi.testclient import TestClient

from app.core.limits import ResearchBudget
from app.intelligence.decision_engine.task_planner import DecisionTaskPlanner
from app.intelligence.intent_engine.engine import HybridIntentEngine
from app.intelligence.intent_engine.schemas import SessionIntakeContext
from app.intelligence.research_loop.state_machine import (
    InvalidStateTransitionError,
    ResearchState,
    ResearchStateMachine,
)
from app.main import create_app


def test_intent_engine_is_domain_independent_across_industries() -> None:
    engine = HybridIntentEngine(mock_mode=True)

    fintech_spec = engine.specify(
        SessionIntakeContext(
            query="Should our startup launch a B2B digital payment platform in Europe in 2027?",
            competitors=["Stripe", "Adyen"],
        )
    )
    assert fintech_spec.industry == "fintech"
    assert fintech_spec.geography == "Europe"
    assert fintech_spec.time_horizon == "2027"
    assert fintech_spec.research_type == "market_entry_analysis"
    assert fintech_spec.decision == "startup_market_entry"
    assert fintech_spec.target_competitors == ["Stripe", "Adyen"]
    assert "regulatory_environment" in fintech_spec.objectives

    healthcare_spec = engine.specify(
        SessionIntakeContext(
            query="Compare top telemedicine competitors in the United States for 2026-2029.",
        )
    )
    assert healthcare_spec.industry == "healthcare"
    assert healthcare_spec.geography == "United States"
    assert healthcare_spec.time_horizon == "2026-2029"
    assert healthcare_spec.research_type == "competitive_landscape"


def test_intent_engine_respects_explicit_overrides_and_gemini_fallback() -> None:
    # Even if an invalid/unreachable api_key is passed in live mode, fallback produces a valid spec.
    engine = HybridIntentEngine(api_key="invalid-key", mock_mode=False)
    spec = engine.specify(
        SessionIntakeContext(
            query="Evaluate renewable energy storage demand for commercial microgrids.",
            industry="Clean Energy Storage",
            geography="Southeast Asia",
            time_horizon="2028",
            objectives=["market_size", "regulatory_environment"],
        )
    )
    assert spec.industry == "clean_energy_storage"
    assert spec.geography == "Southeast Asia"
    assert spec.time_horizon == "2028"
    assert spec.objectives == ["market_size", "regulatory_environment"]
    assert spec.extraction_mode == "deterministic"


def test_decision_task_planner_honors_budget_and_generates_competitor_tasks() -> None:
    engine = HybridIntentEngine(mock_mode=True)
    planner = DecisionTaskPlanner(mock_mode=True)
    spec = engine.specify(
        SessionIntakeContext(
            query="Assess AI SaaS market entry in India for 2027.",
            industry="saas",
            geography="India",
            time_horizon="2027",
            objectives=["market_size", "competitive_landscape"],
            competitors=["Zoho", "Freshworks", "Salesforce"],
        )
    )

    tasks = planner.generate_tasks(spec, ResearchBudget(max_tasks=4))
    assert len(tasks) == 4
    assert [t.priority for t in tasks] == [1, 2, 3, 4]
    assert tasks[0].objective == "market_size"
    assert tasks[2].title == "Competitor deep dive: Zoho"
    assert all(len(t.search_queries) >= 1 for t in tasks)


def test_research_state_machine_enforces_legal_transitions() -> None:
    assert ResearchStateMachine.transition(ResearchState.CREATED, ResearchState.SPECIFYING) == ResearchState.SPECIFYING
    assert ResearchStateMachine.transition(ResearchState.SPECIFYING, ResearchState.PLANNING) == ResearchState.PLANNING
    assert ResearchStateMachine.transition(ResearchState.PLANNING, ResearchState.PLANNED) == ResearchState.PLANNED

    with pytest.raises(InvalidStateTransitionError):
        ResearchStateMachine.transition(ResearchState.CREATED, ResearchState.COMPLETED)


def test_phase2_research_endpoints_lifecycle_pagination_and_404() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        create_resp = client.post(
            "/api/v1/research",
            json={
                "query": "Is the Indian EV market a good opportunity for a startup entering in 2027?",
                "competitors": ["Tata Motors", "Ola Electric"],
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        session_id = created["id"]

        assert created["state"] == "PLANNED"
        assert created["current_iteration"] == 1
        assert created["specification"]["industry"] == "electric_vehicles"
        assert created["specification"]["geography"] == "India"
        assert created["specification"]["time_horizon"] == "2027"
        assert created["specification"]["research_type"] == "market_entry_analysis"
        assert len(created["tasks"]) == 10  # 8 default entry objectives + 2 competitors
        assert [evt["to_state"] for evt in created["state_events"]] == [
            "CREATED",
            "SPECIFYING",
            "PLANNING",
            "PLANNED",
        ]

        list_resp = client.get("/api/v1/research")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 1
        assert list_resp.json()[0]["id"] == session_id

        detail_resp = client.get(f"/api/v1/research/{session_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["specification"]["decision"] == "startup_market_entry"

        status_resp = client.get(f"/api/v1/research/{session_id}/status")
        assert status_resp.status_code == 200
        status_body = status_resp.json()
        assert status_body["state"] == "PLANNED"
        assert status_body["allowed_next_states"] == ["FAILED", "RESEARCHING"]
        assert status_body["total_tasks"] == 10
        assert status_body["task_counts_by_status"] == {"pending": 10}

        tasks_page = client.get(f"/api/v1/research/{session_id}/tasks?limit=3&offset=2")
        assert tasks_page.status_code == 200
        assert tasks_page.json()["total"] == 10
        assert len(tasks_page.json()["items"]) == 3
        assert tasks_page.json()["items"][0]["priority"] == 3

        filtered_tasks = client.get(
            f"/api/v1/research/{session_id}/tasks?objective=competitive_landscape"
        )
        assert filtered_tasks.status_code == 200
        assert filtered_tasks.json()["total"] == 3  # 1 landscape task + 2 competitor deep dives

        missing = client.get("/api/v1/research/non-existent-id/status")
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "not_found"

