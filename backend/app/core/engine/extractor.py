from typing import Any, Optional


class MetricExtractor:
    """
    Safely navigates nested dictionaries and lists using dot notation.
    Examples:
      - 'metrics.cpu.utilization' -> evidence['metrics']['cpu']['utilization']
      - 'disks.0.usage_percent' -> evidence['disks'][0]['usage_percent']
    """

    @staticmethod
    def extract(evidence: Any, path: str) -> Optional[Any]:
        if not path or evidence is None:
            return None

        # Filter out empty keys (handles 'metrics..cpu' or 'metrics.cpu.')
        keys = [k for k in path.strip().split(".") if k]
        if not keys:
            return None

        current: Any = evidence
        for key in keys:
            if isinstance(current, dict):
                if key not in current:
                    return None
                current = current[key]
            elif isinstance(current, list):
                if key.isdigit():
                    idx = int(key)
                    if 0 <= idx < len(current):
                        current = current[idx]
                    else:
                        return None
                else:
                    return None
            else:
                return None

        return current
