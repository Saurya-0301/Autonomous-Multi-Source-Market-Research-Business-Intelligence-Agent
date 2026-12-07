# MarketMind AI — n8n End-to-End Demo Workflow

Import [marketmind_ai_complete_demo.n8n.json](./marketmind_ai_complete_demo.n8n.json) into **n8n** to visually demonstrate and execute the complete 10-phase MarketMind AI autonomous intelligence architecture.

---

## How to Import into n8n

1. Make sure your MarketMind AI backend is running on `http://localhost:8000` (and frontend on `http://localhost:3000`).
2. Open **n8n** → click **New Workflow** → open the top-right **`...`** menu → **Import from File…**
3. Select `workflows/marketmind_ai_complete_demo.n8n.json`.
4. *(Only if n8n runs inside Docker)* Open the **Configure Research Input** node and change `backend_url` from:
   - `http://localhost:8000/api/v1` → `http://host.docker.internal:8000/api/v1`
5. *(Optional)* Customize `query`, `industry`, `geography`, `time_horizon`, `competitors`, and `followup_question` in **Configure Research Input**.
6. Click **Execute Workflow**!

---

## What the n8n Canvas Demonstrates

| Stage | n8n Nodes | MarketMind AI Subsystem |
|---|---|---|
| **1. Intake & Health** | `Start MarketMind Demo` → `Configure Research Input` → `1. Health & Readiness Probe` | Live backend readiness, DB connectivity, Groq & Tavily integration check |
| **2. Intent, Signals & Knowledge** | `2. Intent & Decision Engine` → `3. Acquire Multi-Source Signals` → `4. Build Knowledge Graph & Claims` | Decision specification (`POST /research`), live Tavily acquisition & deduplication (`POST /acquire`), entity/graph/claim/vector indexing (`POST /knowledge/build`) |
| **3. Analytics & Autonomous Loop** | `5. Analytics, Trends & Confidence` → `6. Evaluate Evidence Gaps` → `7. Gaps Found & Budget Left?` (IF) → `7a. Autonomous Replan & Research` | Python TAM/CAGR & confidence scoring (`POST /recalculate`), gap evaluation (`GET /evaluation`), conditional autonomous replanning branch (`POST /continue`) |
| **4. Decisions, Q&A & Reports** | `8. Synthesize Strategic Decisions` → parallel fan-out to `9a. Dashboard KPI Overview`, `9b. Evidence-Grounded Follow-Up Q&A`, `9c. Export 16-Section PDF Report`, `9d. Export 16-Section DOCX Report` → `10. Executive Demo Summary` | Multi-factor opportunities, risk register, scenarios, recommendations, Q&A citations, binary PDF & DOCX downloads, and executive KPI readout |

---

## Extending the Workflow for Presentations

- **Slack / Email / Google Drive Delivery:** Attach a **Gmail**, **Slack**, or **Google Drive** node directly after `9c. Export 16-Section PDF Report` or `9d. Export 16-Section DOCX Report` — both nodes already output real binary files (`report_pdf` and `report_docx`).
- **Scheduled Market Monitoring:** Replace `Start MarketMind Demo` with an n8n **Schedule Trigger** (e.g., weekly) to run recurring autonomous market intelligence reports automatically.
- **API Key Auth:** If you set `API_AUTH_KEY` in `backend/.env`, add an `X-API-Key` header in the HTTP Request nodes.

