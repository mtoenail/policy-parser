from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class Operator(str, Enum):
    LT = "<"
    LTE = "<="
    GT = ">"
    GTE = ">="
    EQ = "=="
    NEQ = "!="
    IS_TRUE = "is_true"
    IS_FALSE = "is_false"


class Severity(str, Enum):
    CRITICAL = "critical"  # Weight: 10
    HIGH = "high"          # Weight: 5
    MEDIUM = "medium"      # Weight: 2
    LOW = "low"            # Weight: 1


class RuleStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"


class PolicyRule(BaseModel):
    """
    Intermediate Representation (IR) of a single extracted compliance rule.
    """
    id: UUID = Field(default_factory=uuid4)
    policy_id: Optional[UUID] = None
    clause_text: str = Field(..., description="Exact original verbatim sentence from the policy document")
    description: str = Field(..., description="Human-readable summary of the rule requirement")
    target_asset_type: str = Field(..., description="Asset type this rule applies to, e.g. database_server")
    metric_path: str = Field(..., description="Key or dot-notation path in evidence JSON, e.g. metrics.cpu_utilization")
    operator: Operator = Field(..., description="Comparison operator to evaluate against actual evidence")
    threshold: Any = Field(..., description="Expected target value (e.g. 85, True, 'us-east-1')")
    threshold_type: str = Field(..., description="Type of threshold: 'numeric', 'boolean', 'string'")
    severity: Severity = Field(default=Severity.MEDIUM)
    status: RuleStatus = Field(default=RuleStatus.DRAFT)
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    extraction_notes: Optional[str] = Field(default=None, description="LLM notes on ambiguity or assumptions")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EvalStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"    # Metric not present in evidence — not a violation
    ERROR = "error"  # Type mismatch or unexpected evaluation failure
