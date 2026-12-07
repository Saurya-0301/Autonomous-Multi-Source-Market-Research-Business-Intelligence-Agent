"""Phase 3 Signal Acquisition Service coordinating SourceAdapters, cleaning, and deduplication."""

from sqlalchemy.orm import Session

from app.api.schemas.sources import (
    AcquireSignalsResponse,
    AcquisitionAttemptResponse,
    SessionSourcesResponse,
    SourceDocumentSummary,
    SourceRecordResponse,
)
from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.intelligence.data_pipeline.pipeline import SignalAcquisitionPipeline
from app.intelligence.research_loop.state_machine import ResearchState
from app.intelligence.signal_acquisition.registry import SourceAdapterRegistry, build_default_registry
from app.models.research import ResearchSessionModel, ResearchTaskModel
from app.repositories.research_repository import ResearchRepository
from app.repositories.source_repository import SourceRepository

logger = get_logger(__name__)


class SignalAcquisitionService:
    """Executes bounded task-driven signal acquisition with fault isolation and deduplication."""

    def __init__(
        self,
        db: Session,
        *,
        registry: SourceAdapterRegistry | None = None,
        pipeline: SignalAcquisitionPipeline | None = None,
    ) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.source_repo = SourceRepository(db)
        self.registry = registry or build_default_registry(
            tavily_api_key=settings.tavily_api_key,
            mock_mode=settings.effective_mock_mode,
        )
        self.pipeline = pipeline or SignalAcquisitionPipeline()

    async def acquire_for_session(
        self,
        session_id: str,
        *,
        max_tasks: int = 2,
        max_results_per_query: int = 3,
    ) -> AcquireSignalsResponse:
        """Acquire, clean, deduplicate, and store signals for the next pending tasks."""
        session = self._require_session(session_id)
        pending_tasks = [
            task
            for task in sorted(session.tasks, key=lambda item: item.priority)
            if task.status in {"pending", "needs_research"}
        ]
        if not pending_tasks:
            return AcquireSignalsResponse(
                session_id=session.id,
                state=session.state,
                tasks_attempted=0,
                tasks_completed=sum(1 for t in session.tasks if t.status == "completed"),
                sources_saved=0,
                duplicates_skipped=0,
                failed_attempts=0,
                completion_score=session.completion_score,
                mock_mode=session.mock_mode,
            )

        if session.state in {ResearchState.PLANNED.value, ResearchState.PROCESSING.value}:
            self.research_repo.transition_state(
                session,
                ResearchState.RESEARCHING,
                actor="signal_acquisition",
                event_type="acquisition_started",
                message=f"Starting signal acquisition for up to {min(max_tasks, len(pending_tasks))} task(s).",
            )
            self.db.commit()

        existing_urls = self.source_repo.get_existing_urls(session.id)
        existing_hashes = self.source_repo.get_existing_content_hashes(session.id)
        adapters = self.registry.search_adapters()

        total_saved = 0
        total_dups = 0
        failed_attempts = 0
        tasks_attempted = 0

        for task in pending_tasks[:max_tasks]:
            tasks_attempted += 1
            saved, dups, failures = await self._acquire_task(
                session=session,
                task=task,
                adapters=adapters,
                existing_urls=existing_urls,
                existing_hashes=existing_hashes,
                max_results_per_query=max_results_per_query,
            )
            total_saved += saved
            total_dups += dups
            failed_attempts += failures

        completed_count = sum(1 for t in session.tasks if t.status == "completed")
        session.completion_score = round(completed_count / max(len(session.tasks), 1), 2)

        if session.state == ResearchState.RESEARCHING.value:
            self.research_repo.transition_state(
                session,
                ResearchState.PROCESSING,
                actor="data_pipeline",
                event_type="signals_processed",
                message=(
                    f"Processed {tasks_attempted} task(s): saved {total_saved} sources "
                    f"({total_dups} duplicates skipped, {failed_attempts} failed attempts)."
                ),
                metadata={
                    "sources_saved": total_saved,
                    "duplicates_skipped": total_dups,
                    "failed_attempts": failed_attempts,
                },
            )

        self.db.commit()
        return AcquireSignalsResponse(
            session_id=session.id,
            state=session.state,
            tasks_attempted=tasks_attempted,
            tasks_completed=completed_count,
            sources_saved=total_saved,
            duplicates_skipped=total_dups,
            failed_attempts=failed_attempts,
            completion_score=session.completion_score,
            mock_mode=session.mock_mode,
        )

    async def _acquire_task(
        self,
        *,
        session: ResearchSessionModel,
        task: ResearchTaskModel,
        adapters: list,
        existing_urls: set[str],
        existing_hashes: dict[str, str],
        max_results_per_query: int,
    ) -> tuple[int, int, int]:
        task.status = "researching"
        saved_total = 0
        dups_total = 0
        failures = 0
        task_source_count = self.source_repo.count_task_sources(task.id)

        queries = list(task.search_queries)[: max(task.max_attempts, 1)]
        for idx, query in enumerate(queries):
            strategy = "primary" if idx == 0 else "authority_retry"
            for adapter in adapters:
                task.attempt_count += 1
                try:
                    raw_records = await adapter.search(query, max_results=max_results_per_query)
                    pipeline_result = self.pipeline.process_batch(
                        raw_records,
                        existing_urls=existing_urls,
                        existing_hashes=existing_hashes,
                    )
                    saved = self.source_repo.save_processed_items(
                        session_id=session.id,
                        task_id=task.id,
                        items=pipeline_result.processed,
                        existing_hashes=existing_hashes,
                    )
                    dups = pipeline_result.skipped_url_duplicates + pipeline_result.content_duplicates
                    self.source_repo.record_attempt(
                        session_id=session.id,
                        task_id=task.id,
                        adapter_name=adapter.name,
                        query=query,
                        strategy=strategy,
                        status="completed",
                        results_fetched=len(raw_records),
                        sources_saved=saved,
                        duplicates_skipped=dups,
                    )
                    saved_total += saved
                    dups_total += dups
                    task_source_count = self.source_repo.count_task_sources(task.id)
                except Exception as exc:
                    failures += 1
                    logger.warning("Adapter %s failed for task %s: %s", adapter.name, task.id, exc)
                    self.source_repo.record_attempt(
                        session_id=session.id,
                        task_id=task.id,
                        adapter_name=adapter.name,
                        query=query,
                        strategy=strategy,
                        status="failed",
                        error_message=str(exc)[:1000],
                    )
                    task.error_message = str(exc)[:1000]

            if task_source_count >= settings.min_sources_per_task:
                task.status = "completed"
                task.error_message = None
                return saved_total, dups_total, failures

        task.status = "completed" if task_source_count >= settings.min_sources_per_task else "needs_research"
        return saved_total, dups_total, failures

    def list_sources(
        self,
        session_id: str,
        *,
        source_type: str | None = None,
        is_mock: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> SessionSourcesResponse:
        self._require_session(session_id)
        total, mock_count, live_count, items, attempts = self.source_repo.list_session_sources(
            session_id,
            source_type=source_type,
            is_mock=is_mock,
            limit=limit,
            offset=offset,
        )
        return SessionSourcesResponse(
            session_id=session_id,
            total_sources=total,
            mock_sources=mock_count,
            live_sources=live_count,
            limit=limit,
            offset=offset,
            items=[
                SourceRecordResponse(
                    id=src.id,
                    canonical_url=src.canonical_url,
                    raw_url=src.raw_url,
                    domain=src.domain,
                    title=src.title,
                    source_type=src.source_type,
                    publisher=src.publisher,
                    author=src.author,
                    published_at=src.published_at,
                    retrieved_at=src.retrieved_at,
                    credibility_score=src.credibility_score,
                    credibility_metadata=src.credibility_metadata,
                    is_mock=src.is_mock,
                    status=src.status,
                    documents=[
                        SourceDocumentSummary(
                            id=doc.id,
                            research_task_id=doc.research_task_id,
                            raw_content_hash=doc.raw_content_hash,
                            cleaned_excerpt=doc.cleaned_text[:500],
                            word_count=doc.word_count,
                            content_format=doc.content_format,
                            is_mock=doc.is_mock,
                            is_duplicate=doc.is_duplicate,
                            duplicate_of_document_id=doc.duplicate_of_document_id,
                            retrieved_at=doc.retrieved_at,
                        )
                        for doc in src.documents
                    ],
                )
                for src in items
            ],
            attempts=[
                AcquisitionAttemptResponse(
                    id=att.id,
                    research_task_id=att.research_task_id,
                    adapter_name=att.adapter_name,
                    query=att.query,
                    strategy=att.strategy,
                    status=att.status,
                    results_fetched=att.results_fetched,
                    sources_saved=att.sources_saved,
                    duplicates_skipped=att.duplicates_skipped,
                    error_message=att.error_message,
                    created_at=att.created_at,
                )
                for att in attempts
            ],
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

