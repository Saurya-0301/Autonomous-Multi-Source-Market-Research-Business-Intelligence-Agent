"""Repository for persisting and querying acquired sources, documents, and search attempts."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.intelligence.data_pipeline.pipeline import ProcessedSourceItem
from app.models.sources import AcquisitionAttemptModel, SourceDocumentModel, SourceModel


class SourceRepository:
    """Data access operations for MarketMind AI Phase 3 source records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_existing_urls(self, session_id: str) -> set[str]:
        rows = self.db.scalars(select(SourceModel.canonical_url).where(SourceModel.session_id == session_id)).all()
        return set(rows)

    def get_existing_content_hashes(self, session_id: str) -> dict[str, str]:
        stmt = select(SourceDocumentModel.raw_content_hash, SourceDocumentModel.id).where(
            SourceDocumentModel.session_id == session_id,
            SourceDocumentModel.is_duplicate.is_(False),
        )
        return {content_hash: doc_id for content_hash, doc_id in self.db.execute(stmt).all()}

    def count_task_sources(self, task_id: str) -> int:
        stmt = select(func.count(func.distinct(SourceDocumentModel.source_id))).where(
            SourceDocumentModel.research_task_id == task_id,
            SourceDocumentModel.is_duplicate.is_(False),
        )
        return int(self.db.scalar(stmt) or 0)

    def save_processed_items(
        self,
        *,
        session_id: str,
        task_id: str,
        items: list[ProcessedSourceItem],
        existing_hashes: dict[str, str],
    ) -> int:
        saved = 0
        for item in items:
            source = SourceModel(
                session_id=session_id,
                canonical_url=item.canonical_url,
                raw_url=item.raw_url,
                domain=item.domain,
                title=item.title,
                source_type=item.source_type,
                publisher=item.publisher,
                author=item.author,
                published_at=item.published_at,
                retrieved_at=item.retrieved_at,
                credibility_score=item.credibility_score,
                credibility_metadata=item.credibility_metadata,
                is_mock=item.is_mock,
                status="mock" if item.is_mock else "cleaned",
            )
            self.db.add(source)
            self.db.flush()

            doc = SourceDocumentModel(
                session_id=session_id,
                source_id=source.id,
                research_task_id=task_id,
                raw_content_hash=item.raw_content_hash,
                raw_content=item.raw_content,
                cleaned_text=item.cleaned_text,
                content_format=item.content_format,
                word_count=item.word_count,
                is_mock=item.is_mock,
                is_duplicate=item.is_duplicate,
                duplicate_of_document_id=item.duplicate_of_document_id,
                retrieved_at=item.retrieved_at,
            )
            self.db.add(doc)
            self.db.flush()

            if not item.is_duplicate and item.raw_content_hash not in existing_hashes:
                existing_hashes[item.raw_content_hash] = doc.id
            saved += 1
        return saved

    def record_attempt(
        self,
        *,
        session_id: str,
        task_id: str,
        adapter_name: str,
        query: str,
        strategy: str,
        status: str,
        results_fetched: int = 0,
        sources_saved: int = 0,
        duplicates_skipped: int = 0,
        error_message: str | None = None,
    ) -> AcquisitionAttemptModel:
        attempt = AcquisitionAttemptModel(
            session_id=session_id,
            research_task_id=task_id,
            adapter_name=adapter_name,
            query=query,
            strategy=strategy,
            status=status,
            results_fetched=results_fetched,
            sources_saved=sources_saved,
            duplicates_skipped=duplicates_skipped,
            error_message=error_message,
        )
        self.db.add(attempt)
        self.db.flush()
        return attempt

    def list_session_sources(
        self,
        session_id: str,
        *,
        source_type: str | None = None,
        is_mock: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, int, int, list[SourceModel], list[AcquisitionAttemptModel]]:
        filters = [SourceModel.session_id == session_id]
        if source_type:
            filters.append(SourceModel.source_type == source_type)
        if is_mock is not None:
            filters.append(SourceModel.is_mock.is_(is_mock))

        total_all = int(
            self.db.scalar(
                select(func.count()).select_from(SourceModel).where(SourceModel.session_id == session_id)
            )
            or 0
        )
        mock_count = int(
            self.db.scalar(
                select(func.count())
                .select_from(SourceModel)
                .where(SourceModel.session_id == session_id, SourceModel.is_mock.is_(True))
            )
            or 0
        )

        items = list(
            self.db.scalars(
                select(SourceModel)
                .where(*filters)
                .options(selectinload(SourceModel.documents))
                .order_by(SourceModel.credibility_score.desc(), SourceModel.created_at.desc())
                .limit(limit)
                .offset(offset)
            ).all()
        )
        attempts = list(
            self.db.scalars(
                select(AcquisitionAttemptModel)
                .where(AcquisitionAttemptModel.session_id == session_id)
                .order_by(AcquisitionAttemptModel.created_at.desc())
                .limit(50)
            ).all()
        )
        return total_all, mock_count, total_all - mock_count, items, attempts

