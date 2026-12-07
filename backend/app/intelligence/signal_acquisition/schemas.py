"""Typed contracts for raw acquired sources and extracted documents."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class RawSourceRecord(BaseModel):
    """Normalized intermediate representation emitted by any SourceAdapter."""

    url: str
    title: str
    source_type: str = "web_article"
    publisher: str | None = None
    author: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_content: str
    content_format: str = "text"
    adapter_name: str
    is_mock: bool = False
    metadata: dict[str, object] = Field(default_factory=dict)


class ExtractedContent(BaseModel):
    """Extracted text and metadata from a fetched web page or document."""

    title: str | None = None
    author: str | None = None
    publisher: str | None = None
    published_at: datetime | None = None
    raw_content: str
    cleaned_text: str
    content_format: str = "html"

