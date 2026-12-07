"""Insight Discovery Engine generating evidence-traceable opportunities, risks, and gaps."""

from pydantic import BaseModel, Field

from app.intelligence.analytics.competitor_analyzer import CompetitorProfileData
from app.intelligence.analytics.market_sizing import MarketAnalyticsSummary
from app.intelligence.analytics.trend_analyzer import DiscoveredTrendData
from app.intelligence.confidence_engine.evaluator import ConfidenceEvaluationSummary
from app.models.knowledge import ClaimModel, EntityModel


class DiscoveredInsightData(BaseModel):
    title: str
    description: str
    category: str  # opportunity, market_gap, competitive_threat, regulatory_change, technology_shift, contradiction, strategic_risk
    supporting_evidence: list[str] = Field(default_factory=list)
    impact: str  # high, medium, low
    confidence: float
    time_horizon: str  # short_term, medium_term, long_term
    relevance: str  # high, medium, low


class InsightDiscoveryEngine:
    """Synthesizes non-trivial, evidence-linked market insights from analytics & confidence signals."""

    def discover(
        self,
        *,
        industry: str,
        geography: str,
        claims: list[ClaimModel],
        entities: list[EntityModel],
        trends: list[DiscoveredTrendData],
        competitors: list[CompetitorProfileData],
        analytics: MarketAnalyticsSummary,
        confidence_summary: ConfidenceEvaluationSummary,
    ) -> list[DiscoveredInsightData]:
        insights: list[DiscoveredInsightData] = []
        readable_industry = industry.replace("_", " ")

        # 1. Accelerating trends -> Market Opportunity
        for trend in trends:
            if trend.stage in {"accelerating", "emerging"} and trend.evidence_strength >= 0.7:
                insights.append(
                    DiscoveredInsightData(
                        title=f"{trend.stage.title()} momentum in {trend.name} ({readable_industry})",
                        description=(
                            f"{trend.name} shows {trend.stage} traction across {trend.source_diversity} "
                            f"source(s) in {geography}: {trend.description}"
                        ),
                        category="opportunity",
                        supporting_evidence=trend.supporting_evidence_ids,
                        impact="high" if trend.stage == "accelerating" else "medium",
                        confidence=round(min(0.95, trend.evidence_strength), 2),
                        time_horizon="medium_term",
                        relevance="high",
                    )
                )

        # 2. Conflicting claims -> Contradiction Insight
        conflicting = [c for c in claims if c.verification_status == "conflicting"]
        if conflicting:
            ev_ids = list(
                dict.fromkeys(
                    link.evidence_id for c in conflicting for link in c.evidence_links
                )
            )
            insights.append(
                DiscoveredInsightData(
                    title=f"Conflicting quantitative estimates detected ({len(conflicting)} claims)",
                    description=(
                        f"Comparable metrics ({', '.join(sorted({c.metric_key for c in conflicting}))}) diverge by >15% "
                        "across independent sources; resolve methodological or segment differences before commitment."
                    ),
                    category="contradiction",
                    supporting_evidence=ev_ids[:10],
                    impact="high",
                    confidence=round(confidence_summary.overall_confidence, 2),
                    time_horizon="short_term",
                    relevance="high",
                )
            )

        # 3. Unsupported claims -> Market / Evidence Gap
        unsupported = [c for c in claims if c.verification_status == "unsupported"]
        if unsupported:
            ev_ids = list(
                dict.fromkeys(
                    link.evidence_id for c in unsupported for link in c.evidence_links
                )
            )
            insights.append(
                DiscoveredInsightData(
                    title=f"Unverified single-source statistics ({len(unsupported)} claims)",
                    description=(
                        f"{len(unsupported)} extracted quantitative claim(s) rely on a single independent source. "
                        "Additional independent corroboration is required."
                    ),
                    category="market_gap",
                    supporting_evidence=ev_ids[:10],
                    impact="medium",
                    confidence=round(max(0.25, confidence_summary.overall_confidence), 2),
                    time_horizon="short_term",
                    relevance="high",
                )
            )

        # 4. Policy entities -> Regulatory Change
        policy_entities = [e for e in entities if e.entity_type == "policy"]
        if policy_entities:
            insights.append(
                DiscoveredInsightData(
                    title=f"Active regulatory & policy drivers in {geography}",
                    description=(
                        f"Identified {len(policy_entities)} policy framework(s) "
                        f"({', '.join(p.canonical_name for p in policy_entities[:3])}) shaping {readable_industry} entry barriers and incentives."
                    ),
                    category="regulatory_change",
                    supporting_evidence=trends[0].supporting_evidence_ids if trends else [],
                    impact="high",
                    confidence=round(max(0.4, confidence_summary.overall_confidence), 2),
                    time_horizon="medium_term",
                    relevance="high",
                )
            )

        # 5. Technology entities -> Technology Shift
        tech_entities = [e for e in entities if e.entity_type == "technology"]
        if tech_entities:
            insights.append(
                DiscoveredInsightData(
                    title=f"Technology enablers shaping {readable_industry}",
                    description=(
                        f"Key enabling technologies detected ({', '.join(t.canonical_name for t in tech_entities[:4])}) "
                        "are influencing cost curves and product differentiation."
                    ),
                    category="technology_shift",
                    supporting_evidence=trends[0].supporting_evidence_ids if trends else [],
                    impact="medium",
                    confidence=round(max(0.4, confidence_summary.overall_confidence), 2),
                    time_horizon="medium_term",
                    relevance="medium",
                )
            )

        # 6. Competitive threats
        strong_competitors = [c for c in competitors if c.market_presence_score >= 0.55]
        if strong_competitors:
            ev_ids = list(
                dict.fromkeys(
                    eid for c in strong_competitors for eid in c.supporting_evidence_ids
                )
            )
            insights.append(
                DiscoveredInsightData(
                    title=f"Incumbent competitive concentration ({len(strong_competitors)} established players)",
                    description=(
                        f"Players with strong market presence ({', '.join(c.name for c in strong_competitors[:3])}) "
                        "require differentiated positioning or niche segment entry."
                    ),
                    category="competitive_threat",
                    supporting_evidence=ev_ids[:10],
                    impact="high",
                    confidence=round(max(0.4, confidence_summary.overall_confidence), 2),
                    time_horizon="short_term",
                    relevance="high",
                )
            )

        # 7. Insufficient forecast data risk
        if not analytics.forecast.forecast_available:
            insights.append(
                DiscoveredInsightData(
                    title="Insufficient historical time-series data for statistical forecasting",
                    description=analytics.forecast.reason,
                    category="strategic_risk",
                    supporting_evidence=[],
                    impact="medium",
                    confidence=0.85,
                    time_horizon="short_term",
                    relevance="medium",
                )
            )

        return insights

