"""Data access repository for Phase 4 Knowledge Layer records."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.knowledge import (
    ClaimEvidenceModel,
    ClaimModel,
    EvidenceModel,
    MarketSignalModel,
)
from app.models.sources import SourceDocumentModel, SourceModel


class KnowledgeRepository:
    """Persists and queries Evidence, Claims, ClaimEvidence links, and Market Signals."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_unindexed_documents(self, session_id: str) -> list[tuple[SourceDocumentModel, SourceModel]]:
        """Return non-duplicate documents that do not yet have an EvidenceModel row."""
        indexed_doc_ids = select(EvidenceModel.source_document_id).where(EvidenceModel.session_id == session_id)
        stmt = (
            select(SourceDocumentModel, SourceModel)
            .join(SourceModel, SourceDocumentModel.source_id == SourceModel.id)
            .where(
                SourceDocumentModel.session_id == session_id,
                SourceDocumentModel.is_duplicate.is_(False),
                SourceDocumentModel.id.not_in(indexed_doc_ids),
            )
            .order_by(SourceDocumentModel.retrieved_at)
        )
        return list(self.db.execute(stmt).all())

    def create_evidence(
        self,
        *,
        session_id: str,
        source: SourceModel,
        document: SourceDocumentModel,
        relevance_score: float,
        quality_score: float,
    ) -> EvidenceModel:
        evidence = EvidenceModel(
            session_id=session_id,
            source_id=source.id,
            source_document_id=document.id,
            research_task_id=document.research_task_id,
            excerpt=document.cleaned_text[:4000],
            published_at=source.published_at,
            relevance_score=relevance_score,
            quality_score=quality_score,
        )
        self.db.add(evidence)
        self.db.flush()
        return evidence

    def create_claim_with_evidence(
        self,
        *,
        session_id: str,
        evidence_id: str,
        metric_key: str,
        claim_text: str,
        numeric_value: float | None,
        unit: str | None,
        period: str | None,
        scope_definition: str,
        claim_kind: str,
        confidence_score: float,
    ) -> ClaimModel:
        claim = ClaimModel(
            session_id=session_id,
            metric_key=metric_key,
            claim_text=claim_text,
            numeric_value=numeric_value,
            unit=unit,
            period=period,
            scope_definition=scope_definition,
            claim_kind=claim_kind,
            verification_status="pending",
            confidence_score=confidence_score,
            independent_source_count=1,
            contradiction_count=0,
        )
        self.db.add(claim)
        self.db.flush()

        self.db.add(
            ClaimEvidenceModel(
                claim_id=claim.id,
                evidence_id=evidence_id,
                stance="supports",
            )
        )
        self.db.flush()
        return claim

    def create_signal(
        self,
        *,
        session_id: str,
        source_document_id: str,
        signal_type: str,
        topic: str,
        summary: str,
        sentiment: str,
        signal_strength: float,
    ) -> MarketSignalModel:
        signal = MarketSignalModel(
            session_id=session_id,
            source_document_id=source_document_id,
            signal_type=signal_type,
            topic=topic,
            summary=summary,
            sentiment=sentiment,
            signal_strength=signal_strength,
        )
        self.db.add(signal)
        self.db.flush()
        return signal

    def list_claims(
        self,
        session_id: str,
        *,
        metric_key: str | None = None,
        verification_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[ClaimModel], dict[str, SourceModel]]:
        filters = [ClaimModel.session_id == session_id]
        if metric_key:
            filters.append(ClaimModel.metric_key == metric_key)
        if verification_status:
            filters.append(ClaimModel.verification_status == verification_status)

        total = int(self.db.scalar(select(func.count()).select_from(ClaimModel).where(*filters)) or 0)
        claims = list(
            self.db.scalars(
                select(ClaimModel)
                .where(*filters)
                .options(selectinload(ClaimModel.evidence_links).selectinload(ClaimEvidenceModel.evidence))
                .order_by(ClaimModel.confidence_score.desc(), ClaimModel.created_at.desc())
                .limit(limit)
                .offset(offset)
            ).all()
        )
        source_ids = {
            link.evidence.source_id
            for claim in claims
            for link in claim.evidence_links
            if link.evidence is not None
        }
        sources: dict[str, SourceModel] = {}
        if source_ids:
            sources = {
                s.id: s
                for s in self.db.scalars(select(SourceModel).where(SourceModel.id.in_(source_ids))).all()
            }
        return total, claims, sources

    def list_signals(self, session_id: str) -> list[MarketSignalModel]:
        return list(
            self.db.scalars(
                select(MarketSignalModel)
                .where(MarketSignalModel.session_id == session_id)
                .order_by(MarketSignalModel.signal_strength.desc(), MarketSignalModel.detected_at.desc())
            ).all()
        )

