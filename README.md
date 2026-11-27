# PowerLeau — Verified Intelligence Analytics Platform

**PowerLeau** is an enterprise-grade, column-agnostic, dual-agent analytics and machine learning platform. It transforms raw datasets (CSV, XLSX, JSON, Parquet) into verified, evidence-backed descriptive, diagnostic, predictive, and prescriptive intelligence with full calculation lineage.

---

## 🚀 Architecture Highlights

```text
REAL DATASET (CSV / XLSX / JSON / PARQUET)
    ↓
AUTOMATIC SCHEMA & SEMANTIC ROLE DETECTION
    ↓
DATA QUALITY PROFILING & AUTOMATED CLEANING
    ↓
PARALLEL AUTONOMOUS AGENT EXECUTION
    ├── AGENT 1: DATA ANALYST (Descriptive & Diagnostic)
    └── AGENT 2: DATA SCIENCE (Predictive & Prescriptive ML)
    ↓
EVIDENCE ENGINE & CALCULATION LINEAGE
    ↓
ENTERPRISE INTELLIGENCE DASHBOARD
    ├── Verified KPIs, Trends, Drivers, Heatmaps
    ├── Model Diagnostics, Confusion Matrix, SHAP Explainability
    ├── Interactive What-If Scenario Simulator
    └── Safe Conversational Analytics
    ↓
EXECUTIVE EXPORTS (PDF / PPTX / Cleaned CSV & XLSX / Power BI Bundle)
```

---

## 🛠️ Quick Start

### 1. Prerequisites
- **Node.js**: v18+ (tested on Node v22)
- **Python**: 3.10+ (tested on Python 3.12)
- **MongoDB**: Running locally on `mongodb://localhost:27017` (fallback in-memory cache enabled if offline)

### 2. Installation

```bash
# Install frontend dependencies
cd frontend
npm install

# Install backend dependencies
cd ../backend
pip install -r requirements.txt

# Install root orchestration tools
cd ..
npm install
```

### 3. Run Both Servers Concurrently

```bash
npm run dev
```

- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **Interactive API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🔒 Security & Verification
- Strict calculation provenance: Every KPI, correlation, and driver traces directly to source columns, formula, and sample data.
- Backend-only AI synthesis: Groq and Tavily never invent figures; they receive verified Python calculation artifacts.
- JWT-based authentication with bcrypt password encryption.
