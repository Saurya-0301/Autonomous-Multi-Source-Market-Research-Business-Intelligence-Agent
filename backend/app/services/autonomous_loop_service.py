"""Phase 6 Autonomous Research Feedback Loop Service."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.loop import ContinueResearchResponse, LoopCycleRecord, SessionEvaluationResponse
from app.core.exceptions import ResourceNotFoundError
from app.core.limits import ResearchBudget
from app.intelligence.research_loop.evaluator import (
    DynamicReplanner,
    ResearchStateEvaluator,
    ResearchStateSnapshot,
    StateEvaluationReport,
)
from app.intelligence.research_loop.state_machine import ResearchState
from app.models.intelligence import CompetitorModel, InsightModel
from app.models.knowledge import ClaimModel, EvidenceModel
from app.models.research import ResearchSessionModel
from app.models.sources import SourceModel
from app.repositories.research_repository import ResearchRepository
from app.services.analytics_service import AnalyticsService
from app.services.knowledge_service import KnowledgeService
from app.services.signal_acquisition_service import SignalAcquisitionService


class AutonomousLoopService:
    """Evaluates gaps, replans within budget, executes acquisition/knowledge/analytics, and halts safely."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.evaluator = ResearchStateEvaluator()
        self.replanner = DynamicReplanner()

    def evaluate_session(self, session_id: str) -> SessionEvaluationResponse:
        session = self._require_session(session_id)
        report, budget = self._evaluate_model(session)
        return SessionEvaluationResponse(
            session_id=session.id,
            state=session.state,
            current_iteration=session.current_iteration,
            total_tasks=len(session.tasks),
            budget=budget,
            evaluation=report,
        )

    async def continue_research(
        self,
        session_id: str,
        *,
        max_cycles: int = 1,
        max_tasks_per_cycle: int = 2,
    ) -> ContinueResearchResponse:
        session = self._require_session(session_id)
        cycles: list[LoopCycleRecord] = []
        stop_reason: str | None = None
        stopped = False

        acquisition_svc = SignalAcquisitionService(self.db)
        knowledge_svc = KnowledgeService(self.db)
        analytics_svc = AnalyticsService(self.db)

        for cycle_idx in range(1, max_cycles + 1):
            session = self._require_session(session_id)
            report, budget = self._evaluate_model(session)

            if report.should_stop:
                stopped = True
                stop_reason = report.stop_reason
                self._transition_to_synthesizing_if_ready(session, stop_reason or "stop_condition_met")
                self.db.commit()
                break

            followup_created = 0
            action_taken = report.next_action

            if report.next_action != "execute_pending_tasks":
                # Replan new targeted iteration
                remaining_budget = budget.max_tasks - len(session.tasks)
                followup_tasks = self.replanner.create_followup_tasks(
                    gaps=report.gaps,
                    existing_tasks=session.tasks,
                    remaining_task_budget=remaining_budget,
                    max_new_tasks=max_tasks_per_cycle,
                )
                if not followup_tasks:
                    stopped = True
                    stop_reason = "no_novel_followup_tasks"
                    self._transition_to_synthesizing_if_ready(session, stop_reason)
                    self.db.commit()
                    break

                if session.state == ResearchState.EVALUATING.value:
                    self.research_repo.transition_state(
                        session,
                        ResearchState.REPLANNING,
                        actor="research_loop",
                        event_type="replanning_triggered",
                        message=f"Generated {len(followup_tasks)} targeted follow-up task(s) to close top research gaps.",
                        metadata={"gap_types": [g.gap_type for g in report.gaps[:3]]},
                    )

                next_iter = session.current_iteration + 1
                self.research_repo.create_iteration_with_tasks(
                    session,
                    iteration_number=next_iter,
                    trigger_reason=f"autonomous_gap_closure:{report.next_action}",
                    planned_tasks=followup_tasks,
                    max_attempts_per_task=budget.max_retries_per_task,
                )
                followup_created = len(followup_tasks)
                self.research_repo.transition_state(
                    session,
                    ResearchState.RESEARCHING,
                    actor="research_loop",
                    event_type="followup_iteration_dispatched",
                    message=f"Dispatched Iteration {next_iter} with {followup_created} follow-up task(s).",
                )
                self.db.commit()

            # Execute bounded acquisition -> knowledge build -> analytics recalculation
            acq_res = await acquisition_svc.acquire_for_session(
                session.id,
                max_tasks=max_tasks_per_cycle,
            )
            know_res = knowledge_svc.build_session_knowledge(session.id)
            recalc_res = analytics_svc.recalculate(session.id)

            session = self._require_session(session.id)
            cycles.append(
                LoopCycleRecord(
                    cycle=cycle_idx,
                    action_taken=action_taken,
                    iteration_number=session.current_iteration,
                    followup_tasks_created=followup_created,
                    tasks_executed=acq_res.tasks_attempted,
                    sources_saved=acq_res.sources_saved,
                    claims_extracted=know_res.claims_extracted,
                    overall_confidence=recalc_res.confidence_summary.overall_confidence,
                    completion_score=session.completion_score,
                )
            )

        # Final post-loop evaluation
        session = self._require_session(session_id)
        final_report, _ = self._evaluate_model(session)
        if not stopped and final_report.should_stop:
            stopped = True
            stop_reason = final_report.stop_reason
            self._transition_to_synthesizing_if_ready(session, stop_reason or "stop_condition_met")
            self.db.commit()
            session = self._require_session(session_id)

        return ContinueResearchResponse(
            session_id=session.id,
            state=session.state,
            cycles_executed=len(cycles),
            stopped=stopped,
            stop_reason=stop_reason,
            current_iteration=session.current_iteration,
            total_tasks=len(session.tasks),
            overall_confidence=session.overall_confidence,
            completion_score=session.completion_score,
            cycles=cycles,
            remaining_gaps=final_report.gaps,
        )

    def _evaluate_model(self, session: ResearchSessionModel) -> tuple[StateEvaluationReport, ResearchBudget]:
        budget = ResearchBudget(
            max_iterations=session.max_iterations,
            max_tasks=session.max_tasks,
            max_duration_seconds=session.max_duration_seconds,
            max_tokens=session.max_tokens,
        )
        created = (
            session.created_at
            if session.created_at.tzinfo
            else session.created_at.replace(tzinfo=timezone.utc)
        )
        elapsed = max(0.0, (datetime.now(timezone.utc) - created).total_seconds())

        sources = list(
            self.db.scalars(select(SourceModel).where(SourceModel.session_id == session.id)).all()
        )
        evidences = list(
            self.db.scalars(select(EvidenceModel).where(EvidenceModel.session_id == session.id)).all()
        )
        claims = list(
            self.db.scalars(select(ClaimModel).where(ClaimModel.session_id == session.id)).all()
        )
        competitors = list(
            self.db.scalars(select(CompetitorModel).where(CompetitorModel.session_id == session.id)).all()
        )
        insights = list(
            self.db.scalars(select(InsightModel).where(InsightModel.session_id == session.id)).all()
        )

        snapshot = ResearchStateSnapshot(
            session=session,
            tasks=session.tasks,
            sources=sources,
            evidences=evidences,
            claims=claims,
            competitors=competitors,
            insights=insights,
            budget=budget,
            elapsed_seconds=elapsed,
        )
        return self.evaluator.evaluate(snapshot), budget

    def _transition_to_synthesizing_if_ready(self, session: ResearchSessionModel, reason: str) -> None:
        if session.state in {ResearchState.EVALUATING.value, ResearchState.REPLANNING.value}:
            self.research_repo.transition_state(
                session,
                ResearchState.SYNTHESIZING,
                actor="research_loop",
                event_type="loop_stopped",
                message=f"Autonomous research loop halted ({reason}); ready for strategic synthesis.",
                metadata={"stop_reason": reason},
            )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

