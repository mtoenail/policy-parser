# FLYYY.AI — Revised Implementation Plan

---

## What Are We Building? (The Plain English Version)

Imagine a company has a rulebook (a PDF) that says things like *"Our servers must keep CPU usage below 85%"*. Now imagine they also have live data from their actual servers showing CPU is at 92%.

We're building a web app that:
1. **Reads** the rulebook PDF and pulls out every rule as structured data
2. **Lets a human review** those extracted rules (because AI isn't perfect)
3. **Compares** real server data against the approved rules
4. **Shows a dashboard** with clear pass/fail verdicts and plain-English explanations

That's it. Policy in, evidence in, compliance verdicts out.

---

## Why This Architecture? (The One Paragraph That Matters Most)

The system is split into **two fundamentally different layers** because the two halves of the problem are fundamentally different:

- **Extracting rules from a PDF** is a language comprehension task — messy, ambiguous, varied. LLMs are great at this.
- **Evaluating evidence against rules** is a math assertion — `92 > 85` is either true or false. There's no room for "the AI thinks maybe."

So we use an **LLM for extraction** (the hard part) and a **deterministic code engine for evaluation** (the critical part). This means:
- Extraction is flexible (handles any phrasing)
- Evaluation is reproducible (same input = same output, every time)
- Evaluation is fast (microseconds, not seconds)
- Evaluation is auditable (every verdict shows the exact comparison performed)
- LLM cost is paid **once** at upload time, **never** during scans

> An all-LLM system would give different verdicts on different runs. An all-regex system would break when phrasing changes. The hybrid approach is the only one that's simultaneously flexible, deterministic, fast, and auditable.

---

## Why Not RAG? (Critical Design Decision)

RAG (Retrieval-Augmented Generation) is designed to answer **known questions** over **large corpora** — "find me the paragraph about data retention in these 500 documents."

Our problem is the **opposite**:
- We don't know the questions in advance — the whole point is to **discover** what rules exist
- We have **one document** at a time, not a corpus of 500
- A 50-page PDF is ~20K tokens — it fits trivially in Gemini Flash's 1M token context window
- We need **exhaustive extraction** (find EVERY rule), not selective retrieval (find ONE answer)

RAG would require us to formulate queries before we know what the document contains. That's a circular dependency. Sending the full document to the LLM in a single call is simpler, more accurate (no retrieval ranking to get wrong), and produces better results because the LLM sees the complete context (cross-references, acronyms, document structure).

## Why No Agent Framework?

The problem statement warns:
> *"Use an agent or LLM framework such as LangGraph only if it adds clear value."*

Our extraction is a **single-step LLM call**: policy text → structured JSON. An agent loop (observe → plan → act → repeat) would add latency, complexity, and ~15 transitive dependencies for what is fundamentally one `gemini.generate_content()` call. Direct API integration is more transparent, more debuggable, and avoids the "numerous APIs without clear explanation" anti-pattern the assignment explicitly warns against.

---

## Architecture Diagram

```mermaid
graph TB
    subgraph INPUT["📄 Input"]
        PDF["Policy PDF"]
        EVIDENCE["Evidence JSON"]
    end

    subgraph EXTRACT["🧠 Extraction Layer — Non-Deterministic, Runs Once"]
        PDFPLUMBER["pdfplumber\n(PDF → raw text)"]
        GEMINI["Gemini 2.0 Flash\n(full-doc JSON mode)"]
        MOCK["MockProvider\n(offline fallback)"]
        VALIDATE["Pydantic Validation\n+ Confidence Scoring"]
    end

    subgraph REVIEW["👁️ Human Review Gate"]
        DRAFT["Draft Rules\n(LLM output)"]
        APPROVED["Approved Rules\n(human-verified)"]
    end

    subgraph ENGINE["⚡ Evaluation Layer — Deterministic, Runs Every Scan"]
        EXTRACTOR["MetricExtractor\n(find the value in evidence)"]
        EVALUATOR["RuleEvaluator\n(8 operators, typed comparison)"]
        SCORER["ComplianceScorer\n(severity-weighted formula)"]
        REASONER["AuditReasoner\n(plain-English verdicts)"]
    end

    subgraph OUTPUT["📊 Output"]
        DASHBOARD["Dashboard\n(score + per-asset verdicts)"]
        EXPORT["JSON Export\n(full audit trail)"]
    end

    PDF --> PDFPLUMBER --> GEMINI & MOCK --> VALIDATE --> DRAFT
    DRAFT -->|"Human approves"| APPROVED
    APPROVED --> EXTRACTOR
    EVIDENCE --> EXTRACTOR
    EXTRACTOR --> EVALUATOR --> SCORER & REASONER --> DASHBOARD --> EXPORT

    style EXTRACT fill:#fff3e0,stroke:#e65100
    style ENGINE fill:#e8f5e9,stroke:#2e7d32
    style REVIEW fill:#e3f2fd,stroke:#1565c0
```

---

## Phase 1: Domain Models + Rule Engine + Tests

*This is the foundation. Everything else depends on it.*

### What's a "Domain Model"?

Think of it as the **blueprint** for your data. Before you write any application logic, you define exactly what shape your data has. In Python, we use **Pydantic models** — classes that describe every field, its type, and its constraints. If someone tries to create a rule with severity `"banana"`, Pydantic will reject it immediately instead of letting bad data silently corrupt your system.

### The PolicyRule Model — Your Intermediate Representation (IR)

This is the most important data structure in the entire app. Every unstructured sentence from a policy PDF gets converted into one of these:

```python
class PolicyRule(BaseModel):
    """
    Every rule the LLM extracts from a policy becomes one of these.

    Think of it as a single, machine-readable compliance check.
    Example: "CPU must be below 85%" becomes:
        metric_path = "cpu_utilization"
        operator = "<"
        threshold = 85
        severity = "critical"
    """
    id: UUID                      # Unique identifier for this rule
    policy_id: UUID               # Which policy document this came from
    clause_text: str              # The EXACT original sentence from the PDF
    description: str              # Human-friendly summary ("CPU must be below 85%")
    target_asset_type: str        # What kind of thing this applies to ("database_server")
    metric_path: str              # Where to find the value in evidence JSON ("cpu_utilization")
    operator: Operator            # How to compare ("<", ">=", "is_true", etc.)
    threshold: Any                # The target value (85, true, ["us-east-1", "eu-west-1"])
    threshold_type: str           # What kind of value threshold is ("numeric", "boolean", "string", "list")
    severity: Severity            # How bad is it if this fails? (critical/high/medium/low)
    status: RuleStatus            # Lifecycle: draft → approved or rejected
    extraction_confidence: float  # LLM's self-reported confidence (0.0 to 1.0)
    extraction_notes: str         # LLM's notes on ambiguity
    created_at: datetime          # When this was extracted
```

**Why `clause_text`?** Provenance. If an auditor asks "where did this rule come from?", you can show the exact sentence from the original PDF. This is non-negotiable in real compliance systems.

**Why `extraction_confidence`?** The LLM isn't always sure. A clause like *"CPU must be below 85%"* is clear (confidence: 0.95). A clause like *"Systems must maintain adequate performance levels"* is vague (confidence: 0.4). We surface this in the UI so the human reviewer knows where to focus attention.

### Operators — The 8 Comparisons We Support

```python
class Operator(str, Enum):
    """
    Every rule boils down to: "Is [actual value] [operator] [threshold]?"

    Example: Is 92 < 85? → No → FAIL
    Example: Is true == true? → Yes → PASS
    """
    LT = "<"            # Less than
    LTE = "<="          # Less than or equal
    GT = ">"            # Greater than
    GTE = ">="          # Greater than or equal
    EQ = "=="           # Equals
    NEQ = "!="          # Not equals
    IS_TRUE = "is_true"     # Value must be true
    IS_FALSE = "is_false"   # Value must be false
```

> **Why only 8?** The problem statement's example uses exactly 2 (`<` and `is_true`). We include 8 to cover realistic policies (numeric comparisons, equality checks, boolean assertions). We do NOT include `IN`, `CONTAINS`, `EXISTS` etc. unless our sample policies actually produce rules that need them. Dead code is worse than missing features — it inflates the test matrix and suggests you didn't think about what's actually needed.
>
> If during development our sample policies need more operators, we add them. The `OPERATOR_MAP` dispatch pattern makes adding a new operator a 1-line change.

### The Severity System

```python
class Severity(str, Enum):
    CRITICAL = "critical"   # weight: 10
    HIGH = "high"           # weight: 5
    MEDIUM = "medium"       # weight: 2
    LOW = "low"             # weight: 1
```

**Why severity weights matter:** Imagine 1 critical rule fails and 9 low rules pass. Without weights, the score would be 90% — misleadingly high. With weights:

$$\text{Score} = \frac{9 \times 1}{(1 \times 10) + (9 \times 1)} \times 100 = \frac{9}{19} \times 100 = 47.4\%$$

One critical failure **tanks the score**. That's the correct behavior — a critical security violation shouldn't be hidden behind 9 passing low-priority checks.

**Edge cases we must handle:**
| Scenario | Behavior | Why |
|---|---|---|
| All rules skip (metric not found in evidence) | Score = N/A, not 0% or 100% | No data ≠ failure |
| 0 approved rules | Scan rejected with 400 error | Nothing to evaluate |
| All pass | 100% | Clean bill of health |
| All fail | 0% | Everything is broken |

### MetricExtractor — Finding Values in Evidence JSON

When the evaluator runs, it needs to find the actual value in the evidence. The evidence JSON looks like:
```json
{
  "asset_id": "prod-db-01",
  "asset_type": "database_server",
  "metrics": {
    "cpu_utilization": 92
  }
}
```

And the rule says `metric_path = "metrics.cpu_utilization"`. The `MetricExtractor` walks the dot-separated path to find the value:

```
"metrics.cpu_utilization"
    → evidence["metrics"]            → {"cpu_utilization": 92}
    → evidence["metrics"]["cpu_utilization"]  → 92
    → Found! Return 92
```

If the path doesn't resolve (the evidence doesn't have that field), it returns `found=False` — and the verdict becomes `SKIP`, not `FAIL`. **A missing metric is not the same as a violation.** This is a deliberate design decision documented in the README.

