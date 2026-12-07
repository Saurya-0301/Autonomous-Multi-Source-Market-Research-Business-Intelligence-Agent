"""Application service orchestrating Phase 2 research creation, intent specification, and task planning."""

from collections import Counter

from sqlalchemy.orm import Session

from app.api.schemas.research import (
    ResearchCreateRequest,
    ResearchIterationResponse,
    ResearchSessionDetailResponse,
    ResearchSessionSummaryResponse,
    ResearchSpecificationResponse,
    ResearchStateEventResponse,
    ResearchStatusResponse,
    ResearchTaskResponse,
    ResearchTasksListResponse,
)
from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.core.limits import ResearchBudget
from app.intelligence.decision_engine.task_planner import DecisionTaskPlanner, TaskPlanner
from app.intelligence.intent_engine.engine import HybridIntentEngine, IntentEngine
from app.intelligence.intent_engine.schemas import SessionIntakeContext
from app.intelligence.research_loop.state_machine import ResearchState, ResearchStateMachine
from app.models.research import ResearchSessionModel
from app.repositories.research_repository import ResearchRepository


class MarketMindResearchService:
    """Coordinates Intent Engine, Decision Task Planner, State Machine, and persistence."""

    def __init__(
        self,
        db: Session,
        *,
        intent_engine: IntentEngine | None = None,
        task_planner: TaskPlanner | None = None,
    ) -> None:
        self.repo = ResearchRepository(db)
        self.db = db
        llm_provider, llm_api_key, llm_base_url, llm_model = settings.resolved_llm_config
        self.intent_engine = intent_engine or HybridIntentEngine(
            api_key=llm_api_key,
            model=llm_model or settings.gemini_model,
            provider=llm_provider,
            base_url=llm_base_url or None,
            mock_mode=settings.effective_mock_mode,
        )
        self.task_planner = task_planner or DecisionTaskPlanner(
            api_key=llm_api_key,
            model=llm_model or settings.gemini_model,
            provider=llm_provider,
            base_url=llm_base_url or None,
            mock_mode=settings.effective_mock_mode,
        )

    def create_research(self, payload: ResearchCreateRequest) -> ResearchSessionDetailResponse:
        """Create a research session, extract its decision specification, and generate initial tasks."""
        budget = payload.budget or ResearchBudget(
            max_iterations=settings.max_research_iterations,
            max_tasks=settings.max_tasks_per_session,
            max_retries_per_task=settings.max_research_attempts,
            max_duration_seconds=settings.max_session_duration_seconds,
            max_tokens=settings.max_token_budget,
        )
        session = self.repo.create_session(
            query=payload.query.strip(),
            budget=budget,
            mock_mode=settings.effective_mock_mode,
        )

        self.repo.transition_state(
            session,
            ResearchState.SPECIFYING,
            actor="intent_engine",
            event_type="intent_analysis_started",
            message="Analyzing user query to determine business decision, industry, geography, and horizon.",
        )

        intake = SessionIntakeContext(
            query=payload.query.strip(),
            industry=payload.industry,
            geography=payload.geography,
            time_horizon=payload.time_horizon,
            objectives=payload.objectives,
            competitors=payload.competitors,
        )
        spec_data = self.intent_engine.specify(intake)
        self.repo.save_specification(session, spec_data)

        self.repo.transition_state(
            session,
            ResearchState.PLANNING,
            actor="decision_engine",
            event_type="specification_created",
            message=f"Built {spec_data.research_type} specification for {spec_data.industry} ({spec_data.geography}).",
            metadata={"extraction_mode": spec_data.extraction_mode, "objectives": spec_data.objectives},
        )

        planned_tasks = self.task_planner.generate_tasks(spec_data, budget)
        iteration = self.repo.create_iteration_with_tasks(
            session,
            iteration_number=1,
            trigger_reason="initial_decision_decomposition",
            planned_tasks=planned_tasks,
            max_attempts_per_task=budget.max_retries_per_task,
        )

        self.repo.transition_state(
            session,
            ResearchState.PLANNED,
            actor="decision_engine",
            event_type="initial_plan_ready",
            message=f"Generated {len(planned_tasks)} prioritized research tasks for Iteration {iteration.iteration_number}.",
            metadata={"iteration_id": iteration.id, "task_count": len(planned_tasks)},
        )

        self.db.commit()
        created = self.repo.get_session(session.id)
        assert created is not None
        return self._to_detail_response(created)

    def list_sessions(self, *, limit: int = 20, offset: int = 0) -> list[ResearchSessionSummaryResponse]:
        sessions = self.repo.list_sessions(limit=limit, offset=offset)
        return [
            ResearchSessionSummaryResponse(
                id=item.id,
                query=item.query,
                state=item.state,
                industry=item.specification.industry if item.specification else None,
                geography=item.specification.geography if item.specification else None,
                time_horizon=item.specification.time_horizon if item.specification else None,
                task_count=len(item.tasks),
                current_iteration=item.current_iteration,
                completion_score=item.completion_score,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in sessions
        ]

    def get_session(self, session_id: str) -> ResearchSessionDetailResponse:
        session = self._require_session(session_id)
        return self._to_detail_response(session)

    def get_status(self, session_id: str) -> ResearchStatusResponse:
        session = self._require_session(session_id)
        counts = dict(Counter(task.status for task in session.tasks))
        return ResearchStatusResponse(
            session_id=session.id,
            state=session.state,
            allowed_next_states=ResearchStateMachine.allowed_next_states(session.state),
            completion_score=session.completion_score,
            overall_confidence=session.overall_confidence,
            current_iteration=session.current_iteration,
            budget=self._budget_from_model(session),
            tokens_used=session.tokens_used,
            task_counts_by_status=counts,
            total_tasks=len(session.tasks),
            mock_mode=session.mock_mode,
            updated_at=session.updated_at,
        )

    def get_tasks(
        self,
        session_id: str,
        *,
        status: str | None = None,
        objective: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> ResearchTasksListResponse:
        self._require_session(session_id)
        total, items = self.repo.list_tasks(
            session_id,
            status=status,
            objective=objective,
            limit=limit,
            offset=offset,
        )
        return ResearchTasksListResponse(
            session_id=session_id,
            total=total,
            limit=limit,
            offset=offset,
            items=[self._to_task_response(task) for task in items],
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

    @staticmethod
    def _budget_from_model(session: ResearchSessionModel) -> ResearchBudget:
        return ResearchBudget(
            max_iterations=session.max_iterations,
            max_tasks=session.max_tasks,
            max_duration_seconds=session.max_duration_seconds,
            max_tokens=session.max_tokens,
        )

    @staticmethod
    def _to_task_response(task) -> ResearchTaskResponse:
        return ResearchTaskResponse(
            id=task.id,
            iteration_id=task.iteration_id,
            objective=task.objective,
            title=task.title,
            description=task.description,
            task_type=task.task_type,
            search_queries=task.search_queries,
            target_source_types=task.target_source_types,
            priority=task.priority,
            status=task.status,
            attempt_count=task.attempt_count,
            max_attempts=task.max_attempts,
            error_message=task.error_message,
            created_at=task.created_at,
        )

    def _to_detail_response(self, session: ResearchSessionModel) -> ResearchSessionDetailResponse:
        spec = session.specification
        return ResearchSessionDetailResponse(
            id=session.id,
            query=session.query,
            state=session.state,
            completion_score=session.completion_score,
            overall_confidence=session.overall_confidence,
            current_iteration=session.current_iteration,
            budget=self._budget_from_model(session),
            tokens_used=session.tokens_used,
            mock_mode=session.mock_mode,
            error_message=session.error_message,
            created_at=session.created_at,
            updated_at=session.updated_at,
            specification=(
                ResearchSpecificationResponse(
                    id=spec.id,
                    research_type=spec.research_type,
                    industry=spec.industry,
                    geography=spec.geography,
                    time_horizon=spec.time_horizon,
                    decision=spec.decision,
                    objectives=spec.objectives,
                    target_competitors=spec.target_competitors,
                    analytical_methods=spec.analytical_methods,
                    recommended_source_types=spec.recommended_source_types,
                    required_information=spec.required_information,
                    reasoning_summary=spec.reasoning_summary,
                    extraction_mode=spec.extraction_mode,
                    created_at=spec.created_at,
                )
                if spec
                else None
            ),
            iterations=[
                ResearchIterationResponse(
                    id=it.id,
                    iteration_number=it.iteration_number,
                    trigger_reason=it.trigger_reason,
                    status=it.status,
                    gaps_identified_count=it.gaps_identified_count,
                    tasks_created_count=it.tasks_created_count,
                    started_at=it.started_at,
                    completed_at=it.completed_at,
                )
                for it in session.iterations
            ],
            tasks=[self._to_task_response(task) for task in session.tasks],
            state_events=[
                ResearchStateEventResponse(
                    id=event.id,
                    from_state=event.from_state,
                    to_state=event.to_state,
                    actor=event.actor,
                    event_type=event.event_type,
                    message=event.message,
                    metadata_json=event.metadata_json,
                    created_at=event.created_at,
                )
                for event in session.state_events
            ],
        )

