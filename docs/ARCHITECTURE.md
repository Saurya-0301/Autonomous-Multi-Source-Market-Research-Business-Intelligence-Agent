# MarketMind AI — Architecture & Engineering Specification

> **Platform:** MarketMind AI — Autonomous Market Intelligence & Strategic Decision Platform  
> **Status:** Phase 10 — Production Ready (All 10 Phases Complete & Verified)  
> **Initial Demonstration Domain:** Indian Electric Vehicle (EV) Market (Domain-Independent Core)

---

## 1. Architecture Analysis

MarketMind AI is designed as a **knowledge-centric, feedback-driven autonomous intelligence platform**, rather than a linear prompt chain (`Planner -> Researcher -> Auditor -> Report`) or a conversational wrapper.

The 11-layer system separates responsibilities across distinct planes:
1. **Interaction & Presentation Plane** (`Layer 1`, `Layer 12`, `Layer 13`): Structured research intake (industry, geography, horizon, objectives, competitors), multi-view intelligence workspace, and multi-format cited exports (DOCX/PDF).
2. **Reasoning & Control Plane** (`Layer 2`, `Layer 10`, `Layer 11`): Decision-first intent specification (`ResearchSpecification`), autonomous gap evaluation (`ResearchStateEvaluator`), bounded iterative replanning, and strategic decision synthesis (opportunities, risks, scenarios, recommendations).
3. **Acquisition & Processing Plane** (`Layer 4`, `Layer 5`): Pluggable `SourceAdapter` connectors feeding a fault-tolerant extraction, normalization, deduplication, entity/claim extraction, and signal detection pipeline.
4. **Unified Knowledge & Analytics Plane** (`Layer 6`, `Layer 7`, `Layer 8`, `Layer 9`): Polyglot persistence (Relational SQL + Neo4j Graph + Qdrant/Chroma Vectors), deterministic Python quantitative analytics, pattern-based insight discovery, and multi-factor confidence scoring with source-lineage tracking.

---

## 2. Potential Architectural Weaknesses & Mitigations

| # | Architectural Weakness | Risk / Failure Mode | Mitigation Strategy |
|---|---|---|---|
| 1 | **Infrastructure Sprawl in Early Development** | Requiring PostgreSQL + Neo4j + Qdrant + Redis + Celery locally blocks onboarding and CI tests. | Use repository/store abstractions (`Protocol` interfaces) with zero-setup local defaults (SQLite, in-memory/NetworkX graph fallback, local Chroma/in-memory vector store, in-process task runner) and Docker Compose for full-stack parity. |
| 2 | **Circular Reasoning in Autonomous Feedback Loops** | Re-queuing low-confidence tasks indefinitely wastes tokens, API quota, and wall-clock time. | Enforce hard `ResearchBudget` guardrails (`max_iterations`, `max_tasks`, `max_tokens`, `max_duration_seconds`, `max_retries_per_task`) and require diminishing-gain stop conditions. |
| 3 | **Echo-Chamber Corroboration ("False Independence")** | Multiple news syndications quoting the same press release or primary report appear as "5 independent sources." | Track canonical source origin, URL/domain similarity, and `REPRODUCES`/`CITES` lineage edges in the Knowledge Graph; count *independent* root publishers during confidence scoring. |
| 4 | **LLM Quantitative Hallucination** | Relying on LLMs to compute CAGR, TAM/SAM/SOM, or forecasts yields arithmetic errors and ungrounded precision. | Enforce strict separation: LLMs extract candidate values/assumptions; deterministic Python (`numpy`/`pandas`/`scipy` or pure Python statistical modules) computes all metrics, variance, and uncertainty intervals. |
| 5 | **Entity & Metric Mismatch Across Sources** | Comparing FY2024 2-wheeler sales with CY2024 total EV registrations triggers false contradiction alerts. | Normalize metrics against `(metric_key, unit, period, scope/segment)` tuples before flagging conflicts; classify misaligned scopes as `context_difference`. |
| 6 | **Single-Source Pipeline Poisoning / Scraping Failures** | One blocked URL or malformed HTML page crashes an entire research batch. | Wrap every `SourceAdapter` and pipeline stage in per-item fault isolation, timeouts, SSRF URL validation, and dead-letter error recording. |
| 7 | **Unbounded API / Secret Exposure** | Calling third-party APIs from frontend or logging raw config leaks credentials. | Keep all external keys strictly server-side (`backend/.env`), attach a secret-redaction log filter, and provide explicit `mock_mode` labeling when keys are absent. |

