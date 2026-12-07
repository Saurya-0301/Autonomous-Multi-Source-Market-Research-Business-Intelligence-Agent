"""Security utilities: secret masking, SSRF-safe URL validation, and API-key checks."""

import hmac
import ipaddress
from urllib.parse import urlparse

from fastapi import Header, HTTPException, status

from app.core.config import settings


def mask_secret(value: str | None, visible_prefix: int = 4) -> str:
    """Return a masked representation of a secret without exposing sensitive material."""
    if not value:
        return "<unset>"
    if len(value) <= visible_prefix:
        return "*" * len(value)
    return f"{value[:visible_prefix]}{'*' * min(len(value) - visible_prefix, 12)}"


def validate_external_url(url: str) -> str:
    """Ensure fetched source URLs use public HTTP(S) schemes and non-private hosts."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme or '<empty>'}")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL must include a valid hostname")

    lowered = hostname.lower()
    if lowered in {"localhost", "localhost.localdomain"} or lowered.endswith(".local"):
        raise ValueError("Localhost URLs are not permitted for external source fetching")

    try:
        ip = ipaddress.ip_address(lowered)
    except ValueError:
        return url.strip()

    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
        raise ValueError("Private or reserved IP addresses are not permitted for external source fetching")
    return url.strip()


def verify_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Enforce X-API-Key header authentication when API_AUTH_KEY is configured."""
    expected = settings.api_auth_key
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

