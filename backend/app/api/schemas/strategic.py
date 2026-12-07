"""Pydantic API contracts for Phase 7 Strategic Decision Intelligence."""

from datetime import datetime

from pydantic import BaseModel


class OpportunityResponse(BaseModel):
    id: str
    title: str
    description: str
    overall_score: float
    demand_score: float
    growth_score: float
    competition_intensity: float
    entry_barrier_score: float
    regulatory_score: float
    technology_readiness: float
    profitability_potential: float
    confidence: float
    is_data_limited: bool
    score_explanation: str
    supporting_evidence_ids: list[str]
    created_at: datetime


class RiskResponse(BaseModel):
    id: str
    title: str
    category: str
    severity: str
    likelihood: str
    description: str
    mitigation: str
    supporting_evidence_ids: list[str]
    created_at: datetime


class RecommendationResponse(BaseModel):
    id: str
    priority: int
    title: str
    recommended_strategy: str
    rationale: str
    expected_benefits: str
    risks: str
    required_resources: str
    time_horizon: str
    alternative_strategies: list[str]
    confidence: float
    supporting_evidence_ids: list[str]
    created_at: datetime


class ScenarioResponse(BaseModel):
    id: str
    scenario_type: str
    title: str
    narrative: str
    assumptions: list[str]
    projected_metrics: dict[str, object]
    confidence: float
    created_at: datetime


class SynthesizeDecisionsResponse(BaseModel):
    session_id: str
    state: str
    opportunities_created: int
    risks_created: int
    recommendations_created: int
    scenarios_created: int
    is_data_limited: bool


class SessionOpportunitiesResponse(BaseModel):
    session_id: str
    total_opportunities: int
    total_risks: int
    opportunities: list[OpportunityResponse]
    risks: list[RiskResponse]


class SessionRecommendationsResponse(BaseModel):
    session_id: str
    total_recommendations: int
    total_scenarios: int
    recommendations: list[RecommendationResponse]
    scenarios: list[ScenarioResponse]

