import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.database import init_db, async_session
from app.models import PolicyModel, RuleModel


@pytest.mark.asyncio
async def test_health_check():
    """Test health endpoint."""
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_scan_gate_blocks_unapproved_rules():
    """Test that scanning a policy with draft rules is strictly rejected with 400."""
    await init_db()

    async with async_session() as session:
        # Create a test policy with a draft rule
        policy = PolicyModel(
            filename="test_policy.pdf",
            title="Test Policy",
            raw_text="Production CPU utilization must be below 80%.",
            total_rules=1,
            approved_rules=0,
        )
        session.add(policy)
        await session.flush()

        rule = RuleModel(
            policy_id=policy.id,
            clause_text="Production CPU utilization must be below 80%.",
            description="CPU < 80%",
            target_asset_type="database_server",
            metric_path="cpu_utilization",
            operator="<",
            threshold=80,
            threshold_type="numeric",
            severity="critical",
            status="draft",  # UNAPPROVED
        )
        session.add(rule)
        await session.commit()
        policy_id = policy.id
        rule_id = rule.id

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Attempt scan while rule is DRAFT -> Must fail with 400
        scan_payload = {
            "policy_id": policy_id,
            "evidence": {
                "asset_id": "db-01",
                "cpu_utilization": 65,
            },
        }
        res = await ac.post("/api/scans/run", json=scan_payload)
        assert res.status_code == 400
        assert "not approved" in str(res.json())

        # 2. Approve the rule via PATCH /api/rules/{id}/status
        approve_res = await ac.patch(f"/api/rules/{rule_id}/status", json={"status": "approved"})
        assert approve_res.status_code == 200
        assert approve_res.json()["status"] == "approved"

        # 3. Re-attempt scan -> Must now succeed with 201
        scan_res = await ac.post("/api/scans/run", json=scan_payload)
        assert scan_res.status_code == 201
        data = scan_res.json()
        assert data["total_checks"] == 1
        assert data["passed"] == 1
        assert data["compliance_score"] == 100.0
        assert len(data["results"]) == 1
        assert data["results"][0]["status"] == "pass"