---

## 3. Proposed Final Architecture

```mermaid
flowchart TB
    UI["Layer 1 & 12: Next.js Intelligence Interface<br/>(Dashboard, Market, Competitors, Trends, Opportunities, KG, Evidence, Reports)"]
    API["FastAPI Versioned Gateway (/api/v1)<br/>Auth · Rate Limits · Validation · Request Context"]

    subgraph Control["Control & Decision Plane"]
        INTENT["Layer 2: Intent & Decision Engine<br/>Query → ResearchSpecification"]
        LOOP["Layer 10: Autonomous Research Feedback Loop<br/>ResearchStateEvaluator · Budgets · Stop Conditions"]
        STRAT["Layer 11: Strategic Decision Intelligence<br/>Opportunity Scoring · Risks · Scenarios · Recommendations"]
    end

    subgraph Acquisition["Acquisition & Processing Plane"]
        ADAPT["Layer 4: SourceAdapter Registry<br/>Tavily · Web Extractor · Company Sites · Public Reports · Mock"]
        PIPE["Layer 5: Fault-Tolerant Data Pipeline<br/>Clean → Normalize → Deduplicate → Entities → Claims → Signals"]
    end

    subgraph Knowledge["Layer 6: Unified Knowledge & Intelligence Plane"]
        PG[("PostgreSQL / SQLite<br/>Sessions, Tasks, Claims, Metrics")]
        NEO[("Neo4j Knowledge Graph<br/>Entities & Relationships")]
        VEC[("Qdrant / Chroma Vector DB<br/>Semantic Retrieval & Cross-Session Memory")]
        ANALYTICS["Layer 7: Python Analytics Engine<br/>TAM/SAM/SOM · CAGR · Trends · Forecasting"]
        INSIGHT["Layer 8: Insight Discovery Engine"]
        CONF["Layer 9: Confidence & Independence Engine"]
    end

    REPORT["Layer 13: Cited Report Exporter (DOCX / PDF)"]

    UI <-->|REST / JSON| API
    API --> INTENT --> LOOP
    LOOP -->|Dispatch Tasks| ADAPT --> PIPE
    PIPE --> PG & NEO & VEC
    PG & NEO & VEC --> ANALYTICS & INSIGHT & CONF
    ANALYTICS & INSIGHT & CONF --> LOOP
    ANALYTICS & INSIGHT & CONF --> STRAT --> API
    PG & STRAT --> REPORT
```

---

## 4. Technology Choices & Rationale

| Layer | Selected Technology | Rationale | Local MVP / Fallback Strategy |
|---|---|---|---|
| **Backend API** | Python 3.12+, FastAPI, Pydantic v2 | Async I/O, strict schema contracts, auto-generated OpenAPI docs, native ecosystem for AI and quantitative analytics. | Runs directly via `uvicorn`. |
| **Relational Store** | PostgreSQL + SQLAlchemy 2.0 + Alembic | ACID transactions, complex relational joins across 22 entities, JSONB support, production concurrency. | SQLite via SQLAlchemy engine factory for zero-setup local dev and `pytest`. |
| **Knowledge Graph** | Neo4j | Native graph traversal for multi-hop entity connections (`Company -> Produces -> Product`, `Claim -> SupportedBy -> Evidence`). | In-memory/JSON graph store implementing the same `KnowledgeGraphPort` interface when Neo4j is unconfigured. |
| **Vector Search** | Qdrant (or Chroma) | Metadata-filtered semantic search across historical sessions, source chunks, and claims. | Local embedded Chroma / TF-IDF cosine fallback when Qdrant is unconfigured. |
| **Task Queue & Cache** | Redis + Celery + LangGraph | Durable background execution for long-horizon research loops, rate-limit counters, and stateful agent graphs. | FastAPI `BackgroundTasks` / in-process async runner + in-memory sliding-window limiter when Redis is absent. |
| **LLM & Search** | Google Gemini API + Tavily Search API | Structured JSON intent/task decomposition and web search with content extraction. | Deterministic `mock_mode` with explicit `[MOCK]` labels when keys are missing. |
| **Reporting** | `python-docx` + WeasyPrint / ReportLab | Programmatic DOCX and PDF generation with structured tables, citations, and uncertainty notes. | `python-docx` active locally; PDF added in Phase 9. |
| **Frontend** | Next.js (App Router), React 19, TypeScript, Tailwind CSS v4, Recharts, TanStack Query, Zustand | Typed, modular intelligence dashboard with responsive layouts and interactive charts. | Next.js + Turbopack (`workerThreads` runtime strategy). |

