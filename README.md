# Policy Parser

An AI-powered compliance engineering tool. **Policy Parser** extracts compliance requirements from unstructured documents (like PDFs) and deterministically evaluates system evidence against those rules to produce weighted compliance reports.

## 🏗️ Architecture

The project is built with a clear separation of concerns:

1. **LLM Extraction Layer (Planned):** Uses AI to read compliance documents and extract rules into a structured Internal Representation (IR).
2. **Deterministic Evaluation Engine (Completed):** A purely code-driven engine that takes the IR rules and evaluates them against JSON evidence (e.g., from an API or server). No LLM hallucinations, 100% reproducible audits.

## ✨ Features (Core Engine)

- **Pydantic IR:** Strongly typed rule definitions (`PolicyRule`) ensuring valid schema.
- **Resilient Metric Extraction:** Safely extracts deeply nested JSON values using dot-notation (e.g., `metrics.cpu.utilization`) with robust handling of missing keys and malformed paths.
- **Deterministic Evaluation:** Type-safe comparisons ensuring correct handling of integers, floats, booleans (fixes the Python string-to-bool trap), and strings.
- **Weighted Compliance Scoring:** Aggregates results into a `ComplianceReport` and calculates a percentage score weighted by rule severity (Critical, High, Medium, Low).
- **Clear Audit Messages:** Generates human-readable explanations of why a rule passed or failed.

## 🚀 Getting Started

### Prerequisites
- Python 3.9+

### Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/mtoenail/policy-parser.git
   cd policy-parser/backend
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Tests

The core evaluation engine is fully unit-tested to guarantee deterministic behavior. Run the test suite using `pytest`:

```bash
python -m pytest tests/test_engine.py -v
```

## 📝 Roadmap

- [x] Build Core Evaluation Engine (Models, Extractor, Evaluator, Runner)
- [ ] Connect Gemini LLM for PDF rule extraction
- [ ] Expose FastAPI endpoints for evaluation and extraction
- [ ] Implement database models for persistent storage (PostgreSQL/SQLAlchemy)
