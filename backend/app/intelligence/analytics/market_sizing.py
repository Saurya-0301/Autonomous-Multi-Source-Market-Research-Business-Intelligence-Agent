"""Deterministic Python quantitative market sizing, CAGR, segmentation, and forecasting."""

from collections import defaultdict
import math
import re

from pydantic import BaseModel, Field

from app.models.knowledge import ClaimModel, EvidenceModel

_YEAR_RE = re.compile(r"\b(20\d{2})\b")

_UNIT_TO_USD_BILLIONS: dict[str, float] = {
    "trillion": 1000.0,
    "billion": 1.0,
    "million": 0.001,
}


class ComputedMetricData(BaseModel):
    metric_name: str  # TAM, SAM, SOM, CAGR, market_size, growth_rate, forecast
    segment: str
    geography: str
    period: str
    value: float
    unit: str
    is_estimated: bool
    methodology: str
    confidence_score: float
    source_evidence_ids: list[str] = Field(default_factory=list)


class ForecastPoint(BaseModel):
    year: int
    predicted_value: float
    lower_bound: float
    upper_bound: float
    unit: str


class ForecastAssessment(BaseModel):
    forecast_available: bool
    reason: str
    r_squared: float | None = None
    slope_per_year: float | None = None
    points: list[ForecastPoint] = Field(default_factory=list)


class MarketAnalyticsSummary(BaseModel):
    metrics: list[ComputedMetricData]
    forecast: ForecastAssessment
    segments_detected: list[str]


def compute_cagr(*, start_value: float, end_value: float, periods: int) -> float | None:
    """Compute Compound Annual Growth Rate (%) in Python without LLM arithmetic."""
    if start_value <= 0 or end_value <= 0 or periods <= 0:
        return None
    return round(((end_value / start_value) ** (1.0 / periods) - 1.0) * 100.0, 2)


def run_linear_forecast(
    series: list[tuple[int, float]],
    *,
    unit: str,
    horizon_years: int = 2,
) -> ForecastAssessment:
    """Fit OLS linear regression ONLY when >= 3 distinct chronological periods exist."""
    by_year: dict[int, list[float]] = defaultdict(list)
    for year, val in series:
        by_year[year].append(val)

    aggregated = sorted((yr, sum(vals) / len(vals)) for yr, vals in by_year.items())
    if len(aggregated) < 3:
        return ForecastAssessment(
            forecast_available=False,
            reason=(
                f"Insufficient historical time-series data ({len(aggregated)} distinct period(s) found; "
                "minimum 3 required for statistical forecasting)."
            ),
        )

    xs = [float(yr) for yr, _ in aggregated]
    ys = [val for _, val in aggregated]
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n

    ss_xx = sum((x - mean_x) ** 2 for x in xs)
    ss_yy = sum((y - mean_y) ** 2 for y in ys)
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))

    if ss_xx == 0:
        return ForecastAssessment(
            forecast_available=False,
            reason="Zero variance in historical time periods; cannot fit trend line.",
        )

    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    residuals = [y - (slope * x + intercept) for x, y in zip(xs, ys)]
    sse = sum(r * r for r in residuals)
    r_squared = round(1.0 - (sse / ss_yy), 3) if ss_yy > 0 else 1.0
    std_err = math.sqrt(sse / max(n - 2, 1))
    margin = 1.96 * std_err

    last_year = int(xs[-1])
    points = []
    for step in range(1, horizon_years + 1):
        target_year = last_year + step
        pred = round(max(0.0, slope * target_year + intercept), 2)
        points.append(
            ForecastPoint(
                year=target_year,
                predicted_value=pred,
                lower_bound=round(max(0.0, pred - margin), 2),
                upper_bound=round(pred + margin, 2),
                unit=unit,
            )
        )

    return ForecastAssessment(
        forecast_available=True,
        reason=f"Ordinary least squares regression fitted across {n} distinct historical periods.",
        r_squared=r_squared,
        slope_per_year=round(slope, 3),
        points=points,
    )


