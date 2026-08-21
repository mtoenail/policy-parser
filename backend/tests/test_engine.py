# pyrefly: ignore [missing-import]
import pytest
from app.schemas.rule import EvalStatus, Operator, PolicyRule, Severity
from app.core.engine.extractor import MetricExtractor
from app.core.engine.evaluator import RuleEvaluator
from app.core.engine.runner import ComplianceRunner


# ─────────────────────────────────────────────────────
# HELPER: Quickly build a rule without repeating boilerplate
# ─────────────────────────────────────────────────────
def make_rule(**overrides) -> PolicyRule:
    """Creates a PolicyRule with sensible defaults, overridable per test."""
    defaults = {
        "clause_text": "Test clause",
        "description": "Test rule",
        "target_asset_type": "server",
        "metric_path": "metrics.cpu",
        "operator": Operator.LT,
        "threshold": 80.0,
        "threshold_type": "numeric",
        "severity": Severity.MEDIUM,
    }
    defaults.update(overrides)
    return PolicyRule(**defaults)


# ─────────────────────────────────────────────────────
# 1. MetricExtractor Tests
# ─────────────────────────────────────────────────────
class TestMetricExtractor:

    def test_simple_nested_path(self):
        """Basic happy path: extract a value two levels deep."""
        evidence = {"metrics": {"cpu": 74.5}}
        result = MetricExtractor.extract(evidence, "metrics.cpu")
        assert result == 74.5

    def test_deeply_nested_path(self):
        """Three levels deep to prove recursion works."""
        evidence = {"metrics": {"memory": {"used_gb": 12}}}
        result = MetricExtractor.extract(evidence, "metrics.memory.used_gb")
        assert result == 12

    def test_list_index_path(self):
        """Array indexing in path traversal: 'disks.0.usage'."""
        evidence = {"disks": [{"usage": 45.2}, {"usage": 88.0}]}
        result = MetricExtractor.extract(evidence, "disks.0.usage")
        assert result == 45.2

    def test_missing_key_returns_none(self):
        """If the key doesn't exist, return None (don't crash)."""
        evidence = {"metrics": {"cpu": 74.5}}
        result = MetricExtractor.extract(evidence, "metrics.disk_io")
        assert result is None

    def test_missing_intermediate_key_returns_none(self):
        """If a key in the MIDDLE of the path is missing, still return None."""
        evidence = {"tags": {"env": "prod"}}
        result = MetricExtractor.extract(evidence, "metrics.cpu.utilization")
        assert result is None

    def test_empty_path_returns_none(self):
        """Empty string path should not crash."""
        evidence = {"metrics": {"cpu": 74.5}}
        assert MetricExtractor.extract(evidence, "") is None

    def test_none_evidence_returns_none(self):
        """Passing None as evidence should not crash."""
        assert MetricExtractor.extract(None, "metrics.cpu") is None

    def test_double_dot_path(self):
        """Handles 'metrics..cpu' (stray double dots) gracefully."""
        evidence = {"metrics": {"cpu": 74.5}}
        result = MetricExtractor.extract(evidence, "metrics..cpu")
        assert result == 74.5

    def test_trailing_dot_path(self):
        """Handles 'metrics.cpu.' (trailing dot) gracefully."""
        evidence = {"metrics": {"cpu": 74.5}}
        result = MetricExtractor.extract(evidence, "metrics.cpu.")
        assert result == 74.5

    def test_top_level_key(self):
        """Single key with no dots."""
        evidence = {"server_id": "srv-9910"}
        result = MetricExtractor.extract(evidence, "server_id")
        assert result == "srv-9910"

    def test_value_is_boolean(self):
        """Extracted value can be a boolean."""
        evidence = {"storage": {"encrypted": True}}
        result = MetricExtractor.extract(evidence, "storage.encrypted")
        assert result is True

    def test_value_is_list(self):
        """If the value at the path is a list, return it as-is."""
        evidence = {"tags": {"regions": ["us-east-1", "eu-west-1"]}}
        result = MetricExtractor.extract(evidence, "tags.regions")
        assert result == ["us-east-1", "eu-west-1"]


