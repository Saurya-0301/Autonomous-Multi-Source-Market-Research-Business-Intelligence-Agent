"""Modular SourceAdapter implementations: Tavily, Web Extractor, Company/Report, and Mock."""

from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from typing import Protocol
from urllib.parse import urlparse

import httpx
from tavily import TavilyClient

from app.core.logging import get_logger
from app.core.security import validate_external_url
from app.intelligence.signal_acquisition.schemas import ExtractedContent, RawSourceRecord

logger = get_logger(__name__)


class SourceAdapter(Protocol):
    """Common interface for all pluggable signal acquisition adapters."""

    name: str

    async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]: ...

    async def fetch(self, source_url: str) -> str: ...

    async def extract(self, content: str) -> ExtractedContent: ...


class _HTMLContentParser(HTMLParser):
    """Lightweight stdlib HTML extractor separating visible text from scripts/styles."""

    _SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "template"})

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.lower()
        if lowered in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if lowered == "title":
            self._in_title = True
        elif lowered == "meta":
            attr_map = {k.lower(): (v or "").strip() for k, v in attrs}
            key = (attr_map.get("name") or attr_map.get("property") or "").lower()
            value = attr_map.get("content", "")
            if key and value:
                self.meta[key] = value

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if lowered in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif lowered == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        stripped = data.strip()
        if not stripped:
            return
        if self._in_title:
            self.title_parts.append(stripped)
        else:
            self.text_parts.append(stripped)


def extract_html_content(raw_html: str) -> ExtractedContent:
    """Parse HTML into cleaned visible text and extracted metadata."""
    parser = _HTMLContentParser()
    parser.feed(raw_html)
    parser.close()

    title = " ".join(parser.title_parts).strip() or parser.meta.get("og:title")
    author = parser.meta.get("author") or parser.meta.get("article:author")
    publisher = parser.meta.get("og:site_name") or parser.meta.get("publisher")
    raw_date = (
        parser.meta.get("article:published_time")
        or parser.meta.get("publish_date")
        or parser.meta.get("date")
    )
    cleaned_text = re.sub(r"\s+", " ", " ".join(parser.text_parts)).strip()
    return ExtractedContent(
        title=title[:500] if title else None,
        author=author[:255] if author else None,
        publisher=publisher[:255] if publisher else None,
        published_at=_parse_iso_datetime(raw_date),
        raw_content=raw_html,
        cleaned_text=cleaned_text,
        content_format="html",
    )


def infer_source_type(url: str, title: str = "", hint: str | None = None) -> str:
    """Classify a source into standard MarketMind source categories."""
    if hint:
        return hint
    parsed = urlparse(url.lower())
    domain = parsed.netloc
    path = parsed.path
    combined = f"{domain} {path} {title.lower()}"

    if domain.endswith(".gov") or domain.endswith(".gov.in") or ".gov." in domain:
        return "government_publication"
    if any(k in combined for k in ("investor", "annual-report", "10-k", "earnings", "sec.gov")):
        return "investor_report"
    if any(k in combined for k in ("press-release", "newsroom", "prnewswire", "businesswire")):
        return "press_release"
    if any(k in combined for k in ("arxiv", "ieee", "sciencedirect", "springer", "researchgate", "paper")):
        return "research_paper"
    if any(k in combined for k in ("statista", "worldbank", "data.gov", "census", "imf.org", "oecd.org")):
        return "statistical_database"
    if any(k in combined for k in ("mckinsey", "bcg", "gartner", "idc", "forrester", "deloitte", "pwc", "report")):
        return "industry_report"
    if any(k in combined for k in ("regulation", "ministry", "policy", "rbi.org", "sebi", "europa.eu")):
        return "regulatory_announcement"
    if any(k in combined for k in ("reuters", "bloomberg", "ft.com", "wsj", "techcrunch", "economictimes", "news")):
        return "news_website"
    return "company_website" if any(k in combined for k in ("/about", "/products", "/solutions")) else "market_research_website"


def _parse_iso_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class WebPageSourceAdapter:
    """Fetches and extracts public HTML pages with SSRF validation and timeouts."""

    name = "web_page_extractor"

    def __init__(self, *, timeout_seconds: float = 15.0, default_source_type: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.default_source_type = default_source_type

    async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
        # Direct URL fetcher does not perform keyword search by itself.
        return []

    async def fetch(self, source_url: str) -> str:
        safe_url = validate_external_url(source_url)
        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "MarketMindAI/0.3 (+evidence-first-research)"},
        ) as client:
            response = await client.get(safe_url)
            response.raise_for_status()
            return response.text

    async def extract(self, content: str) -> ExtractedContent:
        return extract_html_content(content)

    async def fetch_record(self, source_url: str) -> RawSourceRecord:
        raw_html = await self.fetch(source_url)
        extracted = await self.extract(raw_html)
        domain = urlparse(source_url).netloc
        return RawSourceRecord(
            url=source_url,
            title=extracted.title or domain or source_url,
            source_type=infer_source_type(source_url, extracted.title or "", self.default_source_type),
            publisher=extracted.publisher or domain or None,
            author=extracted.author,
            published_at=extracted.published_at,
            raw_content=extracted.raw_content,
            content_format="html",
            adapter_name=self.name,
            is_mock=False,
        )