### RuleEvaluator — The Deterministic Engine

This is the heart of the system. It's a **pure function**: give it a rule and a value, it gives you a verdict. No network calls, no randomness, no state.

```python
# Pseudocode for how evaluation works:
def evaluate(rule, actual_value):
    if actual_value is None:
        return SKIP  # metric not found in evidence

    comparison = OPERATOR_MAP[rule.operator]  # get the right function
    try:
        passed = comparison(actual_value, rule.threshold)  # run it
    except TypeError:
        return ERROR  # type mismatch (comparing string to number)

    if passed:
        return PASS, "CPU utilization is 72%, which is within the maximum threshold of 85%"
    else:
        return FAIL, "CPU utilization is 92%, which exceeds the maximum threshold of 85%"
```

**Why "pure function" matters:** This code has no side effects. It doesn't touch the database, make API calls, or modify any state. It takes inputs and returns outputs. This makes it:
- **Trivially testable** — unit tests are just `assert evaluate(rule, 92) == FAIL`
- **Deterministic** — same inputs always produce the same output
- **Fast** — microseconds, not seconds
- **Auditable** — the verdict string explains exactly what happened

### Unit Tests (Built Alongside, Not After)

| Test | What It Validates |
|---|---|
| Each of 8 operators: pass case | The operator returns `True` when it should |
| Each of 8 operators: fail case | The operator returns `False` when it should |
| Missing metric → `SKIP` | Graceful handling, not a crash |
| Type mismatch (string vs number) → `ERROR` | Error handling with audit explanation |
| Dot-notation path traversal | MetricExtractor walks nested JSON correctly |
| Flat key fallback | MetricExtractor handles non-nested evidence |
| Scoring: 1 critical fail + 9 low pass → ~47% | Severity weighting works correctly |
| Scoring: all skip → N/A (no division by zero) | Edge case doesn't crash |