---

## 5. MVP Scope vs. Full Platform Scope

- **Core MVP Scope (Phases 1–9 Vertical Slice):**
  - Domain-independent `ResearchSpecification` created from user query + optional industry/geography/horizon/competitors.
  - Pluggable `SourceAdapter` with Tavily + Web Page Extractor + Mock Adapter.
  - Fault-tolerant cleaning, deduplication, entity & numeric claim extraction.
  - Persistent relational database (SQLite local / PostgreSQL Docker), lightweight graph & semantic retrieval adapters.
  - Python quantitative metrics (growth/CAGR/market estimates where sourced), confidence scoring with source-independence adjustment, and bounded autonomous feedback loop (`max_iterations`, `max_tasks`).
  - Opportunity scoring, risks, base/optimistic/pessimistic scenarios, and cited DOCX/PDF export.
  - Multi-section intelligence dashboard (Overview, Market, Competitors, Trends, Opportunities, Knowledge Graph, Evidence, Activity, Reports).
- **Deferred Beyond Initial MVP (Post-Phase 10):**
  - Multi-tenant RBAC/OAuth SSO, scheduled continuous market monitoring cron jobs, SEC/MCA filing parsers, and real-time WebSocket token streaming.

---

## 6. Complete Folder Structure

```text
marketmind-ai/
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── ARCHITECTURE.md
│   └── build_academic_report.py
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini                  # (Added when migrations are initialized)
│   ├── migrations/
│   ├── app/
│   │   ├── main.py                  # FastAPI factory, middleware, error handlers, routers
│   │   ├── config.py                # Re-export shim for legacy imports
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic BaseSettings + secret redaction
│   │   │   ├── exceptions.py        # Typed domain exceptions & JSON error handlers
│   │   │   ├── limits.py            # ResearchBudget, RateLimitPolicy, SlidingWindowLimiter
│   │   │   ├── logging.py           # Structured logging + request_id context + secret filter
│   │   │   └── security.py          # API key verification, masking, SSRF URL validator
│   │   ├── database/
│   │   │   ├── base.py              # SQLAlchemy DeclarativeBase
│   │   │   └── session.py           # Engine factory (Postgres/SQLite) + SELECT 1 health check
│   │   ├── api/
│   │   │   ├── dependencies.py      # Shared DI (db session, settings, auth)
│   │   │   ├── routes/
│   │   │   │   ├── health.py        # /health, /health/live, /health/ready
│   │   │   │   └── research.py      # Phase 2+ research endpoints
│   │   │   └── schemas/             # Pydantic request/response contracts
│   │   ├── intelligence/            # Phase 2–7 modular intelligence engines
│   │   │   ├── intent_engine/
│   │   │   ├── decision_engine/
│   │   │   ├── signal_acquisition/
│   │   │   ├── data_pipeline/
│   │   │   ├── knowledge_layer/
│   │   │   ├── analytics/
│   │   │   ├── insight_discovery/
│   │   │   ├── confidence_engine/
│   │   │   ├── research_loop/
│   │   │   └── strategic_intelligence/
│   │   ├── models/                  # Relational ORM models
│   │   ├── repositories/            # Data access repositories
│   │   ├── services/                # Application orchestration services
│   │   ├── tasks/                   # Background / Celery workers
│   │   ├── integrations/            # Gemini, Tavily, Neo4j, Qdrant clients
│   │   └── utils/
│   └── tests/
└── frontend/
    ├── Dockerfile
    ├── next.config.ts
    ├── package.json
    └── src/
        ├── app/                     # App Router pages (dashboard, research, market, etc.)
        ├── components/              # Modular UI & visualization components
        ├── hooks/                   # Custom React Query / polling hooks
        ├── services/                # Typed API service modules
        ├── stores/                  # Zustand workspace state
        ├── types/                   # TypeScript interfaces mirroring backend schemas
        └── lib/                     # Shared fetch client & formatters
```

---

## 7. Database Schema (22 Core Entities)

All entities use UUID primary keys, `created_at` / `updated_at` UTC timestamps, indexed foreign keys, and explicit status fields rather than monolithic JSON blobs:

