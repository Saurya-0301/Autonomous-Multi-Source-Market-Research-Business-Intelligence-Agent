# MarketMind AI — Deployment & Operations Runbook

This guide covers local development, full-stack containerized deployment, security hardening, observability endpoints, and operational verification for **MarketMind AI**.

---

## 1. Deployment Modes

| Mode | Storage Stack | Best For |
|---|---|---|
| **Local Zero-Setup** | SQLite + In-Memory/JSON Graph + Local Cosine Vector Store | Rapid local development, offline demos, CI test runs |
| **Full-Stack Docker Compose** | PostgreSQL 16 + Neo4j 5 + Qdrant + Redis 7 + FastAPI + Next.js | Production-parity staging, multi-session scale, persistent polyglot storage |

---

## 2. Environment Configuration

Copy the root template into `backend/.env`:

```bash
cp .env.example backend/.env
```

### Critical Variables

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | Set to `production` for hardened deployments |
| `LOG_JSON` | `false` | Set to `true` for structured JSON log ingestion |
| `GEMINI_API_KEY` | *(empty)* | Google Gemini key for LLM intent/planning; falls back cleanly to deterministic mode when unset |
| `TAVILY_API_KEY` | *(empty)* | Tavily Search API key; activates explicit `mock_mode` with `[MOCK]` source badges when unset |
| `MOCK_MODE` | `false` | Force synthetic mock signal acquisition even if keys exist |
| `DATABASE_URL` | `sqlite:///./research_agent.db` | Use `postgresql+psycopg://user:pass@host:5432/marketmind` in production |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | *(empty)* | Optional Neo4j Bolt connection for Knowledge Graph persistence |
| `QDRANT_URL` / `QDRANT_COLLECTION` | *(empty)* / `marketmind_knowledge` | Optional Qdrant vector database for semantic cross-session memory |
| `API_AUTH_KEY` | *(empty)* | When set, all mutating `POST` endpoints require header `X-API-Key: <key>` |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | Allowed CORS origin(s) |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `120` | Sliding-window per-client rate limit |

> **Security Rule:** Keep all external API keys (`GEMINI_API_KEY`, `TAVILY_API_KEY`, `API_AUTH_KEY`, DB credentials) strictly in `backend/.env` or container secrets. Never expose them in `frontend/.env.local` or `NEXT_PUBLIC_*` variables.

---

## 3. Local Development Startup

### Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app --port 8000
```

> Always pass `--reload-dir app` so WatchFiles does not monitor `.venv`.

### Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Access:
- **Intelligence Dashboard:** `http://localhost:3000`
- **OpenAPI / Swagger UI:** `http://localhost:8000/docs`
- **Readiness Probe:** `http://localhost:8000/api/v1/health/ready`
- **Runtime Metrics:** `http://localhost:8000/api/v1/health/metrics`

---

## 4. Full-Stack Docker Compose Deployment

Ensure Docker Engine and Docker Compose v2 are installed, configure `backend/.env`, and run:

```bash
docker compose up --build -d
```

Services provisioned by `docker-compose.yml`:
- `postgres` (`5432`) — Relational persistence with `pg_isready` healthcheck
- `redis` (`6379`) — Cache & rate-limiting backend with `redis-cli ping` healthcheck
- `neo4j` (`7474` HTTP, `7687` Bolt) — Native Knowledge Graph store
- `qdrant` (`6333`) — Semantic vector retrieval store
- `backend` (`8000`) — FastAPI API with `/api/v1/health/ready` healthcheck
- `frontend` (`3000`) — Multi-stage production Next.js server waiting for `backend` health

To stop and clean up:

```bash
docker compose down
```

---

## 5. Observability & Health Probes

| Endpoint | Purpose | Expected Response |
|---|---|---|
| `GET /api/v1/health` | Basic service contract | `200 OK` (`{"status": "ok", ...}`) |
| `GET /api/v1/health/live` | Container liveness probe | `200 OK` (`{"status": "alive", ...}`) |
| `GET /api/v1/health/ready` | Database (`SELECT 1`) & subsystem readiness | `200 OK` (`ready`) or `503` (`degraded`) |
| `GET /api/v1/health/metrics` | Request volume, status-class counts, route latencies, DB table counts, and security posture | `200 OK` |

Every HTTP response also carries:
- `X-Request-ID` (correlation ID propagated into structured logs)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`

---

## 6. Verification & Pre-Release Checklist

```bash
# 1. Backend unit, integration, and Phase 10 E2E suite
cd backend && .venv/bin/python -m pytest -v

# 2. Frontend static analysis & production build
npm --prefix frontend run lint
npm --prefix frontend run build
```

Verify live endpoints after startup:

```bash
curl -sS http://127.0.0.1:8000/api/v1/health/ready
curl -sS http://127.0.0.1:8000/api/v1/health/metrics
curl -sS -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3000
```

---

## 7. Troubleshooting

- **Mock Mode Active (`mock_mode: true`)**: Occurs automatically when `TAVILY_API_KEY` is blank or `MOCK_MODE=true`. Synthetic sources are explicitly labeled `[MOCK]` in the UI and exported reports. Set `TAVILY_API_KEY` (and optionally `GEMINI_API_KEY`) in `backend/.env` and restart `uvicorn` to enable live web acquisition.
- **Next.js Turbopack CSS panic on macOS/containers**: `frontend/next.config.ts` pins `experimental.turbopackPluginRuntimeStrategy: "workerThreads"` and `turbopack.root` — do not remove these settings.
- **CORS download filename missing in browser**: `backend/app/main.py` exposes `Content-Disposition`, `X-Report-ID`, and `X-Request-ID` via `expose_headers`. Ensure `FRONTEND_ORIGIN` matches your deployed frontend origin.

