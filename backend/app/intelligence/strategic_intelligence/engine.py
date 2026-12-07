"""Strategic Decision Intelligence Engine: Opportunity Scoring, Risk Assessment, Scenarios & Recommendations."""

from pydantic import BaseModel, Field

from app.models.intelligence import CompetitorModel, InsightModel, MarketMetricModel, TrendModel
from app.models.knowledge import ClaimModel, EvidenceModel


class OpportunityData(BaseModel):
    title: str
    description: str
    overall_score: float
    demand_score: float
    growth_score: float
    competition_intensity: float
    entry_barrier_score: float
    regulatory_score: float
    technology_readiness: float
    profitability_potential: float
    confidence: float
    is_data_limited: bool
    score_explanation: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)


class RiskData(BaseModel):
    title: str
    category: str  # market, competitive, regulatory, technology, financial, operational, adoption
    severity: str  # high, medium, low
    likelihood: str  # high, medium, low
    description: str
    mitigation: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)


class RecommendationData(BaseModel):
    priority: int
    title: str
    recommended_strategy: str
    rationale: str
    expected_benefits: str
    risks: str
    required_resources: str
    time_horizon: str
    alternative_strategies: list[str]
    confidence: float
    supporting_evidence_ids: list[str] = Field(default_factory=list)


class ScenarioData(BaseModel):
    scenario_type: str  # optimistic, base, pessimistic
    title: str
    narrative: str
    assumptions: list[str]
    projected_metrics: dict[str, object]
    confidence: float


class StrategicSynthesisResult(BaseModel):
    opportunities: list[OpportunityData]
    risks: list[RiskData]
    recommendations: list[RecommendationData]
    scenarios: list[ScenarioData]


