from datetime import datetime, timezone

from app.db.database import build_database
from app.db.models import Base, EvidenceItem, PlanRevision, ResearchTask
from app.services.auditor import audit_session
from app.services.research_service import create_research_session


def test_auditor_marks_comparable_conflicting_statistics(monkeypatch) -> None:
    """The Auditor flags values only when metric, time period, unit, and scope align."""
    monkeypatch.setattr("app.services.research_service.settings.gemini_api_key", None)
    engine, session_local = build_database("sqlite://")
    Base.metadata.create_all(bind=engine)
    database_session = session_local()
    try:
        created = create_research_session(database_session, "Assess opportunities and risks in the Indian EV market.")
        first_task = database_session.get(ResearchTask, created.tasks[0].id)
        assert first_task is not None
        database_session.add_all(
            [
                EvidenceItem(
                    research_task_id=first_task.id,
                    source_title="Government EV report",
                    source_url="https://transport.gov.in/ev-report",
                    excerpt="Indian EV sales growth was 40% in 2024.",
                    published_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
                ),
                EvidenceItem(
                    research_task_id=first_task.id,
                    source_title="Industry EV report",
                    source_url="https://example.org/ev-report",
                    excerpt="Indian EV sales growth was 65% in 2024.",
                    published_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
                ),
            ]
        )
        database_session.commit()

        result = audit_session(database_session, created.id)
        updated_task = database_session.get(ResearchTask, first_task.id)
        assert updated_task is not None
        follow_up_status = updated_task.status
        plan_revision_count = database_session.query(PlanRevision).count()
    finally:
        database_session.close()
        engine.dispose()

    assert result.status == "completed"
    assert result.summary["conflicting_claims"] == 2
    assert {claim.verification_status for claim in result.claims} == {"conflicting"}
    assert any(finding.category == "conflict" and finding.severity == "high" for finding in result.findings)
    assert follow_up_status == "needs_research"
    assert plan_revision_count == 2
