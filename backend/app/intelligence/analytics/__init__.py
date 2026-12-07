"""Quantitative Market Analytics Engine package."""

from app.intelligence.analytics.competitor_analyzer import CompetitorAnalyzer, CompetitorProfileData
from app.intelligence.analytics.market_sizing import (
    ComputedMetricData,
    ForecastAssessment,
    ForecastPoint,
    MarketAnalyticsEngine,
    MarketAnalyticsSummary,
    compute_cagr,
    run_linear_forecast,
)
from app.intelligence.analytics.trend_analyzer import DiscoveredTrendData, TrendAnalyzer

__all__ = [
    "CompetitorAnalyzer",
    "CompetitorProfileData",
    "ComputedMetricData",
    "DiscoveredTrendData",
    "ForecastAssessment",
    "ForecastPoint",
    "MarketAnalyticsEngine",
    "MarketAnalyticsSummary",
    "TrendAnalyzer",
    "compute_cagr",
    "run_linear_forecast",
]

