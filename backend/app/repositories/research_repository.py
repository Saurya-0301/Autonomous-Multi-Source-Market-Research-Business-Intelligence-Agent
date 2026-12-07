"""Data access repository for MarketMind AI research sessions."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.limits import ResearchBudget
from app.intelligence.decision_engine.task_planner import PlannedTaskData
from app.intelligence.intent_engine.schemas import ResearchSpecificationData
from app.intelligence.research_loop.state_machine import ResearchState, ResearchStateMachine
from app.models.research import (
    ResearchIterationModel,
    ResearchSessionModel,
    ResearchSpecificationModel,
    ResearchStateEventModel,
    ResearchTaskModel,
)


class ResearchRepository:
    """Encapsulates persistence and queries for MarketMind AI sessions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_session(self, *, query: str, budget: ResearchBudget, mock_mode: bool) -> ResearchSessionModel:
        session = ResearchSessionModel(
            query=query,
            state=ResearchState.CREATED.value,
            max_iterations=budget.max_iterations,
            max_tasks=budget.max_tasks,
            max_duration_seconds=budget.max_duration_seconds,
            max_tokens=budget.max_tokens,
            mock_mode=mock_mode,
        )
        self.db.add(session)
        self.db.flush()
        self.db.add(
            ResearchStateEventModel(
                session_id=session.id,
                from_state=None,
                to_state=ResearchState.CREATED.value,
                actor="session_manager",
                event_type="session_created",
                message="Initialized persistent MarketMind AI research session.",
            )
        )
        return session

    def transition_state(
        self,
        session: ResearchSessionModel,
        target_state: ResearchState,
        *,
        actor: str,
        event_type: str,
        message: str,
        metadata: dict[str, object] | None = None,
    ) -> ResearchState:
        previous = ResearchState(session.state)
        next_state = ResearchStateMachine.transition(previous, target_state)
        session.state = next_state.value
        self.db.add(
            ResearchStateEventModel(
                session_id=session.id,
                from_state=previous.value,
                to_state=next_state.value,
                actor=actor,
                event_type=event_type,
                message=message,
                metadata_json=metadata,
            )
        )
        return next_state

    def save_specification(
        self,
        session: ResearchSessionModel,
        spec: ResearchSpecificationData,
    ) -> ResearchSpecificationModel:
        model = ResearchSpecificationModel(
            session_id=session.id,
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
        )
        self.db.add(model)
        self.db.flush()
        return model

    def create_iteration_with_tasks(
        self,
        session: ResearchSessionModel,
        *,
        iteration_number: int,
        trigger_reason: str,
        planned_tasks: list[PlannedTaskData],
        max_attempts_per_task: int,
    ) -> ResearchIterationModel:
        iteration = ResearchIterationModel(
            session_id=session.id,
            iteration_number=iteration_number,
            trigger_reason=trigger_reason,
            status="planned",
            tasks_created_count=len(planned_tasks),
        )
        self.db.add(iteration)
        self.db.flush()
        session.current_iteration = iteration_number

        for task in planned_tasks:
            self.db.add(
                ResearchTaskModel(
                    session_id=session.id,
                    iteration_id=iteration.id,
                    objective=task.objective,
                    title=task.title,
                    description=task.description,
                    task_type=task.task_type,
                    search_queries=task.search_queries,
                    target_source_types=task.target_source_types,
                    priority=task.priority,
                    status="pending",
                    max_attempts=max_attempts_per_task,
                )
            )
        self.db.flush()
        return iteration

    def get_session(self, session_id: str) -> ResearchSessionModel | None:
        stmt = (
            select(ResearchSessionModel)
            .where(ResearchSessionModel.id == session_id)
            .options(
                selectinload(ResearchSessionModel.specification),
                selectinload(ResearchSessionModel.iterations),
                selectinload(ResearchSessionModel.tasks),
                selectinload(ResearchSessionModel.state_events),
            )
        )
        return self.db.scalar(stmt)

    def list_sessions(self, *, limit: int = 20, offset: int = 0) -> list[ResearchSessionModel]:
        stmt = (
            select(ResearchSessionModel)
            .options(
                selectinload(ResearchSessionModel.specification),
                selectinload(ResearchSessionModel.tasks),
            )
            .order_by(ResearchSessionModel.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).all())

    def list_tasks(
        self,
        session_id: str,
        *,
        status: str | None = None,
        objective: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[ResearchTaskModel]]:
        filters = [ResearchTaskModel.session_id == session_id]
        if status:
            filters.append(ResearchTaskModel.status == status)
        if objective:
            filters.append(ResearchTaskModel.objective == objective)

        total = self.db.scalar(select(func.count()).select_from(ResearchTaskModel).where(*filters)) or 0
        items = list(
            self.db.scalars(
                select(ResearchTaskModel)
                .where(*filters)
                .order_by(ResearchTaskModel.priority)
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return int(total), items

