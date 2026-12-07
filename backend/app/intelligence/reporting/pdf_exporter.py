"""Zero-dependency pure-Python multi-page PDF 1.4 exporter for MarketMind AI reports."""

import textwrap

from app.intelligence.reporting.sections import ReportDocumentBundle

_PAGE_WIDTH = 612
_PAGE_HEIGHT = 792
_MARGIN_LEFT = 48
_TOP_Y = 744
_BOTTOM_Y = 56


def _pdf_escape(text: str) -> str:
    """Encode to safe printable ASCII/WinAnsi and escape PDF string delimiters."""
    safe = (
        text.replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .replace("\u00b7", "|")
    )
    ascii_text = safe.encode("latin-1", errors="replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def export_pdf(bundle: ReportDocumentBundle) -> bytes:
    """Render all 16 sections of a ReportDocumentBundle into a valid multi-page PDF 1.4 file."""
    # Each line tuple: (font_key, font_size, leading, text)
    lines: list[tuple[str, int, int, str]] = []

    def add_wrapped(text: str, *, font: str = "F1", size: int = 10, leading: int = 14, width: int = 92, prefix: str = "") -> None:
        wrapped = textwrap.wrap(text, width=width) or [""]
        for idx, chunk in enumerate(wrapped):
            line_text = f"{prefix}{chunk}" if idx == 0 else f"{' ' * len(prefix)}{chunk}"
            lines.append((font, size, leading, line_text))

    # Title block
    add_wrapped(bundle.title, font="F2", size=16, leading=22, width=58)
    add_wrapped(bundle.subtitle, font="F1", size=10, leading=15, width=90)
    add_wrapped(
        f"Session: {bundle.session_id} | Generated: {bundle.generated_at} | "
        f"Confidence: {round(bundle.overall_confidence * 100)}% | Sources: {bundle.source_count}",
        font="F1",
        size=9,
        leading=14,
        width=96,
    )
    lines.append(("F1", 10, 12, "-" * 88))

    for section in bundle.sections:
        lines.append(("F1", 6, 8, ""))
        add_wrapped(f"{section.number}. {section.heading}", font="F2", size=12, leading=18, width=76)
        for paragraph in section.paragraphs:
            add_wrapped(paragraph, font="F1", size=9, leading=13, width=96)
        for bullet in section.bullets:
            add_wrapped(bullet, font="F1", size=9, leading=13, width=92, prefix="* ")
        if section.table and section.table.rows:
            add_wrapped(" | ".join(section.table.headers), font="F2", size=8, leading=12, width=104)
            for row in section.table.rows:
                add_wrapped(" | ".join(str(cell) for cell in row), font="F1", size=8, leading=11, width=104)

    # Paginate lines into page content streams
    pages_ops: list[list[str]] = []
    current_ops: list[str] = []
    y = _TOP_Y

    for font, size, leading, text in lines:
        if y - leading < _BOTTOM_Y:
            pages_ops.append(current_ops)
            current_ops = []
            y = _TOP_Y
        escaped = _pdf_escape(text)
        current_ops.append(f"BT /{font} {size} Tf {_MARGIN_LEFT} {y} Td ({escaped}) Tj ET")
        y -= leading

    if current_ops or not pages_ops:
        pages_ops.append(current_ops)

    # Add page footers
    total_pages = len(pages_ops)
    for idx, ops in enumerate(pages_ops, start=1):
        footer = _pdf_escape(f"MarketMind AI Report | Page {idx} of {total_pages}")
        ops.append(f"BT /F1 8 Tf {_MARGIN_LEFT} 30 Td ({footer}) Tj ET")

    # Assemble PDF 1.4 objects:
    # 1: Catalog, 2: Pages, 3: Helvetica (F1), 4: Helvetica-Bold (F2), then pairs of (Page, ContentStream)
    objects: list[bytes] = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

    page_obj_ids: list[int] = []
    next_id = 5
    page_entries: list[tuple[int, int, bytes]] = []
    for ops in pages_ops:
        page_id = next_id
        stream_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)
        stream_bytes = "\n".join(ops).encode("latin-1", errors="replace")
        page_entries.append((page_id, stream_id, stream_bytes))

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>".encode("ascii"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    for page_id, stream_id, stream_bytes in page_entries:
        page_obj = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {_PAGE_WIDTH} {_PAGE_HEIGHT}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream_id} 0 R >>"
        ).encode("ascii")
        stream_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objects.append(page_obj)
        objects.append(stream_obj)

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{obj_num} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")

    xref_pos = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        output.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    output.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(output)