---

## Phase 2: LLM Extraction Pipeline + Database + API

*This is where the PDF becomes structured data, and where the backend comes to life.*

### Full-Document Extraction (Not Per-Chunk, Not RAG)

The pipeline is intentionally simple:

```
PDF file
    ↓
pdfplumber extracts ALL text from ALL pages → one big string
    ↓
That string goes to Gemini 2.0 Flash in a SINGLE API call
    ↓
Gemini returns a JSON array of extracted rules
    ↓
Pydantic validates each rule (rejects malformed ones)
    ↓
Valid rules are saved to PostgreSQL with status = "draft"
```

**Why one call instead of chunking the PDF?** Three reasons:
1. **No segmentation bugs.** Chunking a PDF into "clauses" sounds easy but is actually hard — what if a rule spans two paragraphs? What if a paragraph contains 3 rules? The LLM handles this naturally when it sees the whole document.
2. **Cross-references work.** If page 5 says "As per Section 3.2..." and Section 3.2 is on page 2, the LLM has both in context.
3. **It fits easily.** A 50-page PDF is ~20K tokens. Gemini Flash accepts 1M tokens. We're using 2% of the capacity.

### The Extraction Prompt (First-Class Artifact)

This is NOT a throwaway string buried in code. It lives in its own file, is version-controlled, and is the single most important piece of prompt engineering in the project.

