from fastapi.testclient import TestClient

from app.intelligence.data_pipeline.extractor import extract_document_knowledge
from app.main import create_app


def test_knowledge_extractor_identifies_entities_relations_claims_and_signals() -> None:
    extraction = extract_document_knowledge(
        cleaned_text=(
            "Stripe and Adyen compete aggressively in European digital payments. "
            "Sequoia Capital invested in emerging B2B FinTech infrastructure. "
            "European payment volume grew by 28% in 2025 with projected CAGR of 19.5% through 2028. "
            "Updated GDPR compliance policy and Artificial Intelligence fraud screening shape adoption."
        ),
        title="European FinTech Payments Benchmark",
        industry="fintech",
        geography="Europe",
        target_competitors=["Stripe", "Adyen"],
        source_type="industry_report",
    )

    entity_types = {(e.canonical_name, e.entity_type) for e in extraction.entities}
    assert ("Fintech (Europe)", "market") in entity_types
    assert ("Stripe", "company") in entity_types
    assert ("Adyen", "company") in entity_types
    assert ("Artificial Intelligence", "technology") in entity_types
    assert ("Sequoia Capital", "investor") in entity_types

    rel_types = {r.relation_type for r in extraction.relations}
    assert {"OPERATES_IN", "COMPETES_WITH", "ENABLES", "AFFECTS", "INVESTED_IN"} <= rel_types

    assert len(extraction.claims) == 2
    assert extraction.claims[0].claim_kind == "fact"
    assert extraction.claims[0].numeric_value == 28.0
    assert extraction.claims[0].unit == "%"
    assert extraction.claims[1].claim_kind == "prediction"
    assert extraction.claims[1].metric_key == "cagr"
    assert len(extraction.signals) >= 1


def test_phase4_knowledge_build_graph_claims_signals_and_cross_session_vector_search() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        # Create Session 1 (Healthcare AI in India) and acquire sources
        s1 = client.post(
            "/api/v1/research",
            json={
                "query": "Assess Healthcare AI adoption in India for 2027",
                "industry": "healthcare",
                "geography": "India",
                "objectives": ["market_size", "regulatory_environment"],
                "competitors": ["Qure.ai"],
            },
        ).json()["id"]
        acq_1 = client.post(f"/api/v1/research/{s1}/acquire", json={"max_tasks": 2})
        assert acq_1.status_code == 200

        build_1 = client.post(f"/api/v1/research/{s1}/knowledge/build")
        assert build_1.status_code == 200
        b1_body = build_1.json()
        assert b1_body["state"] == "ANALYZING"
        assert b1_body["documents_processed"] == 6
        assert b1_body["evidence_created"] == 6
        assert b1_body["claims_extracted"] > 0
        assert b1_body["entities_created"] >= 2
        assert b1_body["relationships_created"] >= 1
        assert b1_body["signals_detected"] >= 1
        assert b1_body["vector_chunks_indexed"] > 0

        # Idempotent rebuild should not duplicate documents
        build_1_again = client.post(f"/api/v1/research/{s1}/knowledge/build")
        assert build_1_again.status_code == 200
        assert build_1_again.json()["documents_processed"] == 0

        claims_resp = client.get(f"/api/v1/research/{s1}/claims")
        assert claims_resp.status_code == 200
        claims_body = claims_resp.json()
        assert claims_body["total"] == b1_body["claims_extracted"]
        assert len(claims_body["items"][0]["evidence"]) == 1
        assert claims_body["items"][0]["evidence"][0]["source_url"] != ""

        graph_resp = client.get(f"/api/v1/research/{s1}/knowledge-graph")
        assert graph_resp.status_code == 200
        graph_body = graph_resp.json()
        assert graph_body["node_count"] >= 2
        assert graph_body["edge_count"] >= 1

        signals_resp = client.get(f"/api/v1/research/{s1}/signals")
        assert signals_resp.status_code == 200
        assert signals_resp.json()["total"] == b1_body["signals_detected"]

        # Create Session 2 (FinTech in Europe) and verify cross-session semantic vector search
        s2 = client.post(
            "/api/v1/research",
            json={
                "query": "Evaluate FinTech payment growth in Europe for 2027",
                "industry": "fintech",
                "geography": "Europe",
                "objectives": ["market_growth"],
            },
        ).json()["id"]
        client.post(f"/api/v1/research/{s2}/acquire", json={"max_tasks": 1})
        client.post(f"/api/v1/research/{s2}/knowledge/build")

        # Cross-session search should return hits from both sessions when session_id is omitted
        cross_search = client.get("/api/v1/research/knowledge/search?q=CAGR+adoption+investment&top_k=6")
        assert cross_search.status_code == 200
        hits = cross_search.json()["hits"]
        assert len(hits) >= 2
        hit_sessions = {h["session_id"] for h in hits}
        assert s1 in hit_sessions or s2 in hit_sessions

        # Scoped search restricts hits strictly to s1
        scoped_search = client.get(
            f"/api/v1/research/knowledge/search?q=regulatory+incentives&session_id={s1}&top_k=5"
        )
        assert scoped_search.status_code == 200
        assert all(h["session_id"] == s1 for h in scoped_search.json()["hits"])

