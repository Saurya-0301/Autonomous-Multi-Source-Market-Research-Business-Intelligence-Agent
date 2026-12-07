"""MarketMind AI Phase 2 REST endpoints for research creation, intent spec, tasks, and state tracking."""

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, verify_api_key
from app.api.schemas.analytics import (
    RecalculateIntelligenceResponse,
    SessionAnalyticsResponse,
    SessionCompetitorsResponse,
    SessionInsightsResponse,
)
from app.api.schemas.dashboard_v2 import (
    DashboardOverviewResponse,
    SessionFollowUpRequest,
    SessionFollowUpResponse,
)
from app.api.schemas.knowledge import (
    BuildKnowledgeResponse,
    KnowledgeGraphSnapshot,
    SemanticSearchResponse,
    SessionClaimsResponse,
    SessionSignalsResponse,
)
from app.api.schemas.loop import (
    ContinueResearchRequest,
    ContinueResearchResponse,
    SessionEvaluationResponse,
)
from app.api.schemas.reports import ReportExportRequest, SessionReportsResponse
from app.api.schemas.research import (
    ResearchCreateRequest,
    ResearchSessionDetailResponse,
    ResearchSessionSummaryResponse,
    ResearchStatusResponse,
    ResearchTasksListResponse,
)
from app.api.schemas.sources import AcquireSignalsRequest, AcquireSignalsResponse, SessionSourcesResponse
from app.api.schemas.strategic import (
    SessionOpportunitiesResponse,
    SessionRecommendationsResponse,
    SynthesizeDecisionsResponse,
)
from app.services.analytics_service import AnalyticsService
from app.services.autonomous_loop_service import AutonomousLoopService
from app.services.dashboard_v2_service import DashboardIntelligenceService
from app.services.knowledge_service import KnowledgeService
from app.services.marketmind_research_service import MarketMindResearchService
from app.services.report_export_service import ReportExportService
from app.services.signal_acquisition_service import SignalAcquisitionService
from app.services.strategic_service import StrategicService

router = APIRouter(prefix="/research", tags=["marketmind research"])


@router.post(
    "",
    response_model=ResearchSessionDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
)
async def create_research(
    payload: ResearchCreateRequest,
    db: Session = Depends(get_db),
) -> ResearchSessionDetailResponse:
    """Create a research session, run Intent & Decision Engine, and plan initial tasks."""
    return MarketMindResearchService(db).create_research(payload)


@router.get("", response_model=list[ResearchSessionSummaryResponse])
async def list_research_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ResearchSessionSummaryResponse]:
    """List saved MarketMind AI research sessions."""
    return MarketMindResearchService(db).list_sessions(limit=limit, offset=offset)


@router.get("/knowledge/search", response_model=SemanticSearchResponse)
async def semantic_knowledge_search(
    q: str = Query(..., min_length=2, max_length=500),
    session_id: str | None = Query(default=None),
    top_k: int = Query(default=5, ge=1, le=25),
    db: Session = Depends(get_db),
) -> SemanticSearchResponse:
    """Semantic vector search across current or historical research sessions."""
    return KnowledgeService(db).semantic_search(query=q, session_id=session_id, top_k=top_k)


@router.get("/{session_id}", response_model=ResearchSessionDetailResponse)
async def get_research_session(
    session_id: str,
    db: Session = Depends(get_db),
) -> ResearchSessionDetailResponse:
    """Retrieve full research session details including specification, iterations, tasks, and state events."""
    return MarketMindResearchService(db).get_session(session_id)


@router.get("/{session_id}/status", response_model=ResearchStatusResponse)
async def get_research_status(
    session_id: str,
    db: Session = Depends(get_db),
) -> ResearchStatusResponse:
    """Retrieve state-machine status, allowed transitions, budget utilization, and task counts."""
    return MarketMindResearchService(db).get_status(session_id)


