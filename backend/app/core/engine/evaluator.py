from typing import Any, Tuple
from app.schemas.rule import Operator, PolicyRule


def _to_bool(val: Any) -> bool:
    """Safely converts strings, ints, and booleans to a strict bool."""
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes", "enabled")
    if isinstance(val, (int, float)):
        return val != 0
    return bool(val)


class RuleEvaluator:
    """
    Deterministically evaluates a PolicyRule against an extracted evidence value.
    """

    @staticmethod
    def evaluate(rule: PolicyRule, actual_value: Any) -> Tuple[bool, str]:
        if actual_value is None:
            return False, f"Metric '{rule.metric_path}' was not found in evidence."

        op = rule.operator
        threshold = rule.threshold

        try:
            # 1. Equality comparisons
            if op == Operator.EQ:
                passed = str(actual_value) == str(threshold) if isinstance(threshold, str) else actual_value == threshold
            elif op == Operator.NEQ:
                passed = str(actual_value) != str(threshold) if isinstance(threshold, str) else actual_value != threshold

            # 2. Numeric comparisons
            elif op == Operator.LT:
                passed = float(actual_value) < float(threshold)
            elif op == Operator.LTE:
                passed = float(actual_value) <= float(threshold)
            elif op == Operator.GT:
                passed = float(actual_value) > float(threshold)
            elif op == Operator.GTE:
                passed = float(actual_value) >= float(threshold)

            # 3. Safe Boolean checks (resolves bool("False") == True trap)
            elif op == Operator.IS_TRUE:
                passed = _to_bool(actual_value) is True
            elif op == Operator.IS_FALSE:
                passed = _to_bool(actual_value) is False

            else:
                return False, f"Unsupported operator: {op}"

            # 4. Clean audit message formatting
            status = "PASSED" if passed else "FAILED"
            if op in (Operator.IS_TRUE, Operator.IS_FALSE):
                expected = "True" if op == Operator.IS_TRUE else "False"
                return passed, f"[{status}] Expected {expected}, got {actual_value}."

            return passed, f"[{status}] Expected {op.value} {threshold}, got {actual_value}."

        except (ValueError, TypeError) as e:
            return False, f"Evaluation error (type mismatch): {str(e)}"
