<div align="center">

# 🧠 Autonomous Multi-Source Market Research & Business Intelligence Agent

**An Evidence-First, Adaptive Multi-Agent Workflow for Verifiable Business Intelligence**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16.4-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-GenAI-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Tavily](https://img.shields.io/badge/Tavily_Search-API-2563EB?style=for-the-badge)](https://tavily.com/)
[![SQLite](https://img.shields.io/badge/SQLite-SQLAlchemy_2.0-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

*Decompose complex business queries into prioritized tasks, gather multi-source web evidence, audit numeric claims for corroboration & conflicts, recover from insufficient data, and export cited DOCX intelligence reports.*

[Overview](#-overview) • [System Architecture](#-system-architecture) • [Tech Stack](#-technology-stack) • [Key Features](#-key-features--member-ownership) • [API Reference](#-api-reference) • [Getting Started](#-getting-started)

</div>

---

## 📖 Overview

Traditional LLM-based market research assistants often suffer from **unverifiable claims**, **lost state during long-horizon workflows**, and **silent synthesis of conflicting statistics**.

The **Autonomous Multi-Source Market Research & Business Intelligence Agent** solves these challenges by enforcing an **evidence-first, stateful pipeline**. Instead of producing transient chat responses, every stage—from task decomposition and web search attempts to numeric claim extraction, conflict detection, plan revisions, and final DOCX report generation—is persisted in a relational SQLite store and surfaced in an interactive Next.js analytics dashboard.

> **Demonstration Domain:** The initial showcase evaluates commercial opportunities, policy frameworks, competitor positioning, charging infrastructure, and risks in the **Indian Electric Vehicle (EV) Market**.

---

## 🏗️ System Architecture

The agent orchestrates five core stages supervised by an autonomous **Recovery Engine**:

```mermaid
flowchart LR
    Q(["🎯 User Query"]) --> P["🧠 Adaptive Planner<br/>(Gemini API / Fallback)"]
    P -->|4–7 Prioritized Tasks| M["📋 Research Manager<br/>(SQLite Task Queue)"]
    M -->|Next Pending Task| R["🔍 Research Executor<br/>(Tavily Search API)"]
    R -->|Save URLs & Excerpts| E[("🗄️ Persistent Memory<br/>(SQLite / SQLAlchemy)")]
    R -.->|< 2 Sources Found| REC["🔄 Recovery Engine<br/>(Authority-Focused Retry)"]
    REC -.->|Alternate Query| R
    E --> A["⚖️ Evidence Auditor<br/>(Claim & Conflict Engine)"]
    A -->|Unsupported / Conflict >15%| FB["📝 Plan Revision<br/>(needs_research)"]
    FB -.->|Re-queue Task| M
    A -->|Verified Evidence| G["📄 Report Generator<br/>(python-docx & Recharts BI)"]
```

### 🔄 Adaptive Feedback & Recovery Loops
1. **Planner Fallback Loop:** If the Google Gemini API is unconfigured or experiences provider errors, the Planner seamlessly falls back to a deterministic 5-task domain decomposition so the workflow never stalls.
2. **Search Recovery Loop:** When executing a research task, the Researcher starts with a `broad` search strategy. If fewer than `MIN_SOURCES_PER_TASK` (default: `2`) distinct sources are collected, the **Recovery Engine** automatically triggers an `authority_focused` retry targeting official reports and industry associations.
3. **Audit-Driven Re-Planning Loop:** The **Auditor** extracts numeric claims (`%`, `crore`, `million`, `billion`, `units`, `vehicles`, `sales`) and groups them by metric, unit, time period, and scope definition. If claims conflict by `>15%` or lack corroborating sources, the Auditor marks the originating task as `needs_research`, increments the `PlanRevision` version with an explicit rationale, and routes it back to the Researcher.

---

## 🛠️ Technology Stack

### 🖥️ Frontend (Analytics & Workspace UI)
| Technology | Version | Purpose |
| :--- | :--- | :--- |
| **Next.js (App Router)** | `16.4.5` | React framework with Turbopack for fast, modern client/server rendering |
| **React** | `19.3.0` | Component-driven interactive session workspace and state management |
| **TypeScript** | `^5.0` | End-to-end static typing for API contracts, sessions, audits, and metrics |
| **Tailwind CSS** | `^4.0` | Dark-mode slate UI styling and responsive dashboard layout |
| **Recharts** | `^3.10.1` | Interactive Bar & Pie charts for source coverage and claim quality distributions |

### ⚙️ Backend (Agent Orchestration & API)
| Technology | Version | Purpose |
| :--- | :--- | :--- |
| **Python** | `3.12+` | Core runtime for multi-agent services, rule-assisted auditing, and reporting |
| **FastAPI** | `>=0.115` | High-performance async REST API with automatic OpenAPI/Swagger documentation |
| **Pydantic & Settings** | `>=2.6` | Strict request/response schema validation and `.env` configuration management |
| **SQLAlchemy (ORM)** | `>=2.0` | Declarative relational mapping with eager loading (`selectinload`) |
| **SQLite** | `3.x` | Zero-configuration persistent memory for sessions, tasks, evidence, and audits |
| **Google GenAI SDK** | `>=1.0` | `gemini-flash-lite-latest` integration for structured JSON task decomposition |
| **Tavily Python SDK** | `>=0.5` | Advanced-depth web search and excerpt extraction for research tasks |
| **python-docx** | `>=1.1` | Automated generation of formatted, source-cited `.docx` intelligence reports |
| **Pytest & HTTPX** | `>=8.0` | Comprehensive test suite covering planning, execution, auditing, and reporting |

---

## ✨ Key Features & Member Ownership

The repository is structured around three tightly integrated feature boundaries:

| Module | Owner | Core Capabilities |
| :--- | :---: | :--- |
| **1. Adaptive Planner & Research Executor** | **Member 1** | • Decomposes business questions into 4–7 prioritized tasks via Gemini.<br>• Executes targeted Tavily web searches and deduplicates source URLs.<br>• Logs every `SearchAttempt` (strategy, result count, status, error).<br>• Performs automatic authority-focused retries when source counts are low. |
| **2. Evidence Verification & Conflict Engine** | **Member 2** | • Extracts structured numeric claims, units, time periods (`FY2024`, etc.), and scope definitions.<br>• Evaluates comparable claims for **Corroboration** (`≤15%` variance), **Conflict** (`>15%` variance), **Evidence Gaps**, and **Context Differences**.<br>• Computes explainable **Quality Scores (0–100)** based on domain authority (`.gov.in`, `.org`, `.edu`), recency, relevance, and corroboration. |
| **3. Persistent Memory & Business Intelligence** | **Member 3** | • Persists full session state in SQLite (`ResearchSession`, `ResearchTask`, `EvidenceItem`, `AuditRun`, `Claim`, `PlanRevision`, `AgentEvent`, `ReportArtifact`).<br>• Enables zero-duplication session resumption after server restarts.<br>• Renders Recharts BI visualizations and exports cited Word (`.docx`) reports. |

---

## 📂 Project Structure

```text
Autonomous-Multi-Source-Market-Research-Business-Intelligence-Agent/
├── .env.example                     # Template for backend environment variables
├── README.md                        # Project documentation
├── docs/
│   └── build_academic_report.py     # Script to generate the academic project report (.docx)
├── backend/
│   ├── requirements.txt             # Python dependencies
│   ├── app/
│   │   ├── main.py                  # FastAPI app factory, CORS, and /health endpoint
│   │   ├── config.py                # Pydantic settings & environment configuration
│   │   ├── api/
│   │   │   └── research.py          # Versioned REST endpoints (/api/v1/research-sessions)
│   │   ├── db/
│   │   │   ├── database.py          # SQLAlchemy engine & session dependency
│   │   │   └── models.py            # 9 persistent relational models
│   │   ├── schemas/
│   │   │   ├── research.py          # Session, Task, PlanRevision, and Event schemas
│   │   │   ├── audit.py             # AuditRun, Claim, and Finding schemas
│   │   │   └── dashboard.py         # Recharts dashboard metric schemas
│   │   └── services/
│   │       ├── planner.py           # Gemini task decomposition + offline fallback
│   │       ├── research_service.py  # Session lifecycle, Tavily search & recovery logic
│   │       ├── auditor.py           # Regex/rule-assisted claim extraction & conflict audit
│   │       ├── dashboard.py         # Aggregation of task & quality score metrics
│   │       └── report_generator.py  # Cited DOCX business intelligence report builder
│   └── tests/                       # 6 Pytest suites for health, sessions, search, audit, BI, DOCX
└── frontend/
    ├── package.json                 # Next.js 16, React 19, Tailwind v4, Recharts dependencies
    ├── next.config.ts               # Turbopack & CSS loader configuration
    └── src/
        ├── app/                     # Next.js App Router layout, page, and global styles
        └── components/
            └── session-workspace.tsx # Interactive research dashboard & audit viewer
```

---

## 🔌 API Reference

All endpoints are prefixed with `/api/v1`. Interactive Swagger documentation is available at `http://localhost:8000/docs` when the backend is running.

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/v1/health` | Health check returning service status and API version (`v1`). |
| `POST` | `/api/v1/research-sessions` | Create a new research session and generate the initial prioritized task plan. |
| `GET` | `/api/v1/research-sessions` | List all saved research sessions ordered by most recently updated. |
| `GET` | `/api/v1/research-sessions/{id}` | Retrieve full session details including tasks, search attempts, plan revisions, and events. |
| `GET` | `/api/v1/research-sessions/{id}/dashboard` | Retrieve aggregated task status counts, source coverage, and quality distribution for charts. |
| `POST` | `/api/v1/research-sessions/{id}/resume` | Mark an interrupted session as `in_progress` without repeating completed tasks. |
| `POST` | `/api/v1/research-sessions/{id}/run` | Execute Tavily web research for the next `max_tasks` pending/needs_research tasks. |
| `POST` | `/api/v1/research-sessions/{id}/audit` | Run the Evidence Auditor over collected sources, extract claims, and flag conflicts/gaps. |
| `GET` | `/api/v1/research-sessions/{id}/report.docx` | Generate and download a cited Microsoft Word (`.docx`) intelligence report. |

<details>
<summary><b>📌 Example Request: Create a Research Session</b></summary>

```bash
curl -X POST "http://localhost:8000/api/v1/research-sessions" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Assess opportunities and risks in the Indian EV market."
  }'
```
</details>

---

## 🚀 Getting Started

### Prerequisites
- **Python** `3.12+`
- **Node.js** `20+` and **npm**
- *(Optional for live AI planning & web search)* **Google Gemini API Key** and **Tavily API Key**

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/Saurya-0301/Autonomous-Multi-Source-Market-Research-Business-Intelligence-Agent.git
cd Autonomous-Multi-Source-Market-Research-Business-Intelligence-Agent
```

### 2️⃣ Configure Environment Variables
Copy `.env.example` to `backend/.env` and add your server-side API keys:

```bash
cp .env.example backend/.env
```

```ini
# backend/.env
GEMINI_API_KEY=your_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
GEMINI_MODEL=gemini-flash-lite-latest
MIN_SOURCES_PER_TASK=2
MAX_RESEARCH_ATTEMPTS=2
DATABASE_URL=sqlite:///./research_agent.db
FRONTEND_ORIGIN=http://localhost:3000
```
> 🔒 **Security Note:** Keep API keys strictly inside `backend/.env`. Never expose them in `frontend/.env.local` or with a `NEXT_PUBLIC_` prefix.

### 3️⃣ Setup & Start the Backend (FastAPI)

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app --port 8000
```

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app --port 8000
```

### 4️⃣ Setup & Start the Frontend (Next.js)
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```

### 5️⃣ Access the Application
- 📊 **Frontend Dashboard:** [http://localhost:3000](http://localhost:3000)
- 🩺 **API Health Check:** [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
- 📚 **Interactive Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🧪 Testing & Verification

Run the automated backend test suite (covering health checks, session persistence, search execution, recovery retries, claim auditing, dashboard metrics, and DOCX export) and frontend build checks:

```bash
# Run Backend Pytest Suite
cd backend
pytest

# Run Frontend Linting & Production Build
cd ../frontend
npm run lint
npm run build
```

---

## 📊 Five-Day MVP Roadmap

| Milestone | Deliverable | Status |
| :---: | :--- | :---: |
| **Day 1** | Runnable Next.js frontend & FastAPI backend, safe environment configuration, health check test | ✅ Completed |
| **Day 2** | SQLite relational models, persistent research tasks, initial plan revisions, and session workspace | ✅ Completed |
| **Day 3** | Google Gemini planner, Tavily source collection, persisted search attempts, and recovery retries | ✅ Completed |
| **Day 4** | Rule-assisted Evidence Auditor, conflict/corroboration scoring, Recharts BI, and cited DOCX export | ✅ Completed |
| **Day 5** | End-to-end Indian EV market intelligence demonstration and academic report generation | ✅ Completed |

---

<div align="center">
  <sub>Built as an original evidence-first multi-agent MVP inspired by Plan-and-Act and long-horizon agent architectures.</sub>
</div>
