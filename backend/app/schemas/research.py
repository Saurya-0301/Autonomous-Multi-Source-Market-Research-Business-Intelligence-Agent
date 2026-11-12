"""Public request and response shapes for persistent research sessions."""

from datetime import datetime

from pydantic import BaseModel, Field


class ResearchSessionCreate(BaseModel):
    query: str = Field(min_length=12, max_length=2000, description="Business research question")


class ResearchTaskResponse(BaseModel):
    id: str
    title: str
    description: str
    priority: int
    status: str
    attempt_count: int
    plan_version: int
    evidence_count: int
    search_attempts: list["SearchAttemptResponse"]


class SearchAttemptResponse(BaseModel):
    query: str
    strategy: str
    status: str
    result_count: int
    error_message: str | None
    created_at: datetime


class PlanRevisionResponse(BaseModel):
    version: int
    rationale: str
    plan: list[dict[str, object]]
    created_at: datetime


class AgentEventResponse(BaseModel):
    actor: str
    event_type: str
    message: str
    created_at: datetime


class ResearchSessionResponse(BaseModel):
    id: str
    query: str
    status: str
    created_at: datetime
    updated_at: datetime
    tasks: list[ResearchTaskResponse]
    plan_revisions: list[PlanRevisionResponse]
    events: list[AgentEventResponse]


class ResearchSessionSummary(BaseModel):
    id: str
    query: str
    status: str
    created_at: datetime
    task_count: int


class ResearchRunRequest(BaseModel):
    max_tasks: int = Field(default=1, ge=1, le=5)
