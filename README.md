# PowerLeau — Verified Intelligence Analytics Platform

<p align="center">
  <strong>Enterprise-grade, column-agnostic, dual-agent analytics and machine learning platform</strong><br/>
  Transforms raw datasets into verified, evidence-backed intelligence with full calculation lineage.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white"/>
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white"/>
  <img alt="React" src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white"/>
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white"/>
  <img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-7%2B-47A248?logo=mongodb&logoColor=white"/>
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.4%2B-F7931E?logo=scikitlearn&logoColor=white"/>
  <img alt="Tests" src="https://img.shields.io/badge/tests-10%20passed-brightgreen"/>
</p>

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Feature Tour](#feature-tour)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Prerequisites](#prerequisites)
7. [Installation](#installation)
8. [Configuration & Environment Variables](#configuration--environment-variables)
9. [Running the Application](#running-the-application)
10. [API Reference](#api-reference)
11. [Backend Deep-Dive](#backend-deep-dive)
    - [Data Ingestion & Cleaning](#data-ingestion--cleaning)
    - [Dual-Agent Execution Pipeline](#dual-agent-execution-pipeline)
    - [Evidence Engine](#evidence-engine)
    - [AI Integration (Groq + Tavily)](#ai-integration-groq--tavily)
    - [Export Engine](#export-engine)
    - [Security](#security)
12. [Frontend Deep-Dive](#frontend-deep-dive)
13. [Database](#database)
14. [Testing](#testing)
15. [Production Checklist](#production-checklist)
16. [Environment Variables Reference](#environment-variables-reference)
17. [Known Limitations](#known-limitations)
18. [Contributing](#contributing)

---

## Overview

PowerLeau is an end-to-end analytics platform that accepts raw business datasets (CSV, XLSX, JSON, Parquet) and autonomously produces:

- **Descriptive intelligence** — KPIs, trends, distributions, rankings, heatmaps, pie charts, waterfall charts
- **Diagnostic intelligence** — correlation matrices, driver analysis, anomaly detection, segment variance
- **Predictive intelligence** — automated ML (classification, regression, clustering, time-series forecast) with model benchmarking, SHAP feature importances, what-if simulators
- **Prescriptive intelligence** — priority-ranked action cards with Groq-synthesized business rationale, decision matrices, resource allocation guidance
- **Conversational analytics** — natural-language Q&A grounded in real Pandas calculations (not hallucinated)
- **Executive exports** — PDF, PowerPoint, cleaned CSV/XLSX, and Power BI bundle

Every number, chart, and narrative is **traceable** to the exact column, formula, record count, and verification status that produced it. Groq and Tavily receive only pre-verified Python artifacts — they interpret and format, never invent.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                        CLIENT (React / Vite)                       │
│  Auth · Dashboard · Intelligence Dashboard · Execution Stream      │
└──────────────────────────────┬─────────────────────────────────────┘
                               │  HTTPS / Cookie-based JWT
┌──────────────────────────────▼─────────────────────────────────────┐
│                     FastAPI  (Uvicorn ASGI)                        │
│  /api/auth  /api/datasets  /api/analysis  /api/intelligence        │
│  /api/exports  /api/history  /api/profile                          │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │                   Execution Pipeline                        │  │
│  │  ┌─────────────────────┐  ┌──────────────────────────────┐  │  │
│  │  │  Data Analyst Agent  │  │   Data Science Agent         │  │  │
│  │  │  · Descriptive KPIs  │  │   · Auto problem detection   │  │  │
│  │  │  · Trends / Distrib  │  │   · Train & benchmark ML     │  │  │
│  │  │  · Correlations      │  │   · SHAP importances         │  │  │
│  │  │  · Driver analysis   │  │   · What-If scenarios        │  │  │
│  │  │  · Anomalies         │  │   · Prescriptive actions     │  │  │
│  │  └──────────┬──────────┘  └──────────────┬───────────────┘  │  │
│  │             └────────────┬────────────────┘                  │  │
│  │                   Evidence Engine                            │  │
│  │              (UUID-linked calculation registry)              │  │
│  └───────────────────┬─────────────────────────────────────────┘  │
│                      │                                             │
│  ┌───────────────────▼─────────────────────────────────────────┐  │
│  │          AI Layer (backend-only, never client-side)         │  │
│  │  Groq  ─ Executive narrative + prescriptive roadmap + Q&A   │  │
│  │  Tavily ─ Optional real-time web intelligence (2 queries)   │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  MongoDB (primary)  ·  In-memory fallback (opt-in, dev only)      │
└────────────────────────────────────────────────────────────────────┘
```

**Data flow:**

```
Raw File (CSV / XLSX / JSON / Parquet)
  → Magic-byte validation + size guard (100 MB)
  → Universal Loader (pandas / pyarrow)
  → Automated Cleaner (type detection, imputation, lineage)
  → Dual Agents run in parallel (bounded thread-pool executor)
      ├── DataAnalystAgent → Descriptive + Diagnostic results
      └── DataScienceAgent → Predictive + Prescriptive results
  → Evidence Engine compiles UUID-linked registry
  → Groq synthesizes executive narrative (from verified artifacts)
  → Tavily fetches optional web benchmarks (up to 6 deduplicated)
  → Full payload persisted to MongoDB
  → Frontend polls /api/analysis/{run_id}/status → renders dashboard
  → Export on demand: PDF / PPTX / CSV+XLSX / Power BI .zip
```

---

## Feature Tour

### 🔼 Upload & Ingest
- Accepts **CSV, XLSX, JSON, Parquet** up to **100 MB**
- **Magic-byte validation** — file content verified against declared extension before disk write
- **Path-traversal sanitization** — filename stripped of all dangerous characters
- Uploaded files stored as raw + cleaned Parquet (efficient columnar format for all subsequent reads)

### 🧹 Automated Data Cleaning
- Physical type detection (integer, float, boolean, datetime, string) including currency symbols (`$`, `€`, `₹`) and percentage strings
- Semantic role classification: `identifier`, `datetime`, `monetary`, `metric`, `percentage`, `count`, `categorical`, `dimension`
- Missing value imputation (median for numeric, mode for categorical)
- Outlier flagging (IQR method)
- Full **cleaning lineage** — every step logged with before/after stats
- **Data quality score** (A–F grade) across completeness, uniqueness, validity, consistency

### 🤖 Dual Autonomous Agent Execution
Both agents run **in parallel** in a bounded thread-pool executor, then results are merged.

| Agent | Responsibility | Outputs |
|-------|---------------|---------|
| **DataAnalystAgent** | Descriptive + Diagnostic | KPI cards, trend lines, distribution histograms, pie/donut charts, stacked area charts, heatmaps, Pareto charts, waterfall charts, box plots, scatter plots, correlation matrix, driver analysis, anomaly detection, segment variance |
| **DataScienceAgent** | Predictive + Prescriptive | Auto problem detection (classification/regression/clustering/forecast), multi-model training + benchmarking, SHAP feature importances, model diagnostics (overfitting, leakage, class imbalance), what-if scenarios, prescriptive action cards, Groq-enriched decision roadmap |

### 📊 Intelligence Dashboard
Interactive React dashboard with **33 chart types**:

| Category | Charts |
|----------|--------|
| Descriptive | bar, grouped_bar, line, area, area_stacked, pie, donut, waterfall, heatmap, scatter, box_plot, pareto, histogram |
| Diagnostic | variance, contribution, feature_importance, model_comparison, scenario_comparison |
| Predictive (ML) | confusion_matrix, roc_curve, pr_curve, calibration, prediction_distribution, actual_vs_predicted, residual_analysis, prediction_interval, forecast, sensitivity |
| Prescriptive | decision_matrix, resource_allocation, action_prioritization |

### 💬 Conversational Analytics (Natural-Language Q&A)
- Bounded LRU conversation history (100 runs × 20 messages each)
- **Authoritative Python/Pandas calculation** runs first — Groq only interprets and formats the verified result
- Semantic synonym resolution (e.g. "revenue" ↔ "sales" ↔ "turnover")
- Month, quarter, year date filtering
- Categorical value filtering (`WHERE brand = 'Samsung'`)
- Conversation history optionally persisted to MongoDB

### 📤 Export Engine (4 formats)
| Export | Contents |
|--------|---------|
| **PDF** | Executive report with narrative, KPI cards, top charts (ReportLab) |
| **PowerPoint** | Slide deck with Groq executive headline, KPIs, driver analysis, ML summary, prescriptive roadmap (python-pptx) |
| **CSV + XLSX** | Cleaned dataset + KPI summary sheet + feature importances (openpyxl) |
| **Power BI Bundle** | `.zip` with cleaned CSV, schema JSON, DAX measures, and `.pbix` starter file instructions |

Exports auto-expire after **1 hour** (cleaned up per-user on next export request).

### 🔒 Security
- **HTTP-only cookies** for access + refresh tokens (no `localStorage` exposure)
- **HS256 JWT** with per-token `jti` (JWT ID) for revocation
- **Revocation table** in MongoDB with TTL index (tokens expire automatically)
- **bcrypt** password hashing
- **CSRF token** returned on login (for state-changing requests)
- **Rate limiter** (SlowAPI, IP-based)
- **JWT_SECRET required at process startup** — server refuses to start without a 32+ character secret
- **CORS** — explicit origin allowlist, never wildcard + credentials

---

## Tech Stack

### Backend
| Library | Version | Purpose |
|---------|---------|---------|
| FastAPI | ≥ 0.110 | ASGI web framework |
| Uvicorn | ≥ 0.28 | ASGI server |
| Pydantic v2 | ≥ 2.6 | Schema validation & settings |
| pydantic-settings | ≥ 2.2 | `.env` config loading |
| pandas | ≥ 2.2 | Data manipulation |
| numpy | ≥ 1.26 | Numerical operations |
| scipy | ≥ 1.12 | Statistical tests |
| scikit-learn | ≥ 1.4 | ML training & evaluation |
| pyarrow | ≥ 15.0 | Parquet I/O |
| motor | ≥ 3.3 | Async MongoDB driver |
| pymongo | ≥ 4.6 | MongoDB sync driver |
| python-jose | ≥ 3.3 | JWT encoding/decoding |
| bcrypt | ≥ 4.1 | Password hashing |
| groq | ≥ 0.5 | Groq LLM API client |
| tavily-python | ≥ 0.3.3 | Web search |
| reportlab | ≥ 4.1 | PDF generation |
| python-pptx | ≥ 0.6.23 | PowerPoint generation |
| openpyxl | ≥ 3.1 | XLSX generation |
| matplotlib | ≥ 3.8 | Chart rendering for exports |
| slowapi | ≥ 0.1.9 | Rate limiting |
| email-validator | ≥ 2.1 | Email validation |
| pytest + pytest-asyncio | ≥ 8.0 | Test suite |

### Frontend
| Library | Version | Purpose |
|---------|---------|---------|
| React | 18 | UI framework |
| TypeScript | 5.7 | Type safety |
| Vite | 5.4 | Build tool & dev server |
| React Router | 6 | Client-side routing |
| Recharts | 2.15 | All 33 chart types |
| Tailwind CSS | 3.4 | Utility-first styling |
| Framer Motion | 11 | Animations |
| Lucide React | 0.474 | Icon set |
| clsx + tailwind-merge | latest | Conditional class utilities |

### Infrastructure
| Tool | Purpose |
|------|---------|
| MongoDB 7+ | Primary persistence (datasets, runs, users, tokens) |
| concurrently | Run backend + frontend in one terminal |
| kill-port | Ensure port 8000 is free before starting backend |
| wait-on | Frontend waits for backend to be ready before starting |

---

## Project Structure

```
powerleau/
├── backend/
│   ├── agents/
│   │   ├── data_analyst/
│   │   │   ├── agent.py          # DataAnalystAgent — orchestrates descriptive + diagnostic
│   │   │   ├── descriptive.py    # KPIs, trends, distributions, charts
│   │   │   └── diagnostic.py     # Correlations, drivers, anomalies, segments
│   │   └── data_science/
│   │       ├── agent.py          # DataScienceAgent — orchestrates ML pipeline
│   │       ├── target_detection.py  # Auto problem-type + target column detection
│   │       ├── predictive.py     # Train/evaluate classification/regression/clustering/forecast
│   │       ├── diagnostics.py    # Overfitting, leakage, class imbalance checks
│   │       └── prescriptive.py   # Action cards, what-if scenarios, decision matrix
│   ├── ai/
│   │   ├── groq_service.py       # Groq: narrative, prescriptive roadmap, Q&A
│   │   └── tavily_service.py     # Tavily: optional web benchmarks
│   ├── database/
│   │   ├── connection.py         # MongoDB connect/disconnect, index creation
│   │   └── repositories.py       # CRUD for users, datasets, runs, tokens, audit
│   ├── evidence/
│   │   └── engine.py             # EvidenceEngine — UUID-linked calculation registry
│   ├── execution/
│   │   ├── executor.py           # Bounded ThreadPoolExecutor for CPU-heavy agents
│   │   └── pipeline.py           # ExecutionPipeline — 6-stage orchestration
│   ├── exports/
│   │   ├── pdf_exporter.py       # ReportLab PDF
│   │   ├── pptx_exporter.py      # python-pptx PowerPoint
│   │   ├── csv_xlsx_exporter.py  # openpyxl multi-sheet workbook
│   │   ├── powerbi_bundle.py     # Power BI .zip bundle
│   │   ├── chart_renderer.py     # matplotlib charts for PDF/PPTX
│   │   └── generated/            # Runtime export files (auto-cleaned, git-ignored)
│   ├── ingestion/
│   │   └── loader.py             # UniversalDatasetLoader (CSV/XLSX/JSON/Parquet)
│   ├── processing/
│   │   ├── cleaner.py            # AutomatedDataCleaner — type detect, impute, lineage
│   │   └── engine.py             # AdaptiveComputeEngine — pandas summary stats
│   ├── routes/
│   │   ├── auth.py               # POST /register /login /logout /refresh /me
│   │   ├── datasets.py           # Upload, list, get, delete datasets
│   │   ├── analysis.py           # Trigger analysis, poll status
│   │   ├── intelligence.py       # Get payload, natural-language Q&A
│   │   ├── exports.py            # PDF, PPTX, CSV/XLSX, Power BI
│   │   ├── history.py            # List past analysis runs
│   │   └── profile.py            # Update user profile / settings
│   ├── schemas/
│   │   ├── analysis.py           # Pydantic models for DataAnalystResult, DataScienceResult, EvidenceItem
│   │   ├── dataset.py            # Dataset schema
│   │   └── user.py               # User schema
│   ├── security/
│   │   ├── jwt.py                # Token creation, verification, revocation
│   │   ├── password.py           # bcrypt hash + verify
│   │   └── rate_limiter.py       # SlowAPI limiter instance
│   ├── tests/
│   │   ├── test_agents.py        # Dual-agent integration test
│   │   ├── test_cleaner.py       # Cleaning pipeline + semantic role test
│   │   ├── test_config_security.py  # JWT secret validation, Groq model fallback
│   │   ├── test_exports.py       # All 4 export formats
│   │   ├── test_loader.py        # CSV + JSON ingestion
│   │   └── test_serialization.py # numpy/pandas → JSON-safe serialization
│   ├── utils/
│   │   ├── config.py             # Settings (pydantic-settings + SettingsConfigDict)
│   │   ├── logger.py             # Structured logger
│   │   └── serialization.py      # to_native() — numpy/pandas → Python primitives
│   ├── validation/
│   │   └── engine.py             # Validation helpers
│   ├── main.py                   # FastAPI app, startup gate, CORS, routers
│   └── requirements.txt          # Pinned Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # Router + auth guard
│   │   ├── main.tsx              # React entry point
│   │   ├── context/
│   │   │   ├── AuthContext.tsx   # User auth state + login/logout actions
│   │   │   └── ThemeContext.tsx  # Dark/light/system theme
│   │   ├── layouts/
│   │   │   ├── MainLayout.tsx    # Navbar + footer shell
│   │   │   ├── Navbar.tsx        # Navigation + user menu
│   │   │   └── Footer.tsx
│   │   ├── pages/
│   │   │   ├── Home.tsx          # Landing / marketing page
│   │   │   ├── Auth.tsx          # Login + registration
│   │   │   ├── Dashboard.tsx     # Dataset list + upload + run analysis
│   │   │   ├── IntelligenceDashboard.tsx  # Full analytics UI (1400+ LOC)
│   │   │   └── Profile.tsx       # User settings
│   │   ├── components/execution/ # Live execution stream UI
│   │   │   ├── AutonomousExecutionEngine.tsx  # Stage-by-stage progress UI
│   │   │   ├── AgentExecutionStream.tsx
│   │   │   ├── ExecutionTimeline.tsx
│   │   │   ├── LiveActivityConsole.tsx
│   │   │   ├── EvidenceEngineStatus.tsx
│   │   │   ├── ValidationGate.tsx
│   │   │   └── ExecutionSummary.tsx
│   │   ├── services/
│   │   │   └── api.ts            # Typed Fetch wrapper for all backend endpoints
│   │   └── types/
│   │       └── index.ts          # All shared TypeScript types (33 ChartType literals, IntelligencePayload, etc.)
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
│
├── .env                          # Local secrets — NEVER commit (git-ignored)
├── .env.example                  # Safe template for environment setup
├── .gitignore
├── package.json                  # Root orchestration scripts
└── README.md
```

---

## Prerequisites

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| Node.js | v18 | v22 LTS |
| Python | 3.10 | 3.12 |
| MongoDB | 6.0 | 7.0 |
| npm | 9+ | 10+ |
| pip | 23+ | latest |

---

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd powerleau
```

### 2. Set up environment variables

```bash
cp .env.example .env
# Edit .env — set JWT_SECRET (32+ chars), MongoDB URL, and optional API keys
```

### 3. Install all dependencies (one command)

```bash
npm run install:all
```

This runs `npm install` (root dev tools) then `npm install --prefix frontend` (React app).

### 4. Install Python dependencies

```bash
pip install -r backend/requirements.txt
```

> **Tip:** Use a virtual environment:
> ```bash
> python -m venv .venv
> .venv\Scripts\activate   # Windows
> source .venv/bin/activate  # macOS/Linux
> pip install -r backend/requirements.txt
> ```

---

## Configuration & Environment Variables

Create a `.env` file in the project root (next to `package.json`). The backend reads it automatically via `pydantic-settings`.

```dotenv
# ── Required ────────────────────────────────────────────────────────────────
# Must be at least 32 random characters. Server refuses to start without it.
JWT_SECRET=your-very-long-random-secret-at-least-32-chars

# ── Database ─────────────────────────────────────────────────────────────────
MONGODB_URL=mongodb://localhost:27017/powerleau
DATABASE_NAME=powerleau

# Set to true ONLY for development/testing when MongoDB is unavailable.
# Default is false — a missing database is a hard startup failure in production.
ALLOW_IN_MEMORY_DB=false

# ── AI Services (optional — deterministic fallbacks used if unset) ───────────
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile      # Default; override to use another model
TAVILY_API_KEY=tvly-...

# ── App ──────────────────────────────────────────────────────────────────────
ENVIRONMENT=development     # or production
DEBUG=false
FRONTEND_URL=http://localhost:5173

# ── Tokens ───────────────────────────────────────────────────────────────────
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── Analysis ─────────────────────────────────────────────────────────────────
ANALYSIS_TIMEOUT_SECONDS=300
FISCAL_YEAR_START_MONTH=1   # 1=January, 4=April (affects Q1–Q4 definitions)
```

> **Never commit `.env` to version control.** The `.gitignore` explicitly excludes it.

---

## Running the Application

### Development (both servers, one command)

If a dev server is already running, stop it first with `Ctrl+C`, then run from the **project root**:

```bash
npm run dev
```

This uses `concurrently` to:
1. Kill any process already on port 8000 (`kill-port`)
2. Start the **FastAPI backend** with hot-reload
3. Wait for the backend to be ready (`wait-on tcp:127.0.0.1:8000`, up to 120s)
4. Start the **Vite frontend** dev server from `frontend/` (loading `frontend/.env`)

> **Google Sign-In note:** If Google sign-in shows an unauthorized domain error, add `localhost` under **Firebase Console → Authentication → Settings → Authorized domains**.

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger UI (API docs) | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Health check | http://localhost:8000/api/health |

### Production frontend build

```bash
npm run build:frontend
# Output: frontend/dist/ (served by any static host or Nginx)
```

---

## API Reference

All endpoints are prefixed with `/api`. Authentication uses Firebase ID tokens sent in the `Authorization: Bearer <token>` header.

### Authentication — `/api/auth`

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/auth/me` | Verify Firebase ID token, create or link user profile, and return current user |

### Datasets — `/api/datasets`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/datasets/upload` | Upload CSV/XLSX/JSON/Parquet (multipart, max 100 MB) |
| `GET`  | `/datasets` | List all datasets for current user |
| `GET`  | `/datasets/{id}` | Get dataset metadata + 20-row preview |
| `DELETE` | `/datasets/{id}` | Delete dataset + files from disk |

### Analysis — `/api/analysis`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/analysis/{dataset_id}` | Trigger analysis (returns `run_id` immediately; runs in background) |
| `GET`  | `/analysis/{run_id}/status` | Poll execution progress (`status`, `stage`, `progress_pct`, `current_message`) |
| `GET`  | `/analysis` | List all analysis runs for current user |

### Intelligence — `/api/intelligence`

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/intelligence/{run_id}` | Fetch complete intelligence payload (all 4 analytics types) |
| `POST` | `/intelligence/{run_id}/qa` | Submit a natural-language question; returns grounded answer |
| `DELETE` | `/intelligence/{run_id}/qa/history` | Clear conversation history for a run |

### Exports — `/api/exports`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/exports/{run_id}/pdf` | Download executive PDF report |
| `GET` | `/exports/{run_id}/pptx` | Download PowerPoint presentation |
| `GET` | `/exports/{run_id}/csv` | Download cleaned CSV |
| `GET` | `/exports/{run_id}/xlsx` | Download multi-sheet XLSX workbook |
| `GET` | `/exports/{run_id}/powerbi` | Download Power BI bundle (.zip) |

### History — `/api/history`

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/history` | Paginated list of past analysis runs |

### Profile — `/api/profile`

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/profile` | Get user profile |
| `PUT`  | `/profile` | Update name, avatar, settings |

### Health

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/api/health` | Returns `database_connected`, `groq_configured`, `groq_model`, `tavily_configured` |

---

## Backend Deep-Dive

### Data Ingestion & Cleaning

**`backend/ingestion/loader.py` — `UniversalDatasetLoader`**

- Supports `.csv`, `.xlsx`, `.json`, `.parquet`
- Computes `sha256` hash of raw file for integrity tracking
- Returns loader metadata: format, file size, raw row/column counts

**`backend/routes/datasets.py` — Upload endpoint**

- Reads in 256 KB chunks with 100 MB hard cap (raises HTTP 413 beyond limit)
- **Magic-byte validation** before writing to disk:
  - `.xlsx` → must start with `PK\x03\x04` (ZIP magic)
  - `.parquet` → must start with `PAR1`
  - `.json` → must start with `{` or `[`
  - `.csv` → no magic (text format; validated by parse attempt)
- Filename sanitized: path traversal stripped, only `[A-Za-z0-9._\- ]` kept

**`backend/processing/cleaner.py` — `AutomatedDataCleaner`**

1. **Physical type detection** per column (integer, float, boolean, datetime, string) — handles currency strings, percentage strings, mixed formats
2. **Semantic role classification**: identifier, datetime, monetary, metric, percentage, count, categorical, dimension
3. **Imputation**: median for numeric, mode for categorical, forward-fill for datetime
4. **Outlier flagging** (IQR × 1.5)
5. **Cleaning lineage** — step-by-step log with before/after statistics
6. **Data quality score** — completeness, uniqueness, validity, consistency → weighted A–F grade

**`backend/processing/engine.py` — `AdaptiveComputeEngine`**

- `get_summary_stats(df)` — column-level descriptive stats optimized for pandas

---

### Dual-Agent Execution Pipeline

**`backend/execution/executor.py`**

- Bounded `ThreadPoolExecutor` (CPU-bound ML work offloaded from async event loop)
- `run_in_executor(fn)` wraps sync agent `execute()` calls for `asyncio.gather`

**`backend/execution/pipeline.py` — `ExecutionPipeline.run_analysis()`**

Six named stages (progress % reported live to frontend):

| Stage | % | Activity |
|-------|---|---------|
| `initializing` | 10 | Load Parquet, set up evidence engine |
| `planning` | 25 | Resolve dataset name, build agent configs |
| `running` | 45 | **Both agents execute in parallel** via `asyncio.gather` |
| `validating` | 75 | Mathematical verification pass |
| `generating_evidence` | 85 | Evidence registry compile, Groq narrative, Tavily web intel |
| `completed` | 100 | Payload serialized and persisted to MongoDB |

Wraps everything in `asyncio.wait_for` with a configurable timeout (default 300 s).

**`backend/agents/data_analyst/` — DataAnalystAgent**

- `descriptive.py`: KPI cards (sum, mean, min, max, std per numeric column), trend lines, distribution histograms, pie/donut charts, stacked area charts, heatmap (Pearson correlation matrix), box plots, scatter plots, segment comparison, Pareto charts, waterfall charts, rankings
- `diagnostic.py`: Spearman + Pearson correlation with p-values, driver analysis (ANOVA / variance explained), anomaly detection (z-score + IQR), segment variance

**`backend/agents/data_science/` — DataScienceAgent**

- `target_detection.py`: Automatically detects problem type (binary classification, multiclass classification, regression, clustering, time-series forecast) based on column cardinality, data types, and semantic roles
- `predictive.py`: Trains multiple models per problem type (e.g. Random Forest, Gradient Boosting, Logistic/Linear Regression, KMeans), picks best by cross-validated metric, computes SHAP/permutation feature importances, generates what-if scenarios, produces time-series forecast
- `diagnostics.py`: Checks for overfitting (train vs. val gap), data leakage (suspiciously high test scores), class imbalance
- `prescriptive.py`: Ranks features by importance → generates action cards with priority, timeframe, estimated delta %; enriched by Groq with business rationale

---

### Evidence Engine

**`backend/evidence/engine.py` — `EvidenceEngine`**

Every KPI, correlation, driver, and ML metric registers an evidence item:

```python
evidence_id = engine.register_evidence(
    metric_name="Total Revenue",
    source_columns=["sales_revenue"],
    calculation_formula="SUM(sales_revenue)",
    aggregation_method="SUM",
    sample_values=[...],          # up to 5 raw values
    calculated_value=1_234_567.89,
    confidence_score=1.0,
    verification_status="Verified"
)
```

The registry is persisted in the full intelligence payload as `evidence_registry` (a `{evi_xxx: EvidenceItem}` dict). Every chart and KPI card carries its `evidence_id` — clicking "Why this chart?" in the UI traces back to the exact calculation.

---

### AI Integration (Groq + Tavily)

**`backend/ai/groq_service.py` — `GroqReasoningService`**

| Method | Purpose |
|--------|---------|
| `validate_configuration()` | Startup check: key presence + model name. No live API call (avoids burning tokens) |
| `generate_narrative(...)` | Executive briefing: headline, operational overview, diagnostic explanation, predictive outlook, strategic recommendations, top insights |
| `generate_prescriptive_roadmap(...)` | Per-action decision cards: finding, evidence, business impact, recommended action, expected outcome, risk tradeoff, time horizon, confidence |
| `answer_dataset_qa(...)` | Conversational Q&A: interprets the Python-computed answer, formats it in business language |

**Key safety guarantees:**
- `GROQ_API_KEY` unset → deterministic Python fallbacks used automatically (no crash)
- Prompts explicitly instruct Groq to only reference numbers from the verified context, never invent
- 401/404 errors (bad key, wrong model) are surfaced immediately in logs as `ERROR`, not silently swallowed
- Model ID single source of truth: `DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"` defined once in `config.py`, imported everywhere

**`backend/ai/tavily_service.py` — `TavilyWebIntelligenceService`**

- `TAVILY_API_KEY` unset → returns empty list (gracefully skipped)
- Up to 2 queries per analysis run (top driver + target variable)
- Results deduplicated by URL, capped at 6 items

---

### Export Engine

**`backend/routes/exports.py`**

- Each export format has its own route: `GET /api/exports/{run_id}/{format}`
- Exports stored in per-user subdirectory: `backend/exports/generated/{user_id}/`
- Auto-cleanup of files older than **1 hour** on each request (scoped to current user's directory)
- Served as `FileResponse` with correct MIME type and `Content-Disposition: attachment`

| File | Exporter class | Key library |
|------|---------------|-------------|
| `pdf_exporter.py` | `PDFReportExporter` | ReportLab |
| `pptx_exporter.py` | `PPTXReportExporter` | python-pptx |
| `csv_xlsx_exporter.py` | `DataFileExporter` | openpyxl, pandas |
| `powerbi_bundle.py` | `PowerBIBundleExporter` | zipfile, json |
| `chart_renderer.py` | `ChartRenderer` | matplotlib |

---

### Security

| Layer | Implementation |
|-------|---------------|
| **Authentication** | HTTP-only cookie (`access_token` + `refresh_token`), HS256 JWT |
| **Token revocation** | `jti` stored in `revoked_tokens` collection; MongoDB TTL index auto-expires |
| **Password storage** | bcrypt with per-password salt |
| **Startup gate** | `JWT_SECRET` checked at process start — `RuntimeError` if missing or < 32 chars |
| **CORS** | Explicit allowlist (`localhost:5173/5174/3000`, `127.0.0.1:5173/5174/3000`, `FRONTEND_URL`) — no wildcard |
| **Rate limiting** | SlowAPI, IP-based, applied per route |
| **File upload** | Magic-byte check, 100 MB cap, extension allowlist, filename sanitization |
| **MongoDB** | Hard startup failure if unreachable (unless `ALLOW_IN_MEMORY_DB=true`) |

---

## Frontend Deep-Dive

### Routing (`src/App.tsx`)

| Path | Page | Auth required |
|------|------|--------------|
| `/` | Home | No |
| `/auth` | Login / Register | No (redirects if logged in) |
| `/dashboard` | Dataset list + upload | Yes |
| `/intelligence/:runId` | Full analytics dashboard | Yes |
| `/profile` | User settings | Yes |

### State Management

- **Auth state** — `AuthContext` (React Context + `useReducer`); persists user to `localStorage` for page refresh
- **Theme** — `ThemeContext`; respects system preference, stored in user settings
- **Analysis polling** — `useEngineState` custom hook polls `/api/analysis/{runId}/status` every 2 s during execution

### Key Components

**`AutonomousExecutionEngine.tsx`** — The live execution stream shown while analysis runs:
- Stage cards with animated progress bars
- `LiveActivityConsole` — real-time log messages
- `EvidenceEngineStatus` — shows evidence items registering in real-time
- `ValidationGate` — displays mathematical verification status
- `ExecutionSummary` — final stats once complete

**`IntelligenceDashboard.tsx`** — 1,400+ line full analytics UI:
- Renders all 33 chart types via Recharts (`VisualizationCard` component)
- KPI grid, executive narrative, web intelligence panel
- Q&A chat interface with conversation history
- Export buttons (all 5 formats)
- Evidence modal ("Why this chart?")
- What-if scenario cards

**`src/services/api.ts`** — Fully-typed `fetch` wrapper:
- Sends cookies with every request (`credentials: 'include'`)
- CSRF token injected on state-changing requests
- Typed return types matching `src/types/index.ts`

**`src/types/index.ts`** — Single source of truth for all shared types:
- `ChartType` — exhaustive union of all 33 chart type literals
- `IntelligencePayload` — full response shape from `/api/intelligence/{runId}`
- `DataAnalystResult`, `DataScienceResult`, `EvidenceItem`, `KPICardData`, `AnalystVisualization`, etc.

---

## Database

PowerLeau uses **Google Cloud Firestore** as its primary database with the following collections:

| Collection | Description | Notes |
|------------|-------------|-------|
| `users` | User accounts (keyed by Firebase UID) | Unique email enforced via Firestore transaction |
| `datasets` | Dataset metadata + cleaning results | Filtered by `user_id` |
| `analysis_runs` | Pipeline status + intelligence payload | Payloads >750 KB offloaded to Cloud Storage or `result_chunks` subcollection |
| `exports` | Export metadata records | Linked to `user_id` and `run_id` |
| `audit_logs` | Security audit trail | Timestamped with Firestore Timestamps |
| `qa_history` | Per-run conversational Q&A history | Keyed by `run_id` |

### Migrated Users (Google Sign-In Linking)

PowerLeau uses **Google Sign-In only** via Firebase Authentication. Users migrated from MongoDB Atlas cannot keep their old passwords; they must sign in with Google using the **same email address** as their previous account. On first Google login, the backend automatically matches the verified email, links the migrated user profile to their Firebase UID, and reassigns ownership of their existing datasets, analysis runs, exports, and audit logs.

To run the one-time migration from MongoDB Atlas:

```bash
python -m backend.scripts.migrate_atlas_to_firestore --dry-run
python -m backend.scripts.migrate_atlas_to_firestore
```

---

## Testing

```bash
# Run the full test suite
python -m pytest backend/tests/ -v

# With coverage
python -m pytest backend/tests/ -v --cov=backend --cov-report=term-missing
```

**Current test suite (10 tests, 100% pass rate):**

| Test file | What it covers |
|-----------|---------------|
| `test_agents.py` | Full dual-agent execution on a synthetic DataFrame |
| `test_cleaner.py` | Type detection, semantic role assignment, cleaning lineage |
| `test_config_security.py` | JWT secret validation, Groq model ID fallback |
| `test_exports.py` | All 4 export format generators (PDF, PPTX, XLSX, Power BI) |
| `test_loader.py` | CSV and JSON ingestion, metadata extraction |
| `test_serialization.py` | numpy/pandas → JSON-safe type conversion |

### TypeScript type check

```bash
cd frontend
npx tsc --noEmit
```

### Frontend production build

```bash
npm run build:frontend
# Vite bundles 2765 modules → frontend/dist/
```

---

## Production Checklist

Before going to production, verify:

- [ ] `JWT_SECRET` is a securely generated random string of **32+ characters** (e.g. `openssl rand -hex 32`)
- [ ] `ALLOW_IN_MEMORY_DB` is `false` (default) — MongoDB must be reachable
- [ ] `ENVIRONMENT=production` and `DEBUG=false`
- [ ] `FRONTEND_URL` matches your actual production domain
- [ ] MongoDB has authentication enabled and credentials are in `MONGODB_URL`
- [ ] `GROQ_API_KEY` and `TAVILY_API_KEY` are set for AI features
- [ ] Rate limits are tuned for expected traffic (configure in route decorators)
- [ ] `backend/uploads/` and `backend/exports/generated/` are on a persistent volume
- [ ] HTTPS is enforced (the `secure` cookie flag should be `true` in production — currently gated on `DEBUG`)
- [ ] Log output is captured and rotated (e.g. via a process manager like PM2 or systemd)
- [ ] `frontend/dist/` is served by Nginx or a CDN — do not expose the Vite dev server

> **Bundle size note:** The frontend builds to ~879 kB (242 kB gzipped). Consider adding `build.rollupOptions.output.manualChunks` to Vite config to code-split Recharts and Framer Motion into separate chunks for faster initial load.

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FIREBASE_CREDENTIALS_PATH` | **Yes** | — | Path to Firebase service account JSON key; fatal startup error if missing/invalid |
| `FIREBASE_PROJECT_ID` | No | — | Firebase / GCP project ID |
| `FIREBASE_STORAGE_BUCKET` | No | — | Cloud Storage bucket for >750 KB analysis payloads (falls back to subcollection chunks) |
| `VITE_FIREBASE_API_KEY` | **Yes** (FE) | — | Firebase Web SDK API key |
| `VITE_FIREBASE_AUTH_DOMAIN` | **Yes** (FE) | — | Firebase Auth domain |
| `VITE_FIREBASE_PROJECT_ID` | **Yes** (FE) | — | Firebase project ID for frontend |
| `VITE_FIREBASE_APP_ID` | **Yes** (FE) | — | Firebase Web App ID |
| `GROQ_API_KEY` | No | — | Groq API key; deterministic fallbacks used if unset |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Groq model ID |
| `TAVILY_API_KEY` | No | — | Tavily search API key; web intel skipped if unset |
| `ENVIRONMENT` | No | `development` | `development` or `production` |
| `DEBUG` | No | `false` | Enables dev-mode behaviour |
| `HOST` | No | `127.0.0.1` | Uvicorn bind address |
| `PORT` | No | `8000` | Uvicorn bind port |
| `FRONTEND_URL` | No | `http://localhost:5173` | Added to CORS allowlist |
| `ANALYSIS_TIMEOUT_SECONDS` | No | `300` | Max pipeline runtime before timeout |
| `FISCAL_YEAR_START_MONTH` | No | `1` | 1=Jan, 4=Apr — affects Q1–Q4 definitions in Q&A |

---

## Known Limitations

- **Bundle size**: The single-page app bundles to ~879 kB before code-splitting; not critical for internal tooling but worth addressing for public-facing deployments.
- **ML auto-detection**: Problem type is inferred from column heuristics — exotic schemas (multi-label, multi-output) may fall back to clustering or `not_applicable`.
- **Time-series forecast**: Uses a simple trend model; high-frequency or seasonal datasets benefit from dedicated forecasting libraries (Prophet, statsmodels).
- **Groq rate limits**: Very large datasets may produce prompts near token-per-minute limits; `_FIELD_CHAR_LIMIT` and `_STATS_CHAR_LIMIT` truncation guards are in place.
- **In-memory fallback**: Not suitable for multi-process deployments (Gunicorn workers do not share memory).
- **Export TTL**: Files older than 1 hour are deleted. For longer retention, configure persistent object storage (S3, GCS).

---

## Contributing

1. Fork and clone the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes — keep backend and frontend concerns separated
4. Run tests: `python -m pytest backend/tests/ -v`
5. Run type checks: `cd frontend && npx tsc --noEmit`
6. Verify build: `npm run build:frontend`
7. Open a pull request with a clear description of what changed and why

**Code style:**
- Python: follow existing patterns, type-annotate new functions, never catch bare `Exception` without logging
- TypeScript: strict types — no `any`, extend `ChartType` for new chart literals
- All new numeric calculations must register evidence with `EvidenceEngine`

---

<p align="center">Built with FastAPI · React · scikit-learn · Groq · MongoDB</p>
