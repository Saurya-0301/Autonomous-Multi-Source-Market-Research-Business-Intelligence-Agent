"""Small BI aggregates for the persistent research dashboard."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AuditRun, ResearchSession, ResearchTask
from app.schemas.dashboard import DashboardMetricsResponse, TaskDashboardMetric


def get_dashboard_metrics(database_session: Session, session_id: str) -> DashboardMetricsResponse:
    research_session = database_session.scalar(
        select(ResearchSession)
        .where(ResearchSession.id == session_id)
        .options(
            selectinload(ResearchSession.tasks).selectinload(ResearchTask.evidence_items),
            selectinload(ResearchSession.audit_runs).selectinload(AuditRun.claims),
        )
    )
    if research_session is None:
        raise LookupError(session_id)

    tasks = sorted(research_session.tasks, key=lambda item: item.priority)
    latest_audit = max(research_session.audit_runs, key=lambda item: item.created_at, default=None)
    quality_distribution = Counter()
    if latest_audit:
        for claim in latest_audit.claims:
            band = "high" if claim.quality_score >= 70 else "medium" if claim.quality_score >= 45 else "low"
            quality_distribution[band] += 1

    return DashboardMetricsResponse(
        session_id=research_session.id,
        total_tasks=len(tasks),
        completed_tasks=sum(task.status == "completed" for task in tasks),
        total_evidence=sum(len(task.evidence_items) for task in tasks),
        status_counts=dict(Counter(task.status for task in tasks)),
        quality_distribution={band: quality_distribution[band] for band in ("high", "medium", "low")},
        latest_audit_status=latest_audit.status if latest_audit else None,
        tasks=[
            TaskDashboardMetric(
                title=task.title,
                status=task.status,
                evidence_count=len(task.evidence_items),
                attempt_count=task.attempt_count,
            )
            for task in tasks
        ],
    )
