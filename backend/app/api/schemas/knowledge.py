"""Pydantic API contracts for Phase 4 Knowledge Layer (Claims, Evidence, Graph, Signals, Vector Search)."""

from datetime import datetime

from pydantic import BaseModel

from app.intelligence.knowledge_layer.graph_store import KnowledgeGraphSnapshot
from app.intelligence.knowledge_layer.vector_store import VectorSearchHit


class BuildKnowledgeResponse(BaseModel):
    session_id: str
    state: str
    documents_processed: int
    evidence_created: int
    claims_extracted: int
    entities_created: int
    relationships_created: int
    signals_detected: int
    vector_chunks_indexed: int
    graph_backend: str
    vector_backend: str


class ClaimEvidenceItemResponse(BaseModel):
    evidence_id: str
    source_id: str
    source_url: str
    source_title: str
    is_mock: bool
    stance: str
    excerpt: str
    quality_score: float


class ClaimResponse(BaseModel):
    id: str
    metric_key: str
    claim_text: str
    numeric_value: float | None
    unit: str | None
    period: str | None
    scope_definition: str | None
    claim_kind: str
    verification_status: str
    confidence_score: float
    independent_source_count: int
    contradiction_count: int
    evidence: list[ClaimEvidenceItemResponse]
    created_at: datetime


class SessionClaimsResponse(BaseModel):
    session_id: str
    total: int
    limit: int
    offset: int
    items: list[ClaimResponse]


class MarketSignalResponse(BaseModel):
    id: str
    source_document_id: str
    signal_type: str
    topic: str
    summary: str
    sentiment: str
    signal_strength: float
    detected_at: datetime


class SessionSignalsResponse(BaseModel):
    session_id: str
    total: int
    items: list[MarketSignalResponse]


class SemanticSearchResponse(BaseModel):
    query: str
    session_id: str | None
    backend: str
    total_hits: int
    hits: list[VectorSearchHit]


__all__ = [
    "BuildKnowledgeResponse",
    "ClaimEvidenceItemResponse",
    "ClaimResponse",
    "KnowledgeGraphSnapshot",
    "MarketSignalResponse",
    "SemanticSearchResponse",
    "SessionClaimsResponse",
    "SessionSignalsResponse",
]

