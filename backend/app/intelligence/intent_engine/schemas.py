"""Structured schemas for the Intent & Decision Engine."""

from pydantic import BaseModel, Field


DEFAULT_OBJECTIVES: tuple[str, ...] = (
    "market_size",
    "market_growth",
    "competitive_landscape",
    "customer_demand",
    "technology_trends",
    "regulatory_environment",
    "opportunities",
    "risks",
)


class SessionIntakeContext(BaseModel):
    """User query plus optional structured parameters from the Intelligence Interface."""

    query: str = Field(..., min_length=8, max_length=2000)
    industry: str | None = Field(default=None, max_length=128)
    geography: str | None = Field(default=None, max_length=128)
    time_horizon: str | None = Field(default=None, max_length=64)
    objectives: list[str] = Field(default_factory=list)
    competitors: list[str] = Field(default_factory=list)


class ResearchSpecificationData(BaseModel):
    """Decision-centric structured specification produced before searching begins."""

    research_type: str
    industry: str
    geography: str
    time_horizon: str
    decision: str
    objectives: list[str] = Field(min_length=1)
    target_competitors: list[str] = Field(default_factory=list)
    analytical_methods: list[str] = Field(min_length=1)
    recommended_source_types: list[str] = Field(min_length=1)
    required_information: list[str] = Field(min_length=1)
    reasoning_summary: str
    extraction_mode: str = "deterministic"

