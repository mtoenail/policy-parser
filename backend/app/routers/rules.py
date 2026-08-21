"""
Rules router — handles human-in-the-loop review actions (approval, rejection, edits).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import PolicyModel, RuleModel
from app.schemas.policy import RuleResponse, RuleStatusUpdate

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.patch("/{rule_id}/status", response_model=RuleResponse)
async def update_rule_status(
    rule_id: str,
    payload: RuleStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Updates rule status to 'approved', 'rejected', or 'draft'.
    Recalculates the parent policy's approved_rules count.
    """
    new_status = payload.status.lower()
    if new_status not in ("approved", "rejected", "draft"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be one of: 'approved', 'rejected', 'draft'.",
        )

    stmt = select(RuleModel).where(RuleModel.id == rule_id)
    res = await db.execute(stmt)
    rule = res.scalar_one_or_none()

    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with id '{rule_id}' not found.",
        )

    rule.status = new_status

    # Update parent policy approved_rules count
    policy_stmt = select(PolicyModel).where(PolicyModel.id == rule.policy_id)
    policy_res = await db.execute(policy_stmt)
    policy = policy_res.scalar_one_or_none()

    if policy:
        rules_stmt = select(RuleModel).where(RuleModel.policy_id == policy.id)
        all_rules_res = await db.execute(rules_stmt)
        all_rules = all_rules_res.scalars().all()
        policy.approved_rules = sum(1 for r in all_rules if (r.id != rule.id and r.status == "approved") or (r.id == rule.id and new_status == "approved"))

    await db.commit()
    await db.refresh(rule)

    return rule