@router.get("/{session_id}/tasks", response_model=ResearchTasksListResponse)
async def list_research_tasks(
    session_id: str,
    status_filter: str | None = Query(default=None, alias="status"),
    objective: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ResearchTasksListResponse:
    """Retrieve paginated, filterable research tasks for a session."""
    return MarketMindResearchService(db).get_tasks(
        session_id,
        status=status_filter,
        objective=objective,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{session_id}/acquire",
    response_model=AcquireSignalsResponse,
    dependencies=[Depends(verify_api_key)],
)
async def acquire_research_signals(
    session_id: str,
    payload: AcquireSignalsRequest | None = None,
    db: Session = Depends(get_db),
) -> AcquireSignalsResponse:
    """Execute signal acquisition, cleaning, and deduplication for pending tasks."""
    req = payload or AcquireSignalsRequest()
    return await SignalAcquisitionService(db).acquire_for_session(
        session_id,
        max_tasks=req.max_tasks,
        max_results_per_query=req.max_results_per_query,
    )


@router.get("/{session_id}/sources", response_model=SessionSourcesResponse)
async def list_research_sources(
    session_id: str,
    source_type: str | None = Query(default=None),
    is_mock: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> SessionSourcesResponse:
    """List acquired, cleaned, and deduplicated sources with credibility metadata."""
    return SignalAcquisitionService(db).list_sources(
        session_id,
        source_type=source_type,
        is_mock=is_mock,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{session_id}/knowledge/build",
    response_model=BuildKnowledgeResponse,
    dependencies=[Depends(verify_api_key)],
)
async def build_session_knowledge(
    session_id: str,
    db: Session = Depends(get_db),
) -> BuildKnowledgeResponse:
    """Extract entities, claims, evidence, signals, and index into Graph + Vector stores."""
    return KnowledgeService(db).build_session_knowledge(session_id)


@router.get("/{session_id}/claims", response_model=SessionClaimsResponse)
async def list_session_claims(
    session_id: str,
    metric_key: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> SessionClaimsResponse:
    """Retrieve extracted numeric/factual claims with traceable evidence links."""
    return KnowledgeService(db).get_claims(
        session_id,
        metric_key=metric_key,
        verification_status=verification_status,
        limit=limit,
        offset=offset,
    )


@router.get("/{session_id}/knowledge-graph", response_model=KnowledgeGraphSnapshot)
async def get_session_knowledge_graph(
    session_id: str,
    db: Session = Depends(get_db),
) -> KnowledgeGraphSnapshot:
    """Return entities and directed relationships for the session Knowledge Graph."""
    return KnowledgeService(db).get_knowledge_graph(session_id)


@router.get("/{session_id}/signals", response_model=SessionSignalsResponse)
async def list_session_signals(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionSignalsResponse:
    """Return detected market signals and topic classifications."""
    return KnowledgeService(db).get_signals(session_id)


@router.post(
    "/{session_id}/recalculate",
    response_model=RecalculateIntelligenceResponse,
    dependencies=[Depends(verify_api_key)],
)
async def recalculate_session_intelligence(
    session_id: str,
    db: Session = Depends(get_db),
) -> RecalculateIntelligenceResponse:
    """Run quantitative analytics, trend discovery, competitor profiling, insights, and confidence audit."""
    return AnalyticsService(db).recalculate(session_id)


@router.get("/{session_id}/analytics", response_model=SessionAnalyticsResponse)
async def get_session_analytics(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionAnalyticsResponse:
    """Return quantitative market sizing, CAGR, forecasts, trends, and confidence breakdown."""
    return AnalyticsService(db).get_analytics(session_id)


@router.get("/{session_id}/competitors", response_model=SessionCompetitorsResponse)
async def get_session_competitors(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionCompetitorsResponse:
    """Return structured competitor intelligence profiles."""
    return AnalyticsService(db).get_competitors(session_id)


@router.get("/{session_id}/insights", response_model=SessionInsightsResponse)
async def get_session_insights(
    session_id: str,
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> SessionInsightsResponse:
    """Return evidence-traceable insights discovered across signals and metrics."""
    return AnalyticsService(db).get_insights(session_id, category=category)


@router.get("/{session_id}/evaluation", response_model=SessionEvaluationResponse)
async def evaluate_session_state(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionEvaluationResponse:
    """Evaluate research completeness, prioritized gaps, and stopping criteria."""
    return AutonomousLoopService(db).evaluate_session(session_id)


@router.post(
    "/{session_id}/continue",
    response_model=ContinueResearchResponse,
    dependencies=[Depends(verify_api_key)],
)
async def continue_autonomous_research(
    session_id: str,
    payload: ContinueResearchRequest | None = None,
    db: Session = Depends(get_db),
) -> ContinueResearchResponse:
    """Run bounded autonomous feedback cycles (evaluate -> replan -> acquire -> index -> recalculate)."""
    req = payload or ContinueResearchRequest()
    return await AutonomousLoopService(db).continue_research(
        session_id,
        max_cycles=req.max_cycles,
        max_tasks_per_cycle=req.max_tasks_per_cycle,
    )


@router.post(
    "/{session_id}/synthesize",
    response_model=SynthesizeDecisionsResponse,
    dependencies=[Depends(verify_api_key)],
)
async def synthesize_strategic_decisions(
    session_id: str,
    db: Session = Depends(get_db),
) -> SynthesizeDecisionsResponse:
    """Synthesize opportunities, risks, scenarios, and strategic recommendations."""
    return StrategicService(db).synthesize(session_id)


@router.get("/{session_id}/opportunities", response_model=SessionOpportunitiesResponse)
async def get_session_opportunities(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionOpportunitiesResponse:
    """Return scored market opportunities and categorized strategic risks."""
    return StrategicService(db).get_opportunities_and_risks(session_id)


@router.get("/{session_id}/recommendations", response_model=SessionRecommendationsResponse)
async def get_session_recommendations(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionRecommendationsResponse:
    """Return strategic recommendations and optimistic/base/pessimistic scenarios."""
    return StrategicService(db).get_recommendations_and_scenarios(session_id)


@router.get("/{session_id}/dashboard-overview", response_model=DashboardOverviewResponse)
async def get_session_dashboard_overview(
    session_id: str,
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    """Return consolidated KPIs and chart series for the Intelligence Presentation Layer."""
    return DashboardIntelligenceService(db).get_overview(session_id)


@router.post(
    "/{session_id}/ask",
    response_model=SessionFollowUpResponse,
    dependencies=[Depends(verify_api_key)],
)
async def ask_session_followup(
    session_id: str,
    payload: SessionFollowUpRequest,
    db: Session = Depends(get_db),
) -> SessionFollowUpResponse:
    """Answer follow-up questions strictly grounded in the session's collected evidence and claims."""
    return DashboardIntelligenceService(db).ask_followup(session_id, payload.question)


@router.post(
    "/{session_id}/export",
    dependencies=[Depends(verify_api_key)],
)
async def export_research_report(
    session_id: str,
    payload: ReportExportRequest | None = None,
    format_query: str | None = Query(default=None, alias="format"),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Generate and download a 16-section cited DOCX or PDF intelligence report."""
    selected_fmt = format_query or (payload.format if payload else "docx")
    fmt = "pdf" if selected_fmt.lower() == "pdf" else "docx"
    record, content, media_type, filename = ReportExportService(db).export(session_id, fmt=fmt)
    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Report-ID": record.id,
        },
    )


@router.get("/{session_id}/reports", response_model=SessionReportsResponse)
async def list_session_reports(
    session_id: str,
    db: Session = Depends(get_db),
) -> SessionReportsResponse:
    """List persisted DOCX and PDF report generation records for a session."""
    return ReportExportService(db).list_reports(session_id)