# ─────────────────────────────────────────────────────
# 2. RuleEvaluator Tests — Numeric Comparisons
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorNumeric:

    def test_lt_pass(self):
        """74.5 < 80 should pass."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, msg = RuleEvaluator.evaluate(rule, 74.5)
        assert status == EvalStatus.PASS
        assert "PASSED" in msg

    def test_lt_fail(self):
        """85 < 80 should fail."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, msg = RuleEvaluator.evaluate(rule, 85.0)
        assert status == EvalStatus.FAIL
        assert "FAILED" in msg

    def test_lt_boundary_equal(self):
        """80 < 80 should fail (not less than, exactly equal)."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, _ = RuleEvaluator.evaluate(rule, 80.0)
        assert status == EvalStatus.FAIL

    def test_lte_boundary_equal(self):
        """80 <= 80 should pass."""
        rule = make_rule(operator=Operator.LTE, threshold=80.0)
        status, _ = RuleEvaluator.evaluate(rule, 80.0)
        assert status == EvalStatus.PASS

    def test_gt_pass(self):
        """99.9 > 95 should pass."""
        rule = make_rule(operator=Operator.GT, threshold=95.0)
        status, _ = RuleEvaluator.evaluate(rule, 99.9)
        assert status == EvalStatus.PASS

    def test_gte_boundary(self):
        """95 >= 95 should pass."""
        rule = make_rule(operator=Operator.GTE, threshold=95.0)
        status, _ = RuleEvaluator.evaluate(rule, 95.0)
        assert status == EvalStatus.PASS

    def test_integer_vs_float(self):
        """Ensure int 75 and float 80.0 compare correctly."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, _ = RuleEvaluator.evaluate(rule, 75)
        assert status == EvalStatus.PASS

    def test_string_number(self):
        """Evidence value arrives as string '74.5' instead of float."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, _ = RuleEvaluator.evaluate(rule, "74.5")
        assert status == EvalStatus.PASS


# ─────────────────────────────────────────────────────
# 3. RuleEvaluator Tests — Boolean Checks
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorBoolean:

    def test_is_true_with_native_true(self):
        """Python True should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, True)
        assert status == EvalStatus.PASS

    def test_is_true_with_native_false(self):
        """Python False should fail IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, False)
        assert status == EvalStatus.FAIL

    def test_is_true_with_string_true(self):
        """String 'true' should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, "true")
        assert status == EvalStatus.PASS

    def test_is_true_with_enabled_keyword(self):
        """String 'enabled' and 'active' should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status1, _ = RuleEvaluator.evaluate(rule, "enabled")
        status2, _ = RuleEvaluator.evaluate(rule, "active")
        assert status1 == EvalStatus.PASS
        assert status2 == EvalStatus.PASS

    def test_is_true_with_string_false(self):
        """String 'false' must FAIL IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, "false")
        assert status == EvalStatus.FAIL

    def test_is_false_with_disabled_keyword(self):
        """String 'disabled' should pass IS_FALSE."""
        rule = make_rule(operator=Operator.IS_FALSE, threshold=False, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, "disabled")
        assert status == EvalStatus.PASS

    def test_is_false_with_string_false(self):
        """String 'false' should pass IS_FALSE."""
        rule = make_rule(operator=Operator.IS_FALSE, threshold=False, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, "false")
        assert status == EvalStatus.PASS

    def test_is_true_with_int_one(self):
        """Integer 1 should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, 1)
        assert status == EvalStatus.PASS

    def test_is_false_with_int_zero(self):
        """Integer 0 should pass IS_FALSE."""
        rule = make_rule(operator=Operator.IS_FALSE, threshold=False, threshold_type="boolean")
        status, _ = RuleEvaluator.evaluate(rule, 0)
        assert status == EvalStatus.PASS


# ─────────────────────────────────────────────────────
# 4. RuleEvaluator Tests — Equality & Strings
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorEquality:

    def test_eq_string_match(self):
        """Region 'us-east-1' == 'us-east-1' should pass."""
        rule = make_rule(operator=Operator.EQ, threshold="us-east-1", threshold_type="string")
        status, _ = RuleEvaluator.evaluate(rule, "us-east-1")
        assert status == EvalStatus.PASS

    def test_eq_numeric_string_equality(self):
        """String '80' == int 80 should pass in EQ."""
        rule = make_rule(operator=Operator.EQ, threshold=80, threshold_type="numeric")
        status, _ = RuleEvaluator.evaluate(rule, "80")
        assert status == EvalStatus.PASS

    def test_eq_string_mismatch(self):
        """Region 'eu-west-1' == 'us-east-1' should fail."""
        rule = make_rule(operator=Operator.EQ, threshold="us-east-1", threshold_type="string")
        status, _ = RuleEvaluator.evaluate(rule, "eu-west-1")
        assert status == EvalStatus.FAIL

    def test_neq_pass(self):
        """'eu-west-1' != 'us-east-1' should pass."""
        rule = make_rule(operator=Operator.NEQ, threshold="us-east-1", threshold_type="string")
        status, _ = RuleEvaluator.evaluate(rule, "eu-west-1")
        assert status == EvalStatus.PASS


# ─────────────────────────────────────────────────────
# 5. RuleEvaluator Tests — Error & Skip Handling
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorErrorsAndSkips:

    def test_missing_metric_returns_skip(self):
        """Missing metric in evidence must yield SKIP, not FAIL."""
        rule = make_rule()
        status, msg = RuleEvaluator.evaluate(rule, None)
        assert status == EvalStatus.SKIP
        assert "SKIP" in msg

    def test_type_mismatch_returns_error(self):
        """Comparing non-numeric string with '< 80.0' must yield ERROR."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        status, msg = RuleEvaluator.evaluate(rule, "invalid_number_here")
        assert status == EvalStatus.ERROR
        assert "ERROR" in msg


