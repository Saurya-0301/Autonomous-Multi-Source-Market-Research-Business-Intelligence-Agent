from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.limits import ResearchBudget
from app.intelligence.research_loop.evaluator import (
    DynamicReplanner,
    ResearchGap,
    ResearchStateEvaluator,
    ResearchStateSnapshot,
)
from app.models.knowledge import ClaimModel, EvidenceModel
from app.models.research import ResearchSessionModel, ResearchTaskModel
from app.models.sources import SourceModel
from app.main import create_app


def test_evaluator_detects_gaps_prioritizes_and_enforces_stop_conditions() -> None:
    evaluator = ResearchStateEvaluator()
    session = ResearchSessionModel(
        id="sess-1",
        query="Assess FinTech compliance SaaS in Europe",
        state="EVALUATING",
        overall_confidence=0.45,
        current_iteration=1,
        tokens_used=1000,
    )
    old_date = datetime.now(timezone.utc) - timedelta(days=900)
    src = SourceModel(
        id="src-1",
        session_id="sess-1",
        canonical_url="https://single-domain.org/report",
        raw_url="https://single-domain.org/report",
        domain="single-domain.org",
        title="Old Report",
        source_type="industry_report",
        is_mock=False,
    )
    ev = EvidenceModel(
        id="ev-1",
        session_id="sess-1",
        source_id="src-1",
        source_document_id="doc-1",
        research_task_id="task-1",
        excerpt="Old figure 10%",
        published_at=old_date,
    )
    claim = ClaimModel(
        id="c-1",
        session_id="sess-1",
        metric_key="market_size",
        claim_text="Size 10B",
        numeric_value=10.0,
        unit="billion",
        period="2023",
        scope_definition="general_scope",
        claim_kind="fact",
        verification_status="conflicting",
        confidence_score=0.4,
    )
    task = ResearchTaskModel(
        id="task-1",
        session_id="sess-1",
        iteration_id="iter-1",
        objective="market_size",
        title="Market sizing",
        description="desc",
        task_type="market_sizing",
        search_queries=["fintech market size"],
        target_source_types=["industry_report"],
        priority=1,
        status="completed",
    )

    snapshot = ResearchStateSnapshot(
        session=session,
        tasks=[task],
        sources=[src],
        evidences=[ev],
        claims=[claim],
        competitors=[],
        insights=[],
        budget=ResearchBudget(max_iterations=3, max_tasks=10, max_duration_seconds=300, max_tokens=50_000),
        elapsed_seconds=10.0,
    )
    report = evaluator.evaluate(snapshot)
    gap_types = {g.gap_type for g in report.gaps}
    assert {"contradictory_evidence", "low_confidence_claim", "insufficient_source_diversity", "outdated_evidence"} <= gap_types
    assert report.should_stop is False
    assert report.next_action == "resolve_contradiction"
    assert report.gaps[0].priority_score >= report.gaps[-1].priority_score

    # Verify hard stop conditions prevent infinite loops
    exhausted_iter = ResearchStateSnapshot(
        session=ResearchSessionModel(id="s2", query="q", state="EVALUATING", current_iteration=3),
        tasks=[task],
        sources=[src],
        evidences=[ev],
        claims=[claim],
        competitors=[],
        insights=[],
        budget=ResearchBudget(max_iterations=3, max_tasks=10),
        elapsed_seconds=10.0,
    )
    stop_report = evaluator.evaluate(exhausted_iter)
    assert stop_report.should_stop is True
    assert stop_report.stop_reason == "max_iterations_reached"


def test_dynamic_replanner_deduplicates_queries_and_honors_budget() -> None:
    replanner = DynamicReplanner()
    existing = [
        ResearchTaskModel(
            id="t1",
            session_id="s1",
            iteration_id="i1",
            objective="market_size",
            title="Existing task",
            description="d",
            task_type="market_sizing",
            search_queries=["already queried"],
            target_source_types=["industry_report"],
            priority=1,
            status="completed",
        )
    ]
    gaps = [
        ResearchGap(
            gap_id="g1",
            gap_type="contradictory_evidence",
            objective="market_size",
            title="Existing task",  # duplicate title should be skipped
            description="d",
            severity="high",
            decision_criticality=0.9,
            estimated_cost=1,
            priority_score=2.7,
            recommended_action="resolve_contradiction",
            target_query="already queried",
        ),
        ResearchGap(
            gap_id="g2",
            gap_type="low_confidence_claim",
            objective="market_growth",
            title="Corroborate growth rate",
            description="Need independent growth data",
            severity="medium",
            decision_criticality=0.8,
            estimated_cost=1,
            priority_score=1.6,
            recommended_action="search_additional_sources",
            target_query="independent growth rate 2026",
        ),
    ]
    followup = replanner.create_followup_tasks(
        gaps=gaps,
        existing_tasks=existing,
        remaining_task_budget=2,
    )
    assert len(followup) == 1
    assert followup[0].title == "Corroborate growth rate"
    assert followup[0].priority == 2


def test_phase6_autonomous_loop_replanning_and_stopping_via_api() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        created = client.post(
            "/api/v1/research",
            json={
                "query": "Assess Renewable Energy storage opportunities in India for 2027",
                "objectives": ["market_size", "regulatory_environment"],
                "budget": {
                    "max_iterations": 2,
                    "max_tasks": 6,
                    "max_retries_per_task": 2,
                    "max_duration_seconds": 300,
                    "max_tokens": 50000,
                },
            },
        ).json()
        session_id = created["id"]

        # Cycle 1: executes the 2 initial pending tasks -> builds knowledge -> recalculates
        c1 = client.post(
            f"/api/v1/research/{session_id}/continue",
            json={"max_cycles": 1, "max_tasks_per_cycle": 2},
        )
        assert c1.status_code == 200
        b1 = c1.json()
        assert b1["cycles_executed"] == 1
        assert b1["current_iteration"] == 1
        assert b1["cycles"][0]["tasks_executed"] == 2
        assert b1["completion_score"] == 1.0

        eval_resp = client.get(f"/api/v1/research/{session_id}/evaluation")
        assert eval_resp.status_code == 200
        assert eval_resp.json()["evaluation"]["should_stop"] is False
        assert len(eval_resp.json()["evaluation"]["gaps"]) >= 1

        # Cycle 2: no pending tasks left, gaps remain -> replans Iteration 2, executes follow-up tasks, then hits max_iterations=2 and stops!
        c2 = client.post(
            f"/api/v1/research/{session_id}/continue",
            json={"max_cycles": 1, "max_tasks_per_cycle": 2},
        )
        assert c2.status_code == 200
        b2 = c2.json()
        assert b2["current_iteration"] == 2
        assert b2["cycles"][0]["followup_tasks_created"] >= 1
        assert b2["stopped"] is True
        assert b2["stop_reason"] == "max_iterations_reached"
        assert b2["state"] == "SYNTHESIZING"

