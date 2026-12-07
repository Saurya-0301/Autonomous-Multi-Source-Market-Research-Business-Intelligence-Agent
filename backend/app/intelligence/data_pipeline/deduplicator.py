"""Content-hash and canonical-URL deduplication utilities."""

import hashlib
import re

from pydantic import BaseModel


def compute_content_hash(cleaned_text: str) -> str:
    """Hash normalized alphanumeric text to catch syndicated/reposted duplicates across URLs."""
    normalized = re.sub(r"\s+", " ", cleaned_text.lower()).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class DeduplicationResult(BaseModel):
    """Describes whether an acquired document is unique or duplicates existing content."""

    is_url_duplicate: bool = False
    is_content_duplicate: bool = False
    duplicate_of_document_id: str | None = None

