"""Domain-independent Intent & Decision Engine with Gemini support and deterministic fallback."""

import json
import re
from typing import Protocol

from app.core.llm_client import generate_json_text
from app.core.logging import get_logger
from app.intelligence.intent_engine.schemas import (
    DEFAULT_OBJECTIVES,
    ResearchSpecificationData,
    SessionIntakeContext,
)

logger = get_logger(__name__)

_INDUSTRY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("electric_vehicles", ("electric vehicle", "ev ", "ev market", "battery", "charging infrastructure", "e-mobility")),
    ("artificial_intelligence", ("artificial intelligence", "ai ", "generative ai", "llm", "machine learning", "ai agent")),
    ("fintech", ("fintech", "digital payment", "neobank", "upi", "lending", "insurtech", "wealth management")),
    ("healthcare", ("healthcare", "healthtech", "telemedicine", "biotech", "pharma", "medical device", "hospital")),
    ("renewable_energy", ("renewable energy", "solar", "wind power", "green hydrogen", "clean energy", "energy storage")),
    ("saas", ("saas", "b2b software", "cloud software", "subscription software", "enterprise software")),
    ("ecommerce", ("e-commerce", "ecommerce", "quick commerce", "d2c", "online retail", "marketplace")),
    ("telecommunications", ("telecom", "telecommunications", "5g", "broadband", "wireless carrier")),
    ("manufacturing", ("manufacturing", "industrial automation", "robotics", "smart factory", "semiconductor")),
    ("consumer_technology", ("consumer tech", "wearable", "smartphone", "smart home", "consumer electronics")),
)

_GEOGRAPHY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("India", ("india", "indian")),
    ("United States", ("united states", "u.s.", "us market", "america", "north america")),
    ("Europe", ("europe", "european", "eu ", "germany", "france", "uk", "united kingdom")),
    ("Southeast Asia", ("southeast asia", "asean", "singapore", "indonesia", "vietnam")),
    ("Asia-Pacific", ("asia-pacific", "apac", "japan", "south korea", "australia")),
    ("Middle East", ("middle east", "uae", "saudi", "gcc")),
)

_OBJECTIVE_ANALYTICAL_METHOD: dict[str, str] = {
    "market_size": "tam_sam_som_estimation",
    "market_growth": "cagr_and_time_series_analysis",
    "competitive_landscape": "competitor_positioning_benchmark",
    "customer_demand": "adoption_and_segment_demand_analysis",
    "technology_trends": "technology_maturity_and_trend_radar",
    "regulatory_environment": "policy_and_compliance_impact_mapping",
    "opportunities": "opportunity_attractiveness_scoring",
    "risks": "multi_factor_risk_matrix",
}

_OBJECTIVE_SOURCE_TYPES: dict[str, list[str]] = {
    "market_size": ["industry_reports", "statistical_databases", "market_research_websites"],
    "market_growth": ["industry_reports", "investor_reports", "statistical_databases"],
    "competitive_landscape": ["company_websites", "investor_reports", "press_releases"],
    "customer_demand": ["industry_reports", "research_papers", "news_websites"],
    "technology_trends": ["research_papers", "company_websites", "news_websites"],
    "regulatory_environment": ["government_publications", "regulatory_announcements", "news_websites"],
    "opportunities": ["industry_reports", "investor_reports", "market_research_websites"],
    "risks": ["regulatory_announcements", "investor_reports", "news_websites"],
}

_YEAR_PATTERN = re.compile(r"\b(20[2-3]\d(?:\s*[-–to]+\s*20[2-3]\d)?)\b", re.IGNORECASE)


class IntentEngine(Protocol):
    """Contract for converting a business question into a structured research specification."""

    def specify(self, intake: SessionIntakeContext) -> ResearchSpecificationData: ...


class HybridIntentEngine:
    """Uses Groq, Gemini, or OpenAI-compatible LLM when live keys are active, with deterministic fallback."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = "gemini-flash-lite-latest",
        provider: str | None = None,
        base_url: str | None = None,
        mock_mode: bool = True,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.provider = provider
        self.base_url = base_url
        self.mock_mode = mock_mode

    def specify(self, intake: SessionIntakeContext) -> ResearchSpecificationData:
        """Analyze query and overrides into a validated ResearchSpecificationData."""
        if self.api_key and not self.mock_mode:
            try:
                return self._specify_with_llm(intake)
            except Exception as exc:
                logger.warning("LLM intent specification failed (%s); falling back to deterministic classifier", type(exc).__name__)
        return self._specify_deterministically(intake, extraction_mode="deterministic")

    def _specify_with_llm(self, intake: SessionIntakeContext) -> ResearchSpecificationData:
        prompt = f"""
You are the Intent & Decision Engine for MarketMind AI, a domain-independent market intelligence platform.
Analyze the user's market research request and return JSON ONLY (no markdown, no factual claims) matching this schema:
{{
  "research_type": "market_entry_analysis | competitive_landscape | market_sizing | trend_intelligence | regulatory_impact | strategic_assessment",
  "industry": "snake_case_industry_name",
  "geography": "Target geography or Global",
  "time_horizon": "Target year or range e.g. 2027 or 2026-2030",
  "decision": "underlying_business_decision_snake_case",
  "objectives": ["market_size", "market_growth", "competitive_landscape", "customer_demand", "technology_trends", "regulatory_environment", "opportunities", "risks"],
  "target_competitors": ["optional competitor names if mentioned"],
  "analytical_methods": ["appropriate quantitative or qualitative methods"],
  "recommended_source_types": ["industry_reports", "government_publications", "company_websites", "investor_reports", "news_websites"],
  "required_information": ["concrete information items required to make the decision"],
  "reasoning_summary": "1-2 sentence explanation of the business decision and required evidence"
}}

