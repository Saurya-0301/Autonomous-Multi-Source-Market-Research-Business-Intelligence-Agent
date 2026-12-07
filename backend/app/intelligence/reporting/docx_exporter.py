"""Cited DOCX report exporter rendering all 16 MarketMind AI sections."""

from io import BytesIO

from docx import Document
from docx.shared import Pt, RGBColor

from app.intelligence.reporting.sections import ReportDocumentBundle


def export_docx(bundle: ReportDocumentBundle) -> bytes:
    """Render a ReportDocumentBundle into a styled Microsoft Word (.docx) byte payload."""
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    title_p = doc.add_heading(bundle.title, level=0)
    for run in title_p.runs:
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    sub_p = doc.add_paragraph(bundle.subtitle)
    sub_p.runs[0].italic = True

    meta_p = doc.add_paragraph(
        f"Session ID: {bundle.session_id} | Generated: {bundle.generated_at} | "
        f"Confidence: {round(bundle.overall_confidence * 100)}% | "
        f"Sources: {bundle.source_count} | "
        f"Status: {'Data-Limited / Mock' if bundle.is_data_limited else 'Verified Live Evidence'}"
    )
    meta_p.runs[0].font.size = Pt(9)

    for section in bundle.sections:
        heading = doc.add_heading(f"{section.number}. {section.heading}", level=1)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x0E, 0x74, 0x90)

        for paragraph in section.paragraphs:
            doc.add_paragraph(paragraph)

        for bullet in section.bullets:
            doc.add_paragraph(bullet, style="List Bullet")

        if section.table and section.table.rows:
            table = doc.add_table(rows=1, cols=len(section.table.headers))
            table.style = "Table Grid"
            hdr_cells = table.rows[0].cells
            for idx, header in enumerate(section.table.headers):
                hdr_cells[idx].text = str(header)
                for p in hdr_cells[idx].paragraphs:
                    for r in p.runs:
                        r.bold = True
                        r.font.size = Pt(9)

            for row_data in section.table.rows:
                row_cells = table.add_row().cells
                for idx, val in enumerate(row_data):
                    row_cells[idx].text = str(val)
                    for p in row_cells[idx].paragraphs:
                        for r in p.runs:
                            r.font.size = Pt(8.5)
            doc.add_paragraph()

    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()

