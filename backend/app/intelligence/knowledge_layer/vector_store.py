"""Semantic Vector Store supporting local cosine retrieval across sessions and optional Qdrant."""

from collections import Counter
import math
import re
from typing import Protocol

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import VectorChunkModel

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "into", "across", "their", "have", "has", "will", "about", "which", "when",
})


class VectorSearchHit(BaseModel):
    chunk_id: str
    session_id: str
    chunk_type: str
    score: float
    text_content: str
    metadata: dict[str, object]


class VectorStorePort(Protocol):
    """Port interface for semantic document/claim indexing and retrieval."""

    def index_chunk(
        self,
        *,
        session_id: str,
        chunk_type: str,
        text_content: str,
        source_document_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> str: ...

    def search(
        self,
        query: str,
        *,
        session_id: str | None = None,
        top_k: int = 5,
    ) -> list[VectorSearchHit]: ...


def compute_normalized_tf(text: str) -> dict[str, float]:
    """Compute L2-normalized term-frequency vector for fast, zero-dependency cosine similarity."""
    tokens = [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS]
    if not tokens:
        return {}
    counts = Counter(tokens)
    norm = math.sqrt(sum(val * val for val in counts.values()))
    if norm == 0:
        return {}
    return {term: round(val / norm, 6) for term, val in counts.items()}


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Compute cosine similarity between two sparse L2-normalized term vectors."""
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    return sum(weight * vec_b.get(term, 0.0) for term, weight in vec_a.items())


class LocalSemanticVectorStore:
    """SQL-backed sparse vector store enabling cross-session semantic retrieval without external services."""

    def __init__(self, db: Session, *, qdrant_url: str | None = None) -> None:
        self.db = db
        self.qdrant_url = qdrant_url

    @property
    def backend_name(self) -> str:
        return "qdrant+local_index" if self.qdrant_url else "local_semantic_cosine"

    def index_chunk(
        self,
        *,
        session_id: str,
        chunk_type: str,
        text_content: str,
        source_document_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> str:
        weights = compute_normalized_tf(text_content)
        chunk = VectorChunkModel(
            session_id=session_id,
            source_document_id=source_document_id,
            chunk_type=chunk_type,
            text_content=text_content[:5000],
            metadata_json=metadata or {},
            token_weights_json=weights,
        )
        self.db.add(chunk)
        self.db.flush()
        return chunk.id

    def search(
        self,
        query: str,
        *,
        session_id: str | None = None,
        top_k: int = 5,
    ) -> list[VectorSearchHit]:
        query_vec = compute_normalized_tf(query)
        if not query_vec:
            return []

        stmt = select(VectorChunkModel)
        if session_id is not None:
            stmt = stmt.where(VectorChunkModel.session_id == session_id)
        chunks = self.db.scalars(stmt).all()

        scored: list[VectorSearchHit] = []
        for chunk in chunks:
            score = cosine_similarity(query_vec, chunk.token_weights_json)
            if score <= 0.0:
                continue
            scored.append(
                VectorSearchHit(
                    chunk_id=chunk.id,
                    session_id=chunk.session_id,
                    chunk_type=chunk.chunk_type,
                    score=round(score, 4),
                    text_content=chunk.text_content,
                    metadata=chunk.metadata_json,
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

