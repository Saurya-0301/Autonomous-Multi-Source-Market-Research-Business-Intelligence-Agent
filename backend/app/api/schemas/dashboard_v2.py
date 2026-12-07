"""Pydantic API contracts for Phase 8 Intelligence Dashboard Overview and Follow-Up Q&A."""

from pydantic import BaseModel, Field


class ChartDataPoint(BaseModel):
    name: str
    value: float
    category: str | None = None


class DashboardOverviewResponse(BaseModel):
    session_id: str
    query: str
    state: str
    industry: str
    geography: str
    time_horizon: str
    decision: str
    sources_count: int
    live_sources_count: int
    mock_sources_count: int
    total_claims_count: int
    verified_claims_count: int
    conflicting_claims_count: int
    unsupported_claims_count: int
    insights_count: int
    opportunities_count: int
    risks_count: int
    competitors_count: int
    recommendations_count: int
    scenarios_count: int
    graph_nodes_count: int
    graph_edges_count: int
    evidence_confidence: float
    completion_score: float
    current_iteration: int
    max_iterations: int
    mock_mode: bool
    claim_status_distribution: list[ChartDataPoint]
    source_type_distribution: list[ChartDataPoint]
    trend_stage_distribution: list[ChartDataPoint]
    competitor_presence_series: list[ChartDataPoint]
    opportunity_factor_series: list[ChartDataPoint]


class SessionFollowUpRequest(BaseModel):
    question: str = Field(..., min_length=4, max_length=1000)


class CitedSourceReference(BaseModel):
    source_id: str
    title: str
    url: str
    source_type: str
    credibility_score: float
    is_mock: bool


class SessionFollowUpResponse(BaseModel):
    session_id: str
    question: str
    answer: str
    confidence: float
    is_data_limited: bool
    cited_sources: list[CitedSourceReference]
    matched_claims: list[str]
    matched_insights: list[str]

