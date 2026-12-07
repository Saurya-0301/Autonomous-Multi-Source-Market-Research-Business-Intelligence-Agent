"""Pydantic API contracts for MarketMind AI Phase 2 Research Sessions."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.core.limits import ResearchBudget


class ResearchCreateRequest(BaseModel):
    """Structured intake payload for creating a MarketMind AI research session."""

    query: str = Field(..., min_length=8, max_length=2000)
    industry: str | None = Field(default=None, max_length=128)
    geography: str | None = Field(default=None, max_length=128)
    time_horizon: str | None = Field(default=None, max_length=64)
    objectives: list[str] = Field(default_factory=list, max_length=12)
    competitors: list[str] = Field(default_factory=list, max_length=20)
    budget: ResearchBudget | None = None


class ResearchSpecificationResponse(BaseModel):
    id: str
    research_type: str
    industry: str
    geography: str
    time_horizon: str
    decision: str
    objectives: list[str]
    target_competitors: list[str]
    analytical_methods: list[str]
    recommended_source_types: list[str]
    required_information: list[str]
    reasoning_summary: str
    extraction_mode: str
    created_at: datetime


class ResearchIterationResponse(BaseModel):
    id: str
    iteration_number: int
    trigger_reason: str
    status: str
    gaps_identified_count: int
    tasks_created_count: int
    started_at: datetime
    completed_at: datetime | None


class ResearchTaskResponse(BaseModel):
    id: str
    iteration_id: str
    objective: str
    title: str
    description: str
    task_type: str
    search_queries: list[str]
    target_source_types: list[str]
    priority: int
    status: str
    attempt_count: int
    max_attempts: int
    error_message: str | None
    created_at: datetime


class ResearchStateEventResponse(BaseModel):
    id: str
    from_state: str | None
    to_state: str
    actor: str
    event_type: str
    message: str
    metadata_json: dict[str, object] | None
    created_at: datetime


class ResearchSessionDetailResponse(BaseModel):
    id: str
    query: str
    state: str
    completion_score: float
    overall_confidence: float
    current_iteration: int
    budget: ResearchBudget
    tokens_used: int
    mock_mode: bool
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    specification: ResearchSpecificationResponse | None
    iterations: list[ResearchIterationResponse]
    tasks: list[ResearchTaskResponse]
    state_events: list[ResearchStateEventResponse]


class ResearchSessionSummaryResponse(BaseModel):
    id: str
    query: str
    state: str
    industry: str | None
    geography: str | None
    time_horizon: str | None
    task_count: int
    current_iteration: int
    completion_score: float
    created_at: datetime
    updated_at: datetime


class ResearchStatusResponse(BaseModel):
    session_id: str
    state: str
    allowed_next_states: list[str]
    completion_score: float
    overall_confidence: float
    current_iteration: int
    budget: ResearchBudget
    tokens_used: int
    task_counts_by_status: dict[str, int]
    total_tasks: int
    mock_mode: bool
    updated_at: datetime


class ResearchTasksListResponse(BaseModel):
    session_id: str
    total: int
    limit: int
    offset: int
    items: list[ResearchTaskResponse]

