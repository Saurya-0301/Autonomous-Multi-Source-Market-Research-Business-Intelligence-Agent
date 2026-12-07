"""Decision-aligned, domain-independent task generation from a ResearchSpecification."""

import json
from typing import Protocol

from pydantic import BaseModel, Field

from app.core.limits import ResearchBudget
from app.core.llm_client import generate_json_text
from app.core.logging import get_logger
from app.intelligence.intent_engine.schemas import ResearchSpecificationData

logger = get_logger(__name__)

_OBJECTIVE_TASK_META: dict[str, tuple[str, str, str, list[str]]] = {
    "market_size": (
        "market_sizing",
        "Market size & TAM/SAM/SOM estimation",
        "Quantify total addressable, serviceable, and obtainable market size with explicit baseline years.",
        ["industry_reports", "statistical_databases", "market_research_websites"],
    ),
    "market_growth": (
        "growth_forecasting",
        "Historical growth & CAGR trajectory",
        "Gather historical market figures and multi-year CAGR projections to establish growth momentum.",
        ["industry_reports", "investor_reports", "statistical_databases"],
    ),
    "competitive_landscape": (
        "competitor_scan",
        "Competitive landscape & positioning",
        "Map leading incumbents, emerging challengers, pricing tiers, funding, and market share distribution.",
        ["company_websites", "investor_reports", "press_releases"],
    ),
    "customer_demand": (
        "demand_analysis",
        "Customer demand & adoption drivers",
        "Analyze buyer segments, adoption barriers, willingness to pay, and unmet customer needs.",
        ["industry_reports", "research_papers", "news_websites"],
    ),
    "technology_trends": (
        "technology_scan",
        "Technology shifts & capability roadmap",
        "Identify enabling technologies, cost curves, architectural transitions, and innovation bottlenecks.",
        ["research_papers", "company_websites", "news_websites"],
    ),
    "regulatory_environment": (
        "policy_review",
        "Regulatory frameworks & policy incentives",
        "Examine licensing rules, government incentives, compliance requirements, and pending policy changes.",
        ["government_publications", "regulatory_announcements"],
    ),
    "opportunities": (
        "opportunity_scan",
        "Underserved segments & entry opportunities",
        "Identify market gaps, whitespace segments, partnership angles, and high-margin entry wedges.",
        ["industry_reports", "investor_reports", "market_research_websites"],
    ),
    "risks": (
        "risk_assessment",
        "Commercial, operational & execution risks",
        "Surface unit-economics pressure, supply constraints, regulatory uncertainty, and competitive retaliation risks.",
        ["regulatory_announcements", "investor_reports", "news_websites"],
    ),
}


class PlannedTaskData(BaseModel):
    """Structured task blueprint ready for persistence in ResearchTaskModel."""

    objective: str
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=8, max_length=2000)
    task_type: str
    search_queries: list[str] = Field(min_length=1)
    target_source_types: list[str] = Field(min_length=1)
    priority: int = Field(..., ge=1)


class TaskPlanner(Protocol):
    """Contract for generating bounded, prioritized tasks from a ResearchSpecification."""

    def generate_tasks(
        self,
        spec: ResearchSpecificationData,
        budget: ResearchBudget,
    ) -> list[PlannedTaskData]: ...