```python
# core/llm/prompts.py

EXTRACTION_SYSTEM_PROMPT = """
You are a compliance rule extraction engine. You will receive the full text 
of an enterprise policy document. Your job is to extract EVERY machine-testable 
compliance rule as structured JSON.

## Output Format
Return a JSON array. Each element must match this schema exactly:
{
  "clause_text": "The exact sentence from the document this rule comes from",
  "description": "A short human-readable summary of the rule",
  "target_asset_type": "What kind of infrastructure this applies to (e.g., database_server, ec2_instance, iam_role, ml_model)",
  "metric_path": "The evidence field to check (e.g., cpu_utilization, auto_scaling_enabled)",
  "operator": "One of: <, <=, >, >=, ==, !=, is_true, is_false",
  "threshold": "The target value (number, boolean, or string)",
  "threshold_type": "One of: numeric, boolean, string",
  "severity": "One of: critical, high, medium, low",
  "extraction_confidence": "A number between 0.0 and 1.0",
  "extraction_notes": "Any ambiguity or assumptions you made"
}

## Rules for Extraction
1. Extract ALL testable requirements, even if one sentence contains multiple.
2. Only extract requirements that can be tested against measurable evidence. 
   Skip aspirational statements like "we strive to maintain excellence."
3. Set extraction_confidence honestly:
   - 0.9-1.0: Clear, unambiguous numeric or boolean requirement
   - 0.7-0.89: Requirement is clear but some interpretation was needed
   - 0.5-0.69: Significant ambiguity — document your assumptions
   - Below 0.5: Do not extract — too vague to be machine-testable
4. Use extraction_notes to document any assumptions.
5. For operator: use "<" when the policy says "below/under/less than/must not exceed"
   and "is_true" when the policy says something "must be enabled/active/on."

## Examples

Input clause: "Our production database servers must operate with CPU 
utilization below 85% under normal operating conditions."
Output:
{
  "clause_text": "Our production database servers must operate with CPU utilization below 85% under normal operating conditions.",
  "description": "CPU utilization must be below 85%",
  "target_asset_type": "database_server",
  "metric_path": "cpu_utilization",
  "operator": "<",
  "threshold": 85,
  "threshold_type": "numeric",
  "severity": "critical",
  "extraction_confidence": 0.95,
  "extraction_notes": "Mapped 'normal operating conditions' as unconditional. Time-window context not captured in V1 schema."
}

Input clause: "We keep auto-scaling enabled for all production workloads."
Output:
{
  "clause_text": "We keep auto-scaling enabled for all production workloads.",
  "description": "Auto-scaling must be enabled",
  "target_asset_type": "application_server",
  "metric_path": "auto_scaling_enabled",
  "operator": "is_true",
  "threshold": true,
  "threshold_type": "boolean",
  "severity": "high",
  "extraction_confidence": 0.92,
  "extraction_notes": "'All production workloads' — applies to any asset_type in production environment."
}
"""
```

**Why few-shot examples in the prompt?** Without examples, the LLM might use `"<="` instead of `"<"` for "below 85%", or might format confidence as a string instead of a float. The examples **anchor** the output format so the LLM knows exactly what we expect. This is dramatically more reliable than zero-shot.

**Why JSON mode?** Gemini Flash has a native JSON mode that guarantees the output is valid JSON. Without it, the LLM might wrap the JSON in markdown code fences, add commentary, or produce invalid syntax. JSON mode eliminates an entire class of parsing bugs.

### The Provider Pattern (GeminiProvider + MockProvider)

```python
class LLMProvider(Protocol):
    """
    This is an INTERFACE — it defines what methods any provider must have,
    but doesn't implement them. Both GeminiProvider and MockProvider 
    implement this same interface.
    
    Why? The rest of your code calls provider.extract_rules() and doesn't 
    care whether it's talking to Gemini's API or a hardcoded mock. This 
    means you can swap providers without changing a single line of 
    application code.
    """
    async def extract_rules(self, full_text: str) -> list[RuleExtractionResult]: ...
```

- **GeminiProvider**: Makes the real API call to Gemini 2.0 Flash. Used when `OFFLINE_MODE=false`.
- **MockProvider**: Returns hardcoded rules for the sample policies shipped with the repo. Used when `OFFLINE_MODE=true` (the default). This lets an evaluator run the full demo without obtaining an API key.

