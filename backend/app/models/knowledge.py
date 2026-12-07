"""Phase 4 relational ORM models for entities, relationships, claims, evidence, signals, and vector chunks."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class MarketSignalModel(Base):
    """Structured market signal detected from an acquired source document."""

    __tablename__ = "mm_market_signals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    source_document_id: Mapped[str] = mapped_column(ForeignKey("mm_source_documents.id", ondelete="CASCADE"), index=True)
    signal_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(32), default="neutral", nullable=False)
    signal_strength: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class EntityModel(Base):
    """Canonical entity node stored in the Knowledge Layer."""

    __tablename__ = "mm_entities"
    __table_args__ = (
        UniqueConstraint("session_id", "canonical_name", "entity_type", name="uq_mm_entity_session_name_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    canonical_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    attributes: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    mention_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class EntityRelationshipModel(Base):
    """Directed typed relationship connecting two Knowledge Graph entities."""

    __tablename__ = "mm_entity_relationships"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    source_entity_id: Mapped[str] = mapped_column(ForeignKey("mm_entities.id", ondelete="CASCADE"), index=True)
    target_entity_id: Mapped[str] = mapped_column(ForeignKey("mm_entities.id", ondelete="CASCADE"), index=True)
    relation_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    evidence_id: Mapped[str | None] = mapped_column(ForeignKey("mm_evidence.id", ondelete="SET NULL"), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class EvidenceModel(Base):
    """Traceable source-linked evidence excerpt ready for claim verification."""

    __tablename__ = "mm_evidence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("mm_sources.id", ondelete="CASCADE"), index=True)
    source_document_id: Mapped[str] = mapped_column(ForeignKey("mm_source_documents.id", ondelete="CASCADE"), index=True)
    research_task_id: Mapped[str] = mapped_column(ForeignKey("mm_research_tasks.id", ondelete="CASCADE"), index=True)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    claim_links: Mapped[list["ClaimEvidenceModel"]] = relationship(
        back_populates="evidence",
        cascade="all, delete-orphan",
    )


class ClaimModel(Base):
    """Structured factual, estimated, or predicted claim extracted from evidence."""

    __tablename__ = "mm_claims"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    numeric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    period: Mapped[str | None] = mapped_column(String(32), nullable=True)
    scope_definition: Mapped[str | None] = mapped_column(String(64), nullable=True)
    claim_kind: Mapped[str] = mapped_column(String(32), default="fact", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    independent_source_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    contradiction_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    evidence_links: Mapped[list["ClaimEvidenceModel"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
    )


class ClaimEvidenceModel(Base):
    """Many-to-many stance link between extracted claims and supporting/contradicting evidence."""

    __tablename__ = "mm_claim_evidence"
    __table_args__ = (UniqueConstraint("claim_id", "evidence_id", name="uq_mm_claim_evidence"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    claim_id: Mapped[str] = mapped_column(ForeignKey("mm_claims.id", ondelete="CASCADE"), index=True)
    evidence_id: Mapped[str] = mapped_column(ForeignKey("mm_evidence.id", ondelete="CASCADE"), index=True)
    stance: Mapped[str] = mapped_column(String(32), default="supports", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    claim: Mapped[ClaimModel] = relationship(back_populates="evidence_links")
    evidence: Mapped[EvidenceModel] = relationship(back_populates="claim_links")


class VectorChunkModel(Base):
    """Indexed semantic chunk supporting local TF-cosine similarity and external Qdrant sync."""

    __tablename__ = "mm_vector_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("mm_research_sessions.id", ondelete="CASCADE"), index=True)
    source_document_id: Mapped[str | None] = mapped_column(
        ForeignKey("mm_source_documents.id", ondelete="CASCADE"), nullable=True, index=True
    )
    chunk_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    text_content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    token_weights_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

