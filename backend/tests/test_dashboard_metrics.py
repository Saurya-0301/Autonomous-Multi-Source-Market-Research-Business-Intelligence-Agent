from app.db.database import build_database
from app.db.models import Base, EvidenceItem, ResearchTask
from app.services.dashboard import get_dashboard_metrics
from app.services.research_service import create_research_session


def test_dashboard_metrics_summarise_saved_session_state(monkeypatch) -> None:
    monkeypatch.setattr("app.services.research_service.settings.gemini_api_key", None)
    engine, session_local = build_database("sqlite://")
    Base.metadata.create_all(bind=engine)
    database_session = session_local()
    try:
        created = create_research_session(database_session, "Assess opportunities and risks in the Indian EV market.")
        first_task = database_session.get(ResearchTask, created.tasks[0].id)
        assert first_task is not None
        first_task.status = "completed"
        database_session.add(EvidenceItem(research_task_id=first_task.id, source_title="Source", source_url="https://example.org/source", excerpt="Evidence excerpt."))
        database_session.commit()
        metrics = get_dashboard_metrics(database_session, created.id)
    finally:
        database_session.close()
        engine.dispose()

    assert metrics.total_tasks == 5
    assert metrics.completed_tasks == 1
    assert metrics.total_evidence == 1
    assert metrics.status_counts["completed"] == 1
    assert metrics.tasks[0].evidence_count == 1