**The MockProvider is simple on purpose.** It only handles the 2 sample policies we ship. It's not trying to be a fake LLM — it's just a fallback so the demo works offline.

### Database — PostgreSQL

**Why PostgreSQL instead of SQLite?**
- The problem statement says *"PostgreSQL preferred"* — match the stated preference
- PostgreSQL handles `UUID`, `JSONB`, and `TIMESTAMP WITH TIME ZONE` natively
- It runs as one line in `docker-compose.yml` — minimal extra setup
- SQLAlchemy abstracts the SQL differences — our Python code is identical either way

### Database Schema

```mermaid
erDiagram
    POLICIES ||--o{ RULES : "has many"
    POLICIES ||--o{ SCANS : "has many"
    SCANS ||--o{ EVALUATION_RESULTS : "produces"
    RULES ||--o{ EVALUATION_RESULTS : "evaluated in"

    POLICIES {
        uuid id PK
        string filename
        string title
        text raw_text
        datetime uploaded_at
        int total_rules
        int approved_rules
    }

    RULES {
        uuid id PK
        uuid policy_id FK
        text clause_text
        string description
        string target_asset_type
        string metric_path
        string operator
        json threshold
        string threshold_type
        string severity
        string status
        float extraction_confidence
        text extraction_notes
        datetime created_at
    }

    SCANS {
        uuid id PK
        uuid policy_id FK
        json evidence_payload
        float compliance_score
        int total_checks
        int passed
        int failed
        int skipped
        int errors
        datetime executed_at
    }

    EVALUATION_RESULTS {
        uuid id PK
        uuid scan_id FK
        uuid rule_id FK
        string asset_id
        string status
        json actual_value
        string expected
        text audit_reason
        string metric_path_used
        datetime evaluated_at
    }
```

**What each table does:**
- **POLICIES** — One row per uploaded PDF. Stores the filename, extracted raw text, and counts of rules.
- **RULES** — One row per extracted compliance rule. Links back to its parent policy. Has a `status` field that tracks the review lifecycle (draft → approved/rejected).
- **SCANS** — One row per compliance scan. Stores the evidence JSON that was evaluated, the overall score, and summary counts.
- **EVALUATION_RESULTS** — One row per rule-per-asset check. This is the detailed audit trail. If you scan 3 assets against 5 rules, you get 15 rows.

> **V1 Simplification:** No rule versioning, no junction tables. If a rule is edited, it's edited in place. This is a documented trade-off — rule version pinning for audit immutability is a V2 feature.

### REST API Endpoints

| Method | Endpoint | What It Does |
|---|---|---|
| `GET` | `/api/health` | Returns system status. Frontend uses this to verify the backend is running. |
| `POST` | `/api/policies/upload` | Accepts a PDF file, extracts text, calls LLM, saves rules as drafts, returns everything. |
| `GET` | `/api/policies` | Lists all uploaded policies with rule counts. |
| `GET` | `/api/policies/{id}` | Returns one policy with all its rules. |
| `PATCH` | `/api/rules/{id}/status` | Changes a rule's status (draft → approved, or draft → rejected). |
| `POST` | `/api/scans/run` | Accepts `{policy_id, evidence_json}`. Runs all approved rules against evidence. Returns full results. |
| `GET` | `/api/scans` | Lists all past scans with scores. |
| `GET` | `/api/scans/{id}` | Returns one scan with all its evaluation results. |

**The Scan Gate — Critical Behavior:**

When someone calls `POST /api/scans/run`, the backend checks: *"Are ALL rules for this policy approved?"* If any rules are still `draft` or `rejected`, it returns a `400 Bad Request` error:

```json
{
  "detail": "Cannot run scan: 3 rules are not approved",
  "unapproved_rule_ids": ["uuid-1", "uuid-2", "uuid-3"]
}
```

This is enforced at the **API level**, not just the UI. Even if someone calls the API directly (bypassing the frontend), they can't run a scan with unreviewed rules. This is a fundamental compliance requirement — you don't evaluate against rules that haven't been human-verified.

---

## Phase 3: React Frontend

*Two screens. Clean, functional, no extra flourish.*

### Tech Choices

