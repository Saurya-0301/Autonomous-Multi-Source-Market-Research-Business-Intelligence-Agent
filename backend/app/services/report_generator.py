"""Evidence-backed DOCX report generation for Member 3's BI feature."""

from io import BytesIO

from docx import Document
from docx.shared import Pt
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AgentEvent, AuditRun, ResearchSession, ResearchTask, ReportArtifact


def generate_report(database_session: Session, session_id: str) -> tuple[ReportArtifact, bytes]:
    """Build a transparent report from the currently persisted session state."""
    research_session = database_session.scalar(
        select(ResearchSession)
        .where(ResearchSession.id == session_id)
        .options(
            selectinload(ResearchSession.tasks).selectinload(ResearchTask.evidence_items),
            selectinload(ResearchSession.audit_runs).selectinload(AuditRun.claims),
            selectinload(ResearchSession.audit_runs).selectinload(AuditRun.findings),
        )
    )
    if research_session is None:
        raise LookupError(session_id)

    evidence_items = [evidence for task in research_session.tasks for evidence in task.evidence_items]
    latest_audit = max(research_session.audit_runs, key=lambda item: item.created_at, default=None)
    title = "Business Intelligence Report — Indian EV Market"
    artifact = ReportArtifact(
        research_session_id=research_session.id,
        title=title,
        evidence_count=len(evidence_items),
        audit_status=latest_audit.status if latest_audit else None,
    )
    database_session.add(artifact)
    database_session.add(
        AgentEvent(
            research_session_id=research_session.id,
            actor="report_generator",
            event_type="report_generated",
            message=f"Generated an evidence-backed DOCX report from {len(evidence_items)} saved sources.",
            event_payload={"evidence_count": len(evidence_items), "audit_status": artifact.audit_status},
        )
    )
    database_session.commit()
    database_session.refresh(artifact)
    return artifact, _build_docx(research_session, evidence_items, latest_audit)


def _build_docx(research_session: ResearchSession, evidence_items: list, audit_run: AuditRun | None) -> bytes:
    document = Document()
    normal_style = document.styles["Normal"]
    normal_style.font.name = "Aptos"
    normal_style.font.size = Pt(10)

    document.add_heading("Evidence-Backed Market Intelligence Report", 0)
    document.add_paragraph("Scope: Indian EV market", style="Subtitle")
    document.add_heading("Research question", level=1)
    document.add_paragraph(research_session.query)

    document.add_heading("Executive summary", level=1)
    if evidence_items:
        document.add_paragraph(
            f"This report is based on {len(evidence_items)} persisted source records across "
            f"{len(research_session.tasks)} planned research tasks. Conclusions should be read with "
            "the verification notes and source citations below."
        )
    else:
        document.add_paragraph(
            "No source evidence has been collected yet. This document is a session record, not a completed market analysis."
        )

    document.add_heading("Verification summary", level=1)
    if audit_run is None:
        document.add_paragraph("Evidence has not yet been audited. Run the Auditor before relying on any numeric statistic.")
    else:
        summary = audit_run.summary
        document.add_paragraph(
            f"Audit status: {audit_run.status}. Extracted claims: {summary.get('claims_extracted', 0)}; "
            f"verified: {summary.get('verified_claims', 0)}; conflicts: {summary.get('conflicting_claims', 0)}; "
            f"unsupported: {summary.get('unsupported_claims', 0)}."
        )
        for finding in audit_run.findings:
            document.add_paragraph(f"[{finding.severity.upper()}] {finding.explanation}", style="List Bullet")

    document.add_heading("Research coverage", level=1)
    for task in sorted(research_session.tasks, key=lambda item: item.priority):
        document.add_paragraph(
            f"Priority {task.priority}: {task.title} — {task.status}; {len(task.evidence_items)} saved sources.",
            style="List Bullet",
        )

    document.add_heading("Evidence register and citations", level=1)
    if not evidence_items:
        document.add_paragraph("No citations are available until the Researcher saves source evidence.")
    for index, evidence in enumerate(evidence_items, start=1):
        document.add_heading(f"[{index}] {evidence.source_title}", level=2)
        document.add_paragraph(f"Source URL: {evidence.source_url}")
        if evidence.publisher:
            document.add_paragraph(f"Publisher: {evidence.publisher}")
        document.add_paragraph(evidence.excerpt)

    document.add_paragraph(
        "Method note: the system records source URLs and runs a rule-assisted audit. It does not claim to reproduce PLAN-AND-ACT or LongHorizon-Harness results."
    )
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()
