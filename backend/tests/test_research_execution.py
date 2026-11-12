from app.db.database import build_database
from app.db.models import Base
from app.services.research_service import create_research_session, run_session_research


class FakeTavilyClient:
    def search(self, query: str, **_: object) -> dict[str, object]:
        return {
            "results": [
                {
                    "title": "Government EV policy brief",
                    "url": "https://example.gov.in/ev-policy",
                    "content": "A policy source for the Indian EV market.",
                    "published_date": "2025-01-15T00:00:00Z",
                },
                {
                    "title": "Industry market report",
                    "url": "https://example.org/ev-market-report",
                    "content": "An industry source for EV market size and adoption.",
                    "published_date": "2025-02-01T00:00:00Z",
                },
            ]
        }


def test_research_execution_persists_attempts_and_evidence(monkeypatch) -> None:
    monkeypatch.setattr("app.services.research_service.settings.gemini_api_key", None)
    engine, session_local = build_database("sqlite://")
    Base.metadata.create_all(bind=engine)
    database_session = session_local()
    try:
        created = create_research_session(database_session, "Assess opportunities and risks in the Indian EV market.")
        researched = run_session_research(database_session, created.id, search_client=FakeTavilyClient())
    finally:
        database_session.close()
        engine.dispose()

    first_task = researched.tasks[0]
    assert researched.status == "in_progress"
    assert first_task.status == "completed"
    assert first_task.evidence_count == 2
    assert first_task.attempt_count == 1
    assert first_task.search_attempts[0].strategy == "broad"
    assert first_task.search_attempts[0].result_count == 2