- **React 19** — already scaffolded in the project
- **Vite** — already configured, starts in <1 second
- **react-router-dom** — for proper URL-based navigation between screens (needs to be added)
- **No component library** — custom CSS. This is a small app; a UI library adds bundle size and learning curve for minimal benefit
- **`fetch()` for API calls** — no axios needed for 8 endpoints

### Screen 1: Policy Studio (`/policy-studio`)

This is where the user uploads a PDF and reviews the extracted rules.

**What the user sees:**

```
┌──────────────────────────────────────────────────────────────┐
│  FLYYY.AI                              Policy Studio         │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │    📄 Drop your policy PDF here, or click to browse    │  │
│  │       Supported: .pdf  •  Max 10MB                     │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ⚠️ 3 of 5 rules pending approval                           │
│  Approve all rules before running a compliance scan.         │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  CPU utilization < 85%              🔴 CRITICAL        │  │
│  │  Status: ○ Draft    Confidence: 0.95                   │  │
│  │                                                        │  │
│  │  ▸ Original clause: "Our production database servers   │  │
│  │    must operate with CPU utilization below 85%..."      │  │
│  │  ▸ LLM notes: "Clear numeric threshold. High conf."    │  │
│  │                                                        │  │
│  │                          [ ✓ Approve ]  [ ✗ Reject ]   │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Auto-scaling must be enabled       🟠 HIGH            │  │
│  │  Status: ● Approved    Confidence: 0.92                │  │
│  │                                     ✓ Approved         │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  When all rules are approved:  [ → Go to Scanner ]           │
└──────────────────────────────────────────────────────────────┘
```

**Key behaviors:**
- Upload triggers `POST /api/policies/upload`, shows a spinner while waiting (2-5 seconds for Gemini)
- Each rule is displayed as a **card** — expandable to show the verbatim clause text and LLM notes
- Low confidence (< 0.8) shows an **amber warning** — tells the reviewer "the AI wasn't very sure about this one, look closely"
- Approve/Reject buttons call `PATCH /api/rules/{id}/status`
- The banner at the top updates as rules are approved
- Once ALL rules are approved, a "Go to Scanner" button appears

### Screen 2: Compliance Scanner (`/scanner`)

This is where the user pastes evidence JSON, runs a scan, and sees results.

```
┌──────────────────────────────────────────────────────────────┐
│  FLYYY.AI                           Compliance Scanner       │
├────────────────────────┬─────────────────────────────────────┤
│  INPUT                 │  RESULTS                            │
│                        │                                     │
│  Policy:               │  ┌──────────────────────────────┐   │
│  [▼ Select a policy ]  │  │        47.4%                 │   │
│                        │  │   ████████░░░░░░░░░░░        │   │
│  Evidence JSON:        │  │   Compliance Score            │   │
│  ┌──────────────────┐  │  │                              │   │
│  │ {                │  │  │  ✅ 9 Pass   ❌ 1 Fail       │   │
│  │   "assets": [    │  │  │  ⏭️ 0 Skip   ⚠️ 0 Error     │   │
│  │     ...          │  │  └──────────────────────────────┘   │
│  │   ]              │  │                                     │
│  │ }                │  │  ┌─ prod-db-server-01 ──────────┐   │
│  └──────────────────┘  │  │                              │   │
│                        │  │  ❌ CPU Utilization           │   │
│  Quick Load:           │  │     Actual: 92%              │   │
│  [Sample: Mixed]       │  │     Required: < 85%          │   │
│  [Sample: All Pass]    │  │     "CPU utilization is 92%, │   │
│  [Sample: All Fail]    │  │      which exceeds the max   │   │
│                        │  │      threshold of 85%"       │   │
│                        │  │                              │   │
│  ┌──────────────────┐  │  │  ✅ Auto-Scaling             │   │
│  │ 🔍 Run Scan      │  │  │     Actual: true            │   │
│  └──────────────────┘  │  │     Required: is_true        │   │
│                        │  │     "Auto-scaling is ✓"      │   │
│                        │  └──────────────────────────────┘   │
│                        │                                     │
│                        │  [ 📥 Export JSON Report ]          │
├────────────────────────┴─────────────────────────────────────┤
│  Scan History                                                │
│  #2 │ Capacity Gov │ 47.4% │ 2026-08-20 14:32              │
│  #1 │ Capacity Gov │ 100%  │ 2026-08-20 13:15              │
└──────────────────────────────────────────────────────────────┘
```

