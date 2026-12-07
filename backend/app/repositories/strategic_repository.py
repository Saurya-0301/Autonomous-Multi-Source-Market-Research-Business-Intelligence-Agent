"""Data access repository for Phase 7 Opportunities, Risks, Recommendations, and Scenarios."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.intelligence.strategic_intelligence.engine import (
    OpportunityData,
    RecommendationData,
    RiskData,
    ScenarioData,
)
from app.models.strategic import (
    OpportunityModel,
    RecommendationModel,
    RiskModel,
    ScenarioModel,
)


class StrategicRepository:
    """Replaces and queries persisted decision intelligence artifacts."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def replace_strategic_outputs(
        self,
        session_id: str,
        *,
        opportunities: list[OpportunityData],
        risks: list[RiskData],
        recommendations: list[RecommendationData],
        scenarios: list[ScenarioData],
    ) -> None:
        self.db.execute(delete(OpportunityModel).where(OpportunityModel.session_id == session_id))
        self.db.execute(delete(RiskModel).where(RiskModel.session_id == session_id))
        self.db.execute(delete(RecommendationModel).where(RecommendationModel.session_id == session_id))
        self.db.execute(delete(ScenarioModel).where(ScenarioModel.session_id == session_id))

        for opp in opportunities:
            self.db.add(
                OpportunityModel(
                    session_id=session_id,
                    title=opp.title,
                    description=opp.description,
                    overall_score=opp.overall_score,
                    demand_score=opp.demand_score,
                    growth_score=opp.growth_score,
                    competition_intensity=opp.competition_intensity,
                    entry_barrier_score=opp.entry_barrier_score,
                    regulatory_score=opp.regulatory_score,
                    technology_readiness=opp.technology_readiness,
                    profitability_potential=opp.profitability_potential,
                    confidence=opp.confidence,
                    is_data_limited=opp.is_data_limited,
                    score_explanation=opp.score_explanation,
                    supporting_evidence_ids=opp.supporting_evidence_ids,
                )
            )
        for risk in risks:
            self.db.add(
                RiskModel(
                    session_id=session_id,
                    title=risk.title,
                    category=risk.category,
                    severity=risk.severity,
                    likelihood=risk.likelihood,
                    description=risk.description,
                    mitigation=risk.mitigation,
                    supporting_evidence_ids=risk.supporting_evidence_ids,
                )
            )
        for rec in recommendations:
            self.db.add(
                RecommendationModel(
                    session_id=session_id,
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
                )
            )
        for sc in scenarios:
            self.db.add(
                ScenarioModel(
                    session_id=session_id,
                    scenario_type=sc.scenario_type,
                    title=sc.title,
                    narrative=sc.narrative,
                    assumptions=sc.assumptions,
                    projected_metrics=sc.projected_metrics,
                    confidence=sc.confidence,
                )
            )
        self.db.flush()

    def list_opportunities(self, session_id: str) -> list[OpportunityModel]:
        return list(
            self.db.scalars(
                select(OpportunityModel)
                .where(OpportunityModel.session_id == session_id)
                .order_by(OpportunityModel.overall_score.desc())
            ).all()
        )

    def list_risks(self, session_id: str) -> list[RiskModel]:
        return list(
            self.db.scalars(
                select(RiskModel)
                .where(RiskModel.session_id == session_id)
                .order_by(RiskModel.created_at)
            ).all()
        )

    def list_recommendations(self, session_id: str) -> list[RecommendationModel]:
        return list(
            self.db.scalars(
                select(RecommendationModel)
                .where(RecommendationModel.session_id == session_id)
                .order_by(RecommendationModel.priority)
            ).all()
        )

    def list_scenarios(self, session_id: str) -> list[ScenarioModel]:
        return list(
            self.db.scalars(
                select(ScenarioModel)
                .where(ScenarioModel.session_id == session_id)
                .order_by(ScenarioModel.created_at)
            ).all()
        )

