"""Contracts for evidence verification results."""

from datetime import datetime

from pydantic import BaseModel


class AuditClaimResponse(BaseModel):
    id: str
    text: str
    metric_key: str
    numeric_value: float | None
    unit: str | None
    period: str | None
    definition: str | None
    verification_status: str
    quality_score: float
    source_url: str


class AuditFindingResponse(BaseModel):
    category: str
    severity: str
    explanation: str
    claim_ids: list[str]


class AuditRunResponse(BaseModel):
    id: str
    status: str
    summary: dict[str, object]
    created_at: datetime
    claims: list[AuditClaimResponse]
    findings: list[AuditFindingResponse]
