"""Phase 5 Intelligence Service coordinating Confidence, Analytics, Trends, Competitors & Insights."""

from sqlalchemy.orm import Session

from app.api.schemas.analytics import (
    CompetitorResponse,
    ConfidenceSummaryPayload,
    InsightResponse,
    MarketMetricResponse,
    RecalculateIntelligenceResponse,
    SessionAnalyticsResponse,
    SessionCompetitorsResponse,
    SessionInsightsResponse,
    TrendResponse,
)
from app.core.exceptions import ResourceNotFoundError
from app.intelligence.analytics.competitor_analyzer import CompetitorAnalyzer
from app.intelligence.analytics.market_sizing import MarketAnalyticsEngine
from app.intelligence.analytics.trend_analyzer import TrendAnalyzer
from app.intelligence.confidence_engine.evaluator import ConfidenceEvaluator
from app.intelligence.insight_discovery.engine import InsightDiscoveryEngine
from app.intelligence.research_loop.state_machine import ResearchState
from app.models.research import ResearchSessionModel
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.research_repository import ResearchRepository


class AnalyticsService:
    """Runs Phase 5 quantitative analytics, trend/competitor analysis, insights, and confidence scoring."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.analytics_repo = AnalyticsRepository(db)
        self.confidence_evaluator = ConfidenceEvaluator()
        self.market_analytics = MarketAnalyticsEngine()
        self.trend_analyzer = TrendAnalyzer()
        self.competitor_analyzer = CompetitorAnalyzer()
        self.insight_engine = InsightDiscoveryEngine()

    def recalculate(self, session_id: str) -> RecalculateIntelligenceResponse:
        """Evaluate confidence, compute quantitative metrics & trends, profile competitors, and discover insights."""
        session = self._require_session(session_id)
        spec = session.specification
        industry = spec.industry if spec else "general_market"
        geography = spec.geography if spec else "Global"
        time_horizon = spec.time_horizon if spec else "2026-2028"
        competitors_input = spec.target_competitors if spec else []

        claims, evidences, sources, entities, relationships, signals = self.analytics_repo.load_session_inputs(
            session.id
        )

        confidence_summary = self.confidence_evaluator.evaluate_claims(
            claims=claims,
            sources_by_id=sources,
        )
        analytics_summary = self.market_analytics.analyze(
            claims=claims,
            evidences=evidences,
            geography=geography,
            time_horizon=time_horizon,
        )
        trends = self.trend_analyzer.analyze(signals=signals, evidences=evidences)
        competitors = self.competitor_analyzer.analyze(
            entities=entities,
            relationships=relationships,
            evidences=evidences,
            target_competitors=competitors_input,
        )
        insights = self.insight_engine.discover(
            industry=industry,
            geography=geography,
            claims=claims,
            entities=entities,
            trends=trends,
            competitors=competitors,
            analytics=analytics_summary,
            confidence_summary=confidence_summary,
        )

        self.analytics_repo.replace_intelligence_outputs(
            session.id,
            metrics=analytics_summary.metrics,
            trends=trends,
            competitors=competitors,
            insights=insights,
        )
        session.overall_confidence = confidence_summary.overall_confidence

        if session.state == ResearchState.ANALYZING.value:
            self.research_repo.transition_state(
                session,
                ResearchState.EVALUATING,
                actor="intelligence_engines",
                event_type="intelligence_calculated",
                message=(
                    f"Computed {len(analytics_summary.metrics)} metrics, {len(trends)} trends, "
                    f"{len(competitors)} competitor profiles, and {len(insights)} insights "
                    f"(confidence: {confidence_summary.overall_confidence})."
                ),
                metadata={
                    "overall_confidence": confidence_summary.overall_confidence,
                    "verified_claims": confidence_summary.verified_claims,
                    "conflicting_claims": confidence_summary.conflicting_claims,
                    "unsupported_claims": confidence_summary.unsupported_claims,
                },
            )

        self.db.commit()
        return RecalculateIntelligenceResponse(
            session_id=session.id,
            state=session.state,
            confidence_summary=ConfidenceSummaryPayload(
                overall_confidence=confidence_summary.overall_confidence,
                total_claims=confidence_summary.total_claims,
                verified_claims=confidence_summary.verified_claims,
                conflicting_claims=confidence_summary.conflicting_claims,
                unsupported_claims=confidence_summary.unsupported_claims,
            ),
            metrics_computed=len(analytics_summary.metrics),
            trends_discovered=len(trends),
            competitors_profiled=len(competitors),
            insights_discovered=len(insights),
            forecast=analytics_summary.forecast,
            claim_assessments=confidence_summary.assessments,
        )

    def get_analytics(self, session_id: str) -> SessionAnalyticsResponse:
        session = self._require_session(session_id)
        claims, evidences, _, _, _, _ = self.analytics_repo.load_session_inputs(session.id)
        spec = session.specification
        geography = spec.geography if spec else "Global"
        time_horizon = spec.time_horizon if spec else "2026-2028"
        recomputed_forecast = self.market_analytics.analyze(
            claims=claims,
            evidences=evidences,
            geography=geography,
            time_horizon=time_horizon,
        )
        metrics = self.analytics_repo.list_metrics(session.id)
        trends = self.analytics_repo.list_trends(session.id)

        return SessionAnalyticsResponse(
            session_id=session.id,
            state=session.state,
            overall_confidence=session.overall_confidence,
            confidence_summary=ConfidenceSummaryPayload(
                overall_confidence=session.overall_confidence,
                total_claims=len(claims),
                verified_claims=sum(1 for c in claims if c.verification_status == "verified"),
                conflicting_claims=sum(1 for c in claims if c.verification_status == "conflicting"),
                unsupported_claims=sum(1 for c in claims if c.verification_status == "unsupported"),
            ),
            metrics=[
                MarketMetricResponse(
                    id=m.id,
                    metric_name=m.metric_name,
                    segment=m.segment,
                    geography=m.geography,
                    period=m.period,
                    value=m.value,
                    unit=m.unit,
                    is_estimated=m.is_estimated,
                    methodology=m.methodology,
                    confidence_score=m.confidence_score,
                    source_evidence_ids=m.source_evidence_ids,
                    created_at=m.created_at,
                )
                for m in metrics
            ],
            trends=[
                TrendResponse(
                    id=t.id,
                    name=t.name,
                    description=t.description,
                    stage=t.stage,
                    mention_frequency=t.mention_frequency,
                    growth_rate=t.growth_rate,
                    source_diversity=t.source_diversity,
                    evidence_strength=t.evidence_strength,
                    supporting_evidence_ids=t.supporting_evidence_ids,
                    created_at=t.created_at,
                )
                for t in trends
            ],
            forecast=recomputed_forecast.forecast,
            segments_detected=recomputed_forecast.segments_detected,
        )

    def get_competitors(self, session_id: str) -> SessionCompetitorsResponse:
        self._require_session(session_id)
        items = self.analytics_repo.list_competitors(session_id)
        return SessionCompetitorsResponse(
            session_id=session_id,
            total=len(items),
            items=[
                CompetitorResponse(
                    id=c.id,
                    entity_id=c.entity_id,
                    name=c.name,
                    positioning=c.positioning,
                    pricing_summary=c.pricing_summary,
                    funding_summary=c.funding_summary,
                    market_presence_score=c.market_presence_score,
                    strengths=c.strengths,
                    weaknesses=c.weaknesses,
                    products=c.products,
                    supporting_evidence_ids=c.supporting_evidence_ids,
                    created_at=c.created_at,
                )
                for c in items
            ],
        )

    def get_insights(self, session_id: str, *, category: str | None = None) -> SessionInsightsResponse:
        self._require_session(session_id)
        items = self.analytics_repo.list_insights(session_id, category=category)
        return SessionInsightsResponse(
            session_id=session_id,
            total=len(items),
            items=[
                InsightResponse(
                    id=i.id,
                    title=i.title,
                    description=i.description,
                    category=i.category,
                    impact=i.impact,
                    confidence=i.confidence,
                    time_horizon=i.time_horizon,
                    relevance=i.relevance,
                    supporting_evidence_ids=i.supporting_evidence_ids,
                    created_at=i.created_at,
                )
                for i in items
            ],
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

