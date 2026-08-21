"""
Scans router — handles running compliance scans with strict human-approval gate enforcement.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import PolicyModel, RuleModel, ScanModel
from app.schemas.scan import ScanResponse, ScanRunRequest, ScanSummaryResponse
from app.services.evaluation import EvaluationService

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.post("/run", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
async def run_compliance_scan(
    payload: ScanRunRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Executes a compliance scan against an evidence payload.

    CRITICAL COMPLIANCE GATE:
    All rules for the selected policy MUST be in 'approved' status.
    If any rules are pending review (draft) or rejected, the scan is rejected with 400 Bad Request.
    """
    # 1. Fetch policy and rules
    stmt = (
        select(PolicyModel)
        .options(selectinload(PolicyModel.rules))
        .where(PolicyModel.id == payload.policy_id)
    )
    res = await db.execute(stmt)
    policy = res.scalar_one_or_none()

    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy with id '{payload.policy_id}' not found.",
        )

    if not policy.rules:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot run scan: This policy has no extracted rules.",
        )

    # 2. ENFORCE SCAN GATE: Verify all rules are approved
    unapproved_rules = [r for r in policy.rules if r.status != "approved"]
    if unapproved_rules:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Cannot run scan: {len(unapproved_rules)} of {len(policy.rules)} rules are not approved.",
                "unapproved_rules": [
                    {"id": r.id, "description": r.description, "status": r.status}
                    for r in unapproved_rules
                ],
            },
        )

    # 3. Run evaluation across evidence assets
    scan = await EvaluationService.evaluate_and_record_scan(
        db=db,
        policy=policy,
        rules=policy.rules,
        evidence_payload=payload.evidence,
    )

    # 4. Fetch full scan with results
    scan_stmt = (
        select(ScanModel)
        .options(selectinload(ScanModel.results))
        .where(ScanModel.id == scan.id)
    )
    scan_res = await db.execute(scan_stmt)
    full_scan = scan_res.scalar_one()

    return full_scan


@router.get("", response_model=List[ScanSummaryResponse])
async def list_scans(
    db: AsyncSession = Depends(get_db),
):
    """Lists past compliance scans sorted by execution time."""
    stmt = select(ScanModel).order_by(ScanModel.executed_at.desc())
    res = await db.execute(stmt)
    return res.scalars().all()


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan_details(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieves full details of a past scan including all per-asset check results."""
    stmt = (
        select(ScanModel)
        .options(selectinload(ScanModel.results))
        .where(ScanModel.id == scan_id)
    )
    res = await db.execute(stmt)
    scan = res.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan with id '{scan_id}' not found.",
        )

    return scan
