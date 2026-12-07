"""Pydantic API contracts for Phase 3 Signal Acquisition & Sources."""

from datetime import datetime

from pydantic import BaseModel, Field


class AcquireSignalsRequest(BaseModel):
    """Controls bounded batch execution of signal acquisition."""

    max_tasks: int = Field(default=2, ge=1, le=10)
    max_results_per_query: int = Field(default=3, ge=1, le=10)


class SourceDocumentSummary(BaseModel):
    id: str
    research_task_id: str
    raw_content_hash: str
    cleaned_excerpt: str
    word_count: int
    content_format: str
    is_mock: bool
    is_duplicate: bool
    duplicate_of_document_id: str | None
    retrieved_at: datetime


class SourceRecordResponse(BaseModel):
    id: str
    canonical_url: str
    raw_url: str
    domain: str
    title: str
    source_type: str
    publisher: str | None
    author: str | None
    published_at: datetime | None
    retrieved_at: datetime
    credibility_score: float
    credibility_metadata: dict[str, object]
    is_mock: bool
    status: str
    documents: list[SourceDocumentSummary]


class AcquisitionAttemptResponse(BaseModel):
    id: str
    research_task_id: str
    adapter_name: str
    query: str
    strategy: str
    status: str
    results_fetched: int
    sources_saved: int
    duplicates_skipped: int
    error_message: str | None
    created_at: datetime


class AcquireSignalsResponse(BaseModel):
    session_id: str
    state: str
    tasks_attempted: int
    tasks_completed: int
    sources_saved: int
    duplicates_skipped: int
    failed_attempts: int
    completion_score: float
    mock_mode: bool


class SessionSourcesResponse(BaseModel):
    session_id: str
    total_sources: int
    mock_sources: int
    live_sources: int
    limit: int
    offset: int
    items: list[SourceRecordResponse]
    attempts: list[AcquisitionAttemptResponse]