class CompanyWebsiteAdapter(WebPageSourceAdapter):
    """Specialized adapter for company product/investor pages."""

    name = "company_website"

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        super().__init__(timeout_seconds=timeout_seconds, default_source_type="company_website")


class PublicReportAdapter(WebPageSourceAdapter):
    """Specialized adapter for public industry reports and regulatory announcements."""

    name = "public_report"

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        super().__init__(timeout_seconds=timeout_seconds, default_source_type="industry_report")


class TavilySourceAdapter:
    """Tavily Search API adapter emitting structured RawSourceRecord items."""

    name = "tavily_search"

    def __init__(self, api_key: str, *, web_adapter: WebPageSourceAdapter | None = None) -> None:
        self.client = TavilyClient(api_key=api_key)
        self.web_adapter = web_adapter or WebPageSourceAdapter()

    async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
        response = self.client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_raw_content=False,
        )
        raw_results = response.get("results", [])
        if not isinstance(raw_results, list):
            raise ValueError("Tavily returned an invalid results payload")

        records: list[RawSourceRecord] = []
        for item in raw_results:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url", "")).strip()
            title = str(item.get("title", "")).strip()
            content = str(item.get("content", "")).strip()
            if not url or not title or not content:
                continue
            domain = urlparse(url).netloc
            records.append(
                RawSourceRecord(
                    url=url,
                    title=title[:500],
                    source_type=infer_source_type(url, title),
                    publisher=domain or None,
                    published_at=_parse_iso_datetime(item.get("published_date")),
                    raw_content=content,
                    content_format="text",
                    adapter_name=self.name,
                    is_mock=False,
                    metadata={"tavily_score": item.get("score")},
                )
            )
        return records

    async def fetch(self, source_url: str) -> str:
        return await self.web_adapter.fetch(source_url)

    async def extract(self, content: str) -> ExtractedContent:
        return await self.web_adapter.extract(content)


class MockSourceAdapter:
    """Deterministic, clearly labeled mock adapter for offline development and testing."""

    name = "mock_source"

    async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
        slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")[:48] or "market-research"
        templates = [
            (
                f"https://mock-industry.marketmind.local/{slug}/industry-report",
                f"[MOCK] Industry Outlook & Market Sizing Report: {query[:90]}",
                "industry_report",
                "Mock Market Analytics Consortium",
                (
                    f"[MOCK DATA] Comprehensive market sizing analysis for '{query}'. "
                    "Estimated segment revenue expanded by 24.5% in 2025 with projected CAGR of 19.2% through 2028, "
                    "driven by enterprise adoption and capital investment."
                ),
            ),
            (
                f"https://mock-policy.gov.marketmind.local/{slug}/regulatory-brief",
                f"[MOCK] Regulatory & Policy Framework Brief: {query[:90]}",
                "government_publication",
                "Mock Regulatory Authority",
                (
                    f"[MOCK DATA] Policy briefing covering '{query}'. "
                    "Updated compliance standards and targeted incentives took effect in FY 2025-26, "
                    "reducing entry friction for qualified participants by 15%."
                ),
            ),
            (
                f"https://mock-competitors.marketmind.local/{slug}/competitive-benchmark",
                f"[MOCK] Competitive Positioning & Share Benchmark: {query[:90]}",
                "investor_report",
                "Mock Equity Research Desk",
                (
                    f"[MOCK DATA] Competitive benchmark for '{query}'. "
                    "Top three incumbents hold 58% combined market share while emerging entrants capture niche segments "
                    "through specialized workflows and lower total cost of ownership."
                ),
            ),
        ]

        records: list[RawSourceRecord] = []
        for url, title, source_type, publisher, content in templates[:max_results]:
            records.append(
                RawSourceRecord(
                    url=url,
                    title=title,
                    source_type=source_type,
                    publisher=publisher,
                    published_at=datetime(2026, 2, 15, tzinfo=timezone.utc),
                    raw_content=content,
                    content_format="text",
                    adapter_name=self.name,
                    is_mock=True,
                    metadata={"mock_notice": "Synthetic source generated because live API keys are unavailable or mock_mode=True."},
                )
            )
        return records

    async def fetch(self, source_url: str) -> str:
        return f"<html><head><title>[MOCK] {source_url}</title></head><body><p>[MOCK DATA] Content for {source_url}</p></body></html>"

    async def extract(self, content: str) -> ExtractedContent:
        return extract_html_content(content)