1. **`users`**: `id`, `email` (unique), `full_name`, `role`, `is_active`, `created_at`
2. **`research_sessions`**: `id`, `user_id` (FK -> `users.id`, nullable), `query`, `status`, `completion_score`, `overall_confidence`, `budget_json`, `created_at`, `updated_at`
3. **`research_specifications`**: `id`, `session_id` (FK, unique), `research_type`, `industry`, `geography`, `time_horizon`, `decision`, `objectives` (JSON array), `target_competitors` (JSON array), `analytical_methods` (JSON array)
4. **`research_iterations`**: `id`, `session_id` (FK), `iteration_number`, `trigger_reason`, `gaps_identified_count`, `tasks_created_count`, `status`, `started_at`, `completed_at`
5. **`research_tasks`**: `id`, `session_id` (FK), `iteration_id` (FK), `objective`, `title`, `description`, `task_type`, `priority`, `status`, `attempt_count`, `max_attempts`, `error_message`
6. **`sources`**: `id`, `canonical_url` (unique index), `domain`, `title`, `source_type`, `publisher`, `author`, `published_at`, `retrieved_at`, `credibility_score`, `origin_source_id` (self-FK for syndication tracking), `status`
7. **`source_documents`**: `id`, `source_id` (FK), `raw_content_hash` (index), `raw_content`, `cleaned_text`, `content_format`, `language`, `is_mock`, `retrieved_at`
8. **`market_signals`**: `id`, `session_id` (FK), `source_document_id` (FK), `signal_type`, `topic`, `summary`, `sentiment`, `signal_strength`, `detected_at`
9. **`entities`**: `id`, `session_id` (FK), `canonical_name` (index), `entity_type` (`company`, `product`, `technology`, `policy`, `investor`, `market`, `segment`), `attributes` (JSON)
10. **`entity_relationships`**: `id`, `session_id` (FK), `source_entity_id` (FK), `target_entity_id` (FK), `relation_type`, `evidence_id` (FK, nullable), `confidence`
11. **`claims`**: `id`, `session_id` (FK), `metric_key`, `claim_text`, `numeric_value`, `unit`, `period`, `scope_definition`, `claim_kind` (`fact`, `estimate`, `prediction`), `verification_status`, `confidence_score`, `independent_source_count`, `contradiction_count`
12. **`evidence`**: `id`, `source_id` (FK), `source_document_id` (FK), `research_task_id` (FK), `excerpt`, `published_at`, `relevance_score`, `quality_score`
13. **`claim_evidence`**: `id`, `claim_id` (FK), `evidence_id` (FK), `stance` (`supports`, `contradicts`, `contextualizes`), `notes` (Unique constraint on `(claim_id, evidence_id)`)
14. **`market_metrics`**: `id`, `session_id` (FK), `metric_name` (`TAM`, `SAM`, `SOM`, `CAGR`, `market_size`), `segment`, `geography`, `period`, `value`, `unit`, `is_estimated`, `methodology`, `confidence_score`
15. **`trends`**: `id`, `session_id` (FK), `name`, `description`, `stage` (`emerging`, `accelerating`, `mature`, `declining`), `mention_frequency`, `growth_rate`, `source_diversity`, `evidence_strength`
16. **`insights`**: `id`, `session_id` (FK), `title`, `description`, `category`, `impact`, `confidence`, `time_horizon`, `relevance`, `supporting_evidence_ids` (JSON)
17. **`opportunities`**: `id`, `session_id` (FK), `title`, `description`, `overall_score`, `demand_score`, `growth_score`, `competition_intensity`, `entry_barrier_score`, `regulatory_score`, `confidence`, `is_data_limited`
18. **`risks`**: `id`, `session_id` (FK), `title`, `category` (`market`, `competitive`, `regulatory`, `technology`, `financial`, `operational`, `adoption`), `severity`, `likelihood`, `mitigation`, `supporting_evidence_ids` (JSON)
19. **`competitors`**: `id`, `session_id` (FK), `entity_id` (FK), `name`, `positioning`, `pricing_summary`, `funding_summary`, `strengths` (JSON), `weaknesses` (JSON), `products` (JSON)
20. **`recommendations`**: `id`, `session_id` (FK), `priority`, `title`, `recommended_strategy`, `rationale`, `expected_benefits`, `risks`, `required_resources`, `time_horizon`, `alternative_strategies` (JSON), `confidence`, `supporting_evidence_ids` (JSON)
21. **`scenarios`**: `id`, `session_id` (FK), `scenario_type` (`optimistic`, `base`, `pessimistic`), `assumptions` (JSON), `projected_metrics` (JSON), `narrative`, `confidence`
22. **`reports`**: `id`, `session_id` (FK), `format` (`docx`, `pdf`), `title`, `file_path`, `evidence_count`, `overall_confidence`, `created_at`

