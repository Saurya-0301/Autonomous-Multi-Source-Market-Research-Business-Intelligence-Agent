"""Content cleaning, URL normalization, and source credibility metadata extraction."""

from datetime import datetime, timezone
import re
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.intelligence.signal_acquisition.adapters import extract_html_content

_TRACKING_PARAMS = frozenset({"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source", "spm"})


def canonicalize_url(raw_url: str) -> str:
    """Normalize scheme, host casing, trailing slash, and strip tracking query parameters."""
    parsed = urlparse(raw_url.strip())
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]

    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    if path != "/" and path.endswith("/"):
        path = path[:-1]

    filtered_query = [
        (key, val)
        for key, val in parse_qsl(parsed.query, keep_blank_values=False)
        if not key.lower().startswith("utm_") and key.lower() not in _TRACKING_PARAMS
    ]
    query = urlencode(sorted(filtered_query))
    return urlunparse((scheme, netloc, path, "", query, ""))


def clean_content(raw_content: str, *, content_format: str = "text") -> str:
    """Clean raw HTML or plain text into normalized readable prose."""
    text = raw_content
    if content_format == "html" or ("<html" in raw_content.lower() or "<body" in raw_content.lower()):
        text = extract_html_content(raw_content).cleaned_text

    normalized = unicodedata.normalize("NFKC", text)
    normalized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def assess_source_credibility(
    *,
    domain: str,
    source_type: str,
    published_at: datetime | None,
    is_mock: bool,
) -> tuple[float, dict[str, object]]:
    """Compute explainable initial source credibility [0.0, 1.0] and metadata."""
    if is_mock:
        return 0.25, {
            "authority_tier": "mock",
            "domain": domain,
            "has_publish_date": published_at is not None,
            "note": "Synthetic mock source; do not cite as live market evidence.",
        }

    lowered = domain.lower()
    if lowered.endswith(".gov") or lowered.endswith(".gov.in") or ".gov." in lowered:
        authority_tier = "official_government"
        base_score = 0.90
    elif lowered.endswith(".edu") or source_type in {"research_paper", "statistical_database", "regulatory_announcement"}:
        authority_tier = "institutional_research"
        base_score = 0.82
    elif source_type in {"industry_report", "investor_report"}:
        authority_tier = "industry_or_investor_report"
        base_score = 0.76
    elif source_type in {"news_website", "company_website", "press_release"}:
        authority_tier = "primary_or_editorial"
        base_score = 0.65
    else:
        authority_tier = "general_web"
        base_score = 0.55

    recency_bonus = 0.0
    if published_at is not None:
        dt = published_at if published_at.tzinfo else published_at.replace(tzinfo=timezone.utc)
        age_days = (datetime.now(timezone.utc) - dt).days
        recency_bonus = 0.05 if age_days <= 365 else 0.02 if age_days <= 1095 else -0.05

    score = round(max(0.1, min(1.0, base_score + recency_bonus)), 2)
    return score, {
        "authority_tier": authority_tier,
        "domain": domain,
        "has_publish_date": published_at is not None,
    }

