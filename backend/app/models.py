"""
SQLAlchemy ORM models — the database table definitions.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import relationship

from app.database import Base


def generate_uuid():
    return str(uuid.uuid4())


def utc_now():
    return datetime.now(timezone.utc)


class PolicyModel(Base):
    __tablename__ = "policies"

    id = Column(String, primary_key=True, default=generate_uuid)
    filename = Column(String, nullable=False)
    title = Column(String, nullable=True)
    raw_text = Column(Text, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), default=utc_now)
    total_rules = Column(Integer, default=0)
    approved_rules = Column(Integer, default=0)

    rules = relationship("RuleModel", back_populates="policy", cascade="all, delete-orphan")
    scans = relationship("ScanModel", back_populates="policy", cascade="all, delete-orphan")


class RuleModel(Base):
    __tablename__ = "rules"

    id = Column(String, primary_key=True, default=generate_uuid)
    policy_id = Column(String, ForeignKey("policies.id"), nullable=False)
    clause_text = Column(Text, nullable=False)
    description = Column(String, nullable=False)
    target_asset_type = Column(String, nullable=False)
    metric_path = Column(String, nullable=False)
    operator = Column(String, nullable=False)
    threshold = Column(JSON, nullable=False)
    threshold_type = Column(String, nullable=False)
    severity = Column(String, nullable=False, default="medium")
    status = Column(String, nullable=False, default="draft")
    extraction_confidence = Column(Float, default=1.0)
    extraction_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    policy = relationship("PolicyModel", back_populates="rules")


class ScanModel(Base):
    __tablename__ = "scans"

    id = Column(String, primary_key=True, default=generate_uuid)
    policy_id = Column(String, ForeignKey("policies.id"), nullable=False)
    evidence_payload = Column(JSON, nullable=False)
    compliance_score = Column(Float, nullable=True)
    total_checks = Column(Integer, default=0)
    passed = Column(Integer, default=0)
    failed = Column(Integer, default=0)
    skipped = Column(Integer, default=0)
    errors = Column(Integer, default=0)
    executed_at = Column(DateTime(timezone=True), default=utc_now)

    policy = relationship("PolicyModel", back_populates="scans")
    results = relationship("EvaluationResultModel", back_populates="scan", cascade="all, delete-orphan")


class EvaluationResultModel(Base):
    __tablename__ = "evaluation_results"

    id = Column(String, primary_key=True, default=generate_uuid)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=False)
    rule_id = Column(String, nullable=False)
    asset_id = Column(String, nullable=True)
    status = Column(String, nullable=False)
    actual_value = Column(JSON, nullable=True)
    expected = Column(String, nullable=True)
    audit_reason = Column(Text, nullable=True)
    metric_path_used = Column(String, nullable=True)
    evaluated_at = Column(DateTime(timezone=True), default=utc_now)

    scan = relationship("ScanModel", back_populates="results")
