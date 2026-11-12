"""Persistent session management and Tavily research execution."""

from datetime import datetime
from typing import Protocol
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from tavily import TavilyClient

from app.config import settings
from app.db.models import AgentEvent, EvidenceItem, PlanRevision, ResearchSession, ResearchTask, SearchAttempt
from app.schemas.research import AgentEventResponse, PlanRevisionResponse, ResearchSessionResponse, ResearchSessionSummary, ResearchTaskResponse, SearchAttemptResponse
from app.services.planner import build_initial_plan, serialise_plan


class SearchClient(Protocol):
    def search(self, query: str, **kwargs: object) -> dict[str, object]: ...


class ResearchConfigurationError(Exception):
    """Raised when live research was requested without a Tavily key."""


def create_research_session(database_session: Session, query: str) -> ResearchSessionResponse:
    planning = build_initial_plan(query, settings.gemini_api_key, settings.gemini_model)
    research_session = ResearchSession(query=query, status="planned")
    database_session.add(research_session)
    database_session.flush()
    database_session.add(PlanRevision(research_session_id=research_session.id, version=1, rationale=planning.rationale, plan_payload=serialise_plan(planning.tasks)))
    for task in planning.tasks:
        database_session.add(ResearchTask(research_session_id=research_session.id, title=task.title, description=task.description, priority=task.priority, plan_version=1))
    database_session.add(AgentEvent(research_session_id=research_session.id, actor="planner", event_type="plan_created", message=f"Created {len(planning.tasks)} prioritized research tasks.", event_payload={"plan_version": 1, "planner_mode": planning.mode}))
    database_session.commit()
    return get_research_session(database_session, research_session.id)


def run_session_research(database_session: Session, session_id: str, max_tasks: int = 1, search_client: SearchClient | None = None) -> ResearchSessionResponse:
    research_session = _get_session_model(database_session, session_id)
    client = search_client or _build_tavily_client()
    pending_tasks = [task for task in sorted(research_session.tasks, key=lambda item: item.priority) if task.status in {"pending", "needs_research"}]
    if not pending_tasks:
        return _to_detail(research_session)

    research_session.status = "in_progress"
    for task in pending_tasks[:max_tasks]:
        _research_task(database_session, research_session, task, client)

    if all(task.status == "completed" for task in research_session.tasks):
        research_session.status = "research_complete"
        database_session.add(AgentEvent(research_session_id=research_session.id, actor="research_manager", event_type="research_complete", message="All planned tasks have enough source evidence for auditing."))
    database_session.commit()
    return get_research_session(database_session, research_session.id)


def get_research_session(database_session: Session, session_id: str) -> ResearchSessionResponse:
    return _to_detail(_get_session_model(database_session, session_id))


def list_research_sessions(database_session: Session) -> list[ResearchSessionSummary]:
    sessions = database_session.scalars(select(ResearchSession).options(selectinload(ResearchSession.tasks)).order_by(ResearchSession.updated_at.desc())).all()
    return [ResearchSessionSummary(id=item.id, query=item.query, status=item.status, created_at=item.created_at, task_count=len(item.tasks)) for item in sessions]


def resume_research_session(database_session: Session, session_id: str) -> ResearchSessionResponse:
    research_session = database_session.get(ResearchSession, session_id)
    if research_session is None:
        raise LookupError(session_id)
    research_session.status = "in_progress"
    database_session.add(AgentEvent(research_session_id=research_session.id, actor="research_manager", event_type="session_resumed", message="Resumed existing session; completed tasks will not be repeated."))
    database_session.commit()
    return get_research_session(database_session, research_session.id)


def _build_tavily_client() -> TavilyClient:
    if not settings.tavily_api_key:
        raise ResearchConfigurationError("Tavily is not configured. Add TAVILY_API_KEY to backend/.env before running live research.")
    return TavilyClient(api_key=settings.tavily_api_key)


