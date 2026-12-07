from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.intelligence.data_pipeline.cleaner import canonicalize_url, clean_content
from app.intelligence.data_pipeline.pipeline import SignalAcquisitionPipeline
from app.intelligence.signal_acquisition.adapters import extract_html_content
from app.intelligence.signal_acquisition.registry import SourceAdapterRegistry
from app.intelligence.signal_acquisition.schemas import RawSourceRecord
from app.main import create_app


def test_html_extractor_and_cleaner_strip_noise_and_tracking_params() -> None:
    html = """
    <html>
      <head>
        <title>Global FinTech Report 2026</title>
        <meta name="author" content="Jane Analyst" />
        <meta property="og:site_name" content="Market Research Daily" />
        <meta property="article:published_time" content="2026-01-10T00:00:00Z" />
        <style>.hidden { display: none; }</style>
      </head>
      <body>
        <script>console.log("ignore me");</script>
        <h1>FinTech Market Growth</h1>
        <p>Digital payments grew by 28% in 2025 across enterprise corridors.</p>
      </body>
    </html>
    """
    extracted = extract_html_content(html)
    assert extracted.title == "Global FinTech Report 2026"
    assert extracted.author == "Jane Analyst"
    assert extracted.publisher == "Market Research Daily"
    assert "ignore me" not in extracted.cleaned_text
    assert "Digital payments grew by 28%" in extracted.cleaned_text

    cleaned = clean_content(html, content_format="html")
    assert "FinTech Market Growth" in cleaned

    normalized = canonicalize_url(
        "HTTPS://WWW.Example.com/reports/fintech/?utm_source=x&page=2&fbclid=123#section"
    )
    assert normalized == "https://example.com/reports/fintech?page=2"


def test_pipeline_isolates_failures_and_deduplicates_urls_and_content() -> None:
    pipeline = SignalAcquisitionPipeline()
    existing_urls: set[str] = set()
    existing_hashes: dict[str, str] = {}

    records = [
        RawSourceRecord(
            url="https://example.org/report?utm_medium=social",
            title="Primary Industry Report",
            source_type="industry_report",
            raw_content="Global SaaS revenue reached 300 billion in 2025 with 18% annual growth.",
            adapter_name="test_adapter",
        ),
        # Canonical URL duplicate (only tracking param differs)
        RawSourceRecord(
            url="https://www.example.org/report/",
            title="Primary Industry Report Duplicate URL",
            source_type="industry_report",
            raw_content="Global SaaS revenue reached 300 billion in 2025 with 18% annual growth.",
            adapter_name="test_adapter",
        ),
        # Content duplicate on a different syndicated URL
        RawSourceRecord(
            url="https://syndicated.news.com/saas-revenue",
            title="Syndicated Copy",
            source_type="news_website",
            raw_content="Global SaaS revenue reached 300 billion in 2025 with 18% annual growth.",
            adapter_name="test_adapter",
        ),
        # Invalid short record -> isolated failure, should not crash batch
        RawSourceRecord(
            url="https://broken.example.com/empty",
            title="Too short",
            source_type="news_website",
            raw_content="hi",
            adapter_name="test_adapter",
        ),
    ]

    result = pipeline.process_batch(
        records,
        existing_urls=existing_urls,
        existing_hashes=existing_hashes,
    )
    assert result.skipped_url_duplicates == 1
    assert len(result.failures) == 1
    assert len(result.processed) == 2

    # Register first doc hash to verify content-hash duplicate tracking across batches
    existing_hashes[result.processed[0].raw_content_hash] = "doc-1"
    second_batch = pipeline.process_batch(
        [
            RawSourceRecord(
                url="https://another-mirror.org/article",
                title="Another Mirror",
                source_type="news_website",
                raw_content="Global SaaS revenue reached 300 billion in 2025 with 18% annual growth.",
                adapter_name="test_adapter",
            )
        ],
        existing_urls=existing_urls,
        existing_hashes=existing_hashes,
    )
    assert second_batch.content_duplicates == 1
    assert second_batch.processed[0].is_duplicate is True
    assert second_batch.processed[0].duplicate_of_document_id == "doc-1"