---

## 8. Component Interfaces

Core contracts are defined using Python `Protocol` / ABC interfaces so external integrations remain swappable:

- **`IntentEngine`**: `async def classify_and_specify(query: str, overrides: SessionOverrides | None) -> ResearchSpecification`
- **`SourceAdapter`**: `async def search(query: str, **kwargs) -> list[RawSourceRecord]`, `async def fetch(source_url: str) -> RawSourceDocument`, `async def extract(raw_doc: RawSourceDocument) -> ExtractedContent`
- **`DataPipeline`**: `async def process(raw_records: list[RawSourceRecord]) -> PipelineResult` (fault-tolerant per-record processing)
- **`KnowledgeStore`** (facade over SQL + Neo4j + Vector DB): `save_signals(...)`, `upsert_graph_relations(...)`, `index_documents(...)`, `semantic_search(query, filters)`
- **`MarketAnalyticsEngine`**: `compute_market_sizing(...)`, `analyze_trends(...)`, `analyze_competitors(...)`, `forecast_series(...)`
- **`InsightDiscoveryEngine`**: `discover_insights(signals, analytics, graph_context) -> list[InsightRecord]`
- **`ConfidenceEvaluator`**: `score_claim(claim, evidence_items, source_graph) -> ConfidenceAssessment`
- **`ResearchStateEvaluator`**: `evaluate(state) -> StateAssessment`, `identify_gaps(state) -> list[ResearchGap]`, `prioritize_gaps(gaps) -> list[ResearchGap]`, `determine_next_action(state, budget) -> LoopAction`
- **`DecisionIntelligenceEngine`**: `score_opportunities(...)`, `assess_risks(...)`, `build_scenarios(...)`, `generate_recommendations(...)`
- **`ReportExporter`**: `export(session_bundle, format: Literal["docx", "pdf"]) -> bytes`

---

## 9. Autonomous Research State Machine

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> SPECIFYING: Parse query & business decision
    SPECIFYING --> PLANNING: ResearchSpecification validated
    PLANNING --> RESEARCHING: Initial prioritized tasks queued
    RESEARCHING --> PROCESSING: Raw sources acquired
    PROCESSING --> ANALYZING: Entities, claims, graph & vectors updated
    ANALYZING --> EVALUATING: Analytics, insights & confidence computed
    EVALUATING --> REPLANNING: Gaps found & budget remaining
    REPLANNING --> RESEARCHING: Targeted follow-up tasks dispatched
    EVALUATING --> SYNTHESIZING: Stop condition met (confidence threshold OR budget reached)
    SYNTHESIZING --> COMPLETED: Recommendations, scenarios & report ready
    SPECIFYING --> FAILED: Unrecoverable validation error
    RESEARCHING --> PARTIAL_COMPLETE: Budget exhausted with partial evidence
    PARTIAL_COMPLETE --> SYNTHESIZING: Synthesize with explicit uncertainty flags
