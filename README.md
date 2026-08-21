# FLYYY.AI — Policy Parser & Deterministic Compliance Evaluation Engine

An enterprise compliance engine that extracts machine-testable rules from unstructured policy manuals (PDFs) and continuously audits live infrastructure telemetry against approved rules using a deterministic, auditable comparison engine.

---

## 💡 What This System Does

1. **Reads Policy PDFs:** Ingests enterprise rulebooks (e.g., *"Database CPU must stay below 85%"*) and extracts structured compliance rules into an Intermediate Representation (IR) via Gemini 2.0 Flash (with an offline fallback mock provider).
2. **Enforces Human Review:** Places all extracted rules into a gated review workspace. Compliance scans are cryptographically and logically blocked until a human verifies and approves the rules.
3. **Deterministically Audits Evidence:** Evaluates real server telemetry against approved rules using typed mathematical comparisons in microseconds.
4. **Provides Full Provenance:** Generates plain-English verdicts linked back to the verbatim sentences from the original PDF document.

---

## 📸 Screenshots & UI Walkthrough

### 1. Policy Studio — PDF Ingestion & Human-in-the-Loop Review Gate
Upload policy PDFs, inspect LLM-extracted rules with verbatim provenance, confidence scores, and enforce human review before scanning.
![Policy Studio Screenshot](docs/screenshots/policy_studio_view.png)

### 2. Compliance Scanner — Live Telemetry Audit & Score Gauge
Submit real-time telemetry JSON, view severity-weighted score gauge, and inspect plain-English verdicts per asset.
![Compliance Scanner Score](docs/screenshots/compliance_score_gauge.png)

### 3. Multi-Asset Telemetry Breakdown & Historical Audit Trail
Inspect observed values vs policy targets across individual database, API, and cache assets with one-click JSON audit report download.
![Asset Breakdown Details](docs/screenshots/scan_results_lower.png)

---

## 🏛️ Architecture

```mermaid
graph TB
    subgraph INPUT["📄 Inputs"]
        PDF["Policy PDF Document"]
        EVIDENCE["System Telemetry Evidence JSON"]
    end

    subgraph EXTRACT["🧠 Layer 1: Extraction Pipeline (Runs Once at Upload)"]
        PDFPLUMBER["pdfplumber\n(PDF → Text)"]
        GEMINI["Gemini 2.0 Flash\n(Structured JSON Mode)"]
        MOCK["MockProvider\n(Offline Fallback)"]
        PYDANTIC["Pydantic Validation\n+ Confidence Scoring"]
    end

    subgraph GATE["🔒 Human-in-the-Loop Review Gate"]
        DRAFT["Draft Rules (Status: Draft)"]
        APPROVE["Human Reviewer Verification"]
        APPROVED["Approved Rules (Status: Approved)"]
    end

    subgraph ENGINE["⚡ Layer 2: Evaluation Engine (Deterministic, Runs Every Scan)"]
        EXTRACTOR["MetricExtractor\n(Safe Dot-Path Traversal)"]
        EVALUATOR["RuleEvaluator\n(8 Operators, Typed Assertions)"]
        SCORER["ComplianceRunner\n(Severity-Weighted Formula)"]
    end

    subgraph OUTPUT["📊 Results & Auditing"]
        DASHBOARD["Interactive Dashboard\n(Score + Asset Breakdowns)"]
        EXPORT["JSON Audit Report Export"]
    end

    PDF --> PDFPLUMBER --> GEMINI & MOCK --> PYDANTIC --> DRAFT
    DRAFT --> APPROVE --> APPROVED
    APPROVED --> EXTRACTOR
    EVIDENCE --> EXTRACTOR
    EXTRACTOR --> EVALUATOR --> SCORER --> DASHBOARD --> EXPORT

    style EXTRACT fill:#fff3e0,stroke:#e65100
    style GATE fill:#e3f2fd,stroke:#1565c0
    style ENGINE fill:#e8f5e9,stroke:#2e7d32
```

---

## 🎯 Core Architectural Decisions

### 1. Hybrid LLM Extraction + Deterministic Engine
- **The Problem:** An all-LLM evaluator gives non-deterministic verdicts across runs, hallucinates math, and costs money on every scan. An all-regex system breaks on varied phrasing.
- **The Solution:** Use LLMs **once** at upload time for language comprehension (converting text to structured IR), and pure code for evaluation ($92 > 85$ is deterministic). Evaluation runs in microseconds with zero token costs.

### 2. Why Not RAG?
- RAG is designed to search a large corpus (500 documents) for answers to known questions.
- In policy compliance, we have **one document** and need **exhaustive discovery** (extracting *every* testable requirement). Gemini 2.0 Flash easily ingests the entire document in one single-step call with zero chunking boundary errors.

### 3. Why No Agent Framework?
- Rule extraction is fundamentally a single-step transformation: `PDF Text → Structured JSON`. Heavy agent loops add unnecessary latency, tokens, and fragile dependencies without adding value.

---

## ⚖️ Compliance Scoring Formula

Scoring uses a **severity-weighted ratio**:

