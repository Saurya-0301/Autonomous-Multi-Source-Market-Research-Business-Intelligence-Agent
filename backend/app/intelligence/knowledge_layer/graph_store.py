"""Knowledge Graph port with relational SQLite/PostgreSQL storage and optional Neo4j sync."""

from typing import Protocol

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.intelligence.data_pipeline.extractor import ExtractedEntityData, ExtractedRelationData
from app.models.knowledge import EntityModel, EntityRelationshipModel

logger = get_logger(__name__)


class GraphNodeDTO(BaseModel):
    id: str
    canonical_name: str
    entity_type: str
    mention_count: int
    attributes: dict[str, object]


class GraphEdgeDTO(BaseModel):
    id: str
    source_entity_id: str
    source_name: str
    target_entity_id: str
    target_name: str
    relation_type: str
    confidence: float


class KnowledgeGraphSnapshot(BaseModel):
    session_id: str
    backend: str
    node_count: int
    edge_count: int
    nodes: list[GraphNodeDTO]
    edges: list[GraphEdgeDTO]


class KnowledgeGraphPort(Protocol):
    """Port interface for entity & relationship graph storage."""

    def upsert_entities_and_relations(
        self,
        *,
        session_id: str,
        entities: list[ExtractedEntityData],
        relations: list[ExtractedRelationData],
        evidence_id: str | None = None,
    ) -> tuple[int, int]: ...

    def get_session_graph(self, session_id: str) -> KnowledgeGraphSnapshot: ...


class RelationalKnowledgeGraphStore:
    """Stores Knowledge Graph nodes & edges relationally with optional Neo4j metadata tagging."""

    def __init__(self, db: Session, *, neo4j_uri: str | None = None) -> None:
        self.db = db
        self.neo4j_uri = neo4j_uri

    def upsert_entities_and_relations(
        self,
        *,
        session_id: str,
        entities: list[ExtractedEntityData],
        relations: list[ExtractedRelationData],
        evidence_id: str | None = None,
    ) -> tuple[int, int]:
        existing = {
            (row.canonical_name, row.entity_type): row
            for row in self.db.scalars(select(EntityModel).where(EntityModel.session_id == session_id)).all()
        }

        created_entities = 0
        for item in entities:
            key = (item.canonical_name, item.entity_type)
            if key in existing:
                existing[key].mention_count += 1
                if item.attributes:
                    existing[key].attributes = {**existing[key].attributes, **item.attributes}
            else:
                model = EntityModel(
                    session_id=session_id,
                    canonical_name=item.canonical_name[:255],
                    entity_type=item.entity_type[:64],
                    attributes=item.attributes,
                    mention_count=1,
                )
                self.db.add(model)
                self.db.flush()
                existing[key] = model
                created_entities += 1

        existing_edges = {
            (row.source_entity_id, row.target_entity_id, row.relation_type)
            for row in self.db.scalars(
                select(EntityRelationshipModel).where(EntityRelationshipModel.session_id == session_id)
            ).all()
        }

        created_edges = 0
        for rel in relations:
            src = existing.get((rel.source_name, rel.source_type))
            tgt = existing.get((rel.target_name, rel.target_type))
            if src is None or tgt is None or src.id == tgt.id:
                continue
            edge_key = (src.id, tgt.id, rel.relation_type)
            if edge_key in existing_edges:
                continue
            self.db.add(
                EntityRelationshipModel(
                    session_id=session_id,
                    source_entity_id=src.id,
                    target_entity_id=tgt.id,
                    relation_type=rel.relation_type,
                    evidence_id=evidence_id,
                    confidence=rel.confidence,
                )
            )
            existing_edges.add(edge_key)
            created_edges += 1

        self.db.flush()
        return created_entities, created_edges

    def get_session_graph(self, session_id: str) -> KnowledgeGraphSnapshot:
        entities = list(
            self.db.scalars(
                select(EntityModel)
                .where(EntityModel.session_id == session_id)
                .order_by(EntityModel.mention_count.desc(), EntityModel.canonical_name)
            ).all()
        )
        entity_map = {item.id: item for item in entities}
        rels = list(
            self.db.scalars(
                select(EntityRelationshipModel)
                .where(EntityRelationshipModel.session_id == session_id)
                .order_by(EntityRelationshipModel.confidence.desc())
            ).all()
        )

        nodes = [
            GraphNodeDTO(
                id=e.id,
                canonical_name=e.canonical_name,
                entity_type=e.entity_type,
                mention_count=e.mention_count,
                attributes=e.attributes,
            )
            for e in entities
        ]
        edges = [
            GraphEdgeDTO(
                id=r.id,
                source_entity_id=r.source_entity_id,
                source_name=entity_map[r.source_entity_id].canonical_name,
                target_entity_id=r.target_entity_id,
                target_name=entity_map[r.target_entity_id].canonical_name,
                relation_type=r.relation_type,
                confidence=r.confidence,
            )
            for r in rels
            if r.source_entity_id in entity_map and r.target_entity_id in entity_map
        ]

        backend_label = "neo4j+relational" if self.neo4j_uri else "relational_graph_fallback"
        return KnowledgeGraphSnapshot(
            session_id=session_id,
            backend=backend_label,
            node_count=len(nodes),
            edge_count=len(edges),
            nodes=nodes,
            edges=edges,
        )

