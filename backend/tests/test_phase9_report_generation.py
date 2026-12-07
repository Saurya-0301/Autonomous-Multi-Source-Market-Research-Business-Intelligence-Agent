from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from app.main import create_app

EXPECTED_16_SECTIONS = [
    "1. Executive Summary",
    "2. Research Question",
    "3. Market Overview",
    "4. Market Size and Growth",
    "5. Market Trends",
    "6. Competitive Landscape",
    "7. Customer and Segment Analysis",
    "8. Technology Landscape",
    "9. Regulatory Environment",
    "10. Opportunities",
    "11. Risks",
    "12. Scenario Analysis",
    "13. Strategic Recommendations",
    "14. Confidence and Limitations",
    "15. Methodology",
    "16. Sources and References",
]

EXPECTED_EPISTEMIC_TAGS = [
    "[FACT]",
    "[ESTIMATE]",
    "[PREDICTION]",
    "[AI INTERPRETATION]",
    "[ASSUMPTION]",
]


def _extract_docx_text(payload: bytes) -> str:
    doc = Document(BytesIO(payload))
    parts: list[str] = [p.text for p in doc.paragraphs if p.text]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def test_phase9_docx_and_pdf_export_with_16_sections_citations_and_persistence() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        # 1. Initialize and run a full domain-independent research session
        session_id = client.post(
            "/api/v1/research",
            json={
                "query": "Is the Indian EV market a good opportunity for a startup entering in 2027?",
                "industry": "electric_vehicles",
                "geography": "India",
                "time_horizon": "2027",
                "objectives": ["market_size", "regulatory_environment"],
                "competitors": ["Tata Motors", "Ola Electric"],
            },
        ).json()["id"]

        client.post(
            f"/api/v1/research/{session_id}/continue",
            json={"max_cycles": 1, "max_tasks_per_cycle": 2},
        )
        client.post(f"/api/v1/research/{session_id}/synthesize")

        # 2. Export DOCX report via JSON body
        docx_resp = client.post(
            f"/api/v1/research/{session_id}/export",
            json={"format": "docx"},
        )
        assert docx_resp.status_code == 200
        assert (
            docx_resp.headers["content-type"]
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        assert "attachment;" in docx_resp.headers["content-disposition"]
        assert ".docx" in docx_resp.headers["content-disposition"]
        docx_report_id = docx_resp.headers.get("x-report-id")
        assert docx_report_id

        docx_bytes = docx_resp.content
        assert docx_bytes[:2] == b"PK"  # Valid OOXML ZIP container

        docx_text = _extract_docx_text(docx_bytes)
        for heading in EXPECTED_16_SECTIONS:
            assert heading in docx_text, f"Missing DOCX section heading: {heading}"
        for tag in EXPECTED_EPISTEMIC_TAGS:
            assert tag in docx_text, f"Missing DOCX epistemic tag: {tag}"
        assert "[S1]" in docx_text
        assert "https://" in docx_text

        # 3. Export PDF report via query parameter
        pdf_resp = client.post(
            f"/api/v1/research/{session_id}/export?format=pdf",
        )
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert "attachment;" in pdf_resp.headers["content-disposition"]
        assert ".pdf" in pdf_resp.headers["content-disposition"]
        pdf_report_id = pdf_resp.headers.get("x-report-id")
        assert pdf_report_id and pdf_report_id != docx_report_id

        pdf_bytes = pdf_resp.content
        assert pdf_bytes.startswith(b"%PDF-1.4")
        assert pdf_bytes.endswith(b"%%EOF\n")
        assert b"xref" in pdf_bytes

        pdf_text = pdf_bytes.decode("latin-1", errors="ignore")
        assert "1. Executive Summary" in pdf_text
        assert "16. Sources and References" in pdf_text
        assert "[S1]" in pdf_text
        assert "[FACT]" in pdf_text
        assert "[AI INTERPRETATION]" in pdf_text

        # 4. Verify persisted report history via GET /reports
        reports_resp = client.get(f"/api/v1/research/{session_id}/reports")
        assert reports_resp.status_code == 200
        reports_body = reports_resp.json()
        assert reports_body["session_id"] == session_id
        assert reports_body["total"] == 2

        formats = {item["format"] for item in reports_body["items"]}
        assert formats == {"docx", "pdf"}
        for item in reports_body["items"]:
            assert item["section_count"] == 16
            assert item["source_count"] >= 1
            assert item["file_size_bytes"] > 500
            assert item["is_data_limited"] is True


def test_phase9_export_non_ev_domain_and_missing_session_404() -> None:
    app = create_app(database_url="sqlite://")
    with TestClient(app) as client:
        # Domain-independence check (European FinTech)
        session_id = client.post(
            "/api/v1/research",
            json={
                "query": "Should a SaaS startup enter the European FinTech payments compliance market in 2028?",
                "industry": "fintech",
                "geography": "Europe",
                "time_horizon": "2028",
                "objectives": ["market_size", "opportunities"],
                "competitors": ["Stripe", "Adyen"],
            },
        ).json()["id"]

        resp = client.post(
            f"/api/v1/research/{session_id}/export",
            json={"format": "docx"},
        )
        assert resp.status_code == 200
        assert "fintech" in resp.headers["content-disposition"]
        text = _extract_docx_text(resp.content)
        assert "Fintech" in text
        assert "Europe" in text
        assert "16. Sources and References" in text

        # Non-existent session returns 404
        missing = client.post(
            "/api/v1/research/does-not-exist/export",
            json={"format": "pdf"},
        )
        assert missing.status_code == 404