User Query: {intake.query!r}
Explicit Overrides (respect if non-empty):
- industry: {intake.industry!r}
- geography: {intake.geography!r}
- time_horizon: {intake.time_horizon!r}
- objectives: {intake.objectives!r}
- competitors: {intake.competitors!r}
""".strip()

        raw_text, used_provider = generate_json_text(
            prompt,
            api_key=self.api_key or "",
            provider=self.provider,
            model=self.model,
            base_url=self.base_url,
        )
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("LLM intent response must be a JSON object")

        parsed["extraction_mode"] = used_provider
        spec = ResearchSpecificationData.model_validate(parsed)
        return self._apply_explicit_overrides(spec, intake)

    def _specify_deterministically(self, intake: SessionIntakeContext, *, extraction_mode: str) -> ResearchSpecificationData:
        lowered = f" {intake.query.lower()} "

        industry = _normalize_slug(intake.industry) if intake.industry else _infer_industry(lowered)
        geography = intake.geography.strip() if intake.geography else _infer_geography(lowered)
        time_horizon = intake.time_horizon.strip() if intake.time_horizon else _infer_horizon(intake.query)
        research_type, decision = _infer_decision_and_type(lowered)

        objectives = _clean_list(intake.objectives) if intake.objectives else _infer_objectives(lowered, research_type)
        competitors = _clean_list(intake.competitors)

        analytical_methods = list(
            dict.fromkeys(_OBJECTIVE_ANALYTICAL_METHOD.get(obj, "qualitative_evidence_synthesis") for obj in objectives)
        )
        source_types = list(
            dict.fromkeys(
                source
                for obj in objectives
                for source in _OBJECTIVE_SOURCE_TYPES.get(obj, ["industry_reports", "news_websites"])
            )
        )

        readable_industry = industry.replace("_", " ")
        required_information = [
            f"{obj.replace('_', ' ').title()} data for {readable_industry} in {geography} ({time_horizon})"
            for obj in objectives
        ]
        if competitors:
            required_information.append(f"Comparative positioning and offerings for: {', '.join(competitors)}")

        return ResearchSpecificationData(
            research_type=research_type,
            industry=industry,
            geography=geography,
            time_horizon=time_horizon,
            decision=decision,
            objectives=objectives,
            target_competitors=competitors,
            analytical_methods=analytical_methods,
            recommended_source_types=source_types,
            required_information=required_information,
            reasoning_summary=(
                f"Identified decision '{decision.replace('_', ' ')}' for {readable_industry} "
                f"in {geography} ({time_horizon}), requiring multi-source verification across {len(objectives)} objectives."
            ),
            extraction_mode=extraction_mode,
        )

    @staticmethod
    def _apply_explicit_overrides(spec: ResearchSpecificationData, intake: SessionIntakeContext) -> ResearchSpecificationData:
        updates: dict[str, object] = {}
        if intake.industry:
            updates["industry"] = _normalize_slug(intake.industry)
        if intake.geography:
            updates["geography"] = intake.geography.strip()
        if intake.time_horizon:
            updates["time_horizon"] = intake.time_horizon.strip()
        if intake.objectives:
            updates["objectives"] = _clean_list(intake.objectives)
        if intake.competitors:
            updates["target_competitors"] = _clean_list(intake.competitors)
        return spec.model_copy(update=updates) if updates else spec


def _normalize_slug(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")
    return cleaned or "general_market"


def _clean_list(items: list[str]) -> list[str]:
    return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))


def _infer_industry(lowered_query: str) -> str:
    for industry, keywords in _INDUSTRY_KEYWORDS:
        if any(keyword in lowered_query for keyword in keywords):
            return industry
    return "cross_industry"


def _infer_geography(lowered_query: str) -> str:
    for geography, keywords in _GEOGRAPHY_KEYWORDS:
        if any(keyword in lowered_query for keyword in keywords):
            return geography
    return "Global"


def _infer_horizon(query: str) -> str:
    match = _YEAR_PATTERN.search(query)
    if match:
        return re.sub(r"\s+", "", match.group(1))
    return "2026-2028"


def _infer_decision_and_type(lowered_query: str) -> tuple[str, str]:
    if any(token in lowered_query for token in ("enter", "entering", "entry", "startup", "launch in", "expand into")):
        decision = "startup_market_entry" if "startup" in lowered_query else "market_entry_evaluation"
        return "market_entry_analysis", decision
    if any(token in lowered_query for token in ("invest", "investment", "valuation", "acquire", "m&a")):
        return "investment_evaluation", "capital_allocation_decision"
    if any(token in lowered_query for token in ("competitor", "compare", "versus", "vs ", "positioning", "share")):
        return "competitive_landscape", "competitive_positioning"
    if any(token in lowered_query for token in ("regulation", "policy", "compliance", "subsidy", "tariff")):
        return "regulatory_impact", "regulatory_strategy"
    if any(token in lowered_query for token in ("trend", "forecast", "outlook", "future")):
        return "trend_intelligence", "strategic_roadmap_planning"
    return "strategic_assessment", "market_opportunity_evaluation"


def _infer_objectives(lowered_query: str, research_type: str) -> list[str]:
    if research_type == "market_entry_analysis":
        return list(DEFAULT_OBJECTIVES)
    if research_type == "competitive_landscape":
        return ["competitive_landscape", "market_size", "customer_demand", "opportunities", "risks"]
    if research_type == "regulatory_impact":
        return ["regulatory_environment", "market_growth", "competitive_landscape", "opportunities", "risks"]
    if "tam" in lowered_query or "market size" in lowered_query:
        return ["market_size", "market_growth", "customer_demand", "competitive_landscape", "risks"]
    return ["market_size", "market_growth", "competitive_landscape", "technology_trends", "opportunities", "risks"]

