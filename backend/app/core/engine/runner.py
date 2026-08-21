from dataclasses import dataclass, field
from typing import Any, List
from app.schemas.rule import EvalStatus, PolicyRule, Severity
from app.core.engine.extractor import MetricExtractor
from app.core.engine.evaluator import RuleEvaluator


SEVERITY_WEIGHTS = {
    Severity.CRITICAL: 10,
    Severity.HIGH: 5,
    Severity.MEDIUM: 2,
    Severity.LOW: 1,
}


@dataclass
class RuleResult:
    rule: PolicyRule
    status: EvalStatus       # PASS / FAIL / SKIP / ERROR
    actual_value: Any
    message: str


@dataclass
class ComplianceReport:
    total_rules: int = 0
    passed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0   # metric absent — not scored
    error_count: int = 0     # bad data — not scored
    score: float = 0.0       # severity-weighted % of scored rules that passed
    results: List[RuleResult] = field(default_factory=list)


class ComplianceRunner:
    """
    Runs PolicyRules against a single evidence dictionary.
    Only PASS and FAIL rules contribute to the weighted score.
    SKIP and ERROR are excluded — no data ≠ failure.
    """

    @staticmethod
    def run(rules: List[PolicyRule], evidence: dict[str, Any]) -> ComplianceReport:
        report = ComplianceReport(total_rules=len(rules))
        total_weight = 0
        earned_weight = 0

        for rule in rules:
            actual = MetricExtractor.extract(evidence, rule.metric_path)
            status, message = RuleEvaluator.evaluate(rule, actual)

            report.results.append(RuleResult(
                rule=rule,
                status=status,
                actual_value=actual,
                message=message,
            ))

            # Only PASS/FAIL count toward the score
            if status == EvalStatus.PASS:
                report.passed_count += 1
                weight = SEVERITY_WEIGHTS.get(rule.severity, 1)
                total_weight += weight
                earned_weight += weight

            elif status == EvalStatus.FAIL:
                report.failed_count += 1
                weight = SEVERITY_WEIGHTS.get(rule.severity, 1)
                total_weight += weight   # failed weight counts against score

            elif status == EvalStatus.SKIP:
                report.skipped_count += 1  # excluded from denominator

            elif status == EvalStatus.ERROR:
                report.error_count += 1    # excluded from denominator

        report.score = (
            round((earned_weight / total_weight) * 100, 2)
            if total_weight > 0
            else 0.0   # 0 scored rules → score is 0, not 100 (safer default)
        )

        return report