$$\text{Compliance Score} = \frac{\sum \text{Earned Weights of Passing Checks}}{\sum \text{Total Weights of Scored Checks}} \times 100$$

### Severity Weights:
- **Critical:** Weight 10 (Failure severely impacts security/availability)
- **High:** Weight 5
- **Medium:** Weight 2
- **Low:** Weight 1

### Worked Example:
Suppose 1 Critical check fails and 9 Low checks pass:
$$\text{Score} = \frac{9 \times 1}{(1 \times 10) + (9 \times 1)} \times 100 = \frac{9}{19} \times 100 = 47.37\%$$

*One critical failure tanks the score from 90% down to 47.4%, accurately reflecting high risk.*

### Edge Case Handling:
| Scenario | Result | Rationale |
|---|---|---|
| **Metric absent in evidence** | `EvalStatus.SKIP` | Excluded from denominator. Missing data $\neq$ failure. |
| **Corrupted data type** | `EvalStatus.ERROR` | Captured with clear audit reason. |
| **All rules skipped** | `Score = N/A` | Prevents misleading 0% or 100%. |
| **Unapproved rules** | Scan rejected (`400 Bad Request`) | Enforces human-in-the-loop compliance. |

---

## 📋 What This System Can and Cannot Express

| Clause Type | Example | Status | Roadmap / V2 Plan |
|:--|:--|:--|:--|
| **Simple Numeric Threshold** | *"CPU must be below 85%"* | ✅ Expressible | Native V1 support |
| **Boolean State** | *"Auto-scaling must be enabled"* | ✅ Expressible | Native V1 support |
| **Categorical Equality** | *"Region must equal us-east-1"* | ✅ Expressible | Native V1 support |
| **Temporal Window** | *"Average CPU over 5 minutes < 85%"* | ⚠️ Point-in-time | V2: Rolling aggregation engine |
| **Compound Conditions** | *"CPU < 85% AND Memory < 70%"* | ⚠️ 2 separate rules | V2: Compound boolean logic trees |
| **Cross-Asset Ratio** | *"Staging latency ≤ 120% of Prod"* | ❌ Out of scope | V2: Multi-asset relational engine |

---

## 🛠️ Tech Stack & Setup

- **Backend:** FastAPI (Python 3.11+), Pydantic V2, SQLAlchemy, `asyncpg`, `pdfplumber`, `google-genai`
- **Database:** PostgreSQL 16+
- **Frontend:** React 19, Vite, Vanilla CSS Design System, Lucide Icons
- **Orchestration:** Docker & Docker Compose

---

## 🚀 Quickstart: Running the Application

### Option A: One-Command Docker Setup
```bash
docker-compose up --build
```
- Frontend UI: `http://localhost:5173`
- Backend API: `http://localhost:8000/docs`

---

### Option B: Local Development Setup

#### 1. Backend:
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run database migrations and start server
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend:
```powershell
cd frontend
npm install
npm run dev
```

---

## 🧪 Automated Testing

Run the complete test suite (42 tests covering engine math, mock LLM ingestion, and API scan gates):

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest tests/ -v
```

```text
============================= 42 passed in 3.79s ==============================
```

---

## 📂 Project Structure

```text
flyyyy/
├── docker-compose.yml
├── README.md
├── implementation_plan.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── generate_sample_pdfs.py
│   ├── sample_policies/
│   │   ├── infrastructure_governance.pdf
│   │   └── ai_model_governance.pdf
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas/
│   │   │   ├── rule.py
│   │   │   ├── policy.py
│   │   │   └── scan.py
│   │   ├── core/
│   │   │   ├── engine/
│   │   │   │   ├── extractor.py
│   │   │   │   ├── evaluator.py
│   │   │   │   └── runner.py
│   │   │   └── llm/
│   │   │       ├── prompts.py
│   │   │       ├── provider.py
│   │   │       ├── mock.py
│   │   │       └── gemini.py
│   │   ├── services/
│   │   │   ├── ingestion.py
│   │   │   └── evaluation.py
│   │   └── routers/
│   │       ├── policies.py
│   │       ├── rules.py
│   │       └── scans.py
│   └── tests/
│       ├── test_engine.py
│       ├── test_ingestion.py
│       └── test_api.py
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.js
    ├── index.html
    ├── public/
    │   └── sample_evidence/
    │       ├── aws_infra_mixed.json
    │       ├── all_passing.json
    │       └── all_failing.json
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── api.js
        ├── styles/
        │   └── index.css
        └── components/
            ├── shared/
            │   ├── Nav.jsx
            │   ├── SeverityBadge.jsx
            │   └── StatusBadge.jsx
            ├── PolicyStudio/
            │   ├── PolicyStudio.jsx
            │   ├── UploadZone.jsx
            │   ├── RuleCard.jsx
            │   └── ApprovalBanner.jsx
            └── ComplianceScanner/
                ├── ComplianceScanner.jsx
                ├── EvidenceInput.jsx
                ├── ScoreGauge.jsx
                ├── AssetCard.jsx
                └── ScanHistory.jsx
```

---

## 📄 License
MIT
