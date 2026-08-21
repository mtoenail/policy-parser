from typing import Any, Optional


class MetricExtractor:
    """
    Safely navigates nested dictionaries using dot notation.
    Example: 'metrics.cpu.utilization' -> evidence['metrics']['cpu']['utilization']
    """

    @staticmethod
    def extract(evidence: dict[str, Any], path: str) -> Optional[Any]:
        if not path or not isinstance(evidence, dict):
            return None

        # Filter out empty keys (handles 'metrics..cpu' or 'metrics.cpu.')
        keys = [k for k in path.strip().split(".") if k]
        if not keys:
            return None

        current: Any = evidence
        for key in keys:
            if not isinstance(current, dict) or key not in current:
                return None
            current = current[key]

        return current
