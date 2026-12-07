"""Phase 9 Report Export Service generating 16-section cited DOCX & PDF reports."""

import re
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.reports import ReportRecordResponse, SessionReportsResponse
from app.core.exceptions import ResourceNotFoundError
from app.intelligence.analytics.market_sizing import MarketAnalyticsEngine
from app.intelligence.reporting import ReportAssembler, export_docx, export_pdf
from app.models.reports import ReportModel
from app.models.research import ResearchSessionModel, ResearchStateEventModel
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.research_repository import ResearchRepository
from app.repositories.strategic_repository import StrategicRepository


class ReportExportService:
    """Assembles durable session state into cited DOCX or PDF reports and persists report metadata."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.research_repo = ResearchRepository(db)
        self.analytics_repo = AnalyticsRepository(db)
        self.strategic_repo = StrategicRepository(db)
        self.assembler = ReportAssembler()
        self.market_analytics = MarketAnalyticsEngine()

    def export(
        self,
        session_id: str,
        *,
        fmt: Literal["docx", "pdf"] = "docx",
    ) -> tuple[ReportModel, bytes, str, str]:
        session = self._require_session(session_id)
        claims, evidences, sources_map, entities, _, signals = self.analytics_repo.load_session_inputs(
            session.id
        )
        sources = sorted(
            sources_map.values(),
            key=lambda s: (s.credibility_score, s.created_at),
            reverse=True,
        )
        metrics = self.analytics_repo.list_metrics(session.id)
        trends = self.analytics_repo.list_trends(session.id)
        competitors = self.analytics_repo.list_competitors(session.id)
        insights = self.analytics_repo.list_insights(session.id)
        opportunities = self.strategic_repo.list_opportunities(session.id)
        risks = self.strategic_repo.list_risks(session.id)
        recommendations = self.strategic_repo.list_recommendations(session.id)
        scenarios = self.strategic_repo.list_scenarios(session.id)

        spec = session.specification
        forecast = self.market_analytics.analyze(
            claims=claims,
            evidences=evidences,
            geography=spec.geography if spec else "Global",
            time_horizon=spec.time_horizon if spec else "2027",
        ).forecast

        bundle = self.assembler.assemble(
            session=session,
            sources=sources,
            evidences=evidences,
            claims=claims,
            entities=entities,
            signals=signals,
            metrics=metrics,
            trends=trends,
            competitors=competitors,
            insights=insights,
            opportunities=opportunities,
            risks=risks,
            recommendations=recommendations,
            scenarios=scenarios,
            forecast=forecast,
        )

        if fmt == "pdf":
            payload = export_pdf(bundle)
            media_type = "application/pdf"
            ext = "pdf"
        else:
            payload = export_docx(bundle)
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ext = "docx"

        slug = re.sub(r"[^a-z0-9]+", "-", (spec.industry if spec else "market-intelligence").lower()).strip("-")
        filename = f"marketmind-{slug or 'intelligence'}-report.{ext}"

        record = ReportModel(
            session_id=session.id,
            format=fmt,
            title=bundle.title,
            section_count=len(bundle.sections),
            evidence_count=bundle.evidence_count,
            source_count=bundle.source_count,
            overall_confidence=bundle.overall_confidence,
            is_data_limited=bundle.is_data_limited,
            file_size_bytes=len(payload),
        )
        self.db.add(record)
        self.db.add(
            ResearchStateEventModel(
                session_id=session.id,
                from_state=session.state,
                to_state=session.state,
                actor="report_exporter",
                event_type="report_exported",
                message=f"Exported 16-section cited {fmt.upper()} report ({len(payload)} bytes, {bundle.source_count} sources).",
                metadata_json={"format": fmt, "size_bytes": len(payload), "section_count": len(bundle.sections)},
            )
        )
        self.db.commit()
        self.db.refresh(record)
        return record, payload, media_type, filename

    def list_reports(self, session_id: str) -> SessionReportsResponse:
        self._require_session(session_id)
        rows = list(
            self.db.scalars(
                select(ReportModel)
                .where(ReportModel.session_id == session_id)
                .order_by(ReportModel.created_at.desc())
            ).all()
        )
        return SessionReportsResponse(
            session_id=session_id,
            total=len(rows),
            items=[
                ReportRecordResponse(
                    id=r.id,
                    session_id=r.session_id,
                    format=r.format,
                    title=r.title,
                    section_count=r.section_count,
                    evidence_count=r.evidence_count,
                    source_count=r.source_count,
                    overall_confidence=r.overall_confidence,
                    is_data_limited=r.is_data_limited,
                    file_size_bytes=r.file_size_bytes,
                    created_at=r.created_at,
                )
                for r in rows
            ],
        )

    def _require_session(self, session_id: str) -> ResearchSessionModel:
        session = self.research_repo.get_session(session_id)
        if session is None:
            raise ResourceNotFoundError(f"Research session '{session_id}' was not found.")
        return session

