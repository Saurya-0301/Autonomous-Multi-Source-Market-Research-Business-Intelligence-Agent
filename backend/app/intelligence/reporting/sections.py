"""Assembles the 16-section cited intelligence report with explicit epistemic tags."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.intelligence.analytics.market_sizing import ForecastAssessment
from app.models.intelligence import CompetitorModel, InsightModel, MarketMetricModel, TrendModel
from app.models.knowledge import ClaimModel, EntityModel, EvidenceModel, MarketSignalModel
from app.models.research import ResearchSessionModel
from app.models.sources import SourceModel
from app.models.strategic import OpportunityModel, RecommendationModel, RiskModel, ScenarioModel


class ReportTable(BaseModel):
    headers: list[str]
    rows: list[list[str]]


class ReportSection(BaseModel):
    number: int
    heading: str
    paragraphs: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)
    table: ReportTable | None = None


class ReportDocumentBundle(BaseModel):
    title: str
    subtitle: str
    generated_at: str
    session_id: str
    industry: str
    geography: str
    time_horizon: str
    overall_confidence: float
    is_data_limited: bool
    source_count: int
    evidence_count: int
    sections: list[ReportSection]


class ReportAssembler:
    """Builds all 16 required MarketMind AI report sections with source citations and epistemic labels."""

    def assemble(
        self,
        *,
        session: ResearchSessionModel,
        sources: list[SourceModel],
        evidences: list[EvidenceModel],
        claims: list[ClaimModel],
        entities: list[EntityModel],
        signals: list[MarketSignalModel],
        metrics: list[MarketMetricModel],
        trends: list[TrendModel],
        competitors: list[CompetitorModel],
        insights: list[InsightModel],
        opportunities: list[OpportunityModel],
        risks: list[RiskModel],
        recommendations: list[RecommendationModel],
        scenarios: list[ScenarioModel],
        forecast: ForecastAssessment,
    ) -> ReportDocumentBundle:
        spec = session.specification
        industry = (spec.industry if spec else "general_market").replace("_", " ").title()
        geography = spec.geography if spec else "Global"
        horizon = spec.time_horizon if spec else "2027"
        decision = (spec.decision if spec else "strategic_assessment").replace("_", " ")
        research_type = (spec.research_type if spec else "strategic_assessment").replace("_", " ")

        is_data_limited = session.mock_mode or len(sources) < 2 or session.overall_confidence < 0.6
        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        # Assign deterministic citation tags [S1]..[Sn]
        source_ref: dict[str, str] = {src.id: f"[S{idx}]" for idx, src in enumerate(sources, start=1)}
        ev_to_ref: dict[str, str] = {
            ev.id: source_ref.get(ev.source_id, "[S?]") for ev in evidences
        }

        def cite_ids(ev_ids: list[str]) -> str:
            refs = sorted({ev_to_ref[eid] for eid in ev_ids if eid in ev_to_ref})
            return " ".join(refs) if refs else "[No direct source]"

        def claim_tag(claim_kind: str) -> str:
            return {
                "fact": "[FACT]",
                "estimate": "[ESTIMATE]",
                "prediction": "[PREDICTION]",
            }.get(claim_kind, "[ESTIMATE]")

        verified_cnt = sum(1 for c in claims if c.verification_status == "verified")
        conflict_cnt = sum(1 for c in claims if c.verification_status == "conflicting")
        unsupported_cnt = sum(1 for c in claims if c.verification_status == "unsupported")
        mock_cnt = sum(1 for s in sources if s.is_mock)

        # Section 1: Executive Summary
        top_opp_summary = (
            f"Top scored opportunity: '{opportunities[0].title}' ({round(opportunities[0].overall_score * 100)}/100)."
            if opportunities
            else "Strategic opportunity synthesis has not yet been executed."
        )
        top_rec_summary = (
            f"Primary strategic action: {recommendations[0].recommended_strategy}"
            if recommendations
            else "Run Strategic Synthesis to generate actionable recommendations."
        )
        sec1 = ReportSection(
            number=1,
            heading="Executive Summary",
            paragraphs=[
                (
                    f"[AI INTERPRETATION] This intelligence dossier evaluates '{decision}' in the {industry} "
                    f"sector ({geography}, horizon {horizon}) across {len(sources)} acquired sources, "
                    f"{len(evidences)} evidence records, and {len(claims)} extracted quantitative claims."
                ),
                f"[AI INTERPRETATION] {top_opp_summary} {top_rec_summary}",
                (
                    f"[ASSUMPTION] Overall evidence confidence is {round(session.overall_confidence * 100)}% "
                    f"(verified: {verified_cnt}, conflicting: {conflict_cnt}, unsupported: {unsupported_cnt}). "
                    + (
                        "Data-limitation warning: this session contains mock or sparse evidence and must be validated with live primary sources before capital commitment."
                        if is_data_limited
                        else "Findings are grounded in multi-source live evidence."
                    )
                ),
            ],
        )

        # Section 2: Research Question
        sec2 = ReportSection(
            number=2,
            heading="Research Question",
            paragraphs=[
                f"[FACT] Primary Question: {session.query}",
                (
                    f"[AI INTERPRETATION] Classified as '{research_type}' targeting business decision '{decision}' "
                    f"for {industry} in {geography} ({horizon})."
                ),
            ],
            bullets=[
                f"Objective: {obj.replace('_', ' ').title()}"
                for obj in (spec.objectives if spec else [])
            ],
        )

        # Section 3: Market Overview
        sec3 = ReportSection(
            number=3,
            heading="Market Overview",
            paragraphs=[
                (
                    f"[AI INTERPRETATION] Collected {len(signals)} market signal(s) and mapped {len(entities)} "
                    f"Knowledge Graph entities across {industry} ({geography})."
                )
            ],
            bullets=[
                f"[FACT] ({sig.topic} / {sig.sentiment}) {sig.summary}"
                for sig in signals[:6]
            ] or ["[ASSUMPTION] No market signals indexed yet."],
        )

        # Section 4: Market Size and Growth
        metric_rows = [
            [
                m.metric_name,
                m.period,
                f"{m.value} {m.unit}",
                "[ESTIMATE]" if m.is_estimated else "[FACT]",
                m.methodology,
                cite_ids(m.source_evidence_ids),
            ]
            for m in metrics[:12]
        ]
        sec4 = ReportSection(
            number=4,
            heading="Market Size and Growth",
            paragraphs=[
                f"[PREDICTION] Statistical Forecast Status: {forecast.reason}"
                if forecast.forecast_available
                else f"[ASSUMPTION] Statistical Forecast Guardrail: {forecast.reason}"
            ],
            bullets=[
                f"{claim_tag(c.claim_kind)} {c.claim_text} ({c.verification_status}, conf {round(c.confidence_score * 100)}%) {cite_ids([lk.evidence_id for lk in c.evidence_links])}"
                for c in claims[:8]
            ] or ["[ASSUMPTION] No quantitative market size or growth claims extracted yet."],
            table=ReportTable(
                headers=["Metric", "Period", "Value", "Classification", "Methodology", "Citations"],
                rows=metric_rows,
            )
            if metric_rows
            else None,
        )

        # Section 5: Market Trends
        sec5 = ReportSection(
            number=5,
            heading="Market Trends",
            paragraphs=[
                f"[AI INTERPRETATION] Identified {len(trends)} categorized market trend(s) across lifecycle stages."
            ],
            bullets=[
                f"[AI INTERPRETATION] {t.name} ({t.stage.upper()}, {t.mention_frequency} mentions, {t.source_diversity} source(s), strength {round(t.evidence_strength * 100)}%): {t.description} {cite_ids(t.supporting_evidence_ids)}"
                for t in trends
            ] or ["[ASSUMPTION] No trend lifecycle patterns classified yet."],
        )

        # Section 6: Competitive Landscape
        comp_rows = [
            [
                c.name,
                f"{round(c.market_presence_score * 100)}%",
                c.pricing_summary[:80],
                c.funding_summary[:80],
                cite_ids(c.supporting_evidence_ids),
            ]
            for c in competitors
        ]
        sec6 = ReportSection(
            number=6,
            heading="Competitive Landscape",
            paragraphs=[
                f"[AI INTERPRETATION] Profiled {len(competitors)} competitor(s) from Knowledge Graph and evidence records."
            ],
            bullets=[
                f"[AI INTERPRETATION] {c.name}: {c.positioning} Strengths: {'; '.join(c.strengths)}. Weaknesses: {'; '.join(c.weaknesses)}. {cite_ids(c.supporting_evidence_ids)}"
                for c in competitors
            ] or ["[ASSUMPTION] No competitor profiles identified yet."],
            table=ReportTable(
                headers=["Competitor", "Presence", "Pricing", "Funding", "Citations"],
                rows=comp_rows,
            )
            if comp_rows
            else None,
        )

        # Section 7: Customer and Segment Analysis
        segments = sorted({c.scope_definition for c in claims if c.scope_definition}) or ["general_scope"]
        demand_signals = [s for s in signals if s.topic in {"customer_demand", "market_sizing"}]
        sec7 = ReportSection(
            number=7,
            heading="Customer and Segment Analysis",
            paragraphs=[
                f"[AI INTERPRETATION] Detected scope segments in evidence: {', '.join(seg.replace('_', ' ') for seg in segments)}."
            ],
            bullets=[
                f"[FACT] {s.summary}" for s in demand_signals[:5]
            ] or ["[ASSUMPTION] Segment-level customer survey data requires primary buyer discovery."],
        )

        # Section 8: Technology Landscape
        tech_entities = [e for e in entities if e.entity_type == "technology"]
        tech_insights = [i for i in insights if i.category == "technology_shift"]
        sec8 = ReportSection(
            number=8,
            heading="Technology Landscape",
            paragraphs=[
                (
                    f"[FACT] Technology entities extracted from session evidence: "
                    f"{', '.join(t.canonical_name for t in tech_entities) if tech_entities else 'None explicitly detected'}."
                )
            ],
            bullets=[
                f"[AI INTERPRETATION] {ins.title}: {ins.description} {cite_ids(ins.supporting_evidence_ids)}"
                for ins in tech_insights
            ] or ["[ASSUMPTION] Additional technical benchmark research recommended for deep architecture evaluation."],
        )

        # Section 9: Regulatory Environment
        policy_entities = [e for e in entities if e.entity_type == "policy"]
        reg_insights = [i for i in insights if i.category == "regulatory_change"]
        sec9 = ReportSection(
            number=9,
            heading="Regulatory Environment",
            paragraphs=[
                (
                    f"[FACT] Policy/regulatory entities identified for {geography}: "
                    f"{', '.join(p.canonical_name for p in policy_entities) if policy_entities else 'None explicitly detected'}."
                )
            ],
            bullets=[
                f"[AI INTERPRETATION] {ins.title}: {ins.description} {cite_ids(ins.supporting_evidence_ids)}"
                for ins in reg_insights
            ] or ["[ASSUMPTION] Confirm regional licensing and sector compliance with local legal counsel."],
        )

        # Section 10: Opportunities
        opp_rows = [
            [
                o.title[:70],
                f"{round(o.overall_score * 100)}/100",
                f"{round(o.demand_score * 100)}%",
                f"{round(o.growth_score * 100)}%",
                f"{round(o.confidence * 100)}%",
                "Directional" if o.is_data_limited else "Verified",
            ]
            for o in opportunities
        ]
        sec10 = ReportSection(
            number=10,
            heading="Opportunities",
            paragraphs=[
                "[AI INTERPRETATION] Multi-factor opportunity scoring balances demand, growth, competition intensity, entry barriers, regulation, and evidence confidence."
            ],
            bullets=[
                f"[ESTIMATE] {o.title} ({round(o.overall_score * 100)}/100): {o.score_explanation} {cite_ids(o.supporting_evidence_ids)}"
                for o in opportunities
            ] or ["[ASSUMPTION] Run Strategic Decision Synthesis to score market opportunities."],
            table=ReportTable(
                headers=["Opportunity", "Score", "Demand", "Growth", "Confidence", "Status"],
                rows=opp_rows,
            )
            if opp_rows
            else None,
        )

        # Section 11: Risks
        risk_rows = [
            [r.category.title(), r.severity.upper(), r.likelihood.upper(), r.title[:65], r.mitigation[:75]]
            for r in risks
        ]
        sec11 = ReportSection(
            number=11,
            heading="Risks",
            paragraphs=[
                f"[AI INTERPRETATION] Assessed {len(risks)} strategic risk factor(s) across competitive, regulatory, adoption, technology, and financial categories."
            ],
            table=ReportTable(
                headers=["Category", "Severity", "Likelihood", "Risk", "Mitigation"],
                rows=risk_rows,
            )
            if risk_rows
            else None,
            bullets=[] if risk_rows else ["[ASSUMPTION] No risk register synthesized yet."],
        )

        # Section 12: Scenario Analysis
        sec12 = ReportSection(
            number=12,
            heading="Scenario Analysis",
            paragraphs=[
                "[ASSUMPTION] Scenarios illustrate directional trajectories under explicit growth, regulatory, and competitive assumptions."
            ],
            bullets=[
                (
                    f"[PREDICTION] {sc.scenario_type.upper()} — {sc.title} (conf {round(sc.confidence * 100)}%): "
                    f"{sc.narrative} Assumptions: {' | '.join(sc.assumptions)}"
                )
                for sc in scenarios
            ] or ["[ASSUMPTION] Run Strategic Synthesis to generate optimistic, base, and pessimistic scenarios."],
        )

        # Section 13: Strategic Recommendations
        sec13 = ReportSection(
            number=13,
            heading="Strategic Recommendations",
            paragraphs=[
                f"[AI INTERPRETATION] Prioritized strategic actions tailored to '{decision}' over horizon {horizon}."
            ],
            bullets=[
                (
                    f"[AI INTERPRETATION] Priority {rec.priority} ({rec.time_horizon}, conf {round(rec.confidence * 100)}%): "
                    f"{rec.title} — {rec.recommended_strategy} Expected Benefits: {rec.expected_benefits}. "
                    f"Required Resources: {rec.required_resources}. Alternatives: {'; '.join(rec.alternative_strategies)}. "
                    f"{cite_ids(rec.supporting_evidence_ids)}"
                )
                for rec in recommendations
            ] or ["[ASSUMPTION] No recommendations synthesized yet."],
        )

        # Section 14: Confidence and Limitations
        sec14 = ReportSection(
            number=14,
            heading="Confidence and Limitations",
            paragraphs=[
                (
                    f"[FACT] Session Confidence: {round(session.overall_confidence * 100)}% across {len(claims)} claims "
                    f"({verified_cnt} verified, {conflict_cnt} conflicting, {unsupported_cnt} unsupported) and {len(sources)} sources "
                    f"({mock_cnt} mock, {len(sources) - mock_cnt} live)."
                ),
                (
                    "[ASSUMPTION] Limitations: Automated extraction and rule-assisted confidence evaluation cannot replace "
                    "independent financial due diligence or primary legal counsel. Contradictory figures (>15% variance) and "
                    "single-source statistics are explicitly preserved rather than averaged away."
                ),
            ],
            bullets=[
                "[FACT] Epistemic Tags Used: [FACT] = directly sourced observation, [ESTIMATE] = derived or approximate figure, [PREDICTION] = forward projection/CAGR/scenario, [AI INTERPRETATION] = synthesized pattern, [ASSUMPTION] = explicit modeling assumption."
            ],
        )

        # Section 15: Methodology
        sec15 = ReportSection(
            number=15,
            heading="Methodology",
            paragraphs=[
                "[FACT] Generated by MarketMind AI's knowledge-centric autonomous architecture across 11 subsystems: Intent & Decision Engine, Signal Acquisition Adapters, Fault-Tolerant Cleaning & Deduplication Pipeline, Unified Knowledge Layer (Relational + Graph + Semantic Vector Store), Python Quantitative Analytics, Insight Discovery, Multi-Factor Source-Independence Confidence Engine, Bounded Autonomous Feedback Loop, and Strategic Decision Intelligence."
            ],
            bullets=[
                f"[FACT] Autonomous Iterations Completed: {session.current_iteration} / {session.max_iterations} max budget.",
                f"[FACT] Tasks Planned & Tracked: {len(session.tasks)} / {session.max_tasks} max budget.",
                f"[FACT] Execution Mode: {'Mock Mode (Synthetic Sources Labeled)' if session.mock_mode else 'Live API Acquisition'}.",
            ],
        )

        # Section 16: Sources and References
        ref_rows = [
            [
                source_ref[s.id],
                s.title[:80],
                s.source_type,
                f"{round(s.credibility_score * 100)}%",
                "MOCK" if s.is_mock else "LIVE",
                s.canonical_url,
            ]
            for s in sources
        ]
        sec16 = ReportSection(
            number=16,
            heading="Sources and References",
            paragraphs=[
                f"[FACT] Complete citation register of {len(sources)} canonicalized source(s) referenced in this dossier."
            ],
            table=ReportTable(
                headers=["Ref", "Title", "Type", "Credibility", "Mode", "URL"],
                rows=ref_rows,
            )
            if ref_rows
            else None,
            bullets=[] if ref_rows else ["[ASSUMPTION] No sources acquired for this session yet."],
        )

        return ReportDocumentBundle(
            title=f"MarketMind AI — Strategic Intelligence Report: {industry} ({geography})",
            subtitle=f"Decision Scope: {decision.title()} · Horizon: {horizon} · State: {session.state}",
            generated_at=generated_at,
            session_id=session.id,
            industry=industry,
            geography=geography,
            time_horizon=horizon,
            overall_confidence=session.overall_confidence,
            is_data_limited=is_data_limited,
            source_count=len(sources),
            evidence_count=len(evidences),
            sections=[
                sec1, sec2, sec3, sec4, sec5, sec6, sec7, sec8,
                sec9, sec10, sec11, sec12, sec13, sec14, sec15, sec16,
            ],
        )

