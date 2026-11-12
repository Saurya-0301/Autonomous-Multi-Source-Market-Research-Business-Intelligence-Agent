"""Dashboard metrics derived from persistent research state."""

from pydantic import BaseModel


class TaskDashboardMetric(BaseModel):
    title: str
    status: str
    evidence_count: int
    attempt_count: int


class DashboardMetricsResponse(BaseModel):
    session_id: str
    total_tasks: int
    completed_tasks: int
    total_evidence: int
    status_counts: dict[str, int]
    quality_distribution: dict[str, int]
    latest_audit_status: str | None
    tasks: list[TaskDashboardMetric]
