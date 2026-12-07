"""Market Signal Acquisition Layer."""

from app.intelligence.signal_acquisition.adapters import (
    CompanyWebsiteAdapter,
    MockSourceAdapter,
    PublicReportAdapter,
    SourceAdapter,
    TavilySourceAdapter,
    WebPageSourceAdapter,
    extract_html_content,
    infer_source_type,
)
from app.intelligence.signal_acquisition.registry import SourceAdapterRegistry, build_default_registry
from app.intelligence.signal_acquisition.schemas import ExtractedContent, RawSourceRecord

__all__ = [
    "CompanyWebsiteAdapter",
    "ExtractedContent",
    "MockSourceAdapter",
    "PublicReportAdapter",
    "RawSourceRecord",
    "SourceAdapter",
    "SourceAdapterRegistry",
    "TavilySourceAdapter",
    "WebPageSourceAdapter",
    "build_default_registry",
    "extract_html_content",
    "infer_source_type",
]

