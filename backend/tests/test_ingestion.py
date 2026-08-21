# pyrefly: ignore [missing-import]
import pytest
from app.core.llm.mock import MockProvider
from app.schemas.rule import Operator, RuleStatus, Severity
from app.services.ingestion import IngestionService


@pytest.mark.asyncio
async def test_mock_provider_infrastructure_rules():
    """Verify MockProvider detects infrastructure keywords and returns valid rules."""
    provider = MockProvider()
    text = "Enterprise Infrastructure SLA Policy: CPU utilization and auto-scaling rules."
    rules = await provider.extract_rules(text)

    assert len(rules) == 4
    assert any(r["metric_path"] == "cpu_utilization" for r in rules)
    assert any(r["operator"] == "<" for r in rules)


@pytest.mark.asyncio
async def test_mock_provider_ai_governance_rules():
    """Verify MockProvider detects AI/ML keywords."""
    provider = MockProvider()
    text = "AI Model Governance: Model accuracy and inference latency thresholds."
    rules = await provider.extract_rules(text)

    assert len(rules) == 3
    assert any(r["metric_path"] == "model_accuracy" for r in rules)


@pytest.mark.asyncio
async def test_ingestion_service_validation_success():
    """Verify IngestionService converts raw dicts into validated PolicyRule IR."""
    provider = MockProvider()
    text = "Database CPU utilization must remain below 85%."

    rules, errors = await IngestionService.process_policy_text(text, provider=provider)

    assert len(errors) == 0
    assert len(rules) > 0
    for r in rules:
        assert r.status == RuleStatus.DRAFT
        assert isinstance(r.operator, Operator)
        assert isinstance(r.severity, Severity)


@pytest.mark.asyncio
async def test_ingestion_service_handles_malformed_rules_gracefully():
    """If a provider returns an invalid operator or missing field, it shouldn't crash valid rules."""
    class BadProvider:
        async def extract_rules(self, full_text: str):
            return [
                # Valid rule
                {
                    "clause_text": "CPU must be under 80%",
                    "description": "CPU check",
                    "target_asset_type": "server",
                    "metric_path": "cpu",
                    "operator": "<",
                    "threshold": 80,
                    "threshold_type": "numeric",
                    "severity": "high",
                },
                # Malformed rule: invalid operator "INVALID_OP"
                {
                    "clause_text": "Bad clause",
                    "description": "Bad rule",
                    "target_asset_type": "server",
                    "metric_path": "bad",
                    "operator": "INVALID_OP",
                    "threshold": 10,
                    "threshold_type": "numeric",
                },
            ]

    rules, errors = await IngestionService.process_policy_text("sample text", provider=BadProvider())

    assert len(rules) == 1
    assert rules[0].metric_path == "cpu"
    assert len(errors) == 1
    assert "INVALID_OP" in errors[0]["error"]
