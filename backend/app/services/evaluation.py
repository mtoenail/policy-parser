"""
Evaluation Service — orchestrates evidence evaluation against approved policy rules and persists scan results.
"""

from typing import Any, Dict, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.engine.runner import SEVERITY_WEIGHTS, ComplianceRunner
from app.models import EvaluationResultModel, PolicyModel, RuleModel, ScanModel
from app.schemas.rule import EvalStatus, Operator, PolicyRule, RuleStatus, Severity


class EvaluationService:
    """
    Handles parsing multi-asset evidence payloads, executing the deterministic compliance engine,
    calculating aggregate scores, and persisting records.
    """

    @staticmethod
    def normalize_evidence_assets(evidence: Any) -> List[Tuple[str, Dict[str, Any]]]:
        """
        Normalizes various evidence formats into a list of (asset_id, asset_payload) tuples.
        Supported formats:
          1. {"assets": [{"asset_id": "foo", ...}, ...]}
          2. [{"asset_id": "foo", ...}, ...]
          3. {"asset_id": "foo", "metrics": {...}} (single asset)
        """
        assets_list: List[Tuple[str, Dict[str, Any]]] = []

        if isinstance(evidence, dict):
            if "assets" in evidence and isinstance(evidence["assets"], list):
                raw_assets = evidence["assets"]
            else:
                raw_assets = [evidence]
        elif isinstance(evidence, list):
            raw_assets = evidence
        else:
            raw_assets = [{"data": evidence}]

        for idx, item in enumerate(raw_assets):
            if not isinstance(item, dict):
                item = {"value": item}

            asset_id = str(
                item.get("asset_id")
                or item.get("id")
                or item.get("name")
                or item.get("asset_name")
                or f"asset-{idx + 1}"
            )
            assets_list.append((asset_id, item))

        return assets_list

    @classmethod
    async def evaluate_and_record_scan(
        cls,
        db: AsyncSession,
        policy: PolicyModel,
        rules: List[RuleModel],
        evidence_payload: Any,
    ) -> ScanModel:
        """
        Runs compliance checks across all assets, computes weighted score, and persists to DB.
        """
        # Convert ORM RuleModels to PolicyRule domain schemas for the pure engine
        domain_rules: List[PolicyRule] = []
        rule_map: Dict[str, RuleModel] = {}

        for rm in rules:
            rule_map[rm.id] = rm
            p_rule = PolicyRule(
                id=rm.id,
                policy_id=rm.policy_id,
                clause_text=rm.clause_text,
                description=rm.description,
                target_asset_type=rm.target_asset_type,
                metric_path=rm.metric_path,
                operator=Operator(rm.operator),
                threshold=rm.threshold,
                threshold_type=rm.threshold_type,
                severity=Severity(rm.severity),
                status=RuleStatus(rm.status),
                extraction_confidence=rm.extraction_confidence,
                extraction_notes=rm.extraction_notes,
            )
            domain_rules.append(p_rule)

        assets = cls.normalize_evidence_assets(evidence_payload)

        total_checks = 0
        total_passed = 0
        total_failed = 0
        total_skipped = 0
        total_errors = 0

        total_weight = 0
        earned_weight = 0

        scan = ScanModel(
            policy_id=policy.id,
            evidence_payload=evidence_payload,
        )
        db.add(scan)
        await db.flush()  # Generate scan.id

        evaluation_records: List[EvaluationResultModel] = []

        for asset_id, asset_data in assets:
            report = ComplianceRunner.run(domain_rules, asset_data)

            for result in report.results:
                total_checks += 1
                status = result.status

                if status == EvalStatus.PASS:
                    total_passed += 1
                    w = SEVERITY_WEIGHTS.get(result.rule.severity, 1)
                    total_weight += w
                    earned_weight += w
                elif status == EvalStatus.FAIL:
                    total_failed += 1
                    w = SEVERITY_WEIGHTS.get(result.rule.severity, 1)
                    total_weight += w
                elif status == EvalStatus.SKIP:
                    total_skipped += 1
                elif status == EvalStatus.ERROR:
                    total_errors += 1

                # Format expected string
                if result.rule.operator in (Operator.IS_TRUE, Operator.IS_FALSE):
                    expected_str = "true" if result.rule.operator == Operator.IS_TRUE else "false"
                else:
                    expected_str = f"{result.rule.operator.value} {result.rule.threshold}"

                eval_record = EvaluationResultModel(
                    scan_id=scan.id,
                    rule_id=str(result.rule.id),
                    asset_id=asset_id,
                    status=status.value,
                    actual_value=result.actual_value,
                    expected=expected_str,
                    audit_reason=result.message,
                    metric_path_used=result.rule.metric_path,
                )
                evaluation_records.append(eval_record)
                db.add(eval_record)

        # Aggregate compliance score
        if total_weight > 0:
            final_score = round((earned_weight / total_weight) * 100, 2)
        elif total_checks > 0 and total_skipped == total_checks:
            final_score = None  # All rules skipped -> Score is N/A
        else:
            final_score = 100.0

        scan.compliance_score = final_score
        scan.total_checks = total_checks
        scan.passed = total_passed
        scan.failed = total_failed
        scan.skipped = total_skipped
        scan.errors = total_errors

        await db.commit()
        await db.refresh(scan)

        return scan
