from app.db.database import build_database
from app.db.models import Base
from app.services.research_service import create_research_session, resume_research_session


def test_session_creation_persists_an_initial_plan_and_can_resume(monkeypatch) -> None:
    monkeypatch.setattr("app.services.research_service.settings.gemini_api_key", None)
    engine, session_local = build_database("sqlite://")
    Base.metadata.create_all(bind=engine)
    database_session = session_local()
    try:
        created = create_research_session(
            database_session,
            "Assess opportunities and risks in the Indian EV market.",
        )
        resumed = resume_research_session(database_session, created.id)
    finally:
        database_session.close()
        engine.dispose()

    assert created.status == "planned"
    assert len(created.tasks) == 5
    assert created.plan_revisions[0].version == 1
    assert created.events[0].event_type == "plan_created"
    assert resumed.status == "in_progress"
    assert resumed.events[-1].event_type == "session_resumed"
