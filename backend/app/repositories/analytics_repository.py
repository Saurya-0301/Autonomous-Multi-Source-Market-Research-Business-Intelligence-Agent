"""Repository for Phase 5 analytics, trends, competitors, and insights."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.intelligence.analytics.competitor_analyzer import CompetitorProfileData
from app.intelligence.analytics.market_sizing import ComputedMetricData
from app.intelligence.analytics.trend_analyzer import DiscoveredTrendData
from app.intelligence.insight_discovery.engine import DiscoveredInsightData
from app.models.intelligence import (
    CompetitorModel,
    InsightModel,
    MarketMetricModel,
    TrendModel,
)
from app.models.knowledge import (
    ClaimEvidenceModel,
    ClaimModel,
    EntityModel,
    EntityRelationshipModel,
    EvidenceModel,
    MarketSignalModel,
)
from app.models.sources import SourceModel


class AnalyticsRepository:
    """Reads knowledge inputs and replaces/queries computed intelligence outputs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def load_session_inputs(
        self, session_id: str
    ) -> tuple[
        list[ClaimModel],
        list[EvidenceModel],
        dict[str, SourceModel],
        list[EntityModel],
        list[EntityRelationshipModel],
        list[MarketSignalModel],
    ]:
        claims = list(
            self.db.scalars(
                select(ClaimModel)
                .where(ClaimModel.session_id == session_id)
                .options(selectinload(ClaimModel.evidence_links).selectinload(ClaimEvidenceModel.evidence))
            ).all()
        )
        evidences = list(
            self.db.scalars(select(EvidenceModel).where(EvidenceModel.session_id == session_id)).all()
        )
        sources = {
            s.id: s
            for s in self.db.scalars(select(SourceModel).where(SourceModel.session_id == session_id)).all()
        }
        entities = list(
            self.db.scalars(select(EntityModel).where(EntityModel.session_id == session_id)).all()
        )
        relationships = list(
            self.db.scalars(
                select(EntityRelationshipModel).where(EntityRelationshipModel.session_id == session_id)
            ).all()
        )
        signals = list(
            self.db.scalars(select(MarketSignalModel).where(MarketSignalModel.session_id == session_id)).all()
        )
        return claims, evidences, sources, entities, relationships, signals

    def replace_intelligence_outputs(
        self,
        session_id: str,
        *,
        metrics: list[ComputedMetricData],
        trends: list[DiscoveredTrendData],
        competitors: list[CompetitorProfileData],
        insights: list[DiscoveredInsightData],
    ) -> None:
        self.db.execute(delete(MarketMetricModel).where(MarketMetricModel.session_id == session_id))
        self.db.execute(delete(TrendModel).where(TrendModel.session_id == session_id))
        self.db.execute(delete(CompetitorModel).where(CompetitorModel.session_id == session_id))
        self.db.execute(delete(InsightModel).where(InsightModel.session_id == session_id))

        for m in metrics:
            self.db.add(
                MarketMetricModel(
                    session_id=session_id,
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
                )
            )
        for t in trends:
            self.db.add(
                TrendModel(
                    session_id=session_id,
                    name=t.name,
                    description=t.description,
                    stage=t.stage,
                    mention_frequency=t.mention_frequency,
                    growth_rate=t.growth_rate,
                    source_diversity=t.source_diversity,
                    evidence_strength=t.evidence_strength,
                    supporting_evidence_ids=t.supporting_evidence_ids,
                )
            )
        for c in competitors:
            self.db.add(
                CompetitorModel(
                    session_id=session_id,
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
                )
            )
        for ins in insights:
            self.db.add(
                InsightModel(
                    session_id=session_id,
                    title=ins.title,
                    description=ins.description,
                    category=ins.category,
                    impact=ins.impact,
                    confidence=ins.confidence,
                    time_horizon=ins.time_horizon,
                    relevance=ins.relevance,
                    supporting_evidence_ids=ins.supporting_evidence,
                )
            )
        self.db.flush()

    def list_metrics(self, session_id: str) -> list[MarketMetricModel]:
        return list(
            self.db.scalars(
                select(MarketMetricModel)
                .where(MarketMetricModel.session_id == session_id)
                .order_by(MarketMetricModel.metric_name, MarketMetricModel.period)
            ).all()
        )

    def list_trends(self, session_id: str) -> list[TrendModel]:
        return list(
            self.db.scalars(
                select(TrendModel)
                .where(TrendModel.session_id == session_id)
                .order_by(TrendModel.evidence_strength.desc(), TrendModel.mention_frequency.desc())
            ).all()
        )

    def list_competitors(self, session_id: str) -> list[CompetitorModel]:
        return list(
            self.db.scalars(
                select(CompetitorModel)
                .where(CompetitorModel.session_id == session_id)
                .order_by(CompetitorModel.market_presence_score.desc())
            ).all()
        )

    def list_insights(self, session_id: str, *, category: str | None = None) -> list[InsightModel]:
        stmt = select(InsightModel).where(InsightModel.session_id == session_id)
        if category:
            stmt = stmt.where(InsightModel.category == category)
        return list(
            self.db.scalars(stmt.order_by(InsightModel.confidence.desc(), InsightModel.created_at.desc())).all()
        )
