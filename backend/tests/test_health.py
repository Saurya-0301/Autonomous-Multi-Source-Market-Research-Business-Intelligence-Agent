from app.main import health_payload


def test_health_payload_returns_stable_contract() -> None:
    assert health_payload().model_dump() == {
        "status": "ok",
        "service": "market-research-bi-agent",
        "api_version": "v1",
    }