# ─────────────────────────────────────────────────────
# 6. Audit Message Formatting
# ─────────────────────────────────────────────────────
class TestAuditMessages:

    def test_boolean_message_format(self):
        """Boolean message format should be clean."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        _, msg = RuleEvaluator.evaluate(rule, True)
        assert "expected true" in msg.lower()

    def test_numeric_message_shows_operator(self):
        """Numeric message should include operator symbol and threshold."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        _, msg = RuleEvaluator.evaluate(rule, 74.5)
        assert "<" in msg
        assert "80" in msg


# ─────────────────────────────────────────────────────
# 7. ComplianceRunner Tests (Orchestration & Scoring)
# ─────────────────────────────────────────────────────
class TestComplianceRunner:

    def test_all_pass_gives_100_percent(self):
        """When all rules pass, score is 100.0%."""
        rules = [
            make_rule(metric_path="cpu", operator=Operator.LT, threshold=80.0, severity=Severity.HIGH),
            make_rule(metric_path="encrypted", operator=Operator.IS_TRUE, threshold=True, severity=Severity.CRITICAL),
        ]
        evidence = {"cpu": 50.0, "encrypted": True}
        report = ComplianceRunner.run(rules, evidence)

        assert report.total_rules == 2
        assert report.passed_count == 2
        assert report.failed_count == 0
        assert report.score == 100.0

    def test_severity_weighted_scoring_worked_example(self):
        """
        1 Critical failure (weight 10) + 9 Low passes (weight 1 each):
        Total weight = (1 * 10) + (9 * 1) = 19
        Earned weight = 9 * 1 = 9
        Score = (9 / 19) * 100 = 47.37%
        """
        rules = [
            make_rule(metric_path="crit_metric", operator=Operator.LT, threshold=50, severity=Severity.CRITICAL)
        ] + [
            make_rule(metric_path=f"low_metric_{i}", operator=Operator.LT, threshold=50, severity=Severity.LOW)
            for i in range(9)
        ]

        evidence = {"crit_metric": 99} # FAILS (99 > 50)
        for i in range(9):
            evidence[f"low_metric_{i}"] = 10 # PASSES (10 < 50)

        report = ComplianceRunner.run(rules, evidence)
        assert report.passed_count == 9
        assert report.failed_count == 1
        assert report.score == 47.37

    def test_skipped_metrics_excluded_from_score(self):
        """
        If a metric is missing, it is skipped and does NOT penalize the score.
        1 Low pass (weight 1), 1 Critical skipped (not scored).
        Score should be 100.0% (1/1 scored pass).
        """
        rules = [
            make_rule(metric_path="present_metric", operator=Operator.LT, threshold=50, severity=Severity.LOW),
            make_rule(metric_path="missing_metric", operator=Operator.LT, threshold=50, severity=Severity.CRITICAL),
        ]
        evidence = {"present_metric": 20} # only 1 present

        report = ComplianceRunner.run(rules, evidence)
        assert report.passed_count == 1
        assert report.skipped_count == 1
        assert report.failed_count == 0
        assert report.score == 100.0
