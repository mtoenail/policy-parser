"""
Pydantic schemas for Scan API requests and responses.
"""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel


class ScanRunRequest(BaseModel):
    policy_id: str
    evidence: Any  # Can be a single asset dict or {"assets": [...]} or list of assets


class EvaluationResultResponse(BaseModel):
    id: str
    scan_id: str
    rule_id: str
    asset_id: Optional[str] = None
    status: str  # "pass", "fail", "skip", "error"
    actual_value: Any = None
    expected: Optional[str] = None
    audit_reason: Optional[str] = None
    metric_path_used: Optional[str] = None
    evaluated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ScanResponse(BaseModel):
    id: str
    policy_id: str
    compliance_score: Optional[float] = None
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    errors: int = 0
    executed_at: Optional[datetime] = None
    results: List[EvaluationResultResponse] = []

    model_config = {"from_attributes": True}


class ScanSummaryResponse(BaseModel):
    id: str
    policy_id: str
    compliance_score: Optional[float] = None
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    errors: int = 0
    executed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
