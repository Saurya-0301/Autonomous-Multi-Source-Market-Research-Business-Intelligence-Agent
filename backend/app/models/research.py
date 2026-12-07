"""MarketMind AI relational models for research sessions, specifications, iterations, tasks, and state events."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class ResearchSessionModel(Base):
    """Top-level persistent research session with state machine and budget tracking."""

    __tablename__ = "mm_research_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    query: Mapped[str] = mapped_column(Text, nullable=False)
    state: Mapped[str] = mapped_column(String(32), default="CREATED", nullable=False, index=True)
    completion_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    current_iteration: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    max_iterations: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    max_tasks: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    max_duration_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, default=100_000, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    mock_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    specification: Mapped["ResearchSpecificationModel | None"] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        uselist=False,
    )
    iterations: Mapped[list["ResearchIterationModel"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ResearchIterationModel.iteration_number",
    )
    tasks: Mapped[list["ResearchTaskModel"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ResearchTaskModel.priority",
    )
    state_events: Mapped[list["ResearchStateEventModel"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ResearchStateEventModel.created_at",
    )


class ResearchSpecificationModel(Base):
    """Structured decision specification extracted from a user's market research query."""

    __tablename__ = "mm_research_specifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), unique=True, index=True)
    research_type: Mapped[str] = mapped_column(String(64), nullable=False)
    industry: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    geography: Mapped[str] = mapped_column(String(128), nullable=False)
    time_horizon: Mapped[str] = mapped_column(String(64), nullable=False)
    decision: Mapped[str] = mapped_column(String(128), nullable=False)
    objectives: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    target_competitors: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    analytical_methods: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    recommended_source_types: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    required_information: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    reasoning_summary: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    session: Mapped[ResearchSessionModel] = relationship(back_populates="specification")


class ResearchIterationModel(Base):
    """Tracks each bounded planning/research/evaluation iteration for a session."""

    __tablename__ = "mm_research_iterations"
    __table_args__ = (UniqueConstraint("session_id", "iteration_number", name="uq_mm_session_iteration"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    iteration_number: Mapped[int] = mapped_column(Integer, nullable=False)
    trigger_reason: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    gaps_identified_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tasks_created_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped[ResearchSessionModel] = relationship(back_populates="iterations")
    tasks: Mapped[list["ResearchTaskModel"]] = relationship(back_populates="iteration", cascade="all, delete-orphan")


class ResearchTaskModel(Base):
    """An objective-aligned, searchable research task generated by the Decision Task Planner."""

    __tablename__ = "mm_research_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    iteration_id: Mapped[str] = mapped_column(ForeignKey("mm_research_iterations.id", ondelete="CASCADE"), index=True)
    objective: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    task_type: Mapped[str] = mapped_column(String(64), nullable=False)
    search_queries: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    target_source_types: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    session: Mapped[ResearchSessionModel] = relationship(back_populates="tasks")
    iteration: Mapped[ResearchIterationModel] = relationship(back_populates="tasks")


class ResearchStateEventModel(Base):
    """Durable state-machine transition and audit trail event."""

    __tablename__ = "mm_state_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    from_state: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_state: Mapped[str] = mapped_column(String(32), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    session: Mapped[ResearchSessionModel] = relationship(back_populates="state_events")

