"""Phase 8 Dashboard Overview & Evidence-Grounded Follow-Up Question Answering Service."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.dashboard_v2 import (
    ChartDataPoint,
    CitedSourceReference,
    DashboardOverviewResponse,
    SessionFollowUpResponse,
)
from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.intelligence.knowledge_layer.vector_store import LocalSemanticVectorStore
from app.models.intelligence import CompetitorModel, InsightModel, TrendModel
from app.models.knowledge import ClaimModel, EntityModel, EntityRelationshipModel
from app.models.research import ResearchSessionModel
from app.models.sources import SourceModel
from app.models.strategic import OpportunityModel, RecommendationModel, RiskModel, ScenarioModel
from app.repositories.research_repository import ResearchRepository


class DashboardIntelligenceService:
    """Aggregates multi-layer dashboard telemetry and answers follow-up questions from session evidence."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.vector_store = LocalSemanticVectorStore(db, qdrant_url=settings.qdrant_url)

    def get_overview(self, session_id: str) -> DashboardOverviewResponse:
        session = self._require_session(session_id)
        spec = session.specification

        sources = list(
            self.db.scalars(select(SourceModel).where(SourceModel.session_id == session.id)).all()
        )
        claims = list(
            self.db.scalars(select(ClaimModel).where(ClaimModel.session_id == session.id)).all()
        )
        trends = list(
            self.db.scalars(select(TrendModel).where(TrendModel.session_id == session.id)).all()
        )
        competitors = list(
            self.db.scalars(
                select(CompetitorModel)
                .where(CompetitorModel.session_id == session.id)
                .order_by(CompetitorModel.market_presence_score.desc())
            ).all()
        )
        insights = list(
            self.db.scalars(select(InsightModel).where(InsightModel.session_id == session.id)).all()
        )
        opportunities = list(
            self.db.scalars(
                select(OpportunityModel)
                .where(OpportunityModel.session_id == session.id)
                .order_by(OpportunityModel.overall_score.desc())
            ).all()
        )
        risks = list(
            self.db.scalars(select(RiskModel).where(RiskModel.session_id == session.id)).all()
        )
        recommendations = list(
            self.db.scalars(
                select(RecommendationModel).where(RecommendationModel.session_id == session.id)
            ).all()
        )
        scenarios = list(
            self.db.scalars(select(ScenarioModel).where(ScenarioModel.session_id == session.id)).all()
        )
        nodes_count = len(
            self.db.scalars(select(EntityModel.id).where(EntityModel.session_id == session.id)).all()
        )
        edges_count = len(
            self.db.scalars(
                select(EntityRelationshipModel.id).where(EntityRelationshipModel.session_id == session.id)
            ).all()
        )

        mock_sources = sum(1 for s in sources if s.is_mock)
        live_sources = len(sources) - mock_sources

        verified = sum(1 for c in claims if c.verification_status == "verified")
        conflicting = sum(1 for c in claims if c.verification_status == "conflicting")
        unsupported = sum(1 for c in claims if c.verification_status == "unsupported")
        pending_claims = len(claims) - verified - conflicting - unsupported

        claim_dist = [
            ChartDataPoint(name="Verified", value=float(verified)),
            ChartDataPoint(name="Conflicting", value=float(conflicting)),
            ChartDataPoint(name="Unsupported", value=float(unsupported)),
        ]
        if pending_claims > 0:
            claim_dist.append(ChartDataPoint(name="Pending", value=float(pending_claims)))

        source_type_counts = Counter(s.source_type.replace("_", " ") for s in sources)
        source_dist = [
            ChartDataPoint(name=stype, value=float(cnt))
            for stype, cnt in source_type_counts.most_common(6)
        ]

        trend_stage_counts = Counter(t.stage for t in trends)
        trend_dist = [
            ChartDataPoint(name=stage.title(), value=float(trend_stage_counts.get(stage, 0)))
            for stage in ("emerging", "accelerating", "mature", "declining")
        ]

        comp_series = [
            ChartDataPoint(name=c.name, value=round(c.market_presence_score * 100, 1))
            for c in competitors[:8]
        ]

        opp_series: list[ChartDataPoint] = []
        if opportunities:
            top = opportunities[0]
            opp_series = [
                ChartDataPoint(name="Demand", value=round(top.demand_score * 100, 1)),
                ChartDataPoint(name="Growth", value=round(top.growth_score * 100, 1)),
                ChartDataPoint(name="Tech Readiness", value=round(top.technology_readiness * 100, 1)),
                ChartDataPoint(name="Regulatory", value=round(top.regulatory_score * 100, 1)),
                ChartDataPoint(name="Profitability", value=round(top.profitability_potential * 100, 1)),
                ChartDataPoint(name="Low Competition", value=round((1.0 - top.competition_intensity) * 100, 1)),
            ]

        return DashboardOverviewResponse(
            session_id=session.id,
            query=session.query,
            state=session.state,
            industry=spec.industry if spec else "unclassified",
            geography=spec.geography if spec else "Global",
            time_horizon=spec.time_horizon if spec else "2027",
            decision=spec.decision if spec else "strategic_assessment",
            sources_count=len(sources),
            live_sources_count=live_sources,
            mock_sources_count=mock_sources,
            total_claims_count=len(claims),
            verified_claims_count=verified,
            conflicting_claims_count=conflicting,
            unsupported_claims_count=unsupported,
            insights_count=len(insights),
            opportunities_count=len(opportunities),
            risks_count=len(risks),
            competitors_count=len(competitors),
            recommendations_count=len(recommendations),
            scenarios_count=len(scenarios),
            graph_nodes_count=nodes_count,
            graph_edges_count=edges_count,
            evidence_confidence=session.overall_confidence,
            completion_score=session.completion_score,
            current_iteration=session.current_iteration,
            max_iterations=session.max_iterations,
            mock_mode=session.mock_mode,
            claim_status_distribution=claim_dist,
            source_type_distribution=source_dist,
            trend_stage_distribution=trend_dist,
            competitor_presence_series=comp_series,
            opportunity_factor_series=opp_series,
        )

    def ask_followup(self, session_id: str, question: str) -> SessionFollowUpResponse:
        """Answer a follow-up question strictly using the session's persisted evidence, claims, insights, and strategy."""
        session = self._require_session(session_id)
        sources = list(
            self.db.scalars(select(SourceModel).where(SourceModel.session_id == session.id)).all()
        )
        claims = list(
            self.db.scalars(select(ClaimModel).where(ClaimModel.session_id == session.id)).all()
        )
        insights = list(
            self.db.scalars(select(InsightModel).where(InsightModel.session_id == session.id)).all()
        )
        recommendations = list(
            self.db.scalars(
                select(RecommendationModel).where(RecommendationModel.session_id == session.id)
            ).all()
        )
        risks = list(
            self.db.scalars(select(RiskModel).where(RiskModel.session_id == session.id)).all()
        )

        hits = self.vector_store.search(question, session_id=session.id, top_k=4)
        lowered_q = question.lower()

        matched_claims = [c.claim_text for c in claims if any(tok in c.claim_text.lower() for tok in lowered_q.split() if len(tok) > 3)][:3]
        if not matched_claims and claims:
            matched_claims = [c.claim_text for c in claims[:2]]

        matched_insights = [
            f"[{i.category.upper()}] {i.title}: {i.description}"
            for i in insights
            if any(tok in (i.title + " " + i.description).lower() for tok in lowered_q.split() if len(tok) > 3)
        ][:3]
        if not matched_insights and insights:
            matched_insights = [f"[{i.category.upper()}] {i.title}: {i.description}" for i in insights[:2]]

        parts: list[str] = []
        if hits:
            parts.append(f"Relevant evidence from session memory: {hits[0].text_content[:320]}")
        if matched_claims:
            parts.append(f"Key extracted quantitative claim(s): {' | '.join(matched_claims[:2])}")
        if "risk" in lowered_q and risks:
            parts.append(
                "Identified risks: " + "; ".join(f"{r.title} (mitigation: {r.mitigation})" for r in risks[:2])
            )
        elif ("recommend" in lowered_q or "strategy" in lowered_q or "should" in lowered_q) and recommendations:
            parts.append(
                "Strategic recommendation: "
                + "; ".join(f"{r.title} — {r.recommended_strategy}" for r in recommendations[:2])
            )
        elif matched_insights:
            parts.append(f"Discovered insight(s): {' | '.join(matched_insights[:2])}")

        if not parts:
            parts.append(
                "No specific evidence has been indexed for this question yet. Run signal acquisition and knowledge extraction first."
            )

        is_limited = session.mock_mode or len(sources) < 2 or session.overall_confidence < 0.6
        if is_limited:
            parts.append(
                "[Note: Response reflects currently persisted session records (mock/limited evidence); verify with primary sources.]"
            )

        cited = [
            CitedSourceReference(
                source_id=s.id,
                title=s.title,
                url=s.canonical_url,
                source_type=s.source_type,
                credibility_score=s.credibility_score,
                is_mock=s.is_mock,
            )
            for s in sources[:4]
        ]

        return SessionFollowUpResponse(
            session_id=session.id,
            question=question,
            answer=" ".join(parts),
            confidence=round(max(0.25, session.overall_confidence), 2),
            is_data_limited=is_limited,
            cited_sources=cited,
            matched_claims=matched_claims,
            matched_insights=matched_insights,
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