def test_phase3_acquire_and_sources_endpoints_with_mock_mode_and_filtering() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        create_resp = client.post(
            "/api/v1/research",
            json={
                "query": "Evaluate B2B SaaS growth opportunities in Southeast Asia for 2027.",
                "objectives": ["market_size", "regulatory_environment", "opportunities"],
            },
        )
        assert create_resp.status_code == 201
        session_id = create_resp.json()["id"]

        # Acquire first 2 tasks in mock mode (no live keys configured)
        acquire_1 = client.post(
            f"/api/v1/research/{session_id}/acquire",
            json={"max_tasks": 2, "max_results_per_query": 3},
        )
        assert acquire_1.status_code == 200
        body_1 = acquire_1.json()
        assert body_1["state"] == "PROCESSING"
        assert body_1["tasks_attempted"] == 2
        assert body_1["tasks_completed"] == 2
        assert body_1["sources_saved"] == 6
        assert body_1["mock_mode"] is True

        # Acquire remaining 1 task (verifies PROCESSING -> RESEARCHING -> PROCESSING multi-batch flow)
        acquire_2 = client.post(
            f"/api/v1/research/{session_id}/acquire",
            json={"max_tasks": 2, "max_results_per_query": 3},
        )
        assert acquire_2.status_code == 200
        body_2 = acquire_2.json()
        assert body_2["tasks_attempted"] == 1
        assert body_2["tasks_completed"] == 3
        assert body_2["completion_score"] == 1.0

        sources_resp = client.get(f"/api/v1/research/{session_id}/sources")
        assert sources_resp.status_code == 200
        sources_body = sources_resp.json()
        assert sources_body["total_sources"] == 9
        assert sources_body["mock_sources"] == 9
        assert sources_body["live_sources"] == 0
        assert all(item["is_mock"] is True for item in sources_body["items"])
        assert len(sources_body["attempts"]) == 3

        gov_only = client.get(
            f"/api/v1/research/{session_id}/sources?source_type=government_publication"
        )
        assert gov_only.status_code == 200
        assert len(gov_only.json()["items"]) == 3


def test_fault_tolerant_acquisition_continues_when_one_adapter_fails(monkeypatch) -> None:
    class FailingAdapter:
        name = "failing_adapter"
        supports_search = True

        async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
            raise RuntimeError("Upstream 503 timeout")

        async def fetch(self, source_url: str) -> str:
            return ""

        async def extract(self, content: str):
            raise NotImplementedError

    class HealthyAdapter:
        name = "healthy_adapter"
        supports_search = True

        async def search(self, query: str, *, max_results: int = 5) -> list[RawSourceRecord]:
            return [
                RawSourceRecord(
                    url="https://transport.gov.in/ev-outlook-2026",
                    title="Official Market Policy Brief",
                    source_type="government_publication",
                    published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                    raw_content="Official report highlights 32% adoption increase across target corridors.",
                    adapter_name=self.name,
                    is_mock=False,
                ),
                RawSourceRecord(
                    url="https://industry.org/benchmark-2026",
                    title="Independent Sector Benchmark",
                    source_type="industry_report",
                    published_at=datetime(2026, 2, 1, tzinfo=timezone.utc),
                    raw_content="Independent benchmark estimates annual expansion at 29% across tier-1 hubs.",
                    adapter_name=self.name,
                    is_mock=False,
                ),
            ]

        async def fetch(self, source_url: str) -> str:
            return ""

        async def extract(self, content: str):
            raise NotImplementedError

    registry = SourceAdapterRegistry()
    registry.register(FailingAdapter())
    registry.register(HealthyAdapter())
    monkeypatch.setattr(
        "app.services.signal_acquisition_service.build_default_registry",
        lambda **_: registry,
    )

    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        session_id = client.post(
            "/api/v1/research",
            json={"query": "Assess Healthcare AI adoption in India", "objectives": ["market_size"]},
        ).json()["id"]

        resp = client.post(f"/api/v1/research/{session_id}/acquire", json={"max_tasks": 1})
        assert resp.status_code == 200
        body = resp.json()
        assert body["tasks_completed"] == 1
        assert body["sources_saved"] == 2
        assert body["failed_attempts"] == 1

        sources = client.get(f"/api/v1/research/{session_id}/sources").json()
        assert sources["live_sources"] == 2
        assert any(att["status"] == "failed" and "503" in (att["error_message"] or "") for att in sources["attempts"])

