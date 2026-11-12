# Autonomous Multi-Source Market Research & Business Intelligence Agent

An evidence-first research assistant for business questions. The initial demonstration investigates the Indian EV market.

## Current milestone: adaptive research and evidence auditing

This repository contains a working Day 2 foundation:

- `frontend/` — Next.js, TypeScript, Tailwind dashboard shell.
- `backend/` — FastAPI service with versioned health and session endpoints.
- `backend/tests/` — SQLite-backed tests for planning, source collection, and auditing.

Creating a session persists a research question, five prioritized tasks, an initial plan revision, and an agent event. The application can then resume that same session instead of repeating completed work.

## Architecture direction

`Planner → Researcher → Manager → Auditor → Report Generator`

The Recovery Engine observes every stage and retries or reroutes recoverable failures. SQLite will hold research tasks, evidence (including source URLs), agent events, verification results, and report metadata. The UI will display this persistent state rather than temporary chat output.

When the Auditor finds an unsupported claim or a direct conflict, it marks the related task `needs_research`, records a revised plan version, and sends it back to the Researcher. This is the adaptive feedback loop used in the demonstration.

This design is inspired by plan-and-act and long-horizon agent research, but is an original MVP implementation—not a reproduction or benchmark claim.

### Member ownership

| Member | Feature boundary | Current state |
| --- | --- | --- |
| 1 | Adaptive Planner and Research Executor | Gemini task decomposition, Tavily source collection, persisted search attempts, and authority-focused retry are implemented. |
| 2 | Evidence Verification and Conflict Detection | Extracts numeric claims, identifies corroboration, evidence gaps, and comparable conflicts, with explainable quality scores. |
| 3 | Persistent Memory and Business Intelligence | SQLite sessions, task queue, evidence, audit/report metadata, session history, and Recharts dashboard metrics are implemented. |

## Current API

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Check that the backend is available. |
| `POST` | `/api/v1/research-sessions` | Save a question and generate the initial persistent task plan. |
| `GET` | `/api/v1/research-sessions` | List saved research sessions. |
| `GET` | `/api/v1/research-sessions/{id}` | Read a session with tasks, plan revisions, and events. |
| `GET` | `/api/v1/research-sessions/{id}/dashboard` | Read task progress, saved-source, and evidence-quality metrics for dashboard charts. |
| `POST` | `/api/v1/research-sessions/{id}/resume` | Mark an existing session as resumed without creating duplicate tasks. |
| `POST` | `/api/v1/research-sessions/{id}/run` | Research the next pending task and persist attempts plus source evidence. |
| `POST` | `/api/v1/research-sessions/{id}/audit` | Evaluate saved evidence for corroboration, conflicts, and evidence gaps. |
| `GET` | `/api/v1/research-sessions/{id}/report.docx` | Download a cited DOCX report based on the session's persisted evidence and audit. |

Example session request:

```json
{
  "query": "Assess opportunities and risks in the Indian EV market."
}
```

## Live research setup

Copy `backend/.env.example` to `backend/.env` and add the two server-side keys:

```text
GEMINI_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

Gemini converts the question into 4–7 focused research tasks. Tavily then searches one pending task at a time. Each attempt records its query, strategy, result count, status, and any failure. When fewer than two distinct sources are collected, the Recovery Engine retries using an authority-focused query and marks the task `needs_research` if the evidence remains insufficient.

Keys stay in `backend/.env`; never add them to `frontend/.env.local` or use a `NEXT_PUBLIC_` key name.

## Local setup (Windows PowerShell)

1. Create the Python environment and install backend packages:

   ```powershell
   cd backend
   & "C:\\Users\\saury\\AppData\\Local\\Programs\\Python\\Python312\\python.exe" -m venv .venv
   .\\.venv\\Scripts\\Activate.ps1
   pip install -r requirements.txt
   ```

2. Add API keys only to `backend/.env` by copying `backend/.env.example`. Leave them blank until Day 2; never place them in frontend files.

3. Start the API:

   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```

4. In a second terminal, start the frontend:

   ```powershell
   cd frontend
   npm run dev
   ```

5. Verify:

   - Dashboard: `http://localhost:3000`
   - API contract: `http://localhost:8000/api/v1/health`
   - API documentation: `http://localhost:8000/docs`

## Five-day MVP plan

| Day | Deliverable |
| --- | --- |
| 1 | Runnable frontend/backend, safe configuration, health test |
| 2 | SQLite models, persistent research tasks, initial plan, and dashboard session control |
| 3 | Gemini planner, Tavily source collection, persistent search attempts, and recovery retries |
| 4 | Evidence audit dashboard and cited DOCX report export |
| 5 | Indian EV demo data, end-to-end testing, screenshots and academic report |

## Commands

```powershell
# Backend tests (after virtual environment setup)
cd backend
pytest

# Frontend verification
cd frontend
npm run lint
npm run build
```
