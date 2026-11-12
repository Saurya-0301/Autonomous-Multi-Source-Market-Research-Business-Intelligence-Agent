from datetime import datetime, timezone
from io import BytesIO

from docx import Document

from app.db.database import build_database
from app.db.models import Base, EvidenceItem, ResearchTask
from app.services.auditor import audit_session
from app.services.research_service import create_research_session
from app.services.report_generator import generate_report


def test_report_generator_creates_cited_docx_from_saved_evidence(monkeypatch) -> None:
    monkeypatch.setattr("app.services.research_service.settings.gemini_api_key", None)
    engine, session_local = build_database("sqlite://")
    Base.metadata.create_all(bind=engine)
    database_session = session_local()
    try:
        created = create_research_session(database_session, "Assess opportunities and risks in the Indian EV market.")
        first_task = database_session.get(ResearchTask, created.tasks[0].id)
        assert first_task is not None
        database_session.add(
            EvidenceItem(
                research_task_id=first_task.id,
                source_title="EV policy source",
                source_url="https://example.gov.in/ev-policy",
                excerpt="India EV sales growth was 40% in 2024.",
                published_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
            )
        )
        database_session.commit()
        audit_session(database_session, created.id)
        artifact, report_bytes = generate_report(database_session, created.id)
    finally:
        database_session.close()
        engine.dispose()

    document = Document(BytesIO(report_bytes))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert artifact.evidence_count == 1
    assert report_bytes.startswith(b"PK")
    assert "Evidence-Backed Market Intelligence Report" in text
    assert "https://example.gov.in/ev-policy" in text