class StrategicDecisionEngine:
    """Synthesizes evidence-backed opportunities, risks, scenarios, and recommendations."""

    def synthesize(
        self,
        *,
        industry: str,
        geography: str,
        time_horizon: str,
        decision: str,
        overall_confidence: float,
        mock_mode: bool,
        evidences: list[EvidenceModel],
        claims: list[ClaimModel],
        metrics: list[MarketMetricModel],
        trends: list[TrendModel],
        competitors: list[CompetitorModel],
        insights: list[InsightModel],
    ) -> StrategicSynthesisResult:
        readable_industry = industry.replace("_", " ")
        is_data_limited = mock_mode or len(evidences) < 4 or overall_confidence < 0.60
        all_ev_ids = [e.id for e in evidences[:8]]

        opportunities = self._score_opportunities(
            readable_industry=readable_industry,
            geography=geography,
            time_horizon=time_horizon,
            overall_confidence=overall_confidence,
            is_data_limited=is_data_limited,
            metrics=metrics,
            trends=trends,
            competitors=competitors,
            all_ev_ids=all_ev_ids,
        )
        risks = self._assess_risks(
            readable_industry=readable_industry,
            geography=geography,
            claims=claims,
            competitors=competitors,
            insights=insights,
            all_ev_ids=all_ev_ids,
        )
        scenarios = self._build_scenarios(
            readable_industry=readable_industry,
            geography=geography,
            time_horizon=time_horizon,
            overall_confidence=overall_confidence,
            is_data_limited=is_data_limited,
            metrics=metrics,
        )
        recommendations = self._build_recommendations(
            readable_industry=readable_industry,
            geography=geography,
            time_horizon=time_horizon,
            decision=decision,
            overall_confidence=overall_confidence,
            is_data_limited=is_data_limited,
            opportunities=opportunities,
            risks=risks,
            all_ev_ids=all_ev_ids,
        )

        return StrategicSynthesisResult(
            opportunities=opportunities,
            risks=risks,
            recommendations=recommendations,
            scenarios=scenarios,
        )

    def _score_opportunities(
        self,
        *,
        readable_industry: str,
        geography: str,
        time_horizon: str,
        overall_confidence: float,
        is_data_limited: bool,
        metrics: list[MarketMetricModel],
        trends: list[TrendModel],
        competitors: list[CompetitorModel],
        all_ev_ids: list[str],
    ) -> list[OpportunityData]:
        growth_vals = [m.value for m in metrics if m.metric_name in {"CAGR", "growth_rate"}]
        avg_growth = sum(growth_vals) / len(growth_vals) if growth_vals else 15.0
        growth_score = round(min(0.92, max(0.35, avg_growth / 35.0)), 2)

        accel_trends = [t for t in trends if t.stage in {"accelerating", "emerging"}]
        demand_score = round(min(0.90, 0.50 + 0.08 * len(accel_trends)), 2)

        comp_count = len(competitors)
        competition_intensity = round(min(0.88, 0.35 + 0.12 * comp_count), 2)
        entry_barrier = round(min(0.85, 0.40 + 0.08 * comp_count), 2)
        regulatory_score = 0.72
        tech_readiness = 0.76
        profitability = round(max(0.40, 0.75 - (competition_intensity * 0.25)), 2)

        # Positive drivers minus friction drivers
        attractiveness = (
            (demand_score * 0.22)
            + (growth_score * 0.22)
            + ((1.0 - competition_intensity) * 0.14)
            + ((1.0 - entry_barrier) * 0.12)
            + (regulatory_score * 0.10)
            + (tech_readiness * 0.10)
            + (profitability * 0.10)
        )
        overall_score = round(max(0.15, min(0.95, attractiveness)), 2)

        limitation_note = (
            " [Directional Score Only: Data is limited or includes mock sources; collect live independent sources before capital commitment.]"
            if is_data_limited
            else " [Grounded in multi-source evidence.]"
        )

        opportunities: list[OpportunityData] = [
            OpportunityData(
                title=f"Specialized segment entry in {readable_industry} ({geography}, {time_horizon})",
                description=(
                    f"Target high-growth workflow or underserved customer tier in {readable_industry} "
                    f"where demand momentum ({round(demand_score * 100)}%) and growth ({round(growth_score * 100)}%) "
                    f"outpace incumbent inertia."
                ),
                overall_score=overall_score,
                demand_score=demand_score,
                growth_score=growth_score,
                competition_intensity=competition_intensity,
                entry_barrier_score=entry_barrier,
                regulatory_score=regulatory_score,
                technology_readiness=tech_readiness,
                profitability_potential=profitability,
                confidence=round(max(0.25, overall_confidence), 2),
                is_data_limited=is_data_limited,
                score_explanation=(
                    f"Weighted from demand ({demand_score}), growth ({growth_score}), competition intensity "
                    f"({competition_intensity}), entry barriers ({entry_barrier}), regulatory ({regulatory_score}), "
                    f"and technology readiness ({tech_readiness}).{limitation_note}"
                ),
                supporting_evidence_ids=all_ev_ids[:5],
            )
        ]

        if accel_trends:
            top_trend = accel_trends[0]
            sub_score = round(max(0.20, min(0.92, overall_score + 0.04)), 2)
            opportunities.append(
                OpportunityData(
                    title=f"Compliance & capability wedge around {top_trend.name}",
                    description=top_trend.description,
                    overall_score=sub_score,
                    demand_score=min(0.92, demand_score + 0.05),
                    growth_score=growth_score,
                    competition_intensity=max(0.25, competition_intensity - 0.10),
                    entry_barrier_score=entry_barrier,
                    regulatory_score=regulatory_score,
                    technology_readiness=tech_readiness,
                    profitability_potential=profitability,
                    confidence=round(max(0.25, min(overall_confidence, top_trend.evidence_strength)), 2),
                    is_data_limited=is_data_limited,
                    score_explanation=f"Derived from {top_trend.stage} signal strength ({top_trend.evidence_strength}).{limitation_note}",
                    supporting_evidence_ids=top_trend.supporting_evidence_ids or all_ev_ids[:4],
                )
            )

        return opportunities

    def _assess_risks(
        self,
        *,
        readable_industry: str,
        geography: str,
        claims: list[ClaimModel],
        competitors: list[CompetitorModel],
        insights: list[InsightModel],
        all_ev_ids: list[str],
    ) -> list[RiskData]:
        comp_names = ", ".join(c.name for c in competitors[:3]) or "incumbent leaders"
        conflicting = [c for c in claims if c.verification_status == "conflicting"]

        risks = [
            RiskData(
                title=f"Competitive retaliation from established {readable_industry} incumbents",
                category="competitive",
                severity="high" if len(competitors) >= 2 else "medium",
                likelihood="high",
                description=(
                    f"Established participants ({comp_names}) control distribution and brand trust in {geography}, "
                    "creating customer acquisition pressure for new entrants."
                ),
                mitigation="Enter via an underserved vertical or interoperability wedge rather than head-on platform competition.",
                supporting_evidence_ids=all_ev_ids[:4],
            ),
            RiskData(
                title=f"Regulatory & policy compliance shifts in {geography}",
                category="regulatory",
                severity="medium",
                likelihood="medium",
                description=(
                    f"Evolving licensing, subsidy eligibility, or sector compliance rules in {geography} "
                    "can alter unit economics and launch timelines."
                ),
                mitigation="Design modular compliance architecture and qualify for regional incentive frameworks early.",
                supporting_evidence_ids=all_ev_ids[:4],
            ),
            RiskData(
                title="Customer adoption & switching-cost friction",
                category="adoption",
                severity="medium",
                likelihood="medium",
                description=(
                    f"Target buyers in {readable_industry} face integration, capital, or workflow switching costs "
                    "that can lengthen sales cycles."
                ),
                mitigation="Offer low-friction pilot deployments with measurable ROI milestones within 60–90 days.",
                supporting_evidence_ids=all_ev_ids[:3],
            ),
            RiskData(
                title="Technology & supply-chain execution risk",
                category="technology",
                severity="medium",
                likelihood="medium",
                description="Rapid technology standard transitions or vendor dependencies may compress product lifecycles.",
                mitigation="Maintain vendor-agnostic interfaces and milestone-gated R&D capital allocation.",
                supporting_evidence_ids=all_ev_ids[:3],
            ),
            RiskData(
                title="Working capital & unit-economics compression",
                category="financial",
                severity="high" if conflicting else "medium",
                likelihood="medium",
                description=(
                    "Upfront customer acquisition costs and pricing pressure can delay breakeven if market sizing assumptions prove optimistic."
                ),
                mitigation="Gate expansion capital on verified gross-margin retention and payback periods under 18 months.",
                supporting_evidence_ids=all_ev_ids[:3],
            ),
        ]
        return risks

    def _build_scenarios(
        self,
        *,
        readable_industry: str,
        geography: str,
        time_horizon: str,
        overall_confidence: float,
        is_data_limited: bool,
        metrics: list[MarketMetricModel],
    ) -> list[ScenarioData]:
        growth_vals = [m.value for m in metrics if m.metric_name in {"CAGR", "growth_rate"}]
        base_growth = round(sum(growth_vals) / len(growth_vals), 1) if growth_vals else 18.0
        tam_metric = next((m for m in metrics if m.metric_name == "TAM"), None)
        base_tam = tam_metric.value if tam_metric else None
        tam_unit = tam_metric.unit if tam_metric else "billion USD"

        caveat = "Directional assumption (limited/mock data)" if is_data_limited else "Sourced baseline"

        return [
            ScenarioData(
                scenario_type="optimistic",
                title=f"Optimistic Expansion Scenario ({time_horizon})",
                narrative=(
                    f"Favorable policy incentives, rapid buyer adoption, and easing cost curves accelerate "
                    f"{readable_industry} expansion in {geography} above baseline projections."
                ),
                assumptions=[
                    f"Annual market growth averages ~{round(base_growth * 1.25, 1)}% ({caveat}).",
                    "Regulatory approvals and incentives remain supportive with minimal compliance delays.",
                    "New entrants capture niche share without severe price wars.",
                ],
                projected_metrics={
                    "assumed_cagr_pct": round(base_growth * 1.25, 1),
                    "projected_tam": round(base_tam * 1.20, 2) if base_tam is not None else "unavailable",
                    "unit": tam_unit,
                },
                confidence=round(max(0.20, overall_confidence * 0.85), 2),
            ),
            ScenarioData(
                scenario_type="base",
                title=f"Base Case Trajectory ({time_horizon})",
                narrative=(
                    f"{readable_industry} in {geography} grows in line with observed industry signals "
                    "while incumbents and challengers split segment growth."
                ),
                assumptions=[
                    f"Annual market growth tracks baseline ~{base_growth}% ({caveat}).",
                    "Current regulatory frameworks and competitive intensity persist.",
                    "Customer adoption follows standard enterprise/consumer qualification cycles.",
                ],
                projected_metrics={
                    "assumed_cagr_pct": base_growth,
                    "projected_tam": base_tam if base_tam is not None else "unavailable",
                    "unit": tam_unit,
                },
                confidence=round(max(0.25, overall_confidence), 2),
            ),
            ScenarioData(
                scenario_type="pessimistic",
                title=f"Downside / Headwind Scenario ({time_horizon})",
                narrative=(
                    f"Macroeconomic tightening, regulatory friction, or aggressive incumbent price compression slows "
                    f"{readable_industry} adoption in {geography}."
                ),
                assumptions=[
                    f"Annual market growth decelerates to ~{round(base_growth * 0.60, 1)}% ({caveat}).",
                    "Customer acquisition costs rise 25–40% due to incumbent bundling.",
                    "Regulatory or infrastructure bottlenecks delay commercialization by 6–12 months.",
                ],
                projected_metrics={
                    "assumed_cagr_pct": round(base_growth * 0.60, 1),
                    "projected_tam": round(base_tam * 0.75, 2) if base_tam is not None else "unavailable",
                    "unit": tam_unit,
                },
                confidence=round(max(0.20, overall_confidence * 0.85), 2),
            ),
        ]

    def _build_recommendations(
        self,
        *,
        readable_industry: str,
        geography: str,
        time_horizon: str,
        decision: str,
        overall_confidence: float,
        is_data_limited: bool,
        opportunities: list[OpportunityData],
        risks: list[RiskData],
        all_ev_ids: list[str],
    ) -> list[RecommendationData]:
        top_opp = opportunities[0]
        top_risk = risks[0]
        conf = round(max(0.25, overall_confidence), 2)

        recs = [
            RecommendationData(
                priority=1,
                title=f"Phased niche-wedge execution for '{decision.replace('_', ' ')}'",
                recommended_strategy=(
                    f"Enter {readable_industry} in {geography} ({time_horizon}) through a focused beachhead segment "
                    f"(opportunity score {round(top_opp.overall_score * 100)}%) rather than broad horizontal rollout."
                ),
                rationale=top_opp.score_explanation,
                expected_benefits="Lower initial capital burn, faster product-market validation, and insulation from direct incumbent retaliation.",
                risks=f"{top_risk.title}: {top_risk.description}",
                required_resources="Dedicated domain product/engineering squad, regional compliance counsel, and 12–18 month runway.",
                time_horizon="short_to_medium_term (0–12 months)",
                alternative_strategies=[
                    "Partner or white-label with an established regional incumbent to share distribution.",
                    "Delay direct entry until conflicting market sizing claims are corroborated with primary buyer interviews.",
                ],
                confidence=conf,
                supporting_evidence_ids=all_ev_ids[:5],
            ),
            RecommendationData(
                priority=2,
                title="Evidence corroboration & regulatory de-risking gate",
                recommended_strategy=(
                    "Establish a pre-scale stage gate requiring independent primary validation of customer unit economics "
                    f"and regulatory compliance in {geography}."
                ),
                rationale=(
                    "Current intelligence includes data limitations or single-source claims that must be verified before scaling."
                    if is_data_limited
                    else "Continuous monitoring of regulatory and competitive signals protects capital allocation."
                ),
                expected_benefits="Prevents premature scaling on unverified TAM assumptions and reduces regulatory surprise.",
                risks="Modest 4–6 week validation overhead before full commercial launch.",
                required_resources="15–20 structured customer discovery interviews and regulatory compliance audit.",
                time_horizon="short_term (0–3 months)",
                alternative_strategies=[
                    "Acquire or license localized market dataset from specialized sector research providers.",
                ],
                confidence=conf,
                supporting_evidence_ids=all_ev_ids[:4],
            ),
        ]
        return recs

