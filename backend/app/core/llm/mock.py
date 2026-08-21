"""
MockProvider — offline fallback for development and demo.

WHY DOES THIS EXIST?
1. An evaluator testing your project shouldn't need a Gemini API key
2. You can develop and test the full pipeline without burning API tokens
3. CI/CD tests run without network access

This is NOT trying to be a fake LLM — it just returns hardcoded rules
for the 2 sample policies we ship. If you upload a policy it doesn't
recognize, it returns a sensible default set of rules.
"""

from typing import Any


class MockProvider:
    """Returns pre-built rule extractions without calling any LLM."""

    async def extract_rules(self, full_text: str) -> list[dict[str, Any]]:
        """
        Looks for keywords in the document text to decide which
        hardcoded ruleset to return. Falls back to a generic set.
        """
        text_lower = full_text.lower()

        # Detect which sample policy this is based on keywords
        if "cpu utilization" in text_lower or "infrastructure" in text_lower:
            return self._infrastructure_rules()
        elif "model accuracy" in text_lower or "ai" in text_lower or "ml" in text_lower:
            return self._ai_governance_rules()
        else:
            # Unknown policy — return a minimal generic set
            return self._generic_rules()

    def _infrastructure_rules(self) -> list[dict[str, Any]]:
        """Rules for the Infrastructure SLA & Capacity Governance policy."""
        return [
            {
                "clause_text": "Our production database servers must operate with CPU utilization below 85% under normal operating conditions.",
                "description": "CPU utilization must be below 85%",
                "target_asset_type": "database_server",
                "metric_path": "cpu_utilization",
                "operator": "<",
                "threshold": 85,
                "threshold_type": "numeric",
                "severity": "critical",
                "extraction_confidence": 0.95,
                "extraction_notes": "Clear numeric threshold from policy document.",
            },
            {
                "clause_text": "Memory usage across all production systems must remain below 70% of provisioned capacity.",
                "description": "Memory usage must stay below 70%",
                "target_asset_type": "database_server",
                "metric_path": "memory_usage_percent",
                "operator": "<",
                "threshold": 70,
                "threshold_type": "numeric",
                "severity": "high",
                "extraction_confidence": 0.93,
                "extraction_notes": "Mapped 'provisioned capacity' to percentage metric.",
            },
            {
                "clause_text": "We keep auto-scaling enabled for all production workloads.",
                "description": "Auto-scaling must be enabled",
                "target_asset_type": "application_server",
                "metric_path": "auto_scaling_enabled",
                "operator": "is_true",
                "threshold": True,
                "threshold_type": "boolean",
                "severity": "high",
                "extraction_confidence": 0.92,
                "extraction_notes": "Boolean requirement — auto-scaling must be on.",
            },
            {
                "clause_text": "All production databases must have automated backups running at least every 24 hours.",
                "description": "Backup frequency must be at least daily (every 24 hours)",
                "target_asset_type": "database_server",
                "metric_path": "backup_frequency_hours",
                "operator": "<=",
                "threshold": 24,
                "threshold_type": "numeric",
                "severity": "critical",
                "extraction_confidence": 0.91,
                "extraction_notes": "Mapped 'at least every 24 hours' to <= 24.",
            },
        ]

    def _ai_governance_rules(self) -> list[dict[str, Any]]:
        """Rules for the AI/ML Model Governance policy."""
        return [
            {
                "clause_text": "All production ML models must maintain a minimum accuracy of 90% on their validation dataset.",
                "description": "Model accuracy must be at least 90%",
                "target_asset_type": "ml_model",
                "metric_path": "model_accuracy",
                "operator": ">=",
                "threshold": 90,
                "threshold_type": "numeric",
                "severity": "critical",
                "extraction_confidence": 0.94,
                "extraction_notes": "Clear numeric threshold for model quality.",
            },
            {
                "clause_text": "Inference latency for customer-facing models must not exceed 200 milliseconds at the 95th percentile.",
                "description": "P95 inference latency must be under 200ms",
                "target_asset_type": "ml_model",
                "metric_path": "p95_latency_ms",
                "operator": "<",
                "threshold": 200,
                "threshold_type": "numeric",
                "severity": "high",
                "extraction_confidence": 0.90,
                "extraction_notes": "Mapped 'must not exceed' to strict less-than.",
            },
            {
                "clause_text": "Bias monitoring must be enabled for all models processing personal data.",
                "description": "Bias monitoring must be enabled",
                "target_asset_type": "ml_model",
                "metric_path": "bias_monitoring_enabled",
                "operator": "is_true",
                "threshold": True,
                "threshold_type": "boolean",
                "severity": "critical",
                "extraction_confidence": 0.88,
                "extraction_notes": "Boolean requirement for regulatory compliance.",
            },
        ]

    def _generic_rules(self) -> list[dict[str, Any]]:
        """Fallback rules for unrecognized policy documents."""
        return [
            {
                "clause_text": "Systems must maintain uptime of at least 99.9%.",
                "description": "Uptime SLA must be at least 99.9%",
                "target_asset_type": "application_server",
                "metric_path": "uptime_percent",
                "operator": ">=",
                "threshold": 99.9,
                "threshold_type": "numeric",
                "severity": "critical",
                "extraction_confidence": 0.85,
                "extraction_notes": "Generic uptime requirement (mock fallback).",
            },
        ]
