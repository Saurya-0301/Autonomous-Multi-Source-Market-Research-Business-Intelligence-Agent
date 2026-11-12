"""Persistent research session endpoints used by the dashboard."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.audit import AuditRunResponse
from app.schemas.dashboard import DashboardMetricsResponse
from app.schemas.research import ResearchRunRequest, ResearchSessionCreate, ResearchSessionResponse, ResearchSessionSummary
from app.services.auditor import audit_session
from app.services.dashboard import get_dashboard_metrics
from app.services.research_service import ResearchConfigurationError, create_research_session, get_research_session, list_research_sessions, resume_research_session, run_session_research
from app.services.report_generator import generate_report

router = APIRouter(prefix="/research-sessions", tags=["research sessions"])


@router.post("", response_model=ResearchSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(payload: ResearchSessionCreate, database_session: Session = Depends(get_db)) -> ResearchSessionResponse:
    return create_research_session(database_session, payload.query)


@router.get("", response_model=list[ResearchSessionSummary])
async def list_sessions(database_session: Session = Depends(get_db)) -> list[ResearchSessionSummary]:
    return list_research_sessions(database_session)


@router.get("/{session_id}", response_model=ResearchSessionResponse)
async def get_session(session_id: str, database_session: Session = Depends(get_db)) -> ResearchSessionResponse:
    try:
        return get_research_session(database_session, session_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None


@router.get("/{session_id}/dashboard", response_model=DashboardMetricsResponse)
async def get_dashboard(session_id: str, database_session: Session = Depends(get_db)) -> DashboardMetricsResponse:
    """Return compact chart data from the session's durable research records."""
    try:
        return get_dashboard_metrics(database_session, session_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None


@router.post("/{session_id}/resume", response_model=ResearchSessionResponse)
async def resume_session(session_id: str, database_session: Session = Depends(get_db)) -> ResearchSessionResponse:
    try:
        return resume_research_session(database_session, session_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None


@router.post("/{session_id}/run", response_model=ResearchSessionResponse)
async def run_session(session_id: str, payload: ResearchRunRequest, database_session: Session = Depends(get_db)) -> ResearchSessionResponse:
    """Research the next pending tasks, with persisted retries and source evidence."""
    try:
        return run_session_research(database_session, session_id, payload.max_tasks)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None
    except ResearchConfigurationError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@router.post("/{session_id}/audit", response_model=AuditRunResponse)
async def audit_evidence(session_id: str, database_session: Session = Depends(get_db)) -> AuditRunResponse:
    """Verify persisted evidence and return explainable conflicts or evidence gaps."""
    try:
        return audit_session(database_session, session_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None


@router.get("/{session_id}/report.docx")
async def download_report(session_id: str, database_session: Session = Depends(get_db)) -> StreamingResponse:
    """Generate a cited DOCX from the durable session and return it as a download."""
    try:
        _, report_bytes = generate_report(database_session, session_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Research session not found") from None
    return StreamingResponse(
        iter([report_bytes]),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="indian-ev-market-intelligence-report.docx"'},
    )
