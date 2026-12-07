"""Phase 3 relational ORM models for acquired sources, raw/cleaned documents, and search attempts."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class SourceModel(Base):
    """Normalized source metadata deduplicated by canonical URL per session."""

    __tablename__ = "mm_sources"
    __table_args__ = (UniqueConstraint("session_id", "canonical_url", name="uq_mm_session_canonical_url"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    canonical_url: Mapped[str] = mapped_column(String(2048), nullable=False, index=True)
    raw_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    credibility_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    credibility_metadata: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="acquired", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    documents: Mapped[list["SourceDocumentModel"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )


class SourceDocumentModel(Base):
    """Stores raw and cleaned text separately for auditability and deduplication."""

    __tablename__ = "mm_source_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("mm_sources.id", ondelete="CASCADE"), index=True)
    research_task_id: Mapped[str] = mapped_column(ForeignKey("mm_research_tasks.id", ondelete="CASCADE"), index=True)
    raw_content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_format: Mapped[str] = mapped_column(String(32), default="text", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_of_document_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    source: Mapped[SourceModel] = relationship(back_populates="documents")


class AcquisitionAttemptModel(Base):
    """Audit log of every adapter search/fetch attempt, including errors and dedup counts."""

    __tablename__ = "mm_acquisition_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    research_task_id: Mapped[str] = mapped_column(ForeignKey("mm_research_tasks.id", ondelete="CASCADE"), index=True)
    adapter_name: Mapped[str] = mapped_column(String(64), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    results_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sources_saved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicates_skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

