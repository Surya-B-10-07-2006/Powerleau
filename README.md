# ⚡ PowerLeau — Verified Intelligence Analytics Platform

<p align="center">
  <strong>Enterprise-grade, column-agnostic, dual-agent analytics and machine learning platform</strong><br/>
  Transforms raw datasets into verified, evidence-backed intelligence with full calculation lineage.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white"/>
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white"/>
  <img alt="React" src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white"/>
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white"/>
  <img alt="Firebase" src="https://img.shields.io/badge/Firebase-Firestore-FFCA28?logo=firebase&logoColor=black"/>
  <img alt="Groq" src="https://img.shields.io/badge/Groq-AI-FF4A00?logo=data:image/svg+xml;base64,&logoColor=white"/>
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.4%2B-F7931E?logo=scikitlearn&logoColor=white"/>
  <img alt="Vite" src="https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white"/>
  <img alt="TailwindCSS" src="https://img.shields.io/badge/TailwindCSS-3-06B6D4?logo=tailwindcss&logoColor=white"/>
  <img alt="Tests" src="https://img.shields.io/badge/tests-passing-brightgreen?logo=pytest"/>
</p>

---

## 📋 Table of Contents

1. [Overview](#-overview)
2. [Architecture](#-architecture)
3. [Feature Tour](#-feature-tour)
4. [Tech Stack](#-tech-stack)
5. [Project Structure](#-project-structure)
6. [Prerequisites](#-prerequisites)
7. [Installation](#-installation)
8. [Environment Variables](#-environment-variables)
9. [Running the Application](#-running-the-application)
10. [API Reference](#-api-reference)
11. [Backend Deep-Dive](#-backend-deep-dive)
12. [Frontend Deep-Dive](#-frontend-deep-dive)
13. [Testing](#-testing)
14. [Production Checklist](#-production-checklist)

---

## 🔭 Overview

**PowerLeau** is an end-to-end analytics platform that accepts raw business datasets (CSV, XLSX, JSON, Parquet) and autonomously produces verified, evidence-backed intelligence across four analytical tiers:

| Tier | Description |
|---|---|
| 📊 **Descriptive** | KPIs, trends, distributions, rankings, heatmaps, pie charts, waterfall charts |
| 🔍 **Diagnostic** | Correlation matrices, driver analysis, anomaly detection, segment variance |
| 🤖 **Predictive** | Automated ML (classification, regression, clustering, time-series forecast), SHAP importances, what-if simulators |
| 🎯 **Prescriptive** | Priority-ranked action cards with Groq-synthesized rationale, decision matrices, resource allocation guidance |

> Every number, chart, and narrative is **traceable** to the exact column, formula, record count, and verification status that produced it. Groq and Tavily receive only pre-verified Python artifacts — they interpret and format, never invent.

---

## 🏗 Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                      CLIENT  (React 18 / Vite 5)                     │
│         Auth · Dashboard · Intelligence Dashboard · Exec Stream      │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  HTTPS / Cookie-based JWT (Firebase)
┌───────────────────────────────▼──────────────────────────────────────┐
│                    FastAPI  (Uvicorn ASGI, port 8000)                 │
│   /api/auth  /api/datasets  /api/analysis  /api/intelligence         │
│   /api/exports  /api/history  /api/profile                           │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                      Execution Pipeline                        │  │
│  │  ┌──────────────────────┐    ┌────────────────────────────┐   │  │
│  │  │   Data Analyst Agent  │    │   Data Science Agent       │   │  │
│  │  │  · Descriptive        │    │  · Predictive ML           │   │  │
│  │  │  · Diagnostic         │    │  · Target Detection        │   │  │
│  │  └──────────────────────┘    │  · Prescriptive Actions    │   │  │
│  │           │                  └────────────────────────────┘   │  │
│  │           └────────────── Evidence Engine ────────────────┘   │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────────┐ │
│  │  Groq LLM   │  │   Tavily     │  │      Export Engine          │ │
│  │  (Narrative │  │  (Web Intel  │  │  PDF · PPTX · CSV · Power BI│ │
│  │   Q&A)      │  │   Enrich.)   │  └─────────────────────────────┘ │
│  └─────────────┘  └──────────────┘                                  │
└──────────────────────────────────────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                    Firebase / Firestore                               │
│       Auth · Datasets · Analysis History · User Profiles             │
└──────────────────────────────────────────────────────────────────────┘
```

---

## ✨ Feature Tour

- **Drag-and-drop dataset upload** — CSV, XLSX, JSON, Parquet (auto-cleaned, validated)
- **Column-agnostic intelligence** — no schema configuration required; agents discover dimensions automatically
- **Dual-agent execution pipeline** — Data Analyst Agent + Data Science Agent run sequentially with evidence linking
- **Evidence Engine** — every computed metric carries source column, formula, record count, and verification hash
- **Groq-powered narratives** — LLM generates business rationale from pre-verified numerical outputs only
- **Tavily web enrichment** — optional live web context appended to intelligence reports
- **Conversational Q&A** — natural-language queries grounded in real Pandas calculations
- **Executive exports** — PDF, PowerPoint (PPTX), cleaned CSV/XLSX, Power BI bundle
- **Firebase Auth** — email/password and Google SSO with JWT cookie sessions
- **Rate limiting** — SlowAPI-based per-route throttling
- **Dark / Light theme** — persistent theme context across sessions
- **Live execution stream** — real-time SSE-based progress UI with stage cards, timeline, and console

---

## 🛠 Tech Stack

### Backend

| Layer | Technology | Version |
|---|---|---|
| Web Framework | FastAPI | ≥ 0.110 |
| ASGI Server | Uvicorn | ≥ 0.28 |
| Data Validation | Pydantic v2 + pydantic-settings | ≥ 2.6 |
| Data Processing | Pandas, NumPy, SciPy | ≥ 2.2 / 1.26 / 1.12 |
| Machine Learning | scikit-learn | ≥ 1.4 |
| Visualizations | Matplotlib | ≥ 3.8 |
| Auth & Database | Firebase Admin SDK + Firestore | ≥ 6.5 |
| AI Inference | Groq SDK | ≥ 0.5 |
| Web Search | Tavily Python | ≥ 0.3.3 |
| PDF Export | ReportLab | ≥ 4.1 |
| PPTX Export | python-pptx | ≥ 0.6.23 |
| Excel / Parquet | openpyxl, pyarrow | ≥ 3.1.2 / 15.0 |
| Rate Limiting | SlowAPI | ≥ 0.1.9 |
| Testing | pytest, pytest-asyncio | ≥ 8.0 / 0.23 |

### Frontend

| Layer | Technology | Version |
|---|---|---|
| UI Framework | React | 18.3 |
| Language | TypeScript | 5.7 |
| Build Tool | Vite | 5.4 |
| Styling | TailwindCSS | 3.4 |
| Routing | React Router DOM | 6.29 |
| Animations | Framer Motion | 11 |
| Charts | Recharts | 2.15 |
| Auth & Config | Firebase Web SDK | 13.4 |
| Icons | Lucide React | 0.474 |
| Utilities | clsx, tailwind-merge | — |

---

## 📁 Project Structure

```
Powerleau/
│
├── 📄 package.json               # Root — dev orchestration scripts (concurrently)
├── 📄 package-lock.json
├── 📄 .env                       # Root environment variables (backend)
├── 📄 .env.example               # Environment variable template
├── 📄 .gitignore
│
├── 🐍 backend/                   # FastAPI Python backend
│   ├── 📄 main.py                # FastAPI app entry point, router registration, CORS
│   ├── 📄 requirements.txt       # Python dependencies
│   ├── 📄 requirements-dev.txt   # Dev/test-only dependencies
│   ├── 📄 __init__.py
│   │
│   ├── 🤖 agents/                # Dual-Agent Execution System
│   │   ├── 📄 __init__.py
│   │   ├── 📁 data_analyst/      # Data Analyst Agent (Descriptive + Diagnostic)
│   │   │   ├── 📄 agent.py       # Agent orchestrator & evidence linking
│   │   │   ├── 📄 descriptive.py # Descriptive analytics module
│   │   │   └── 📄 diagnostic.py  # Diagnostic analytics module
│   │   └── 📁 data_science/      # Data Science Agent (Predictive + Prescriptive)
│   │       ├── 📄 agent.py       # Agent orchestrator & model routing
│   │       ├── 📄 predictive.py  # ML pipeline (classification, regression, clustering, forecast)
│   │       ├── 📄 prescriptive.py# Action cards, decision matrices, priority ranking
│   │       ├── 📄 diagnostics.py # Additional diagnostic utilities
│   │       └── 📄 target_detection.py # Auto-detects target column + task type
│   │
│   ├── 🧠 ai/                    # External AI Service Integrations
│   │   ├── 📄 __init__.py
│   │   ├── 📄 groq_service.py    # Groq LLM: narrative synthesis, Q&A, prescriptive rationale
│   │   └── 📄 tavily_service.py  # Tavily: web intelligence enrichment
│   │
│   ├── 🗄 database/              # Firebase / Firestore Layer
│   │   ├── 📄 __init__.py
│   │   ├── 📄 connection.py      # Firestore connection manager (singleton)
│   │   ├── 📄 models.py          # Firestore document models
│   │   ├── 📄 repositories.py    # CRUD repositories for all collections
│   │   └── 📄 migrations.py      # Schema migration utilities
│   │
│   ├── 🔬 evidence/              # Evidence Engine
│   │   ├── 📄 __init__.py
│   │   ├── 📄 engine.py          # Evidence generation, hashing, traceability
│   │   └── 📄 validator.py       # Cross-evidence consistency checks
│   │
│   ├── ⚙️  execution/            # Execution Pipeline Coordinator
│   │   ├── 📄 __init__.py
│   │   ├── 📄 coordinator.py     # Orchestrates dual-agent sequential execution
│   │   ├── 📄 pipeline.py        # Stage management, progress events, SSE emission
│   │   └── 📄 state.py           # Mutable execution state & stage lifecycle
│   │
│   ├── 📤 exports/               # Export Engine
│   │   ├── 📄 __init__.py
│   │   ├── 📄 pdf_exporter.py    # ReportLab PDF generation (charts + tables + narrative)
│   │   ├── 📄 pptx_exporter.py   # python-pptx PowerPoint slide deck generation
│   │   ├── 📄 csv_xlsx_exporter.py # Cleaned CSV / XLSX export
│   │   ├── 📄 powerbi_bundle.py  # Power BI .pbix-compatible bundle packager
│   │   ├── 📄 chart_renderer.py  # Matplotlib/Seaborn chart generation (PNG/SVG)
│   │   └── 📁 generated/         # Runtime-generated export files (gitignored)
│   │
│   ├── 📥 ingestion/             # Data Ingestion & Validation
│   │   ├── 📄 __init__.py
│   │   ├── 📄 loader.py          # Multi-format file loader (CSV, XLSX, JSON, Parquet)
│   │   └── 📄 validator.py       # Schema & integrity validation on upload
│   │
│   ├── 🔧 processing/            # Data Processing & Cleaning
│   │   ├── 📄 __init__.py
│   │   ├── 📄 cleaner.py         # Null imputation, type coercion, deduplication
│   │   ├── 📄 transformer.py     # Feature engineering, normalization, encoding
│   │   └── 📄 profiler.py        # Dataset profiling & metadata extraction
│   │
│   ├── 🌐 routes/                # FastAPI Routers (REST API)
│   │   ├── 📄 __init__.py
│   │   ├── 📄 auth.py            # POST /api/auth/verify, /logout, /me
│   │   ├── 📄 datasets.py        # POST /api/datasets/upload, GET /list, /detail, DELETE
│   │   ├── 📄 analysis.py        # POST /api/analysis/run, GET /status, /stream (SSE)
│   │   ├── 📄 intelligence.py    # GET /api/intelligence/{id}, POST /ask (Q&A)
│   │   ├── 📄 exports.py         # POST /api/exports/{format}, GET /download/{id}
│   │   ├── 📄 history.py         # GET /api/history, /history/{id}, DELETE
│   │   └── 📄 profile.py         # GET/PATCH /api/profile
│   │
│   ├── 📐 schemas/               # Pydantic Request/Response Schemas
│   │   ├── 📄 __init__.py
│   │   ├── 📄 analysis.py        # Analysis request/response schemas
│   │   ├── 📄 datasets.py        # Dataset upload & metadata schemas
│   │   └── 📄 intelligence.py    # Intelligence response & Q&A schemas
│   │
│   ├── 🔒 security/              # Security & Auth Middleware
│   │   ├── 📄 __init__.py
│   │   ├── 📄 firebase_auth.py   # Firebase ID token verification, JWT cookie extraction
│   │   └── 📄 rate_limiter.py    # SlowAPI limiter instance & per-route decorators
│   │
│   ├── 🧪 tests/                 # Backend Test Suite
│   │   ├── 📄 __init__.py
│   │   ├── 📄 test_agents.py     # Dual-agent unit & integration tests
│   │   ├── 📄 test_cleaner.py    # Data cleaning pipeline tests
│   │   ├── 📄 test_config_security.py # Settings & auth security tests
│   │   ├── 📄 test_exports.py    # Export engine tests (PDF, PPTX, CSV)
│   │   ├── 📄 test_firestore_repositories.py # Firestore CRUD tests (mocked)
│   │   ├── 📄 test_loader.py     # File ingestion loader tests
│   │   └── 📄 test_serialization.py # Schema serialization / deserialization tests
│   │
│   ├── 📦 uploads/               # Uploaded dataset files (gitignored)
│   │
│   ├── 🛠 utils/                 # Shared Utilities
│   │   ├── 📄 __init__.py
│   │   ├── 📄 config.py          # Pydantic Settings (loads .env)
│   │   ├── 📄 logger.py          # Structured logging setup
│   │   ├── 📄 helpers.py         # Shared helper functions
│   │   └── 📄 serializers.py     # JSON-safe serialization for Pandas/NumPy types
│   │
│   ├── ✅ validation/            # Input Validation Layer
│   │   └── 📄 validators.py      # Cross-cutting field & business-rule validators
│   │
│   └── 🗃 scripts/               # Utility Scripts
│       └── 📄 migrate_to_firestore.py # One-time MongoDB → Firestore migration script
│
└── ⚛️  frontend/                 # React + Vite TypeScript frontend
    ├── 📄 index.html             # Vite HTML entry point
    ├── 📄 package.json           # Frontend NPM dependencies
    ├── 📄 vite.config.ts         # Vite build configuration (proxy → :8000)
    ├── 📄 tsconfig.json          # TypeScript compiler options
    ├── 📄 tailwind.config.js     # TailwindCSS configuration
    ├── 📄 postcss.config.js      # PostCSS (autoprefixer)
    ├── 📄 .env                   # Frontend Firebase Web SDK keys (VITE_*)
    │
    └── 📁 src/
        ├── 📄 main.tsx           # React DOM entry point
        ├── 📄 App.tsx            # Root router (React Router DOM v6)
        ├── 📄 index.css          # TailwindCSS directives + global styles
        │
        ├── 🔧 config/
        │   └── 📄 firebase.ts    # Firebase Web SDK initialization
        │
        ├── 🌍 context/
        │   ├── 📄 AuthContext.tsx  # Firebase auth state, user session management
        │   └── 📄 ThemeContext.tsx # Dark/light theme toggle, localStorage persistence
        │
        ├── 📐 layouts/
        │   ├── 📄 MainLayout.tsx  # Root layout wrapper (Navbar + Footer + outlet)
        │   ├── 📄 Navbar.tsx      # Top navigation bar (auth-aware, theme toggle)
        │   └── 📄 Footer.tsx      # Footer component
        │
        ├── 📄 pages/
        │   ├── 📄 Home.tsx               # Landing / marketing page
        │   ├── 📄 Auth.tsx               # Sign-in / Sign-up (Firebase email + Google SSO)
        │   ├── 📄 Dashboard.tsx          # Main dataset upload & analysis launch dashboard
        │   ├── 📄 IntelligenceDashboard.tsx # Full intelligence results viewer (4 tiers + exports)
        │   └── 📄 Profile.tsx            # User profile settings & analysis history
        │
        ├── 🚀 components/execution/      # Live Execution Stream Components
        │   ├── 📄 AutonomousExecutionEngine.tsx # Top-level SSE orchestration container
        │   ├── 📄 AgentExecutionStream.tsx      # SSE event consumer & state manager
        │   ├── 📄 ExecutionTimeline.tsx         # Stage-by-stage visual timeline
        │   ├── 📄 ExecutionStageCard.tsx        # Individual stage status card
        │   ├── 📄 ExecutionSummary.tsx          # Completion summary panel
        │   ├── 📄 EvidenceEngineStatus.tsx      # Live evidence count & verification status
        │   ├── 📄 LiveActivityConsole.tsx       # Scrolling real-time log console
        │   ├── 📄 ProgressSignal.tsx            # Animated progress indicator
        │   ├── 📄 DataFlowConnector.tsx         # Visual data-flow connector lines
        │   ├── 📄 ValidationGate.tsx            # Pre-analysis validation gate UI
        │   ├── 📄 useEngineState.ts             # Custom hook: execution state machine
        │   ├── 📄 types.ts                      # Execution component TypeScript types
        │   └── 📄 index.ts                      # Barrel re-exports
        │
        ├── 🌐 services/
        │   └── 📄 api.ts           # Axios/fetch wrapper — all backend API calls
        │
        └── 📝 types/
            └── 📄 index.ts         # Shared TypeScript interfaces & types
```

---

## ✅ Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.10+ | Recommend 3.11 for best performance |
| Node.js | 18+ | LTS recommended |
| npm | 9+ | Bundled with Node.js |
| Firebase project | — | Firestore + Auth must be enabled |
| Groq API key | — | Optional — enables AI narratives & Q&A |
| Tavily API key | — | Optional — enables web intelligence enrichment |

---

## 🚀 Installation

### 1 · Clone the Repository

```bash
git clone https://github.com/<your-org>/powerleau.git
cd powerleau
```

### 2 · Create a Python Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3 · Install All Dependencies

```bash
# Install root (orchestration) + frontend Node dependencies
npm run install:all

# Install backend Python dependencies
pip install -r backend/requirements.txt
```

### 4 · Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials — see [Environment Variables](#-environment-variables) below.

---

## 🔐 Environment Variables

### Root `.env` — Backend Configuration

```dotenv
# ── Application ───────────────────────────────────────────────
ENVIRONMENT=development
DEBUG=true
HOST=127.0.0.1
PORT=8000
FRONTEND_URL=http://localhost:5173

# ── Firebase Admin SDK (Backend) ──────────────────────────────
FIREBASE_CREDENTIALS_PATH=./firebase-service-account.json
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_STORAGE_BUCKET=your-firebase-project-id.appspot.com

# ── External AI & Integrations ────────────────────────────────
GROQ_API_KEY=your-groq-api-key              # Optional — AI narratives & Q&A
GROQ_MODEL=openai/gpt-oss-120b              # Groq model name (default)
TAVILY_API_KEY=your-tavily-api-key          # Optional — web enrichment

# ── Analysis Configuration ────────────────────────────────────
ANALYSIS_TIMEOUT_SECONDS=300
FISCAL_YEAR_START_MONTH=1
```

### `frontend/.env` — Firebase Web SDK

```dotenv
VITE_FIREBASE_API_KEY=your-firebase-web-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-firebase-project-id
VITE_FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=your-messaging-sender-id
VITE_FIREBASE_APP_ID=your-firebase-app-id
```

> **Firebase Setup:** Download your Firebase Admin service account JSON from the Firebase Console → Project Settings → Service Accounts → "Generate new private key". Save it as `firebase-service-account.json` in the project root.

---

## ▶️ Running the Application

### Development Mode (Recommended)

The root `package.json` orchestrates both servers with `concurrently`:

```bash
npm run dev
```

This command:
1. Kills any existing process on port 8000
2. Starts the **FastAPI** backend at `http://127.0.0.1:8000` (with hot-reload)
3. Waits for the backend to be ready, then starts the **Vite** frontend at `http://localhost:5173`

### Individual Commands

```bash
# Backend only
npm run dev:backend

# Frontend only (requires backend already running)
npm run dev:frontend

# Build frontend for production
npm run build:frontend
```

### API Documentation (Dev only)

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/docs` | Swagger UI — interactive API explorer |
| `http://127.0.0.1:8000/redoc` | ReDoc — full API reference |
| `http://127.0.0.1:8000/api/health` | Health check endpoint |

---

## 📡 API Reference

### Authentication (`/api/auth`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/verify` | Verify Firebase ID token, set JWT cookie |
| `POST` | `/api/auth/logout` | Clear session cookie |
| `GET` | `/api/auth/me` | Return authenticated user profile |

### Datasets (`/api/datasets`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/datasets/upload` | Upload CSV, XLSX, JSON, or Parquet file |
| `GET` | `/api/datasets` | List all datasets for current user |
| `GET` | `/api/datasets/{id}` | Get dataset metadata & schema |
| `DELETE` | `/api/datasets/{id}` | Delete a dataset and its associated analyses |

### Analysis (`/api/analysis`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/analysis/run` | Launch dual-agent analysis pipeline |
| `GET` | `/api/analysis/{id}/status` | Poll current execution status |
| `GET` | `/api/analysis/{id}/stream` | SSE stream of real-time execution events |

### Intelligence (`/api/intelligence`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/intelligence/{id}` | Retrieve full 4-tier intelligence report |
| `POST` | `/api/intelligence/{id}/ask` | Conversational Q&A grounded in Pandas results |

### Exports (`/api/exports`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/exports/{id}/pdf` | Generate & cache PDF report |
| `POST` | `/api/exports/{id}/pptx` | Generate & cache PowerPoint deck |
| `POST` | `/api/exports/{id}/csv` | Export cleaned dataset as CSV |
| `POST` | `/api/exports/{id}/xlsx` | Export cleaned dataset as XLSX |
| `POST` | `/api/exports/{id}/powerbi` | Generate Power BI bundle |
| `GET` | `/api/exports/download/{file_id}` | Download a previously generated export |

### History & Profile

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/history` | List all analysis runs for current user |
| `GET` | `/api/history/{id}` | Retrieve a specific historical run |
| `DELETE` | `/api/history/{id}` | Delete a historical analysis |
| `GET` | `/api/profile` | Get user profile |
| `PATCH` | `/api/profile` | Update user profile settings |

---

## 🔬 Backend Deep-Dive

### Data Ingestion & Cleaning

The ingestion pipeline (`backend/ingestion/`, `backend/processing/`) handles:

- **Multi-format loading** — CSV, XLSX, JSON, Parquet via pandas + pyarrow
- **Schema validation** — column count, type inference, encoding detection
- **Auto-cleaning** — null imputation (median/mode/forward-fill), type coercion, duplicate removal
- **Dataset profiling** — cardinality, distribution stats, inferred column semantic types (numeric, categorical, datetime, text, ID)

### Dual-Agent Execution Pipeline

```
Upload → Clean → Profile
              │
              ▼
   ┌──────────────────────┐
   │  Data Analyst Agent  │   ← Descriptive + Diagnostic tier
   │  backend/agents/     │
   │  data_analyst/       │
   └──────────┬───────────┘
              │  Evidence artifacts
              ▼
   ┌──────────────────────┐
   │  Data Science Agent  │   ← Predictive + Prescriptive tier
   │  backend/agents/     │
   │  data_science/       │
   └──────────┬───────────┘
              │
              ▼
         Evidence Engine
         (traceability hashes)
              │
              ▼
         AI Enrichment
         (Groq + Tavily)
```

**Data Analyst Agent** (`backend/agents/data_analyst/`):
- `descriptive.py` — KPIs, trend lines, distributions, heatmaps, pie/waterfall charts
- `diagnostic.py` — Pearson/Spearman correlation, driver analysis, anomaly (IQR + Z-score), segment variance

**Data Science Agent** (`backend/agents/data_science/`):
- `target_detection.py` — auto-identifies target column and task type (classification / regression / clustering / time-series)
- `predictive.py` — trains multiple sklearn models, runs cross-validation, computes SHAP importances
- `prescriptive.py` — generates ranked action cards with Groq rationale, decision matrices
- `diagnostics.py` — advanced residual analysis and model diagnostic utilities

### Evidence Engine

Every metric produced by either agent is wrapped in an `Evidence` object:

```python
Evidence(
    metric_name  = "total_revenue",
    value        = 4_823_501.72,
    source_cols  = ["revenue"],
    formula      = "df['revenue'].sum()",
    record_count = 12_450,
    verified     = True,
    hash         = "sha256:a3f1..."
)
```

Groq and Tavily receive only the verified numerical outputs. They cannot fabricate data.

### AI Integration (Groq + Tavily)

| Service | Role | Fallback |
|---|---|---|
| **Groq** (`groq_service.py`) | Narrative synthesis, conversational Q&A, prescriptive rationale | Deterministic template-based output |
| **Tavily** (`tavily_service.py`) | Appends live web market context to intelligence reports | Skipped silently |

Both services are **optional** — the platform is fully functional without API keys.

### Export Engine (`backend/exports/`)

| File | Output | Library |
|---|---|---|
| `pdf_exporter.py` | Multi-page PDF with charts, tables, narrative | ReportLab |
| `pptx_exporter.py` | Branded slide deck (title, KPI, chart, action slides) | python-pptx |
| `csv_xlsx_exporter.py` | Cleaned dataset in CSV or XLSX format | pandas + openpyxl |
| `powerbi_bundle.py` | Zipped Power BI–compatible data model | pyarrow + json |
| `chart_renderer.py` | PNG/SVG chart images for embedding | Matplotlib |

### Security

- **Firebase ID token verification** (`security/firebase_auth.py`) — every protected route requires a valid Firebase JWT extracted from the `Authorization` header or `session` cookie
- **Rate limiting** (`security/rate_limiter.py`) — SlowAPI decorators on upload and analysis routes prevent abuse
- **CORS** — explicit origin allowlist in `main.py` (no wildcard + credentials)
- **Global exception handler** — masks internal stack traces from API consumers

---

## 🖥 Frontend Deep-Dive

### Routing (React Router DOM v6)

```
/              → Home.tsx           (public landing page)
/auth          → Auth.tsx           (Firebase sign-in / sign-up)
/dashboard     → Dashboard.tsx      (protected — dataset upload + analysis launch)
/intelligence/:id → IntelligenceDashboard.tsx (protected — results viewer)
/profile       → Profile.tsx        (protected — settings & history)
```

### Context Providers

| Context | File | Responsibility |
|---|---|---|
| `AuthContext` | `context/AuthContext.tsx` | Firebase `onAuthStateChanged`, user object, sign-out |
| `ThemeContext` | `context/ThemeContext.tsx` | Dark/light toggle, localStorage persistence |

### Execution Stream Components (`components/execution/`)

The live execution stream is a fully decoupled component system driven by SSE:

```
AutonomousExecutionEngine  ← top-level SSE orchestrator
  └── AgentExecutionStream ← SSE consumer, state dispatcher
        ├── ExecutionTimeline
        │     └── ExecutionStageCard (×N stages)
        ├── EvidenceEngineStatus
        ├── LiveActivityConsole
        ├── ProgressSignal
        ├── DataFlowConnector
        └── ExecutionSummary (shown on completion)
```

The `useEngineState` custom hook manages the state machine (idle → running → stage-N → complete/error).

### Services Layer (`services/api.ts`)

Thin typed wrappers around `fetch` for all backend endpoints. Handles:
- Auth header injection from Firebase ID token
- JSON response parsing with TypeScript generics
- Centralized error handling and re-throw

---

## 🧪 Testing

```bash
# Run the full test suite from the project root
pytest backend/tests/ -v

# Run a specific test module
pytest backend/tests/test_agents.py -v

# Run with coverage report
pytest backend/tests/ --cov=backend --cov-report=term-missing
```

| Test File | Covers |
|---|---|
| `test_agents.py` | Data Analyst + Data Science agent logic |
| `test_cleaner.py` | Null handling, deduplication, type coercion |
| `test_config_security.py` | Pydantic settings loading, auth edge cases |
| `test_exports.py` | PDF, PPTX, CSV, Power BI generation |
| `test_firestore_repositories.py` | Firestore CRUD with mocked Firebase |
| `test_loader.py` | CSV, XLSX, JSON, Parquet ingestion |
| `test_serialization.py` | Pydantic schema round-trips |

---

## 🏭 Production Checklist

- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Use a production ASGI server (e.g. `gunicorn -k uvicorn.workers.UvicornWorker`)
- [ ] Store `firebase-service-account.json` in a secrets manager (not in the repo)
- [ ] Restrict CORS `_allowed_origins` in `main.py` to your production domain
- [ ] Set `ANALYSIS_TIMEOUT_SECONDS` appropriate for your hardware
- [ ] Enable Firebase App Check to prevent abuse of Firebase Auth endpoints
- [ ] Run `npm run build:frontend` and serve the `frontend/dist/` directory via nginx/CDN
- [ ] Configure rate limit thresholds in `security/rate_limiter.py` for expected traffic
- [ ] Set up log aggregation for structured logs from `utils/logger.py`
- [ ] Add `backend/uploads/` and `backend/exports/generated/` to `.gitignore` (already done)

---

<p align="center">
  Built with ⚡ by the PowerLeau team · <em>Verified Intelligence, Not Hallucinated Answers</em>
</p>
