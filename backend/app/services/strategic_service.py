"""Phase 7 Strategic Decision Intelligence Service."""

from sqlalchemy.orm import Session

from app.api.schemas.strategic import (
    OpportunityResponse,
    RecommendationResponse,
    RiskResponse,
    ScenarioResponse,
    SessionOpportunitiesResponse,
    SessionRecommendationsResponse,
    SynthesizeDecisionsResponse,
)
from app.core.exceptions import ResourceNotFoundError
from app.intelligence.research_loop.state_machine import ResearchState
from app.intelligence.strategic_intelligence.engine import StrategicDecisionEngine
from app.models.research import ResearchSessionModel
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.research_repository import ResearchRepository
from app.repositories.strategic_repository import StrategicRepository


class StrategicService:
    """Coordinates opportunity scoring, risk analysis, scenario modeling, and recommendations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.analytics_repo = AnalyticsRepository(db)
        self.strategic_repo = StrategicRepository(db)
        self.engine = StrategicDecisionEngine()

    def synthesize(self, session_id: str) -> SynthesizeDecisionsResponse:
        session = self._require_session(session_id)
        spec = session.specification
        industry = spec.industry if spec else "general_market"
        geography = spec.geography if spec else "Global"
        time_horizon = spec.time_horizon if spec else "2027"
        decision = spec.decision if spec else "strategic_market_assessment"

        if session.state in {
            ResearchState.EVALUATING.value,
            ResearchState.REPLANNING.value,
            ResearchState.PARTIAL_COMPLETE.value,
            ResearchState.COMPLETED.value,
        }:
            self.research_repo.transition_state(
                session,
                ResearchState.SYNTHESIZING,
                actor="strategic_intelligence",
                event_type="synthesis_started",
                message="Synthesizing opportunities, risks, scenarios, and strategic recommendations.",
            )

        claims, evidences, _, _, _, _ = self.analytics_repo.load_session_inputs(session.id)
        metrics = self.analytics_repo.list_metrics(session.id)
        trends = self.analytics_repo.list_trends(session.id)
        competitors = self.analytics_repo.list_competitors(session.id)
        insights = self.analytics_repo.list_insights(session.id)

        result = self.engine.synthesize(
            industry=industry,
            geography=geography,
            time_horizon=time_horizon,
            decision=decision,
            overall_confidence=session.overall_confidence,
            mock_mode=session.mock_mode,
            evidences=evidences,
            claims=claims,
            metrics=metrics,
            trends=trends,
            competitors=competitors,
            insights=insights,
        )

        self.strategic_repo.replace_strategic_outputs(
            session.id,
            opportunities=result.opportunities,
            risks=result.risks,
            recommendations=result.recommendations,
            scenarios=result.scenarios,
        )

        if session.state == ResearchState.SYNTHESIZING.value:
            self.research_repo.transition_state(
                session,
                ResearchState.COMPLETED,
                actor="strategic_intelligence",
                event_type="research_completed",
                message=(
                    f"Completed strategic synthesis: {len(result.opportunities)} opportunities, "
                    f"{len(result.risks)} risks, {len(result.recommendations)} recommendations, "
                    f"and {len(result.scenarios)} scenarios."
                ),
            )

        self.db.commit()
        is_limited = any(o.is_data_limited for o in result.opportunities)
        return SynthesizeDecisionsResponse(
            session_id=session.id,
            state=session.state,
            opportunities_created=len(result.opportunities),
            risks_created=len(result.risks),
            recommendations_created=len(result.recommendations),
            scenarios_created=len(result.scenarios),
            is_data_limited=is_limited,
        )

    def get_opportunities_and_risks(self, session_id: str) -> SessionOpportunitiesResponse:
        self._require_session(session_id)
        opps = self.strategic_repo.list_opportunities(session_id)
        risks = self.strategic_repo.list_risks(session_id)
        return SessionOpportunitiesResponse(
            session_id=session_id,
            total_opportunities=len(opps),
            total_risks=len(risks),
            opportunities=[
                OpportunityResponse(
                    id=o.id,
                    title=o.title,
                    description=o.description,
                    overall_score=o.overall_score,
                    demand_score=o.demand_score,
                    growth_score=o.growth_score,
                    competition_intensity=o.competition_intensity,
                    entry_barrier_score=o.entry_barrier_score,
                    regulatory_score=o.regulatory_score,
                    technology_readiness=o.technology_readiness,
                    profitability_potential=o.profitability_potential,
                    confidence=o.confidence,
                    is_data_limited=o.is_data_limited,
                    score_explanation=o.score_explanation,
                    supporting_evidence_ids=o.supporting_evidence_ids,
                    created_at=o.created_at,
                )
                for o in opps
            ],
            risks=[
                RiskResponse(
                    id=r.id,
                    title=r.title,
                    category=r.category,
                    severity=r.severity,
                    likelihood=r.likelihood,
                    description=r.description,
                    mitigation=r.mitigation,
                    supporting_evidence_ids=r.supporting_evidence_ids,
                    created_at=r.created_at,
                )
                for r in risks
            ],
        )

    def get_recommendations_and_scenarios(self, session_id: str) -> SessionRecommendationsResponse:
        self._require_session(session_id)
        recs = self.strategic_repo.list_recommendations(session_id)
        scenarios = self.strategic_repo.list_scenarios(session_id)
        return SessionRecommendationsResponse(
            session_id=session_id,
            total_recommendations=len(recs),
            total_scenarios=len(scenarios),
            recommendations=[
                RecommendationResponse(
                    id=rec.id,
                    priority=rec.priority,
                    title=rec.title,
                    recommended_strategy=rec.recommended_strategy,
                    rationale=rec.rationale,
                    expected_benefits=rec.expected_benefits,
                    risks=rec.risks,
                    required_resources=rec.required_resources,
                    time_horizon=rec.time_horizon,
                    alternative_strategies=rec.alternative_strategies,
                    confidence=rec.confidence,
                    supporting_evidence_ids=rec.supporting_evidence_ids,
                    created_at=rec.created_at,
                )
                for rec in recs
            ],
            scenarios=[
                ScenarioResponse(
                    id=sc.id,
                    scenario_type=sc.scenario_type,
                    title=sc.title,
                    narrative=sc.narrative,
                    assumptions=sc.assumptions,
                    projected_metrics=sc.projected_metrics,
                    confidence=sc.confidence,
                    created_at=sc.created_at,
                )
                for sc in scenarios
            ],
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session
