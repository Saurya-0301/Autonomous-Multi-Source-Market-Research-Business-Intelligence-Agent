"""Autonomous research state machine enforcing legal lifecycle transitions."""

from enum import StrEnum

from app.core.exceptions import MarketMindError


class ResearchState(StrEnum):
    """Lifecycle states for a MarketMind AI research session."""

    CREATED = "CREATED"
    SPECIFYING = "SPECIFYING"
    PLANNING = "PLANNING"
    PLANNED = "PLANNED"
    RESEARCHING = "RESEARCHING"
    PROCESSING = "PROCESSING"
    ANALYZING = "ANALYZING"
    EVALUATING = "EVALUATING"
    REPLANNING = "REPLANNING"
    SYNTHESIZING = "SYNTHESIZING"
    COMPLETED = "COMPLETED"
    PARTIAL_COMPLETE = "PARTIAL_COMPLETE"
    FAILED = "FAILED"


ALLOWED_TRANSITIONS: dict[ResearchState, frozenset[ResearchState]] = {
    ResearchState.CREATED: frozenset({ResearchState.SPECIFYING, ResearchState.FAILED}),
    ResearchState.SPECIFYING: frozenset({ResearchState.PLANNING, ResearchState.FAILED}),
    ResearchState.PLANNING: frozenset({ResearchState.PLANNED, ResearchState.FAILED}),
    ResearchState.PLANNED: frozenset({ResearchState.RESEARCHING, ResearchState.FAILED}),
    ResearchState.RESEARCHING: frozenset({ResearchState.PROCESSING, ResearchState.PARTIAL_COMPLETE, ResearchState.FAILED}),
    ResearchState.PROCESSING: frozenset({ResearchState.RESEARCHING, ResearchState.ANALYZING, ResearchState.EVALUATING, ResearchState.FAILED}),
    ResearchState.ANALYZING: frozenset({ResearchState.RESEARCHING, ResearchState.EVALUATING, ResearchState.FAILED}),
    ResearchState.EVALUATING: frozenset({ResearchState.REPLANNING, ResearchState.RESEARCHING, ResearchState.SYNTHESIZING, ResearchState.FAILED}),
    ResearchState.REPLANNING: frozenset({ResearchState.RESEARCHING, ResearchState.SYNTHESIZING, ResearchState.FAILED}),
    ResearchState.PARTIAL_COMPLETE: frozenset({ResearchState.SYNTHESIZING, ResearchState.FAILED}),
    ResearchState.SYNTHESIZING: frozenset({ResearchState.COMPLETED, ResearchState.FAILED}),
    ResearchState.COMPLETED: frozenset({ResearchState.SYNTHESIZING, ResearchState.EVALUATING}),
    ResearchState.FAILED: frozenset(),
}


class InvalidStateTransitionError(MarketMindError):
    """Raised when a workflow component attempts an illegal state-machine transition."""

    status_code = 409
    error_code = "invalid_state_transition"


class ResearchStateMachine:
    """Validates and resolves allowed state transitions."""

    @staticmethod
    def allowed_next_states(current_state: str | ResearchState) -> list[str]:
        """Return sorted valid target states from the given state."""
        state = ResearchState(current_state)
        return sorted(item.value for item in ALLOWED_TRANSITIONS[state])

    @staticmethod
    def transition(current_state: str | ResearchState, target_state: str | ResearchState) -> ResearchState:
        """Validate and return the next state, raising InvalidStateTransitionError if disallowed."""
        current = ResearchState(current_state)
        target = ResearchState(target_state)
        if target not in ALLOWED_TRANSITIONS[current]:
            raise InvalidStateTransitionError(
                f"Cannot transition research session from '{current.value}' to '{target.value}'."
            )
        return target

