<div align="center">

# 🧠 MarketMind AI

### **Autonomous Market Intelligence & Strategic Decision Platform**

*Transform complex business questions into evidence-verified market intelligence, knowledge graphs, quantitative analytics, scored opportunities, and 16-section cited DOCX/PDF reports.*

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16.4-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![React 19](https://img.shields.io/badge/React-19.3-61DAFB?style=for-the-badge&logo=react&logoColor=000000)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![SQLAlchemy 2.0](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Recharts](https://img.shields.io/badge/Recharts-3.10-22B5BF?style=for-the-badge)](https://recharts.org/)
[![Groq / Gemini](https://img.shields.io/badge/LLM-Groq_%7C_Gemini-F55036?style=for-the-badge)](https://groq.com/)
[![Tavily](https://img.shields.io/badge/Search-Tavily_Live-2563EB?style=for-the-badge)](https://tavily.com/)
[![n8n Workflow](https://img.shields.io/badge/Automation-n8n_Workflow-EA4B71?style=for-the-badge&logo=n8n&logoColor=white)](workflows/README.md)
[![Pytest](https://img.shields.io/badge/Tests-37_Passing-22C55E?style=for-the-badge&logo=pytest&logoColor=white)](#-testing--verification)

<p>
  <a href="#-live-platform-screenshots">Screenshots</a> •
  <a href="#-why-marketmind-ai">Why MarketMind AI</a> •
  <a href="#-complete-technology-stack-explained">Tech Stack Explained</a> •
  <a href="#-system-architecture">Architecture</a> •
  <a href="#-n8n-workflow-automation">n8n Workflow</a> •
  <a href="#-api-reference-apiv1">API Reference</a> •
  <a href="#-quick-start">Quick Start</a>
</p>

</div>

---

## 🌟 Why MarketMind AI?

Most AI research tools are either **stateless chat wrappers** or **brittle linear prompt chains** (`Planner → Search → Summary`) that hallucinate numbers, hide conflicting statistics, and lose context across runs.

**MarketMind AI** is engineered as a **Knowledge-Centric, Feedback-Driven Autonomous Intelligence Platform** that works across **any industry** (Electric Vehicles, AI, FinTech, Healthcare, Renewable Energy, SaaS, E-Commerce, Telecom, Manufacturing):

- **Decision-First Intent Modeling** — Converts open-ended questions into structured `ResearchSpecification` contracts (`research_type`, `industry`, `geography`, `time_horizon`, `decision`, `objectives`, `competitors`) before searching.
- **Fault-Tolerant Signal Acquisition** — Pluggable `SourceAdapter` registry (Live Tavily Search, Web Extractor, Company Sites, Public Reports, plus explicit `[MOCK]` mode) with SSRF protection, URL canonicalization, HTML cleaning, and deduplication.
- **Unified Polyglot Knowledge Layer** — Combines relational persistence (**SQLite / PostgreSQL**), an entity-relationship **Knowledge Graph** (**Neo4j / Local Graph**), and cross-session **Semantic Vector Search** (**Qdrant / Local Cosine Index**).
- **Deterministic Python Quantitative Analytics** — Never lets an LLM hallucinate arithmetic; computes TAM/SAM/SOM, CAGR, trend lifecycle stages, competitor benchmarks, and guarded linear forecasts in Python.
- **Source-Independence Confidence Engine** — Detects syndicated duplicates and preserves statistical contradictions (`>15%` variance) explicitly instead of silently averaging them away.
- **Bounded Autonomous Feedback Loop** — Evaluates evidence gaps, prioritizes them by `(decision_criticality × severity) / cost`, and autonomously replans within strict `ResearchBudget` limits.
- **16-Section Cited DOCX & PDF Reports** — Generates executive dossiers with clickable/canonical `[S1]`–`[Sn]` references and explicit epistemic labels (`[FACT]`, `[ESTIMATE]`, `[PREDICTION]`, `[AI INTERPRETATION]`, `[ASSUMPTION]`).

---

## 📸 Live Platform Screenshots

### 1. Research Intake Workspace & Decision-First Specification
> Live provider status (`API READY`, `Live Providers Active`), 10-phase module indicators, domain-independent research intake, and structured intent specification.

![MarketMind AI Hero and Research Intake Workspace](docs/screenshots/01-hero-and-intake.png)

### 2. Executive Intelligence Command Center
> 8 real-time KPI cards, Claim Verification Distribution donut chart, Opportunity Score Factor Breakdown bar chart, one-click **⚡ Run Full Autonomous Pipeline**, and instant **DOCX / PDF** export actions.

![MarketMind AI Executive Intelligence Dashboard](docs/screenshots/02-executive-dashboard.png)

### 3. Interactive Knowledge Graph Explorer
> Entity filtering (`market`, `company`, `technology`, `policy`, `investor`) and directed relationship mapping (`OPERATES_IN`, `COMPETES_WITH`, `ENABLES`, `AFFECTS`, `SUPPORTED_BY`).

![MarketMind AI Interactive Knowledge Graph Explorer](docs/screenshots/03-knowledge-graph-explorer.png)

### 4. 16-Section Cited Report Generator & Export History
> Blueprint of all 16 structured sections, epistemic classification tags, and persisted DOCX/PDF generation history with file sizes and data-limitation indicators.

![MarketMind AI 16-Section Cited Report Export](docs/screenshots/04-reports-and-export.png)

### 5. Strategic Decision Intelligence (Opportunities, Risks, Scenarios & Recommendations)
> Multi-factor explainable opportunity scoring (`0–100`), categorized risk matrix with mitigations, optimistic/base/pessimistic scenarios, and prioritized recommendations.

![MarketMind AI Strategic Decision Intelligence](docs/screenshots/05-strategic-decisions.png)

---

## 🛠️ Complete Technology Stack Explained

Every library and service in MarketMind AI was chosen for a specific architectural responsibility — with **zero-setup local fallbacks** and **full Docker production parity**.

### 🖥️ Frontend — Intelligence Presentation Layer

| Technology | Version | Role & Why It Was Chosen |
| :--- | :--- | :--- |
| **Next.js (App Router)** | `16.4.5` | Full-stack React framework with **Turbopack** (`workerThreads` runtime strategy) for instant HMR, modular route layouts, and optimized production builds. |
| **React** | `19.3.0` | Powers the interactive 8-tab Executive Command Center, live state transitions, clickable source explorer, and follow-up Q&A session investigator. |
| **TypeScript** | `^5.0` | Strict end-to-end static typing across all 24+ API contracts (`src/types/research.ts`), preventing frontend/backend payload drift. |
| **Tailwind CSS** | `^4.0` | Utility-first dark-mode executive BI design system with responsive grids, semantic status badges, and zero CSS bloat. |
| **Recharts** | `^3.10.1` | Declarative SVG charting library rendering Claim Verification Pie charts, Opportunity Factor Horizontal Bar charts, Trend Radar charts, and Competitor Presence benchmarks. |
| **ESLint 9** | `^9` | Automated static code quality and React hooks enforcement (`eslint-config-next`). |

---

### ⚙️ Backend — Autonomous Orchestration & REST Gateway

| Technology | Version | Role & Why It Was Chosen |
| :--- | :--- | :--- |
| **Python** | `3.12+` | Core runtime uniting async API orchestration, regex/NLP extraction, deterministic statistical analytics, and document generation. |
| **FastAPI** | `>=0.115` | High-performance async REST framework providing versioned `/api/v1` endpoints, dependency injection, automatic OpenAPI/Swagger docs, and streaming binary downloads. |
| **Uvicorn** | `>=0.30` | Lightning-fast ASGI server powering local `--reload` development and production container workloads. |
| **Pydantic v2 & `pydantic-settings`** | `>=2.6` | Strict request/response schema validation, typed `.env` loading, secret redaction, and safe readiness flags (`configured_integrations()`). |
| **HTTPX** | `>=0.27` | Modern sync/async HTTP client powering Groq/OpenAI-compatible LLM calls, external web page extraction, and FastAPI `TestClient` integration tests. |

---

### 🤖 AI, LLM & Live Web Signal Acquisition

| Technology | Role & Why It Was Chosen |
| :--- | :--- |
| **Groq API (`llama-3.3-70b-versatile`)** | Ultra-low-latency OpenAI-compatible LLM provider for structured JSON intent classification and decision-aligned task planning (auto-detected via `GROQ_API_KEY` or `gsk_` prefix). |
| **Google Gemini (`google-genai >=1.0`)** | Native Google GenAI SDK support (`gemini-flash-lite-latest` / `gemini-2.5-flash`) with automatic fallback to deterministic classifiers so workflows never stall on quota errors. |
| **OpenAI-Compatible Gateway (`LLM_BASE_URL`)** | Universal JSON completion adapter (`backend/app/core/llm_client.py`) supporting OpenRouter, Ollama (local), DeepSeek, Mistral, or OpenAI without code changes. |
| **Tavily Search API (`tavily-python >=0.5`)** | Purpose-built AI search engine retrieving real-time authoritative web articles, titles, canonical URLs, and clean content excerpts — automatically falling back to clearly labeled `[MOCK]` sources when keys are unset. |

---

### 🗄️ Polyglot Knowledge Layer & Persistence

| Technology | Role & Local / Production Strategy |
| :--- | :--- |
| **SQLAlchemy 2.0 ORM** | Declarative relational data layer managing all `mm_*` tables (sessions, specifications, iterations, tasks, state events, sources, documents, claims, evidence, metrics, trends, competitors, insights, opportunities, risks, recommendations, scenarios, reports). |
| **SQLite / PostgreSQL 16** | Zero-setup **SQLite** for instant local dev & `pytest`; **PostgreSQL 16** via Docker Compose for production ACID concurrency. |
| **Neo4j 5 / Local Graph Store** | Stores directed business relationships (`Company —[COMPETES_WITH]→ Company`, `Technology —[ENABLES]→ Product`, `Policy —[AFFECTS]→ Market`) with an in-process graph fallback when Neo4j is unconfigured. |
| **Qdrant / Local Cosine Vector Store** | Indexes source excerpts and claims for **cross-session semantic retrieval** (`GET /api/v1/research/knowledge/search`), using an embedded TF-IDF cosine vector engine locally when Qdrant is absent. |
| **Redis 7** | Optional distributed cache & rate-limit backend in Docker Compose (backed by an in-memory sliding-window rate limiter locally). |

---

### 📊 Quantitative Analytics, Reporting & Automation

| Technology | Role & Why It Was Chosen |
| :--- | :--- |
| **Deterministic Python Analytics Engine** | Custom statistical modules (`market_sizing.py`, `trend_analyzer.py`, `competitor_analyzer.py`, `evaluator.py`) computing CAGR, TAM/SAM/SOM, linear regression R² forecasting (with insufficiency guardrails), and source-independence confidence scores. |
| **`python-docx` (`>=1.1`)** | Programmatically builds formatted Microsoft Word (`.docx`) executive intelligence dossiers with structured tables, headings, `[S1]`–`[Sn]` citations, and epistemic tags. |
| **Pure-Python PDF 1.4 Engine** | Zero-dependency multi-page PDF writer (`pdf_exporter.py`) generating valid `%PDF-1.4` reports with line wrapping, page footers, and cross-reference tables—no Cairo/WeasyPrint system C libraries needed. |
| **n8n Workflow Automation** | Importable 20-node workflow ([workflows/marketmind_ai_complete_demo.n8n.json](workflows/marketmind_ai_complete_demo.n8n.json)) orchestrating health checks, research loops (`IF` gap branching), follow-up Q&A, and parallel PDF/DOCX binary exports. |
| **Docker & Docker Compose** | Multi-stage `backend/Dockerfile` and `frontend/Dockerfile` with `HEALTHCHECK` probes plus a 6-service `docker-compose.yml` (`postgres`, `redis`, `neo4j`, `qdrant`, `backend`, `frontend`). |
| **Pytest (`>=8.0`)** | 37 automated unit, integration, multi-industry E2E, restart-resilience, and security tests across all 10 phases. |

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    UI["Layer 1 & 12: Next.js 16 Intelligence Command Center<br/>(8 Tabs: Overview · Market · Competitors · Opportunities · Evidence · KG · Q&A · Reports)"]
    API["FastAPI Versioned Gateway (/api/v1)<br/>X-API-Key Auth · Rate Limiter · Security Headers · Telemetry (/health/metrics)"]

    subgraph Control["Control & Decision Plane"]
        INTENT["Layer 2: Intent & Decision Engine<br/>Groq / Gemini / Deterministic → ResearchSpecification"]
        LOOP["Layer 10: Autonomous Research Feedback Loop<br/>Gap Prioritization · ResearchBudget Guardrails · Replanning"]
        STRAT["Layer 11: Strategic Decision Intelligence<br/>0–100 Opportunity Scores · Risks · Scenarios · Recommendations"]
    end

    subgraph Acquisition["Signal Acquisition & Data Pipeline"]
        ADAPT["Layer 4: SourceAdapter Registry<br/>Tavily Live · Web Extractor · Company Sites · Public Reports · Mock"]
        PIPE["Layer 5: Fault-Tolerant Pipeline<br/>SSRF Guard → Clean → Canonicalize → Deduplicate → Extract"]
    end

    subgraph Knowledge["Unified Knowledge & Quantitative Plane"]
        SQL[("PostgreSQL / SQLite<br/>Relational Persistence")]
        GRAPH[("Neo4j / Local KG<br/>Entities & Edges")]
        VEC[("Qdrant / Cosine Store<br/>Cross-Session Semantic Search")]
        ANAL["Layers 7–9: Python Analytics · Trend Radar · Confidence Engine"]
    end

    REPORT["Layer 13: 16-Section Cited Report Exporter (DOCX & PDF)"]
    N8N["n8n End-to-End Orchestration Workflow"]

    UI <-->|REST / JSON & Binary Downloads| API
    N8N <-->|HTTP / Webhook Automation| API
    API --> INTENT --> LOOP
    LOOP --> ADAPT --> PIPE
    PIPE --> SQL & GRAPH & VEC
    SQL & GRAPH & VEC --> ANAL
    ANAL --> LOOP
    ANAL --> STRAT --> API
    SQL & STRAT --> REPORT
```

### Autonomous Research State Machine

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> SPECIFYING: Parse business decision
    SPECIFYING --> PLANNING: ResearchSpecification validated
    PLANNING --> PLANNED: Prioritized tasks generated
    PLANNED --> RESEARCHING: Signal acquisition started
    RESEARCHING --> PROCESSING: Raw sources deduplicated
    PROCESSING --> ANALYZING: KG, claims & vectors built
    ANALYZING --> EVALUATING: Analytics & confidence scored
    EVALUATING --> REPLANNING: Gaps found & budget remaining
    REPLANNING --> RESEARCHING: Follow-up tasks dispatched
    EVALUATING --> SYNTHESIZING: Stop threshold or budget met
    SYNTHESIZING --> COMPLETED: Decisions & reports ready
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete 22-entity data model and subsystem interface contracts.

---

## 🔄 n8n Workflow Automation

An importable **20-node n8n workflow** is included in [workflows/marketmind_ai_complete_demo.n8n.json](workflows/marketmind_ai_complete_demo.n8n.json) (see [workflows/README.md](workflows/README.md)):

1. **Stage 1 (Intake & Health):** Configures query/industry/competitors and verifies `GET /api/v1/health/ready`.
2. **Stage 2 (Intent, Acquisition & Knowledge):** Calls `POST /research` → `POST /acquire` → `POST /knowledge/build`.
3. **Stage 3 (Analytics & Autonomous Loop):** Calls `POST /recalculate` → `GET /evaluation` → **`IF` node (`should_stop == false`)** → conditionally triggers `POST /continue`.
4. **Stage 4 (Strategic Synthesis & Parallel Fan-Out):** Calls `POST /synthesize` and fans out simultaneously to Dashboard KPIs, Follow-Up Q&A (`POST /ask`), binary **PDF** export, and binary **DOCX** export.

---

## 🔌 API Reference (`/api/v1`)

Interactive Swagger UI is served at `http://localhost:8000/docs`.

### Observability & System Health
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/v1/health` | Stable v1 health contract |
| `GET` | `/api/v1/health/live` | Process liveness probe |
| `GET` | `/api/v1/health/ready` | Database (`SELECT 1`) & live provider readiness (`groq`, `gemini`, `tavily`) |
| `GET` | `/api/v1/health/metrics` | Request volume, route latency, DB entity counts & security posture |

### MarketMind Autonomous Intelligence Endpoints
| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/api/v1/research` | Run Intent Engine, persist `ResearchSpecification`, and plan Iteration 1 tasks |
| `GET` | `/api/v1/research` | List saved MarketMind research sessions |
| `GET` | `/api/v1/research/{id}` | Retrieve full specification, tasks, iterations, and state transition audit log |
| `GET` | `/api/v1/research/{id}/status` | Inspect state-machine status, allowed transitions, and budget consumption |
| `POST` | `/api/v1/research/{id}/acquire` | Acquire, clean, and deduplicate web signals via `SourceAdapter` registry |
| `GET` | `/api/v1/research/{id}/sources` | List canonicalized sources, credibility scores, and acquisition attempts |
| `POST` | `/api/v1/research/{id}/knowledge/build` | Extract claims, entities, Knowledge Graph edges, signals, and vector chunks |
| `GET` | `/api/v1/research/{id}/claims` | Inspect verified, conflicting, and unsupported claims with evidence links |
| `GET` | `/api/v1/research/{id}/knowledge-graph` | Retrieve entity nodes and directed relationship edges |
| `GET` | `/api/v1/research/{id}/signals` | List classified market signals and sentiments |
| `GET` | `/api/v1/research/knowledge/search` | Cross-session semantic vector search |
| `POST` | `/api/v1/research/{id}/recalculate` | Re-run Python quantitative analytics, trends, competitors, insights, and confidence |
| `GET` | `/api/v1/research/{id}/analytics` | Retrieve market sizing, CAGR, trend stages, and guarded forecasts |
| `GET` | `/api/v1/research/{id}/competitors` | Retrieve structured competitor benchmark profiles |
| `GET` | `/api/v1/research/{id}/insights` | Retrieve evidence-traceable insights |
| `GET` | `/api/v1/research/{id}/evaluation` | Evaluate coverage, prioritized evidence gaps, and stop criteria |
| `POST` | `/api/v1/research/{id}/continue` | Execute bounded autonomous feedback cycles |
| `POST` | `/api/v1/research/{id}/synthesize` | Generate opportunities, risks, scenarios, and recommendations |
| `GET` | `/api/v1/research/{id}/opportunities` | Retrieve scored opportunities (`0–100`) and categorized risk register |
| `GET` | `/api/v1/research/{id}/recommendations` | Retrieve prioritized recommendations and optimistic/base/pessimistic scenarios |
| `GET` | `/api/v1/research/{id}/dashboard-overview` | Retrieve consolidated KPIs and Recharts data series |
| `POST` | `/api/v1/research/{id}/ask` | Ask evidence-grounded follow-up questions against session memory |
| `POST` | `/api/v1/research/{id}/export` | Download 16-section cited DOCX or PDF report (`{"format": "docx" \| "pdf"}`) |
| `GET` | `/api/v1/research/{id}/reports` | List persisted DOCX/PDF export metadata for a session |

*(Legacy `/api/v1/research-sessions/*` routes remain mounted for backward compatibility.)*

---

## 🚀 Quick Start

### Option A — Local Development (Zero External Infra)

```bash
# 1. Configure backend environment (add GROQ_API_KEY or GEMINI_API_KEY + TAVILY_API_KEY for live mode)
cp .env.example backend/.env

# 2. Start FastAPI Backend (Terminal 1)
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app --port 8000

# 3. Start Next.js Frontend (Terminal 2)
cd frontend
npm install
npm run dev
```

Open **[http://localhost:3000](http://localhost:3000)** to launch the MarketMind Intelligence Workspace.

> **No API keys yet?** Leave keys blank to run immediately in explicit **Mock Mode** (`[MOCK]` labeled sources). Add `GROQ_API_KEY` (or `GEMINI_API_KEY`) + `TAVILY_API_KEY` in `backend/.env` to switch automatically to **Live Providers Active**.

### Option B — Full-Stack Docker Compose (PostgreSQL + Neo4j + Qdrant + Redis)

```bash
cp .env.example backend/.env
docker compose up --build -d
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production hardening, `X-API-Key` authentication, observability probes, and troubleshooting.

---

## 🧪 Testing & Verification

```bash
# Backend unit, integration, multi-industry E2E, restart-resilience & security suite (37 tests)
cd backend && .venv/bin/python -m pytest -v

# Frontend ESLint & TypeScript/Next.js production build
npm --prefix frontend run lint && npm --prefix frontend run build
```

---

## 📂 Project Structure

```text
├── .env.example                     # Safe environment variable template
├── docker-compose.yml               # Full-stack Postgres + Redis + Neo4j + Qdrant + API + UI
├── docs/
│   ├── ARCHITECTURE.md              # 11-layer design, 22-entity schema & state machine
│   ├── DEPLOYMENT.md                # Production runbook, probes & security checklist
│   └── screenshots/                 # Live UI screenshots embedded in README
├── workflows/
│   ├── marketmind_ai_complete_demo.n8n.json  # Importable 20-node n8n workflow
│   └── README.md                    # n8n import & Cloud tunnel guide
├── backend/
│   ├── Dockerfile                   # Production FastAPI container with HEALTHCHECK
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                  # App factory, CORS, security headers & telemetry middleware
│   │   ├── core/                    # config, llm_client (Groq/Gemini), limits, security, observability
│   │   ├── database/                # SQLAlchemy engine factory (SQLite/PostgreSQL)
│   │   ├── models/                  # Relational ORM models (mm_* tables)
│   │   ├── intelligence/            # Intent, Planner, Adapters, Pipeline, KG, Analytics, Loop, Strategy, Reports
│   │   ├── services/                # Application orchestration services
│   │   └── api/routes/              # /health/* and /research/* versioned endpoints
│   └── tests/                       # 37 automated tests covering Phases 1–10 + legacy baseline
└── frontend/
    ├── Dockerfile                   # Multi-stage Next.js production container with HEALTHCHECK
    └── src/
        ├── app/                     # Next.js App Router entry & layout
        ├── components/              # Executive Dashboard, Intake, KG, Analytics, Loop, Strategy panels
        ├── services/                # Typed REST & binary export clients
        ├── lib/                     # API fetch client & safe external URL validation
        └── types/                   # Full TypeScript domain contracts
```

---

## 📊 10-Phase Delivery Roadmap

| Phase | Milestone | Status |
| :---: | :--- | :---: |
| **1** | Foundation (`core/`, `database/`, health/live/ready, Docker, UI shell) | ✅ Verified |
| **2** | Research Session, Intent & Decision Engine, State Machine | ✅ Verified |
| **3** | Signal Acquisition Adapters & Fault-Tolerant Data Pipeline | ✅ Verified |
| **4** | Unified Knowledge Layer (SQL + Knowledge Graph + Cross-Session Vector Search) | ✅ Verified |
| **5** | Quantitative Analytics, Trend Radar, Insights & Source-Independence Confidence Engine | ✅ Verified |
| **6** | Bounded Autonomous Research Feedback Loop & Dynamic Replanning | ✅ Verified |
| **7** | Strategic Decision Intelligence (Opportunities, Risks, Scenarios, Recommendations) | ✅ Verified |
| **8** | 8-Tab Executive Intelligence Command Center & Evidence-Grounded Follow-Up Q&A | ✅ Verified |
| **9** | 16-Section Cited DOCX & PDF Report Generator + Export History | ✅ Verified |
| **10** | Runtime Telemetry (`/health/metrics`), Security Headers, Multi-Industry E2E Tests & n8n Workflow | ✅ Verified |
