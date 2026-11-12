from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "deliverables" / "autonomous_market_research_academic_report.docx"


def shade(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def set_cell_text(cell, text: str, bold: bool = False, color: str = "000000") -> None:
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_table(document: Document, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.width = Inches(widths[index])
        shade(cell, "17365D")
        set_cell_text(cell, header, bold=True, color="FFFFFF")
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].width = Inches(widths[index])
            if row_index % 2 == 1:
                shade(cells[index], "EDF3F8")
            set_cell_text(cells[index], value)
    document.add_paragraph()


def add_bullet(document: Document, text: str) -> None:
    document.add_paragraph(text, style="List Bullet")


def add_heading(document: Document, text: str, level: int = 1) -> None:
    paragraph = document.add_heading(text, level=level)
    for run in paragraph.runs:
        run.font.color.rgb = RGBColor(0, 0, 0)


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    styles = document.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(11)
    styles["Normal"].paragraph_format.space_after = Pt(7)
    for name, size in [("Title", 22), ("Subtitle", 13), ("Heading 1", 15), ("Heading 2", 12)]:
        style = styles[name]
        style.font.name = "Aptos"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)


def build_report() -> None:
    document = Document()
    configure_document(document)

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Autonomous Multi Source Market Research and Business Intelligence Agent")
    subtitle = document.add_paragraph(style="Subtitle")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Academic Project Report")
    document.add_paragraph()
    metadata = document.add_paragraph()
    metadata.alignment = WD_ALIGN_PARAGRAPH.CENTER
    metadata.add_run("Group project with three members\n").bold = True
    metadata.add_run("Demonstration domain Indian electric vehicle market\n")
    metadata.add_run(f"Prepared on {date(2026, 11, 12).strftime('%d %B %Y')}")
    document.add_page_break()

    add_heading(document, "Abstract")
    document.add_paragraph(
        "This project implements an evidence first market research application that decomposes a business question, gathers multi source evidence, preserves work across sessions, audits numeric claims, requests follow up research, and produces a cited business intelligence report. The system is demonstrated on the Indian electric vehicle market. Its main contribution is not a claim of fully autonomous truth verification. Instead, it makes each stage inspectable by storing tasks, sources, search attempts, audit findings, plan revisions, and report metadata in SQLite."
    )
    document.add_paragraph(
        "A live end to end demonstration created five Gemini planned tasks, stored fifteen source records through Tavily searches, extracted twenty eight numeric claims, triggered audit feedback and three plan versions, and generated a valid cited DOCX report. The implementation is an original MVP inspired by plan and act research patterns and long horizon task management ideas. It does not reproduce or benchmark any prior system."
    )

    add_heading(document, "1 Introduction")
    document.add_paragraph(
        "Business research often fails when facts are copied without traceable sources, when a long research process loses its state after interruption, or when conflicting figures are silently combined. Our application addresses these problems with a persistent multi agent workflow. The user asks one market question and can inspect how the system planned, searched, verified, recovered, and reported its work."
    )
    document.add_paragraph(
        "The Indian electric vehicle market was selected as a useful demonstration because it requires market sizing, policy analysis, competitor comparison, charging ecosystem assessment, and commercial risk analysis. These areas naturally produce heterogeneous sources and potentially conflicting statistics."
    )

    add_heading(document, "2 Objectives")
    for objective in [
        "Decompose a complex business question into focused research tasks using Gemini.",
        "Collect and preserve source evidence with URLs through Tavily Search.",
        "Resume interrupted research without repeating completed work.",
        "Detect unsupported and conflicting comparable numeric claims.",
        "Send audit feedback to the research workflow and retain revised plans.",
        "Display progress and evidence metrics in a dashboard and export a cited DOCX report.",
    ]:
        add_bullet(document, objective)

    add_heading(document, "3 System Architecture")
    document.add_paragraph(
        "The application follows the sequence User Query to Adaptive Planner to Research Executor to Evidence Verification to Persistent Memory and Business Intelligence to Final Report. A Recovery Engine observes planning, source collection, and audit results. Each component writes durable state rather than passing only temporary chat text."
    )
    add_table(
        document,
        ["Component", "Responsibility", "Persistent output"],
        [
            ["Planner", "Uses Gemini to create four to seven prioritized research tasks and falls back to a local plan if the provider is unavailable.", "Plan revision and planner event"],
            ["Researcher", "Uses Tavily to search one focused task, save URLs and excerpts, and record every search attempt.", "Evidence items and search attempts"],
            ["Manager", "Coordinates status changes, resumes sessions, and avoids rerunning completed work.", "Task status and agent events"],
            ["Auditor", "Extracts numeric claims, checks comparable values, scores evidence quality, and flags gaps or conflicts.", "Claims, findings, and audit runs"],
            ["Recovery Engine", "Retries with authority focused search and routes audit uncertainty back to research.", "Needs research state and revised plan"],
            ["Report Generator", "Builds a cited DOCX from persisted tasks, evidence, and audit outcomes.", "Report artifact and generation event"],
        ],
        [1.15, 3.1, 2.15],
    )

    add_heading(document, "4 Technology Stack")
    add_table(
        document,
        ["Layer", "Technology", "Reason for use"],
        [
            ["Frontend", "Next.js TypeScript Tailwind CSS Recharts", "Interactive typed dashboard with responsive styling and charts."],
            ["Backend", "Python FastAPI Pydantic", "Versioned API contracts, request validation, and automatic API documentation."],
            ["Research", "Google Gemini API and Tavily Search API", "Task decomposition and multi source web discovery."],
            ["Persistence", "SQLite and SQLAlchemy", "Simple local relational storage for sessions, evidence, events, and audits."],
            ["Reporting", "python docx", "Cited Word report export from durable evidence."],
        ],
        [1.0, 2.25, 3.15],
    )

    add_heading(document, "5 Member Contributions")
    add_heading(document, "5.1 Member 1 Adaptive Multi Agent Research Planner", level=2)
    document.add_paragraph(
        "Member 1 owns adaptive task planning and research execution. Gemini transforms the query into prioritized, searchable tasks. Tavily then searches one pending task at a time. Each search attempt is persisted with its strategy, result count, and failure message. When a task has too little evidence, the Recovery Engine tries an authority focused alternative query. The planner also preserves the initial and later revised plans, making changes explainable."
    )
    add_heading(document, "5.2 Member 2 Evidence Verification and Conflict Detection Engine", level=2)
    document.add_paragraph(
        "Member 2 owns the evidence audit. The Auditor extracts simple numeric claims from saved source excerpts and compares claims only when their metric category, unit, period, and scope are compatible. Values with a large relative difference are flagged as conflicts. Differences caused by dates, units, or definitions are recorded as context differences rather than false contradictions. The quality score combines source authority, recency, task relevance, and corroboration context."
    )
    add_heading(document, "5.3 Member 3 Persistent Research Memory and Business Intelligence", level=2)
    document.add_paragraph(
        "Member 3 owns the durable state and business intelligence interface. SQLite stores sessions, tasks, sources, audit results, plan versions, events, and report metadata. The dashboard lists previous sessions and visualizes source coverage and evidence quality using Recharts. The report generator converts the selected session into a cited DOCX. This allows a demonstration in which the process is interrupted, restarted, and resumed without discarding evidence."
    )

    add_heading(document, "6 Research Workflow and Adaptive Recovery")
    document.add_paragraph(
        "A new session begins with an initial plan. The Researcher selects the highest priority pending task and searches using a broad query. If fewer than the configured minimum number of distinct sources are retained, the system tries an authority focused query. All attempts remain visible in the task record. Once enough sources exist, the task is marked complete."
    )
    document.add_paragraph(
        "The Auditor then reviews saved evidence. Unsupported or conflicting claims cause the associated task to move to needs research. The system stores another plan revision with a rationale explaining that independent corroboration or conflict resolution is required. The Researcher can then revisit only affected tasks. This loop is the core adaptive recovery mechanism."
    )

    add_heading(document, "7 Demonstration Results")
    document.add_paragraph(
        "The following results were observed in a live Indian EV workflow using configured Gemini and Tavily API keys. The task planner used the Gemini Flash Lite model after a higher demand model returned a temporary provider error. This illustrates the importance of provider fallback in a practical MVP."
    )
    add_table(
        document,
        ["Measure", "Observed result", "Interpretation"],
        [
            ["Tasks planned", "5", "The query was decomposed into market size, policy, competition, ecosystem, and risk tasks."],
            ["Saved sources", "15", "Three sources were retained for each completed task."],
            ["Search attempts", "6", "One task was researched again after audit feedback; the other four required one attempt each."],
            ["Claims extracted", "28", "The rule assisted Auditor found numeric statements in persisted excerpts."],
            ["Verified claims", "2", "Comparable values were sufficiently aligned under the implemented rules."],
            ["Conflicting claims", "11", "Comparable values differed materially and were surfaced for review."],
            ["Unsupported claims", "15", "Claims did not have a second comparable source and triggered follow up research."],
            ["Plan versions", "3", "The system retained the initial plan and audit driven revisions."],
            ["Report output", "Valid DOCX with 15 cited sources", "The report generator completed from durable state."],
        ],
        [1.35, 1.35, 3.7],
    )
    document.add_paragraph(
        "These figures evaluate workflow observability rather than market truth. A high conflict or unsupported count is useful in this demonstration because it shows that the system does not silently convert every collected statistic into a conclusion."
    )

    add_heading(document, "8 Evaluation Criteria")
    add_table(
        document,
        ["Feature", "Metric", "How to demonstrate"],
        [
            ["Adaptive planning", "Number of planned tasks and plan revisions", "Create a session and show Gemini plan plus audit driven revision."],
            ["Research recovery", "Attempts per task and completion rate", "Show a task with broad and authority focused search records."],
            ["Evidence audit", "Verified conflicting and unsupported claim counts", "Run audit and open source linked findings."],
            ["Persistent memory", "Session reload after restart", "Restart backend and load the same session from history."],
            ["Business intelligence", "Sources per task and quality distribution", "Show Recharts dashboard visualizations."],
            ["Reporting", "Citations included in generated DOCX", "Download and inspect the report evidence register."],
        ],
        [1.25, 2.0, 3.15],
    )

    add_heading(document, "9 Limitations and Ethical Use")
    document.add_paragraph(
        "The Auditor is rule assisted, not a substitute for expert judgement. It currently extracts numeric statements from source excerpts and uses heuristic categories for metric, scope, and quality. It cannot establish that a web source is factually correct, and it may flag apparent conflicts that require human interpretation. Date ranges, segment definitions, and denominators should be inspected before using a statistic in a business decision."
    )
    document.add_paragraph(
        "The system preserves URLs and excerpts for traceability, but web content can change. API availability, cost limits, search ranking, and model responses can affect results. API keys are stored only in the server side environment file and are never sent to the browser. The prototype should therefore be used as an evidence organizing and review assistant, not as an autonomous decision maker."
    )

    add_heading(document, "10 Future Improvements")
    for improvement in [
        "Add semantic claim extraction and explicit unit normalization before conflict comparison.",
        "Use source domain allowlists and richer authority signals for sector specific research.",
        "Add human approval before a conflict is converted into a final report conclusion.",
        "Add competitor comparison templates and sector specific market dashboards.",
        "Migrate from local SQLite to a shared production database for multi user deployment.",
        "Evaluate the workflow with labelled claim datasets and measure precision and recall for conflict detection.",
    ]:
        add_bullet(document, improvement)

    add_heading(document, "11 Conclusion")
    document.add_paragraph(
        "The project delivers a working evidence first market research MVP. Its value lies in maintaining a durable chain from query to task to source to audit outcome to report. The three member contributions are independently demonstrable while remaining integrated: adaptive planning and research execution, evidence verification and conflict detection, and persistent business intelligence with reporting. The Indian EV demonstration shows both successful collection and the system's ability to expose uncertainty through recovery and audit feedback."
    )

    add_heading(document, "References")
    references = [
        "Google AI. Gemini API documentation. https://ai.google.dev/gemini-api/docs. Accessed 12 November 2026.",
        "Tavily. Tavily documentation. https://docs.tavily.com/. Accessed 12 November 2026.",
        "FastAPI. First Steps. https://fastapi.tiangolo.com/tutorial/first-steps/. Accessed 12 November 2026.",
        "SQLAlchemy. ORM documentation. https://docs.sqlalchemy.org/en/20/orm/. Accessed 12 November 2026.",
        "Next.js. Documentation. https://nextjs.org/docs. Accessed 12 November 2026.",
        "Recharts. Documentation. https://recharts.org/. Accessed 12 November 2026.",
    ]
    for reference in references:
        document.add_paragraph(reference, style="List Number")

    OUTPUT.parent.mkdir(exist_ok=True)
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build_report()
