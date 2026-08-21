from dataclasses import dataclass, field
from typing import Any, List
from app.schemas.rule import PolicyRule, Severity
from app.core.engine.extractor import MetricExtractor
from app.core.engine.evaluator import RuleEvaluator


# ─────────────────────────────────────────────────────
# 1. Result of evaluating a single rule
# ─────────────────────────────────────────────────────
@dataclass
class RuleResult:
    rule: PolicyRule
    passed: bool
    actual_value: Any
    message: str


# ─────────────────────────────────────────────────────
# 2. Full compliance report for one asset
# ─────────────────────────────────────────────────────
@dataclass
class ComplianceReport:
    total_rules: int = 0
    passed_count: int = 0
    failed_count: int = 0
    score: float = 0.0
    results: List[RuleResult] = field(default_factory=list)


# ─────────────────────────────────────────────────────
# 3. Severity weights for weighted scoring
# ─────────────────────────────────────────────────────
SEVERITY_WEIGHTS = {
    Severity.CRITICAL: 10,
    Severity.HIGH: 5,
    Severity.MEDIUM: 2,
    Severity.LOW: 1,
}


# ─────────────────────────────────────────────────────
# 4. The Runner: ties extractor + evaluator together
# ─────────────────────────────────────────────────────
class ComplianceRunner:
    """
    Runs a list of PolicyRules against a single evidence dictionary.
    Produces a ComplianceReport with a weighted compliance score.
    """

    @staticmethod
    def run(rules: List[PolicyRule], evidence: dict[str, Any]) -> ComplianceReport:
        report = ComplianceReport()
        report.total_rules = len(rules)

        total_weight = 0
        earned_weight = 0

        for rule in rules:
            # Step A: Extract the actual value from evidence
            actual = MetricExtractor.extract(evidence, rule.metric_path)

            # Step B: Evaluate the rule
            passed, message = RuleEvaluator.evaluate(rule, actual)

            # Step C: Record the result
            result = RuleResult(
                rule=rule,
                passed=passed,
                actual_value=actual,
                message=message,
            )
            report.results.append(result)

            # Step D: Update counters
            if passed:
                report.passed_count += 1
            else:
                report.failed_count += 1

            # Step E: Weighted score calculation
            weight = SEVERITY_WEIGHTS.get(rule.severity, 1)
            total_weight += weight
            if passed:
                earned_weight += weight

        # Step F: Calculate final percentage score
        if total_weight > 0:
            report.score = round((earned_weight / total_weight) * 100, 2)
        else:
            report.score = 100.0

        return report