class DecisionTaskPlanner:
    """Generates objective-aligned, domain-independent research tasks within budget constraints."""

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

    def generate_tasks(
        self,
        spec: ResearchSpecificationData,
        budget: ResearchBudget,
    ) -> list[PlannedTaskData]:
        """Generate prioritized tasks bounded by budget.max_tasks."""
        if self.api_key and not self.mock_mode:
            try:
                tasks = self._generate_with_llm(spec, budget)
                if tasks:
                    return tasks
            except Exception as exc:
                logger.warning("LLM task planning failed (%s); falling back to deterministic planner", type(exc).__name__)
        return self._generate_deterministically(spec, budget)

    def _generate_with_llm(
        self,
        spec: ResearchSpecificationData,
        budget: ResearchBudget,
    ) -> list[PlannedTaskData]:
        max_initial_tasks = min(len(spec.objectives) + len(spec.target_competitors), budget.max_tasks, 8)
        prompt = f"""
You are the Decision Task Planner for MarketMind AI.
Create {max(3, min(max_initial_tasks, 8))} focused, non-overlapping research tasks for this specification:
{spec.model_dump_json()}

Return JSON ONLY as a list of objects:
[
  {{
    "objective": "one objective from spec.objectives",
    "title": "concise task title",
    "description": "what evidence must be collected",
    "task_type": "market_sizing | growth_forecasting | competitor_scan | demand_analysis | technology_scan | policy_review | opportunity_scan | risk_assessment",
    "search_queries": ["specific search query 1", "authoritative search query 2"],
    "target_source_types": ["industry_reports", "government_publications"],
    "priority": 1
  }}
]
Do not invent statistics or factual claims.
""".strip()

        raw_text, _ = generate_json_text(
            prompt,
            api_key=self.api_key or "",
            provider=self.provider,
            model=self.model,
            base_url=self.base_url,
        )
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict) and isinstance(parsed.get("tasks"), list):
            parsed = parsed["tasks"]
        if not isinstance(parsed, list) or not parsed:
            raise ValueError("LLM task planner must return a non-empty list")

        tasks: list[PlannedTaskData] = []
        for idx, item in enumerate(parsed[: budget.max_tasks], start=1):
            if not isinstance(item, dict):
                raise ValueError("Each task item must be a JSON object")
            item["priority"] = idx
            tasks.append(PlannedTaskData.model_validate(item))
        return tasks

    def _generate_deterministically(
        self,
        spec: ResearchSpecificationData,
        budget: ResearchBudget,
    ) -> list[PlannedTaskData]:
        readable_industry = spec.industry.replace("_", " ")
        tasks: list[PlannedTaskData] = []
        priority = 1

        for objective in spec.objectives:
            if priority > budget.max_tasks:
                break
            task_type, base_title, base_desc, source_types = _OBJECTIVE_TASK_META.get(
                objective,
                (
                    "general_research",
                    f"{objective.replace('_', ' ').title()} analysis",
                    f"Collect verified multi-source evidence regarding {objective.replace('_', ' ')}.",
                    ["industry_reports", "news_websites"],
                ),
            )
            tasks.append(
                PlannedTaskData(
                    objective=objective,
                    title=f"{base_title} ({readable_industry}, {spec.geography})",
                    description=(
                        f"{base_desc} Focus on {readable_industry} in {spec.geography} "
                        f"for horizon {spec.time_horizon} to inform '{spec.decision.replace('_', ' ')}'."
                    ),
                    task_type=task_type,
                    search_queries=[
                        f"{readable_industry} {objective.replace('_', ' ')} {spec.geography} {spec.time_horizon}",
                        f"{readable_industry} {objective.replace('_', ' ')} {spec.geography} official report data",
                    ],
                    target_source_types=source_types,
                    priority=priority,
                )
            )
            priority += 1

        for competitor in spec.target_competitors:
            if priority > budget.max_tasks:
                break
            tasks.append(
                PlannedTaskData(
                    objective="competitive_landscape",
                    title=f"Competitor deep dive: {competitor}",
                    description=(
                        f"Evaluate {competitor}'s products, pricing, market share, funding, partnerships, "
                        f"strengths, and weaknesses in {spec.geography}."
                    ),
                    task_type="competitor_scan",
                    search_queries=[
                        f"{competitor} {readable_industry} {spec.geography} market share revenue products",
                        f"{competitor} investor presentation financial report {spec.time_horizon}",
                    ],
                    target_source_types=["company_websites", "investor_reports", "press_releases"],
                    priority=priority,
                )
            )
            priority += 1

        return tasks