**Key behaviors:**
- Policy dropdown only shows policies where ALL rules are approved
- JSON textarea validates as you type — red border for invalid JSON
- "Quick Load" buttons fill the textarea with pre-built sample evidence files
- "Run Scan" is disabled if JSON is invalid or no policy is selected (tooltip says why)
- Results appear in-place after scan completes — no page navigation
- Score color: red (< 60%), amber (60-79%), green (≥ 80%)
- Each asset card shows per-rule verdicts with the plain-English audit reason
- "Export JSON" downloads the full scan result as a `.json` file
- Scan history at the bottom — clickable to re-view past results

### Frontend Folder Structure

```
frontend/src/
├── main.jsx                          # Entry point, renders App
├── App.jsx                           # Router setup (2 routes)
├── api.js                            # Centralized fetch wrapper
│                                     #   - Base URL config
│                                     #   - Error handling
│                                     #   - JSON parsing
├── components/
│   ├── PolicyStudio/
│   │   ├── PolicyStudio.jsx          # Screen 1 container
│   │   ├── UploadZone.jsx            # Drag-and-drop PDF upload
│   │   ├── RuleCard.jsx              # Expandable rule display
│   │   └── ApprovalBanner.jsx        # "N rules pending" banner
│   ├── ComplianceScanner/
│   │   ├── ComplianceScanner.jsx     # Screen 2 container
│   │   ├── EvidenceInput.jsx         # JSON textarea + validation
│   │   ├── ScoreGauge.jsx            # Animated compliance score
│   │   ├── AssetCard.jsx             # Per-asset results
│   │   └── ScanHistory.jsx           # Past scans table
│   └── shared/
│       ├── SeverityBadge.jsx         # Color-coded severity pill
│       ├── StatusBadge.jsx           # Draft/Approved indicator
│       └── Nav.jsx                   # Top navigation bar
├── styles/
│   └── index.css                     # All styles (CSS custom properties)
└── public/
    └── sample_evidence/              # JSON files for "Quick Load" buttons
        ├── aws_infra_mixed.json
        ├── all_passing.json
        └── all_failing.json
```

---

## Phase 4: Sample Data + Documentation + Polish

### Sample Policy PDFs (2)

We create 2 realistic mock policy documents:

**1. Infrastructure SLA & Capacity Governance** (primary demo)
- CPU utilization thresholds
- Memory usage limits
- Auto-scaling requirements
- Backup frequency requirements

**2. AI/ML Model Governance**
- Model accuracy thresholds
- Inference latency limits
- Bias monitoring requirements

These are written in realistic enterprise language: *"We maintain...", "Our systems must...", "We follow..."* — exactly as the problem statement specifies.

### Sample Evidence JSON Files (3)

Pre-built evidence payloads for the "Quick Load" buttons:

1. **`aws_infra_mixed.json`** — 3 assets, some pass some fail (demonstrates mixed dashboard)
2. **`all_passing.json`** — 2 assets, everything compliant (demonstrates 100% score)
3. **`all_failing.json`** — 3 assets, everything violated (demonstrates 0% score with critical failures)

### Schema Limitations Report

After the system is built and we've seen what the LLM actually extracts, we document what the schema **cannot** express:

| Clause Type | Example | Status | V2 Plan |
|---|---|---|---|
| Simple numeric | "CPU < 85%" | ✅ Expressible | — |
| Boolean | "Auto-scaling enabled" | ✅ Expressible | — |
| Temporal window | "Average CPU over 5 minutes" | ⚠️ Partial — point-in-time only | Add time-window aggregation |
| Multi-condition AND | "CPU < 85% AND memory < 70%" | ⚠️ Partial — modeled as 2 separate rules | Add compound rule support |
| Cross-asset comparison | "Staging latency ≤ 120% of production" | ❌ Out of scope | Requires cross-asset evaluation engine |

This becomes the "What This System Can and Cannot Express" README section. It's honest, grounded, and shows the evaluator you understand the problem's boundaries.

### README Structure

1. **What This System Does** — 2 sentences
2. **Architecture Diagram** — Mermaid
3. **Core Design Decision** — Why hybrid LLM + deterministic
4. **Why Not RAG?** — 3 sentences
5. **Why No Agent Framework?** — 3 sentences
6. **What This System Can and Cannot Express** — Schema limitations table
7. **The Rule Review Gate** — Why human-in-the-loop is mandatory
8. **Compliance Scoring Formula** — The math, weights, worked example
9. **Tech Stack & Rationale** — FastAPI, React/Vite, PostgreSQL, pdfplumber — why each
10. **Setup & Run** — `docker-compose up` or 4 manual commands
11. **Project Structure** — Annotated directory tree
12. **Screenshots** — 4 captures of the running app
13. **Future Work / V2 Roadmap** — Grounded items from schema spike

