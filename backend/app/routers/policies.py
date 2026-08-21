"""
Policies router — handles policy PDF upload, rule extraction, and retrieval.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import PolicyModel, RuleModel
from app.schemas.policy import PolicyDetailResponse, PolicyResponse
from app.services.ingestion import IngestionService

router = APIRouter(prefix="/api/policies", tags=["policies"])


@router.post("/upload", response_model=PolicyDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_policy_pdf(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
):
    """
    Accepts a PDF policy file, extracts text via pdfplumber, runs LLM rule extraction,
    saves policy and draft rules to the database, and returns the full details.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are supported.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )

    # 1. Extract text from PDF
    try:
        raw_text = IngestionService.extract_text_from_pdf(file_bytes)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to read PDF content: {str(e)}",
        )

    if not raw_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text found in the PDF. Scanned images are not supported in V1.",
        )

    # 2. Extract rules via LLM / MockProvider
    title = file.filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
    policy = PolicyModel(
        filename=file.filename,
        title=title,
        raw_text=raw_text,
    )
    db.add(policy)
    await db.flush()

    valid_rules, _ = await IngestionService.process_policy_text(
        text=raw_text,
        policy_id=policy.id,
    )

    rule_models: List[RuleModel] = []
    for r in valid_rules:
        rm = RuleModel(
            id=str(r.id),
            policy_id=policy.id,
            clause_text=r.clause_text,
            description=r.description,
            target_asset_type=r.target_asset_type,
            metric_path=r.metric_path,
            operator=r.operator.value,
            threshold=r.threshold,
            threshold_type=r.threshold_type,
            severity=r.severity.value,
            status=r.status.value,
            extraction_confidence=r.extraction_confidence,
            extraction_notes=r.extraction_notes,
        )
        db.add(rm)
        rule_models.append(rm)

    policy.total_rules = len(rule_models)
    policy.approved_rules = sum(1 for r in rule_models if r.status == "approved")

    await db.commit()
    await db.refresh(policy)

    # Fetch with loaded rules
    stmt = (
        select(PolicyModel)
        .options(selectinload(PolicyModel.rules))
        .where(PolicyModel.id == policy.id)
    )
    res = await db.execute(stmt)
    saved_policy = res.scalar_one()

    return saved_policy


@router.get("", response_model=List[PolicyResponse])
async def list_policies(
    db: AsyncSession = Depends(get_db),
):
    """Lists all uploaded policies with total and approved rule counts."""
    stmt = select(PolicyModel).order_by(PolicyModel.uploaded_at.desc())
    res = await db.execute(stmt)
    return res.scalars().all()


@router.get("/{policy_id}", response_model=PolicyDetailResponse)
async def get_policy(
    policy_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieves a single policy and all its extracted rules."""
    stmt = (
        select(PolicyModel)
        .options(selectinload(PolicyModel.rules))
        .where(PolicyModel.id == policy_id)
    )
    res = await db.execute(stmt)
    policy = res.scalar_one_or_none()

    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy with id '{policy_id}' not found.",
        )

    return policy


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_policy(
    policy_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Deletes a policy and cascades to all its rules and scans."""
    stmt = select(PolicyModel).where(PolicyModel.id == policy_id)
    res = await db.execute(stmt)
    policy = res.scalar_one_or_none()

    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy with id '{policy_id}' not found.",
        )

    await db.delete(policy)
    await db.commit()
    return None
