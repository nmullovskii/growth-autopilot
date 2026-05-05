import pytest
from httpx import AsyncClient

from app.models.tenant import Tenant
from app.services.meta_ads_service import MetaAdsService


async def get_auth_header(client: AsyncClient, email: str, password: str = "testpass123") -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_meta_connection_callback_and_readiness(
    async_client: AsyncClient,
    startup_tenant: Tenant,
    monkeypatch,
):
    async def fake_exchange(self, code: str, redirect_uri: str | None):
        return {"access_token": "meta-token", "token_type": "bearer"}

    async def fake_sync(self, connection, *, ad_account_id, page_id, pixel_id, instagram_actor_id):
        connection.details = {
            "ad_account_id": ad_account_id,
            "page_id": page_id,
            "pixel_id": pixel_id,
            "instagram_actor_id": instagram_actor_id,
            "ad_account_name": "Meta Account",
            "page_name": "Meta Page",
            "account_status": 1,
            "funding_source_details": {"id": "card_123"},
            "currency": "EUR",
        }
        return connection

    async def fake_validate(self, connection):
        return ("connected_with_warnings", ["Pixel missing. Conversion optimization will be limited."])

    monkeypatch.setattr(MetaAdsService, "exchange_code_for_token", fake_exchange)
    monkeypatch.setattr(MetaAdsService, "sync_connection_details", fake_sync)
    monkeypatch.setattr(MetaAdsService, "validate_connection", fake_validate)

    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={"type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users"},
        headers=headers,
    )
    product_id = product_res.json()["id"]

    callback_res = await async_client.post(
        "/api/channel-connections/meta/callback",
        json={
            "product_id": product_id,
            "code": "demo-code",
            "account_name": "Meta Account",
            "ad_account_id": "act_1",
            "page_id": "page_1",
        },
        headers=headers,
    )
    assert callback_res.status_code == 200
    assert callback_res.json()["status"] == "connected_with_warnings"

    readiness_res = await async_client.get(
        f"/api/channel-readiness?product_id={product_id}",
        headers=headers,
    )
    assert readiness_res.status_code == 200
    rows = readiness_res.json()["readiness_matrix"]
    meta_row = next(row for row in rows if row["channel"] == "meta_ads")
    assert meta_row["status"] == "connected_with_warnings"
    assert meta_row["setup_health"] == "Connected. Ready for campaign launch."
