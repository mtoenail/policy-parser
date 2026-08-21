# pyrefly: ignore [missing-import]
import pytest
from app.schemas.rule import PolicyRule, Operator, Severity
from app.core.engine.extractor import MetricExtractor
from app.core.engine.evaluator import RuleEvaluator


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
        passed, msg = RuleEvaluator.evaluate(rule, 74.5)
        assert passed is True
        assert "PASSED" in msg

    def test_lt_fail(self):
        """85 < 80 should fail."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        passed, msg = RuleEvaluator.evaluate(rule, 85.0)
        assert passed is False
        assert "FAILED" in msg

    def test_lt_boundary_equal(self):
        """80 < 80 should fail (not less than, exactly equal)."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        passed, _ = RuleEvaluator.evaluate(rule, 80.0)
        assert passed is False

    def test_lte_boundary_equal(self):
        """80 <= 80 should pass."""
        rule = make_rule(operator=Operator.LTE, threshold=80.0)
        passed, _ = RuleEvaluator.evaluate(rule, 80.0)
        assert passed is True

    def test_gt_pass(self):
        """99.9 > 95 should pass."""
        rule = make_rule(operator=Operator.GT, threshold=95.0)
        passed, _ = RuleEvaluator.evaluate(rule, 99.9)
        assert passed is True

    def test_gte_boundary(self):
        """95 >= 95 should pass."""
        rule = make_rule(operator=Operator.GTE, threshold=95.0)
        passed, _ = RuleEvaluator.evaluate(rule, 95.0)
        assert passed is True

    def test_integer_vs_float(self):
        """Ensure int 75 and float 80.0 compare correctly."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        passed, _ = RuleEvaluator.evaluate(rule, 75)
        assert passed is True

    def test_string_number(self):
        """Evidence value arrives as string '74.5' instead of float."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        passed, _ = RuleEvaluator.evaluate(rule, "74.5")
        assert passed is True


# ─────────────────────────────────────────────────────
# 3. RuleEvaluator Tests — Boolean Checks
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorBoolean:

    def test_is_true_with_native_true(self):
        """Python True should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, True)
        assert passed is True

    def test_is_true_with_native_false(self):
        """Python False should fail IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, False)
        assert passed is False

    def test_is_true_with_string_true(self):
        """String 'true' should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, "true")
        assert passed is True

    def test_is_true_with_string_false(self):
        """
        THE CRITICAL BUG FIX TEST:
        String 'false' must FAIL IS_TRUE.
        Without _to_bool(), bool('false') == True (Python trap).
        """
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, "false")
        assert passed is False

    def test_is_false_with_string_false(self):
        """String 'false' should pass IS_FALSE."""
        rule = make_rule(operator=Operator.IS_FALSE, threshold=False, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, "false")
        assert passed is True

    def test_is_true_with_int_one(self):
        """Integer 1 should pass IS_TRUE."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, 1)
        assert passed is True

    def test_is_false_with_int_zero(self):
        """Integer 0 should pass IS_FALSE."""
        rule = make_rule(operator=Operator.IS_FALSE, threshold=False, threshold_type="boolean")
        passed, _ = RuleEvaluator.evaluate(rule, 0)
        assert passed is True


# ─────────────────────────────────────────────────────
# 4. RuleEvaluator Tests — Equality & Strings
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorEquality:

    def test_eq_string_match(self):
        """Region 'us-east-1' == 'us-east-1' should pass."""
        rule = make_rule(operator=Operator.EQ, threshold="us-east-1", threshold_type="string")
        passed, _ = RuleEvaluator.evaluate(rule, "us-east-1")
        assert passed is True

    def test_eq_string_mismatch(self):
        """Region 'eu-west-1' == 'us-east-1' should fail."""
        rule = make_rule(operator=Operator.EQ, threshold="us-east-1", threshold_type="string")
        passed, _ = RuleEvaluator.evaluate(rule, "eu-west-1")
        assert passed is False

    def test_neq_pass(self):
        """'eu-west-1' != 'us-east-1' should pass."""
        rule = make_rule(operator=Operator.NEQ, threshold="us-east-1", threshold_type="string")
        passed, _ = RuleEvaluator.evaluate(rule, "eu-west-1")
        assert passed is True


# ─────────────────────────────────────────────────────
# 5. RuleEvaluator Tests — Error Handling
# ─────────────────────────────────────────────────────
class TestRuleEvaluatorErrors:

    def test_missing_metric(self):
        """None value should return failure with descriptive message."""
        rule = make_rule()
        passed, msg = RuleEvaluator.evaluate(rule, None)
        assert passed is False
        assert "not found" in msg

    def test_type_mismatch(self):
        """Comparing string 'unknown' with numeric threshold via '<' should not crash."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        passed, msg = RuleEvaluator.evaluate(rule, "unknown")
        assert passed is False
        assert "type mismatch" in msg.lower() or "error" in msg.lower()


# ─────────────────────────────────────────────────────
# 6. Audit Message Formatting
# ─────────────────────────────────────────────────────
class TestAuditMessages:

    def test_boolean_message_does_not_show_none(self):
        """IS_TRUE message should say 'Expected True', not 'Expected is_true None'."""
        rule = make_rule(operator=Operator.IS_TRUE, threshold=True, threshold_type="boolean")
        _, msg = RuleEvaluator.evaluate(rule, True)
        assert "None" not in msg
        assert "Expected True" in msg

    def test_numeric_message_shows_operator(self):
        """Numeric message should include the operator symbol."""
        rule = make_rule(operator=Operator.LT, threshold=80.0)
        _, msg = RuleEvaluator.evaluate(rule, 74.5)
        assert "<" in msg
        assert "80" in msg
