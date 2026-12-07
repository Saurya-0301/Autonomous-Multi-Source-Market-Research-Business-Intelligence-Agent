"""Pydantic API contracts for Phase 9 Report Generation & Export."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ReportExportRequest(BaseModel):
    format: Literal["docx", "pdf"] = "docx"


class ReportRecordResponse(BaseModel):
    id: str
    session_id: str
    format: str
    title: str
    section_count: int
    evidence_count: int
    source_count: int
    overall_confidence: float
    is_data_limited: bool
    file_size_bytes: int
    created_at: datetime


class SessionReportsResponse(BaseModel):
    session_id: str
    total: int
    items: list[ReportRecordResponse]

