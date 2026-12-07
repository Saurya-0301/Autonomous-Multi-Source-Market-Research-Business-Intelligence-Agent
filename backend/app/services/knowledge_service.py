"""Phase 4 Knowledge Layer Service orchestrating extraction, graph upsert, and vector indexing."""

import re

from sqlalchemy.orm import Session

from app.api.schemas.knowledge import (
    BuildKnowledgeResponse,
    ClaimEvidenceItemResponse,
    ClaimResponse,
    MarketSignalResponse,
    SemanticSearchResponse,
    SessionClaimsResponse,
    SessionSignalsResponse,
)
from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.intelligence.data_pipeline.extractor import extract_document_knowledge
from app.intelligence.knowledge_layer.graph_store import (
    KnowledgeGraphSnapshot,
    RelationalKnowledgeGraphStore,
)
from app.intelligence.knowledge_layer.vector_store import LocalSemanticVectorStore
from app.intelligence.research_loop.state_machine import ResearchState
from app.models.research import ResearchSessionModel
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.research_repository import ResearchRepository


class KnowledgeService:
    """Builds and queries the Unified Market Knowledge Layer (SQL + Graph + Vector)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.knowledge_repo = KnowledgeRepository(db)
        self.graph_store = RelationalKnowledgeGraphStore(db, neo4j_uri=settings.neo4j_uri)
        self.vector_store = LocalSemanticVectorStore(db, qdrant_url=settings.qdrant_url)

    def build_session_knowledge(self, session_id: str) -> BuildKnowledgeResponse:
        """Extract entities, claims, evidence, and signals from unindexed source documents."""
        session = self._require_session(session_id)
        spec = session.specification
        industry = spec.industry if spec else "general_market"
        geography = spec.geography if spec else "Global"
        competitors = spec.target_competitors if spec else []

        pending_docs = self.knowledge_repo.get_unindexed_documents(session.id)
        task_map = {t.id: t for t in session.tasks}

        evidence_created = 0
        claims_extracted = 0
        entities_created = 0
        relationships_created = 0
        signals_detected = 0
        vector_chunks_indexed = 0

        for doc, source in pending_docs:
            task = task_map.get(doc.research_task_id)
            relevance = _compute_relevance(task.title if task else session.query, doc.cleaned_text)
            quality = round(min(1.0, (source.credibility_score * 0.65) + (relevance * 0.35)), 2)

            evidence = self.knowledge_repo.create_evidence(
                session_id=session.id,
                source=source,
                document=doc,
                relevance_score=relevance,
                quality_score=quality,
            )
            evidence_created += 1

            extraction = extract_document_knowledge(
                cleaned_text=doc.cleaned_text,
                title=source.title,
                industry=industry,
                geography=geography,
                target_competitors=competitors,
                source_type=source.source_type,
            )

            e_cnt, r_cnt = self.graph_store.upsert_entities_and_relations(
                session_id=session.id,
                entities=extraction.entities,
                relations=extraction.relations,
                evidence_id=evidence.id,
            )
            entities_created += e_cnt
            relationships_created += r_cnt

            for sig in extraction.signals:
                self.knowledge_repo.create_signal(
                    session_id=session.id,
                    source_document_id=doc.id,
                    signal_type=sig.signal_type,
                    topic=sig.topic,
                    summary=sig.summary,
                    sentiment=sig.sentiment,
                    signal_strength=sig.signal_strength,
                )
                signals_detected += 1

            for claim_data in extraction.claims:
                self.knowledge_repo.create_claim_with_evidence(
                    session_id=session.id,
                    evidence_id=evidence.id,
                    metric_key=claim_data.metric_key,
                    claim_text=claim_data.claim_text,
                    numeric_value=claim_data.numeric_value,
                    unit=claim_data.unit,
                    period=claim_data.period,
                    scope_definition=claim_data.scope_definition,
                    claim_kind=claim_data.claim_kind,
                    confidence_score=quality,
                )
                claims_extracted += 1
                self.vector_store.index_chunk(
                    session_id=session.id,
                    chunk_type="claim",
                    text_content=claim_data.claim_text,
                    source_document_id=doc.id,
                    metadata={
                        "metric_key": claim_data.metric_key,
                        "source_url": source.canonical_url,
                        "industry": industry,
                        "geography": geography,
                        "is_mock": source.is_mock,
                    },
                )
                vector_chunks_indexed += 1

            self.vector_store.index_chunk(
                session_id=session.id,
                chunk_type="source_document",
                text_content=f"{source.title}. {doc.cleaned_text}",
                source_document_id=doc.id,
                metadata={
                    "source_id": source.id,
                    "source_url": source.canonical_url,
                    "topics": extraction.topics,
                    "industry": industry,
                    "geography": geography,
                    "is_mock": source.is_mock,
                },
            )
            vector_chunks_indexed += 1

        if session.state == ResearchState.PROCESSING.value:
            self.research_repo.transition_state(
                session,
                ResearchState.ANALYZING,
                actor="knowledge_layer",
                event_type="knowledge_built",
                message=(
                    f"Indexed {len(pending_docs)} document(s): extracted {claims_extracted} claims, "
                    f"{entities_created} entities, {relationships_created} relationships, and {signals_detected} signals."
                ),
                metadata={
                    "documents_processed": len(pending_docs),
                    "claims_extracted": claims_extracted,
                    "entities_created": entities_created,
                },
            )

        self.db.commit()
        return BuildKnowledgeResponse(
            session_id=session.id,
            state=session.state,
            documents_processed=len(pending_docs),
            evidence_created=evidence_created,
            claims_extracted=claims_extracted,
            entities_created=entities_created,
            relationships_created=relationships_created,
            signals_detected=signals_detected,
            vector_chunks_indexed=vector_chunks_indexed,
            graph_backend="neo4j+relational" if settings.neo4j_uri else "relational_graph_fallback",
            vector_backend=self.vector_store.backend_name,
        )

    def get_claims(
        self,
        session_id: str,
        *,
        metric_key: str | None = None,
        verification_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> SessionClaimsResponse:
        self._require_session(session_id)
        total, claims, sources = self.knowledge_repo.list_claims(
            session_id,
            metric_key=metric_key,
            verification_status=verification_status,
            limit=limit,
            offset=offset,
        )
        return SessionClaimsResponse(
            session_id=session_id,
            total=total,
            limit=limit,
            offset=offset,
            items=[
                ClaimResponse(
                    id=claim.id,
                    metric_key=claim.metric_key,
                    claim_text=claim.claim_text,
                    numeric_value=claim.numeric_value,
                    unit=claim.unit,
                    period=claim.period,
                    scope_definition=claim.scope_definition,
                    claim_kind=claim.claim_kind,
                    verification_status=claim.verification_status,
                    confidence_score=claim.confidence_score,
                    independent_source_count=claim.independent_source_count,
                    contradiction_count=claim.contradiction_count,
                    created_at=claim.created_at,
                    evidence=[
                        ClaimEvidenceItemResponse(
                            evidence_id=link.evidence.id,
                            source_id=link.evidence.source_id,
                            source_url=sources[link.evidence.source_id].canonical_url
                            if link.evidence.source_id in sources
                            else "",
                            source_title=sources[link.evidence.source_id].title
                            if link.evidence.source_id in sources
                            else "Unknown Source",
                            is_mock=sources[link.evidence.source_id].is_mock
                            if link.evidence.source_id in sources
                            else False,
                            stance=link.stance,
                            excerpt=link.evidence.excerpt[:400],
                            quality_score=link.evidence.quality_score,
                        )
                        for link in claim.evidence_links
                        if link.evidence is not None
                    ],
                )
                for claim in claims
            ],
        )

    def get_knowledge_graph(self, session_id: str) -> KnowledgeGraphSnapshot:
        self._require_session(session_id)
        return self.graph_store.get_session_graph(session_id)

    def get_signals(self, session_id: str) -> SessionSignalsResponse:
        self._require_session(session_id)
        signals = self.knowledge_repo.list_signals(session_id)
        return SessionSignalsResponse(
            session_id=session_id,
            total=len(signals),
            items=[
                MarketSignalResponse(
                    id=sig.id,
                    source_document_id=sig.source_document_id,
                    signal_type=sig.signal_type,
                    topic=sig.topic,
                    summary=sig.summary,
                    sentiment=sig.sentiment,
                    signal_strength=sig.signal_strength,
                    detected_at=sig.detected_at,
                )
                for sig in signals
            ],
        )

    def semantic_search(
        self,
        *,
        query: str,
        session_id: str | None = None,
        top_k: int = 5,
    ) -> SemanticSearchResponse:
        if session_id is not None:
            self._require_session(session_id)
        hits = self.vector_store.search(query, session_id=session_id, top_k=top_k)
        return SemanticSearchResponse(
            query=query,
            session_id=session_id,
            backend=self.vector_store.backend_name,
            total_hits=len(hits),
            hits=hits,
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session


def _compute_relevance(reference_text: str, document_text: str) -> float:
    ref_terms = {w for w in re.findall(r"[a-z]{4,}", reference_text.lower())}
    doc_terms = set(re.findall(r"[a-z]{4,}", document_text.lower()))
    if not ref_terms:
        return 0.65
    overlap = len(ref_terms & doc_terms) / max(len(ref_terms), 1)
    return round(min(1.0, 0.45 + overlap * 0.55), 2)

