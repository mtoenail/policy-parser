"""
Pydantic schemas for Policy API requests/responses.
"""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel


class RuleResponse(BaseModel):
    id: str
    policy_id: str
    clause_text: str
    description: str
    target_asset_type: str
    metric_path: str
    operator: str
    threshold: Any
    threshold_type: str
    severity: str
    status: str
    extraction_confidence: float
    extraction_notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PolicyResponse(BaseModel):
    id: str
    filename: str
    title: Optional[str] = None
    uploaded_at: Optional[datetime] = None
    total_rules: int = 0
    approved_rules: int = 0

    model_config = {"from_attributes": True}


class PolicyDetailResponse(PolicyResponse):
    raw_text: str
    rules: List[RuleResponse] = []

    model_config = {"from_attributes": True}


class RuleStatusUpdate(BaseModel):
    status: str  # "approved" or "rejected"
