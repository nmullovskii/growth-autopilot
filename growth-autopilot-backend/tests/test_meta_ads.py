import uuid

import pytest

from app.models.channel_connections import ChannelConnectionRecord
from app.models.tenant import Tenant
from app.schemas.meta_ads import MetaCampaignLaunchRequest, MetaCreativeRequest, MetaTargetingRequest
from app.services.meta_ads_service import MetaAdsService


async def get_auth_header(client, email: str, password: str = "testpass123") -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_meta_overview_endpoint(async_client, startup_tenant: Tenant):
    headers = await get_auth_header(async_client, startup_tenant.email)
    res = await async_client.get("/api/meta/overview", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert "Ad account ID" in body["officially_required_fields"]
    assert "Business ID" in body["removed_fields"]
    assert "ads_management" in body["required_scopes"]


@pytest.mark.asyncio
async def test_meta_launch_builds_campaign_adset_creative_and_ad(db_session):
    service = MetaAdsService(db_session)
    connection = ChannelConnectionRecord(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        product_id=None,
        channel_type="meta_ads",
        status="connected",
        execution_mode="api",
        account_name="Meta",
        external_account_id="act_123",
        auth_provider="meta_oauth",
        scopes_granted=["ads_management", "ads_read"],
        warnings=[],
        details={
            "ad_account_id": "act_123",
            "page_id": "page_456",
            "instagram_actor_id": "ig_789",
            "funding_source_details": {"id": "card_123"},
        },
        encrypted_credentials="encrypted",
    )

    calls: list[tuple[str, dict]] = []

    class FakeClient:
        async def post(self, path: str, *, data: dict):
            calls.append((path, data))
            if path.endswith("/campaigns"):
                return {"id": "cmp_1"}
            if path.endswith("/adsets"):
                return {"id": "adset_1"}
            if path.endswith("/adcreatives"):
                return {"id": "creative_1"}
            if path.endswith("/ads"):
                return {"id": "ad_1"}
            raise AssertionError(path)

    service._client_for_connection = lambda _: FakeClient()  # type: ignore[method-assign]

    result = await service.launch_campaign(
        connection.tenant_id,
        connection,
        MetaCampaignLaunchRequest(
            campaign_name="Launch campaign",
            campaign_status="ACTIVE",
            adset_name="Core audience",
            daily_budget=2500,
            targeting=MetaTargetingRequest(countries=["DE"], age_min=18, age_max=34),
            creative_name="Creative A",
            creative=MetaCreativeRequest(
                primary_text="Learn faster with our app.",
                headline="Try the app",
                destination_url="https://example.com",
                image_url="https://example.com/creative.jpg",
            ),
            ad_name="Ad A",
        ),
    )

    assert result.campaign_id == "cmp_1"
    assert result.ad_id == "ad_1"
    assert calls[0][0] == "act_123/campaigns"
    assert calls[1][0] == "act_123/adsets"
    assert calls[2][0] == "act_123/adcreatives"
    assert calls[3][0] == "act_123/ads"
    assert calls[0][1]["special_ad_categories"] == "[]"
    assert "targeting" in calls[1][1]
    assert "object_story_spec" in calls[2][1]
