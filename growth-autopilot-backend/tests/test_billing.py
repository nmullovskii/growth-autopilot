import uuid

import pytest

from app.models.channel_connections import ChannelConnectionRecord
from app.models.tenant import Tenant


async def get_auth_header(client, email: str, password: str = "testpass123") -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_billing_snapshot_and_spend_plan(
    async_client,
    db_session,
    startup_tenant: Tenant,
    sample_playbook,
):
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={"type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users"},
        headers=headers,
    )
    product_id = product_res.json()["id"]

    db_session.add(
        ChannelConnectionRecord(
            tenant_id=startup_tenant.id,
            product_id=uuid.UUID(product_id),
            channel_type="meta_ads",
            status="connected",
            execution_mode="api",
            account_name="Meta Test Account",
            external_account_id="act_123",
            auth_provider="meta_oauth",
            scopes_granted=["ads_management"],
            warnings=[],
            details={
                "ad_account_id": "act_123",
                "page_id": "page_123",
                "pixel_id": "pixel_123",
                "funding_source_details": {"id": "card_123"},
                "currency": "EUR",
            },
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    run_res = await async_client.post(
        "/api/playbook-runs",
        json={"playbook_id": str(sample_playbook.id), "product_id": product_id, "budget_total": 1200.0},
        headers=headers,
    )
    assert run_res.status_code == 200
    run_id = run_res.json()["id"]

    native_status_res = await async_client.get(
        f"/api/billing/native-status?product_id={product_id}",
        headers=headers,
    )
    assert native_status_res.status_code == 200
    payload = native_status_res.json()
    assert payload["platformCredits"]["credit_balance"] == 500.0
    assert payload["metaBilling"]["readiness_status"] == "ready"
    assert payload["googleBilling"]["readiness_status"] == "blocked"

    spend_plan_res = await async_client.get(
        f"/api/billing/spend-plan/{run_id}",
        headers=headers,
    )
    assert spend_plan_res.status_code == 200
    assert spend_plan_res.json()["planned_meta_spend"] == 1200.0
    assert spend_plan_res.json()["planned_platform_credit_use"] >= 25.0


@pytest.mark.asyncio
async def test_launch_blocked_when_native_billing_not_ready(
    async_client,
    db_session,
    startup_tenant: Tenant,
    sample_playbook,
):
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={"type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users"},
        headers=headers,
    )
    product_id = product_res.json()["id"]

    db_session.add(
        ChannelConnectionRecord(
            tenant_id=startup_tenant.id,
            product_id=uuid.UUID(product_id),
            channel_type="meta_ads",
            status="connected",
            execution_mode="api",
            account_name="Meta Test Account",
            external_account_id="act_123",
            auth_provider="meta_oauth",
            scopes_granted=["ads_management"],
            warnings=[],
            details={
                "ad_account_id": "act_123",
                "page_id": "page_123",
                "pixel_id": "pixel_123",
                "funding_source_details": None,
                "currency": "EUR",
            },
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    run_res = await async_client.post(
        "/api/playbook-runs",
        json={"playbook_id": str(sample_playbook.id), "product_id": product_id, "budget_total": 1200.0},
        headers=headers,
    )
    assert run_res.status_code == 400
    assert "billing" in run_res.json()["detail"].lower()
