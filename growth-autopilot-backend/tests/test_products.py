import pytest
from httpx import AsyncClient

from app.models.tenant import Tenant


async def get_auth_header(client: AsyncClient, email: str, password: str = "testpass123") -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_list_products_returns_current_tenant_products(
    async_client: AsyncClient,
    startup_tenant: Tenant,
):
    headers = await get_auth_header(async_client, startup_tenant.email)

    first = await async_client.post(
        "/api/products",
        json={
            "type": "mobile_app",
            "category": "education",
            "platforms": ["ios"],
            "primary_goal": "new_users",
        },
        headers=headers,
    )
    second = await async_client.post(
        "/api/products",
        json={
            "type": "mobile_app",
            "category": "fitness",
            "platforms": ["android"],
            "primary_goal": "revenue",
        },
        headers=headers,
    )

    res = await async_client.get("/api/products", headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert res.status_code == 200

    payload = res.json()
    assert len(payload) == 2
    assert [product["id"] for product in payload] == [second.json()["id"], first.json()["id"]]

