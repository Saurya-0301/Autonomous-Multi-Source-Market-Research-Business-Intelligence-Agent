"""Pydantic API contracts for Phase 6 Autonomous Research Feedback Loop."""

from pydantic import BaseModel, Field

from app.core.limits import ResearchBudget
from app.intelligence.research_loop.evaluator import ResearchGap, StateEvaluationReport


class ContinueResearchRequest(BaseModel):
    max_cycles: int = Field(default=1, ge=1, le=5)
    max_tasks_per_cycle: int = Field(default=2, ge=1, le=5)


class SessionEvaluationResponse(BaseModel):
    session_id: str
    state: str
    current_iteration: int
    total_tasks: int
    budget: ResearchBudget
    evaluation: StateEvaluationReport


class LoopCycleRecord(BaseModel):
    cycle: int
    action_taken: str
    iteration_number: int
    followup_tasks_created: int
    tasks_executed: int
    sources_saved: int
    claims_extracted: int
    overall_confidence: float
    completion_score: float


class ContinueResearchResponse(BaseModel):
    session_id: str
    state: str
    cycles_executed: int
    stopped: bool
    stop_reason: str | None
    current_iteration: int
    total_tasks: int
    overall_confidence: float
    completion_score: float
    cycles: list[LoopCycleRecord]
    remaining_gaps: list[ResearchGap]

