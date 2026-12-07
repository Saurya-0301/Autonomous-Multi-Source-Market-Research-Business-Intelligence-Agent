from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.intelligence.analytics.market_sizing import compute_cagr, run_linear_forecast
from app.intelligence.signal_acquisition.registry import SourceAdapterRegistry
from app.intelligence.signal_acquisition.schemas import RawSourceRecord
from app.main import create_app


def test_python_cagr_and_linear_forecast_insufficiency_guard() -> None:
    cagr = compute_cagr(start_value=100.0, end_value=144.0, periods=2)
    assert cagr == 20.0

    insufficient = run_linear_forecast([(2024, 10.0), (2025, 12.5)], unit="billion USD")
    assert insufficient.forecast_available is False
    assert "minimum 3 required" in insufficient.reason
    assert insufficient.points == []

    sufficient = run_linear_forecast(
        [(2023, 10.0), (2024, 12.0), (2025, 14.0)],
        unit="billion USD",
        horizon_years=2,
    )
    assert sufficient.forecast_available is True
    assert sufficient.r_squared == 1.0
    assert sufficient.slope_per_year == 2.0
    assert len(sufficient.points) == 2
    assert sufficient.points[0].year == 2026
    assert sufficient.points[0].predicted_value == 16.0


def test_confidence_independence_detection_and_phase5_analytics_endpoints(monkeypatch) -> None:
    class MultiSourceAdapter:
        name = "multi_source"
        supports_search = True

        async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
            return [
                # Independent government source
                RawSourceRecord(
                    url="https://commerce.gov/saas-2025",
                    title="Official SaaS Market Report 2025",
                    source_type="government_publication",
                    publisher="Ministry of Commerce",
                    published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                    raw_content=(
                        "Enterprise SaaS revenue reached 120 billion in 2025. "
                        "Stripe and Freshworks expanded enterprise adoption with 25% growth in 2025."
                    ),
                    adapter_name=self.name,
                    is_mock=False,
                ),
                # Independent industry report contradicting market size (120B vs 190B -> >15% spread)
                # while corroborating growth (25% vs 26% -> <=15% spread)
                RawSourceRecord(
                    url="https://gartner.org/saas-outlook",
                    title="Enterprise SaaS Outlook",
                    source_type="industry_report",
                    publisher="Gartner Research",
                    published_at=datetime(2026, 2, 1, tzinfo=timezone.utc),
                    raw_content=(
                        "Enterprise SaaS revenue reached 190 billion in 2025. "
                        "Enterprise adoption achieved 26% growth in 2025."
                    ),
                    adapter_name=self.name,
                    is_mock=False,
                ),
                # Echo/syndicated copy from another domain repeating identical market size excerpt
                RawSourceRecord(
                    url="https://reprint-blog.com/saas-copy",
                    title="Reprinted SaaS Blog",
                    source_type="news_website",
                    publisher="Ministry of Commerce",  # Same publisher -> NOT independent!
                    published_at=datetime(2026, 2, 15, tzinfo=timezone.utc),
                    raw_content="Enterprise SaaS revenue reached 120 billion in 2025.",
                    adapter_name=self.name,
                    is_mock=False,
                ),
            ]

        async def fetch(self, source_url: str) -> str:
            return ""

        async def extract(self, content: str):
            raise NotImplementedError

    registry = SourceAdapterRegistry()
    registry.register(MultiSourceAdapter())
    monkeypatch.setattr(
        "app.services.signal_acquisition_service.build_default_registry",
        lambda **_: registry,
    )

    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        session_id = client.post(
            "/api/v1/research",
            json={
                "query": "Evaluate Enterprise SaaS growth in India for 2027",
                "industry": "saas",
                "geography": "India",
                "objectives": ["market_size"],
                "competitors": ["Stripe", "Freshworks"],
            },
        ).json()["id"]

        client.post(f"/api/v1/research/{session_id}/acquire", json={"max_tasks": 1})
        client.post(f"/api/v1/research/{session_id}/knowledge/build")

        recalc = client.post(f"/api/v1/research/{session_id}/recalculate")
        assert recalc.status_code == 200
        body = recalc.json()
        assert body["state"] == "EVALUATING"
        assert body["confidence_summary"]["verified_claims"] >= 2
        assert body["confidence_summary"]["conflicting_claims"] >= 2
        assert body["metrics_computed"] >= 4  # TAM, SAM, SOM, sourced metrics
        assert body["trends_discovered"] >= 1
        assert body["competitors_profiled"] == 2
        assert body["insights_discovered"] >= 2
        assert body["forecast"]["forecast_available"] is False  # only 1 distinct year (2025)

        analytics = client.get(f"/api/v1/research/{session_id}/analytics").json()
        metric_names = {m["metric_name"] for m in analytics["metrics"]}
        assert {"TAM", "SAM", "SOM", "market_size", "growth_rate"} <= metric_names
        tam = next(m for m in analytics["metrics"] if m["metric_name"] == "TAM")
        som = next(m for m in analytics["metrics"] if m["metric_name"] == "SOM")
        assert tam["is_estimated"] is False
        assert som["is_estimated"] is True

        competitors = client.get(f"/api/v1/research/{session_id}/competitors").json()
        assert competitors["total"] == 2
        assert {c["name"] for c in competitors["items"]} == {"Stripe", "Freshworks"}

        insights = client.get(f"/api/v1/research/{session_id}/insights").json()
        categories = {i["category"] for i in insights["items"]}
        assert "contradiction" in categories

        filtered = client.get(f"/api/v1/research/{session_id}/insights?category=contradiction").json()
        assert filtered["total"] == 1