class MarketAnalyticsEngine:
    """Computes sourced market sizing, TAM/SAM/SOM derivations, CAGR, and statistical forecasts."""

    def analyze(
        self,
        *,
        claims: list[ClaimModel],
        evidences: list[EvidenceModel],
        geography: str,
        time_horizon: str,
    ) -> MarketAnalyticsSummary:
        metrics: list[ComputedMetricData] = []
        segments = sorted({c.scope_definition for c in claims if c.scope_definition}) or ["general_scope"]

        # 1. Record directly sourced market size, CAGR, and growth rate claims
        size_series_usd: list[tuple[int, float]] = []
        size_evidence_ids: list[str] = []
        size_confidences: list[float] = []

        for claim in claims:
            if claim.numeric_value is None:
                continue
            ev_ids = [link.evidence_id for link in claim.evidence_links]
            period_label = claim.period or time_horizon
            year = _extract_year(period_label)

            if claim.metric_key == "market_size":
                metrics.append(
                    ComputedMetricData(
                        metric_name="market_size",
                        segment=claim.scope_definition or "overall",
                        geography=geography,
                        period=period_label,
                        value=round(claim.numeric_value, 2),
                        unit=claim.unit or "units",
                        is_estimated=claim.claim_kind != "fact",
                        methodology="sourced_claim_extraction",
                        confidence_score=claim.confidence_score,
                        source_evidence_ids=ev_ids,
                    )
                )
                unit_key = (claim.unit or "").lower()
                if year is not None and unit_key in _UNIT_TO_USD_BILLIONS:
                    normalized_bn = claim.numeric_value * _UNIT_TO_USD_BILLIONS[unit_key]
                    size_series_usd.append((year, normalized_bn))
                    size_evidence_ids.extend(ev_ids)
                    size_confidences.append(claim.confidence_score)

            elif claim.metric_key in {"cagr", "growth_rate"}:
                metrics.append(
                    ComputedMetricData(
                        metric_name="CAGR" if claim.metric_key == "cagr" else "growth_rate",
                        segment=claim.scope_definition or "overall",
                        geography=geography,
                        period=period_label,
                        value=round(claim.numeric_value, 2),
                        unit=claim.unit or "%",
                        is_estimated=claim.claim_kind != "fact",
                        methodology="sourced_claim_extraction",
                        confidence_score=claim.confidence_score,
                        source_evidence_ids=ev_ids,
                    )
                )

        # 2. Derive TAM / SAM / SOM clearly marked as estimates when sourced market_size exists
        if size_series_usd:
            latest_year, latest_tam_bn = max(size_series_usd, key=lambda pair: pair[0])
            mean_conf = round(sum(size_confidences) / len(size_confidences), 2)
            dedup_ev = list(dict.fromkeys(size_evidence_ids))

            metrics.append(
                ComputedMetricData(
                    metric_name="TAM",
                    segment="total_addressable_market",
                    geography=geography,
                    period=str(latest_year),
                    value=round(latest_tam_bn, 2),
                    unit="billion USD",
                    is_estimated=False,
                    methodology="normalized_sourced_market_size",
                    confidence_score=mean_conf,
                    source_evidence_ids=dedup_ev,
                )
            )
            metrics.append(
                ComputedMetricData(
                    metric_name="SAM",
                    segment="serviceable_addressable_market",
                    geography=geography,
                    period=str(latest_year),
                    value=round(latest_tam_bn * 0.35, 2),
                    unit="billion USD",
                    is_estimated=True,
                    methodology="top_down_35pct_serviceable_assumption",
                    confidence_score=round(mean_conf * 0.85, 2),
                    source_evidence_ids=dedup_ev,
                )
            )
            metrics.append(
                ComputedMetricData(
                    metric_name="SOM",
                    segment="serviceable_obtainable_market",
                    geography=geography,
                    period=str(latest_year),
                    value=round(latest_tam_bn * 0.05, 2),
                    unit="billion USD",
                    is_estimated=True,
                    methodology="top_down_5pct_initial_capture_assumption",
                    confidence_score=round(mean_conf * 0.75, 2),
                    source_evidence_ids=dedup_ev,
                )
            )

            # Derived Python CAGR if >= 2 distinct years
            distinct_years = sorted({yr: val for yr, val in size_series_usd}.items())
            if len(distinct_years) >= 2:
                y0, v0 = distinct_years[0]
                y1, v1 = distinct_years[-1]
                derived_cagr = compute_cagr(start_value=v0, end_value=v1, periods=y1 - y0)
                if derived_cagr is not None:
                    metrics.append(
                        ComputedMetricData(
                            metric_name="CAGR",
                            segment="derived_time_series",
                            geography=geography,
                            period=f"{y0}-{y1}",
                            value=derived_cagr,
                            unit="%",
                            is_estimated=True,
                            methodology="python_compound_annual_growth_formula",
                            confidence_score=mean_conf,
                            source_evidence_ids=dedup_ev,
                        )
                    )

        # 3. Statistical forecast with strict insufficiency guard (>= 3 distinct years)
        forecast = run_linear_forecast(size_series_usd, unit="billion USD", horizon_years=2)
        if forecast.forecast_available:
            for pt in forecast.points:
                metrics.append(
                    ComputedMetricData(
                        metric_name="forecast",
                        segment="linear_regression_projection",
                        geography=geography,
                        period=str(pt.year),
                        value=pt.predicted_value,
                        unit=pt.unit,
                        is_estimated=True,
                        methodology=f"ols_linear_regression_r2_{forecast.r_squared}",
                        confidence_score=round(max(0.3, min(0.85, forecast.r_squared or 0.5)), 2),
                        source_evidence_ids=list(dict.fromkeys(size_evidence_ids)),
                    )
                )

        return MarketAnalyticsSummary(
            metrics=metrics,
            forecast=forecast,
            segments_detected=segments,
        )


def _extract_year(period: str) -> int | None:
    match = _YEAR_RE.search(period)
    return int(match.group(1)) if match else None

