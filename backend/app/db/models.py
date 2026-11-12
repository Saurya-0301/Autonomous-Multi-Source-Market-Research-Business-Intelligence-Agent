"""Persistent state used by all three project features."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class ResearchSession(Base):
    """One user research question and all work performed for it."""

    __tablename__ = "research_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    tasks: Mapped[list["ResearchTask"]] = relationship(back_populates="research_session", cascade="all, delete-orphan")
    plan_revisions: Mapped[list["PlanRevision"]] = relationship(back_populates="research_session", cascade="all, delete-orphan")
    events: Mapped[list["AgentEvent"]] = relationship(back_populates="research_session", cascade="all, delete-orphan")
    audit_runs: Mapped[list["AuditRun"]] = relationship(back_populates="research_session", cascade="all, delete-orphan")
    report_artifacts: Mapped[list["ReportArtifact"]] = relationship(back_populates="research_session", cascade="all, delete-orphan")


class ResearchTask(Base):
    """A focused unit of research planned by Member 1's workflow."""

    __tablename__ = "research_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_session_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    plan_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    research_session: Mapped[ResearchSession] = relationship(back_populates="tasks")
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(back_populates="research_task", cascade="all, delete-orphan")
    search_attempts: Mapped[list["SearchAttempt"]] = relationship(back_populates="research_task", cascade="all, delete-orphan")


class SearchAttempt(Base):
    """A query execution record used by the Recovery Engine to avoid blind retries."""

    __tablename__ = "search_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_task_id: Mapped[str] = mapped_column(ForeignKey("research_tasks.id"), index=True)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    result_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_task: Mapped[ResearchTask] = relationship(back_populates="search_attempts")


class PlanRevision(Base):
    """Initial and revised plans make adaptive decisions explainable."""

    __tablename__ = "plan_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_session_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    plan_payload: Mapped[list[dict[str, object]]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_session: Mapped[ResearchSession] = relationship(back_populates="plan_revisions")


class AgentEvent(Base):
    """A compact audit trail for planning, recovery, and later verification events."""

    __tablename__ = "agent_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_session_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.id"), index=True)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    event_payload: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_session: Mapped[ResearchSession] = relationship(back_populates="events")


class EvidenceItem(Base):
    """Source-level evidence saved by the Researcher before the Auditor evaluates it."""

    __tablename__ = "evidence_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_task_id: Mapped[str] = mapped_column(ForeignKey("research_tasks.id"), index=True)
    source_title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_task: Mapped[ResearchTask] = relationship(back_populates="evidence_items")
    claims: Mapped[list["Claim"]] = relationship(back_populates="evidence_item", cascade="all, delete-orphan")


class AuditRun(Base):
    """One explainable verification pass over the evidence gathered for a session."""

    __tablename__ = "audit_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_session_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_session: Mapped[ResearchSession] = relationship(back_populates="audit_runs")
    claims: Mapped[list["Claim"]] = relationship(back_populates="audit_run", cascade="all, delete-orphan")
    findings: Mapped[list["AuditFinding"]] = relationship(back_populates="audit_run", cascade="all, delete-orphan")


class Claim(Base):
    """A numeric statement extracted from an evidence excerpt for comparison."""

    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    audit_run_id: Mapped[str] = mapped_column(ForeignKey("audit_runs.id"), index=True)
    evidence_item_id: Mapped[str] = mapped_column(ForeignKey("evidence_items.id"), index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False)
    numeric_value: Mapped[float | None] = mapped_column(nullable=True)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    period: Mapped[str | None] = mapped_column(String(32), nullable=True)
    definition: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    quality_score: Mapped[float] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    audit_run: Mapped[AuditRun] = relationship(back_populates="claims")
    evidence_item: Mapped[EvidenceItem] = relationship(back_populates="claims")


class AuditFinding(Base):
    """A human-readable conflict, corroboration, or evidence-gap conclusion."""

    __tablename__ = "audit_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    audit_run_id: Mapped[str] = mapped_column(ForeignKey("audit_runs.id"), index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    claim_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    audit_run: Mapped[AuditRun] = relationship(back_populates="findings")


class ReportArtifact(Base):
    """Persistent metadata for each generated, evidence-backed DOCX report."""

    __tablename__ = "report_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_session_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.id"), index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    audit_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    research_session: Mapped[ResearchSession] = relationship(back_populates="report_artifacts")
