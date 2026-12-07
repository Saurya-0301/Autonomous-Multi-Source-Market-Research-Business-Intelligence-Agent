"""Fault-tolerant Data Intelligence Pipeline (Phase 3: Extract -> Clean -> Normalize -> Deduplicate)."""

from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.intelligence.data_pipeline.cleaner import (
    assess_source_credibility,
    canonicalize_url,
    clean_content,
)
from app.intelligence.data_pipeline.deduplicator import compute_content_hash
from app.intelligence.signal_acquisition.schemas import RawSourceRecord

logger = get_logger(__name__)


class ProcessedSourceItem(BaseModel):
    """Cleaned, normalized source + document ready for Knowledge Layer persistence."""

    canonical_url: str
    raw_url: str
    domain: str
    title: str
    source_type: str
    publisher: str | None
    author: str | None
    published_at: datetime | None
    retrieved_at: datetime
    credibility_score: float
    credibility_metadata: dict[str, object]
    is_mock: bool
    raw_content: str
    cleaned_text: str
    raw_content_hash: str
    content_format: str
    word_count: int
    is_duplicate: bool = False
    duplicate_of_document_id: str | None = None


class PipelineFailure(BaseModel):
    """Captures an isolated per-source processing failure without halting the batch."""

    url: str
    reason: str


class SignalPipelineResult(BaseModel):
    """Summary of a fault-tolerant pipeline run over acquired records."""

    processed: list[ProcessedSourceItem] = Field(default_factory=list)
    skipped_url_duplicates: int = 0
    content_duplicates: int = 0
    failures: list[PipelineFailure] = Field(default_factory=list)


class SignalAcquisitionPipeline:
    """Processes RawSourceRecord batches with URL canonicalization, cleaning, and deduplication."""

    def process_batch(
        self,
        records: list[RawSourceRecord],
        *,
        existing_urls: set[str],
        existing_hashes: dict[str, str],
    ) -> SignalPipelineResult:
        """Clean, normalize, and deduplicate records; isolate per-record failures."""
        result = SignalPipelineResult()

        for record in records:
            try:
                if not record.url.strip() or not record.raw_content.strip():
                    raise ValueError("Source record missing URL or content")

                canonical_url = canonicalize_url(record.url)
                if canonical_url in existing_urls:
                    result.skipped_url_duplicates += 1
                    continue

                cleaned = clean_content(record.raw_content, content_format=record.content_format)
                if len(cleaned) < 20:
                    raise ValueError("Cleaned content is too short (<20 characters)")

                content_hash = compute_content_hash(cleaned)
                duplicate_doc_id = existing_hashes.get(content_hash)
                is_content_dup = duplicate_doc_id is not None
                if is_content_dup:
                    result.content_duplicates += 1

                domain = urlparse(canonical_url).netloc or "unknown"
                credibility_score, credibility_meta = assess_source_credibility(
                    domain=domain,
                    source_type=record.source_type,
                    published_at=record.published_at,
                    is_mock=record.is_mock,
                )

                item = ProcessedSourceItem(
                    canonical_url=canonical_url,
                    raw_url=record.url.strip()[:2048],
                    domain=domain[:255],
                    title=record.title.strip()[:500] or domain,
                    source_type=record.source_type,
                    publisher=(record.publisher or domain)[:255] if (record.publisher or domain) else None,
                    author=record.author[:255] if record.author else None,
                    published_at=record.published_at,
                    retrieved_at=record.retrieved_at,
                    credibility_score=credibility_score,
                    credibility_metadata=credibility_meta,
                    is_mock=record.is_mock,
                    raw_content=record.raw_content[:50_000],
                    cleaned_text=cleaned[:20_000],
                    raw_content_hash=content_hash,
                    content_format=record.content_format,
                    word_count=len(cleaned.split()),
                    is_duplicate=is_content_dup,
                    duplicate_of_document_id=duplicate_doc_id,
                )
                existing_urls.add(canonical_url)
                result.processed.append(item)
            except Exception as exc:
                logger.warning("Isolated source processing failure for %s: %s", record.url, exc)
                result.failures.append(PipelineFailure(url=record.url, reason=str(exc)))

        return result