```

**Terminal / Stop Conditions:**
1. All `ResearchSpecification` objectives meet minimum evidence & confidence thresholds (`>= 0.70`), OR
2. `iteration_count >= budget.max_iterations`, OR
3. `total_tasks >= budget.max_tasks`, OR
4. `elapsed_seconds >= budget.max_duration_seconds` or `tokens_used >= budget.max_tokens`.

---

## 10. Autonomous Research Feedback Loop

1. **Evaluate State** (`ResearchStateEvaluator.evaluate`): Compute objective coverage %, mean claim confidence, unresolved conflicts, and stale-source ratio.
2. **Identify Gaps** (`identify_gaps`): Flag missing objectives, claims with `confidence < 0.6` or `independent_sources < 2`, conflicting comparable metrics (`variance > 15%`), unsupported insights, and missing historical data points.
3. **Prioritize Gaps** (`prioritize_gaps`): Rank by `(decision_criticality * severity) / estimated_cost`.
4. **Budget Gate Check**: Verify remaining iterations, task budget, token budget, and wall-clock deadline.
5. **Determine Next Action** (`determine_next_action`): Choose targeted action (`search_additional_sources`, `research_company`, `resolve_contradiction`, `fetch_historical_series`, `research_policy`, `stop_and_synthesize`).
6. **Execute & Recompute**: Run `SourceAdapter` -> `DataPipeline` -> `KnowledgeLayer` -> re-run `Analytics` + `InsightDiscovery` + `ConfidenceEvaluator`.

---

## 11. API Endpoints (`/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Basic service health contract (`status`, `service`, `api_version`) |
| `GET` | `/api/v1/health/live` | Process liveness probe |
| `GET` | `/api/v1/health/ready` | Database (`SELECT 1`) & subsystem readiness check |
| `POST` | `/api/v1/research` | Create session, run Intent Engine, and persist `ResearchSpecification` |
| `GET` | `/api/v1/research/{id}` | Get session overview & specification |
| `GET` | `/api/v1/research/{id}/status` | Get state-machine status, iteration metrics, and budget consumption |
| `GET` | `/api/v1/research/{id}/tasks` | Paginated task queue & search attempt logs |
| `GET` | `/api/v1/research/{id}/sources` | Collected sources, credibility metadata, and mock indicators |
| `GET` | `/api/v1/research/{id}/claims` | Extracted claims, verification status, and confidence breakdowns |
| `GET` | `/api/v1/research/{id}/insights` | Evidence-linked market insights |
| `GET` | `/api/v1/research/{id}/analytics` | TAM/SAM/SOM, CAGR, trends, and forecasts |
| `GET` | `/api/v1/research/{id}/competitors` | Competitor comparison matrix |
| `GET` | `/api/v1/research/{id}/opportunities` | Scored opportunities & risks |
| `GET` | `/api/v1/research/{id}/knowledge-graph` | Nodes & edges subgraph for interactive visualization |
| `GET` | `/api/v1/research/{id}/recommendations` | Strategic recommendations & scenarios |
| `POST` | `/api/v1/research/{id}/continue` | Trigger next bounded autonomous research iteration |
| `POST` | `/api/v1/research/{id}/recalculate` | Re-run analytics, insights, and confidence scoring |
| `POST` | `/api/v1/research/{id}/export` | Export cited DOCX or PDF report |

*(Legacy `/api/v1/research-sessions/*` routes remain mounted during migration so the existing MVP stays runnable.)*

---

## 12. 10-Phase Implementation Roadmap

| Phase | Name | Key Deliverables | Status |
|---|---|---|---|
| **Phase 1** | **Foundation** | Modular structure, `core/` (config, logging, security, limits, exceptions), `database/` (Postgres/SQLite + `SELECT 1`), health/live/ready endpoints, Dockerfiles & Compose, MarketMind AI frontend shell, Phase 1 tests | **Completed & Verified** |
| **Phase 2** | **Research Session & Intent** | `IntentEngine`, `ResearchSpecification`, `ResearchStateMachine`, bounded task planner, `POST /api/v1/research` | **Completed & Verified** |
| **Phase 3** | **Signal Acquisition** | `SourceAdapter` registry, Tavily + Web extractor + Company + Public Report + Mock adapters, fault-tolerant cleaning & deduplication pipeline | **Completed & Verified** |
| **Phase 4** | **Knowledge Layer** | Entity/claim/signal extraction, Neo4j/local graph store, Qdrant/local vector store & cross-session semantic retrieval | **Completed & Verified** |
| **Phase 5** | **Intelligence Engines** | Python quantitative analytics (TAM/SAM/SOM, CAGR, trends, guarded forecasting), insight discovery, source-independence confidence engine | **Completed & Verified** |
| **Phase 6** | **Autonomous Feedback Loop** | `ResearchStateEvaluator`, prioritized gap detection, bounded replanning & execution cycles | **Completed & Verified** |
| **Phase 7** | **Decision Intelligence** | Multi-factor opportunity scorer, categorized risk register, optimistic/base/pessimistic scenarios, strategic recommendations | **Completed & Verified** |
| **Phase 8** | **Intelligence Dashboard** | Multi-tab MarketMind Command Center (Overview, Market & Trends, Competitors, Opportunities & Risks, Evidence Explorer, Knowledge Graph, Follow-Up Q&A) | **Completed & Verified** |
| **Phase 9** | **Report Generation** | 16-section cited DOCX & PDF generator with `[S1]`–`[Sn]` references, epistemic tags, report metadata persistence, and export UI | **Completed & Verified** |
| **Phase 10** | **Testing & Deployment** | Runtime metrics (`/health/metrics`), security headers, multi-industry E2E & restart-resilience tests, container healthchecks, and production deployment docs | **Completed & Verified** |