def _research_task(database_session: Session, research_session: ResearchSession, task: ResearchTask, client: SearchClient) -> None:
    existing_urls = {item.source_url for item in task.evidence_items}
    evidence_count = len(existing_urls)
    for strategy, query in _search_strategies(research_session.query, task):
        attempt = SearchAttempt(research_task_id=task.id, query=query, strategy=strategy, status="running")
        task.status = "researching"
        task.attempt_count += 1
        database_session.add(attempt)
        database_session.commit()
        try:
            response = client.search(query=query, search_depth="advanced", max_results=3, include_raw_content=False)
            results = response.get("results", [])
            if not isinstance(results, list):
                raise ValueError("Tavily returned an invalid results collection")
            attempt.result_count = len(results)
            saved_count = _save_evidence(database_session, task, results, existing_urls)
            evidence_count += saved_count
            attempt.status = "completed"
            if evidence_count >= settings.min_sources_per_task:
                task.status = "completed"
                database_session.add(AgentEvent(research_session_id=research_session.id, actor="researcher", event_type="task_completed", message=f"Collected {evidence_count} sources for '{task.title}'.", event_payload={"task_id": task.id, "attempt_id": attempt.id}))
                database_session.commit()
                return
            database_session.commit()
        except Exception as error:
            attempt.status = "failed"
            attempt.error_message = str(error)[:1000]
            database_session.commit()

    task.status = "needs_research"
    database_session.add(AgentEvent(research_session_id=research_session.id, actor="recovery_engine", event_type="research_insufficient", message=f"'{task.title}' has only {evidence_count} sources after alternate search strategies.", event_payload={"task_id": task.id, "sources_found": evidence_count, "minimum_required": settings.min_sources_per_task}))
    database_session.commit()


def _search_strategies(session_query: str, task: ResearchTask) -> list[tuple[str, str]]:
    return [
        ("broad", f"{session_query} {task.title} India"),
        ("authority_focused", f"{task.title} India official report industry association data"),
    ][: settings.max_research_attempts]


def _save_evidence(database_session: Session, task: ResearchTask, results: list[object], existing_urls: set[str]) -> int:
    saved_count = 0
    for raw_result in results:
        if not isinstance(raw_result, dict):
            continue
        url = str(raw_result.get("url", "")).strip()
        title = str(raw_result.get("title", "")).strip()
        excerpt = str(raw_result.get("content", "")).strip()
        if not url or not title or not excerpt or url in existing_urls:
            continue
        database_session.add(EvidenceItem(research_task_id=task.id, source_title=title[:500], source_url=url[:2048], publisher=urlparse(url).netloc or None, published_at=_parse_date(raw_result.get("published_date")), excerpt=excerpt[:10000]))
        existing_urls.add(url)
        saved_count += 1
    return saved_count


def _parse_date(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _get_session_model(database_session: Session, session_id: str) -> ResearchSession:
    statement = select(ResearchSession).where(ResearchSession.id == session_id).options(selectinload(ResearchSession.tasks).selectinload(ResearchTask.evidence_items), selectinload(ResearchSession.tasks).selectinload(ResearchTask.search_attempts), selectinload(ResearchSession.plan_revisions), selectinload(ResearchSession.events))
    research_session = database_session.scalar(statement)
    if research_session is None:
        raise LookupError(session_id)
    return research_session


def _to_detail(research_session: ResearchSession) -> ResearchSessionResponse:
    return ResearchSessionResponse(
        id=research_session.id,
        query=research_session.query,
        status=research_session.status,
        created_at=research_session.created_at,
        updated_at=research_session.updated_at,
        tasks=[ResearchTaskResponse(id=task.id, title=task.title, description=task.description, priority=task.priority, status=task.status, attempt_count=task.attempt_count, plan_version=task.plan_version, evidence_count=len(task.evidence_items), search_attempts=[SearchAttemptResponse(query=attempt.query, strategy=attempt.strategy, status=attempt.status, result_count=attempt.result_count, error_message=attempt.error_message, created_at=attempt.created_at) for attempt in sorted(task.search_attempts, key=lambda item: item.created_at)]) for task in sorted(research_session.tasks, key=lambda item: item.priority)],
        plan_revisions=[PlanRevisionResponse(version=revision.version, rationale=revision.rationale, plan=revision.plan_payload, created_at=revision.created_at) for revision in sorted(research_session.plan_revisions, key=lambda item: item.version)],
        events=[AgentEventResponse(actor=event.actor, event_type=event.event_type, message=event.message, created_at=event.created_at) for event in sorted(research_session.events, key=lambda item: item.created_at)],
    )