### Docker Compose (One-Command Setup)

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: flyyy
      POSTGRES_USER: flyyy
      POSTGRES_PASSWORD: flyyy
    ports: ["5432:5432"]

  backend:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      OFFLINE_MODE: "true"
      DATABASE_URL: postgresql://flyyy:flyyy@db:5432/flyyy
    depends_on: [db]

  frontend:
    build: ./frontend
    ports: ["5173:5173"]
    depends_on: [backend]
```

One command: `docker-compose up` → the evaluator sees the full app.

---

## Backend Folder Structure (Complete)

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app, CORS, lifespan, router registration
│   ├── config.py                   # Pydantic Settings (env vars: OFFLINE_MODE, API key, DB URL)
│   ├── database.py                 # SQLAlchemy engine, session factory, Base
│   ├── models.py                   # SQLAlchemy ORM models (tables)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── policy.py               # Pydantic schemas for policy requests/responses
│   │   ├── rule.py                 # PolicyRule IR + rule response schemas
│   │   └── scan.py                 # Scan request/response + EvaluationResult
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── policies.py             # /api/policies/* endpoints
│   │   ├── rules.py                # /api/rules/* endpoints
│   │   └── scans.py                # /api/scans/* endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ingestion.py            # Orchestrates: PDF → text → LLM → validate → save
│   │   └── evaluation.py           # Orchestrates: rules + evidence → evaluate → score → save
│   └── core/
│       ├── __init__.py
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── provider.py         # LLMProvider Protocol + factory function
│       │   ├── gemini.py           # GeminiProvider implementation
│       │   ├── mock.py             # MockProvider implementation
│       │   └── prompts.py          # THE extraction prompt (first-class artifact)
│       └── engine/
│           ├── __init__.py
│           ├── extractor.py        # MetricExtractor (finds values in evidence JSON)
│           ├── evaluator.py        # RuleEvaluator (8 operators, typed comparison)
│           └── scorer.py           # ComplianceScorer (severity-weighted formula)
├── tests/
│   ├── __init__.py
│   ├── test_engine.py              # Unit tests for evaluator + extractor + scorer
│   ├── test_ingestion.py           # Tests for extraction pipeline (uses MockProvider)
│   └── test_api.py                 # Integration tests for API endpoints
├── sample_policies/                # PDF files shipped with repo
│   ├── infrastructure_governance.pdf
│   └── ai_model_governance.pdf
├── requirements.txt
├── Dockerfile
└── .env.example
```

---

## Verification Plan

### Automated Tests
```bash
# Rule engine + scoring unit tests
cd backend && python -m pytest tests/test_engine.py -v

# Extraction pipeline (MockProvider)
cd backend && python -m pytest tests/test_ingestion.py -v

# API integration tests
cd backend && python -m pytest tests/test_api.py -v
```

### Manual Verification Checklist
- [ ] Upload sample PDF → rules appear as `draft` with clause text and confidence
- [ ] Low-confidence rules show amber warning
- [ ] "Run Scan" button disabled when rules are unapproved (tooltip explains why)
- [ ] API returns 400 if scan attempted with unapproved rules
- [ ] Approve all rules → scanner becomes available
- [ ] Run scan with non-compliant evidence → score reflects severity weighting
- [ ] Audit reasons show actual values, thresholds, and metric paths
- [ ] "Quick Load" buttons populate valid JSON
- [ ] Export downloads well-formed JSON report
- [ ] Full demo works with `OFFLINE_MODE=true` (no API key needed)
- [ ] Scan history shows past scans
- [ ] Fresh clone → `docker-compose up` → everything works

---

## Phase Timeline

| Phase | What | Deliverables |
|---|---|---|
| **Phase 1** | Domain models + Rule engine + Unit tests | `schemas/`, `core/engine/`, `tests/test_engine.py` — all passing |
| **Phase 2** | LLM extraction + Database + Full API | `core/llm/`, `models.py`, `database.py`, `routers/`, `services/` — all endpoints working |
| **Phase 3** | React frontend (both screens) | Policy Studio + Compliance Scanner — full flow working |
| **Phase 4** | Sample data + Schema report + README + Docker | PDFs, evidence JSONs, `docker-compose.yml`, screenshots, final README |
