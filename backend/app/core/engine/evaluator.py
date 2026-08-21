from typing import Any, Tuple
from app.schemas.rule import EvalStatus, Operator, PolicyRule


def _to_bool(val: Any) -> bool:
    """Safely converts strings, ints, and booleans to a strict bool."""
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        cleaned = val.strip().lower()
        if cleaned in ("true", "1", "yes", "enabled", "on", "active", "pass"):
            return True
        if cleaned in ("false", "0", "no", "disabled", "off", "inactive", "fail"):
            return False
        return False
    if isinstance(val, (int, float)):
        return val != 0
    return bool(val)


def _safe_eq(val1: Any, val2: Any) -> bool:
    """Safely compares two values handling string/numeric conversions."""
    if val1 == val2:
        return True
    # Try numeric equality if both look like numbers
    try:
        if isinstance(val1, (int, float, str)) and isinstance(val2, (int, float, str)):
            return float(val1) == float(val2)
    except (ValueError, TypeError):
        pass
    # Fallback to string comparison
    return str(val1).strip().lower() == str(val2).strip().lower()


class RuleEvaluator:
    """
    Deterministically evaluates a PolicyRule against an extracted evidence value.
    Returns an EvalStatus (PASS/FAIL/SKIP/ERROR) and a plain-English audit reason.
    """

    @staticmethod
    def evaluate(rule: PolicyRule, actual_value: Any) -> Tuple[EvalStatus, str]:
        # ── SKIP: metric was absent from evidence entirely ─────────────────
        if actual_value is None:
            return (
                EvalStatus.SKIP,
                f"SKIP: metric '{rule.metric_path}' was not present in evidence. "
                "No data is not a violation.",
            )

        op = rule.operator
        threshold = rule.threshold

        try:
            # ── Equality ───────────────────────────────────────────────────
            if op == Operator.EQ:
                passed = _safe_eq(actual_value, threshold)
            elif op == Operator.NEQ:
                passed = not _safe_eq(actual_value, threshold)

            # ── Numeric ────────────────────────────────────────────────────
            elif op in (Operator.LT, Operator.LTE, Operator.GT, Operator.GTE):
                try:
                    actual_f = float(actual_value)
                    threshold_f = float(threshold)
                except (ValueError, TypeError):
                    return (
                        EvalStatus.ERROR,
                        f"ERROR: cannot compare '{actual_value}' (type {type(actual_value).__name__}) "
                        f"numerically against threshold {threshold}. "
                        "Evidence value is not a valid number.",
                    )
                if op == Operator.LT:
                    passed = actual_f < threshold_f
                elif op == Operator.LTE:
                    passed = actual_f <= threshold_f
                elif op == Operator.GT:
                    passed = actual_f > threshold_f
                else:
                    passed = actual_f >= threshold_f

            # ── Boolean ────────────────────────────────────────────────────
            elif op == Operator.IS_TRUE:
                passed = _to_bool(actual_value) is True
            elif op == Operator.IS_FALSE:
                passed = _to_bool(actual_value) is False

            else:
                return EvalStatus.ERROR, f"ERROR: unsupported operator '{op}'."

        except Exception as e:
            return EvalStatus.ERROR, f"ERROR: unexpected evaluation failure: {e}"

        # ── Audit message ──────────────────────────────────────────────────
        status = EvalStatus.PASS if passed else EvalStatus.FAIL
        label = "PASSED" if passed else "FAILED"

        if op in (Operator.IS_TRUE, Operator.IS_FALSE):
            expected = "true" if op == Operator.IS_TRUE else "false"
            return status, f"{label}: expected {expected}, got '{actual_value}'."

        return status, f"{label}: expected {op.value} {threshold}, got {actual_value}."
