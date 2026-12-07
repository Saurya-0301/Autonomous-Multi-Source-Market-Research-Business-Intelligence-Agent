"""Pydantic API contracts for Phase 5 Analytics, Trends, Competitors, Insights, and Confidence."""

from datetime import datetime

from pydantic import BaseModel

from app.intelligence.analytics.market_sizing import ForecastAssessment
from app.intelligence.confidence_engine.evaluator import ClaimConfidenceAssessment


class MarketMetricResponse(BaseModel):
    id: str
    metric_name: str
    segment: str
    geography: str
    period: str
    value: float
    unit: str
    is_estimated: bool
    methodology: str
    confidence_score: float
    source_evidence_ids: list[str]
    created_at: datetime


class TrendResponse(BaseModel):
    id: str
    name: str
    description: str
    stage: str
    mention_frequency: int
    growth_rate: float | None
    source_diversity: int
    evidence_strength: float
    supporting_evidence_ids: list[str]
    created_at: datetime


class CompetitorResponse(BaseModel):
    id: str
    entity_id: str | None
    name: str
    positioning: str
    pricing_summary: str
    funding_summary: str
    market_presence_score: float
    strengths: list[str]
    weaknesses: list[str]
    products: list[str]
    supporting_evidence_ids: list[str]
    created_at: datetime


class InsightResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    impact: str
    confidence: float
    time_horizon: str
    relevance: str
    supporting_evidence_ids: list[str]
    created_at: datetime


class ConfidenceSummaryPayload(BaseModel):
    overall_confidence: float
    total_claims: int
    verified_claims: int
    conflicting_claims: int
    unsupported_claims: int


class RecalculateIntelligenceResponse(BaseModel):
    session_id: str
    state: str
    confidence_summary: ConfidenceSummaryPayload
    metrics_computed: int
    trends_discovered: int
    competitors_profiled: int
    insights_discovered: int
    forecast: ForecastAssessment
    claim_assessments: list[ClaimConfidenceAssessment]


class SessionAnalyticsResponse(BaseModel):
    session_id: str
    state: str
    overall_confidence: float
    confidence_summary: ConfidenceSummaryPayload
    metrics: list[MarketMetricResponse]
    trends: list[TrendResponse]
    forecast: ForecastAssessment
    segments_detected: list[str]


class SessionCompetitorsResponse(BaseModel):
    session_id: str
    total: int
    items: list[CompetitorResponse]


class SessionInsightsResponse(BaseModel):
    session_id: str
    total: int
    items: list[InsightResponse]

