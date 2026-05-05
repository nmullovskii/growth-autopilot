import uuid

import pytest
from httpx import AsyncClient
from app.models.channel_connections import ChannelConnectionRecord
from app.models.tenant import Tenant
from app.services.seed import seed_playbooks
from app.services.product_reasoning import ProductReasoningService


async def get_auth_header(client: AsyncClient, email: str, password: str = "testpass123") -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_get_recommended_playbooks(async_client: AsyncClient, startup_tenant: Tenant, sample_playbook):
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post("/api/products", json={
        "type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users",
    }, headers=headers)
    product_id = product_res.json()["id"]

    res = await async_client.get(f"/api/playbooks/recommended?product_id={product_id}", headers=headers)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


@pytest.mark.asyncio
async def test_create_and_pause_run(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
    sample_playbook,
):
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post("/api/products", json={
        "type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users",
    }, headers=headers)
    product_id = product_res.json()["id"]

    db_session.add(ChannelConnectionRecord(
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
        },
        encrypted_credentials="encrypted",
    ))
    await db_session.flush()

    run_res = await async_client.post("/api/playbook-runs", json={
        "playbook_id": str(sample_playbook.id),
        "product_id": product_id,
        "budget_total": 2000.0,
    }, headers=headers)
    assert run_res.status_code == 200
    run_id = run_res.json()["id"]
    assert run_res.json()["status"] == "active"

    pause_res = await async_client.post(f"/api/playbook-runs/{run_id}/pause", headers=headers)
    assert pause_res.status_code == 200
    assert pause_res.json()["status"] == "paused"

    resume_res = await async_client.post(f"/api/playbook-runs/{run_id}/resume", headers=headers)
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] == "active"


@pytest.mark.asyncio
async def test_meta_first_playbook_is_recommended_for_meta_ready_startup(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
):
    await seed_playbooks(db_session)
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post("/api/products", json={
        "type": "mobile_app", "category": "education", "platforms": ["ios"], "primary_goal": "new_users",
    }, headers=headers)
    product_id = product_res.json()["id"]

    db_session.add(ChannelConnectionRecord(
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
        },
        encrypted_credentials="encrypted",
    ))
    await db_session.flush()

    res = await async_client.get(f"/api/playbooks/recommended?product_id={product_id}", headers=headers)
    assert res.status_code == 200
    names = [playbook["name"] for playbook in res.json()]
    assert "Meta First Campaign" in names


@pytest.mark.asyncio
async def test_google_search_starter_is_ranked_first_for_b2b_low_budget_product(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
):
    await seed_playbooks(db_session)
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={
            "type": "saas",
            "category": "sales",
            "platforms": ["web"],
            "primary_goal": "new_users",
            "product_description": "CRM workflow software for sales teams.",
            "onboarding_context": {
                "product_stage": "pre_launch",
                "monthly_marketing_budget_range": "<500",
                "primary_goal_next_30_days": "signups_or_installs",
            },
        },
        headers=headers,
    )
    product_id = product_res.json()["id"]

    db_session.add(
        ChannelConnectionRecord(
            tenant_id=startup_tenant.id,
            product_id=uuid.UUID(product_id),
            channel_type="google_ads",
            status="connected",
            execution_mode="api",
            account_name="Google Test Account",
            external_account_id="123-456-7890",
            auth_provider="google_oauth",
            scopes_granted=["https://www.googleapis.com/auth/adwords"],
            warnings=[],
            details={
                "customer_id": "123-456-7890",
                "billing_configured": True,
                "conversion_actions_present": False,
            },
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    res = await async_client.get(f"/api/playbooks/recommended?product_id={product_id}", headers=headers)
    assert res.status_code == 200
    ranked = res.json()
    assert ranked[0]["name"] == "Google Search Starter"


@pytest.mark.asyncio
async def test_playbook_recommendation_endpoint_returns_summary_and_persists_snapshot(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
):
    await seed_playbooks(db_session)
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={
            "type": "mobile_app",
            "category": "education",
            "platforms": ["ios"],
            "primary_goal": "new_users",
            "product_url": "https://example.de/app",
            "product_description": "A language learning app for students and young professionals.",
            "onboarding_context": {
                "product_stage": "just_launched",
                "monthly_marketing_budget_range": "500_2000",
                "primary_goal_next_30_days": "signups_or_installs",
                "audience": "students and young professionals learning languages",
            },
        },
        headers=headers,
    )
    product = product_res.json()
    product_id = product["id"]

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
            details={"ad_account_id": "act_123", "page_id": "page_123", "funding_source_details": {"id": "card_123"}},
            encrypted_credentials="encrypted",
        )
    )
    db_session.add(
        ChannelConnectionRecord(
            tenant_id=startup_tenant.id,
            product_id=uuid.UUID(product_id),
            channel_type="google_ads",
            status="connected",
            execution_mode="api",
            account_name="Google Test Account",
            external_account_id="123-456-7890",
            auth_provider="google_oauth",
            scopes_granted=["https://www.googleapis.com/auth/adwords"],
            warnings=[],
            details={
                "billing_configured": True,
                "conversion_actions_present": True,
            },
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    res = await async_client.get(f"/api/playbooks/recommendation?product_id={product_id}", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["recommended_playbook"]["playbook"]["name"] in {"Paid Launch: Meta + Search", "Meta First Campaign"}
    assert body["profile"]["product_type"] == "mobile_app"
    assert body["targeting"]["countries"] == ["Germany"]
    assert body["onboarding_steps"][1]["id"] == "finalize_channel_setup"
    assert any(item["channel"] == "meta_ads" for item in body["campaign_setup"])
    assert any(item["channel"] == "meta_ads" for item in body["creative_plan"])
    assert body["launch_ready"] is True
    assert body["initial_budget_split"]

    stored = await async_client.get(f"/api/products/{product_id}", headers=headers)
    snapshot = stored.json()["playbook_recommendation"]
    assert snapshot["playbook_name"] in {"Paid Launch: Meta + Search", "Meta First Campaign"}
    assert snapshot["_response"]["onboarding_steps"][2]["id"] == "create_channel_creatives"
    assert snapshot["launch_ready"] is True


@pytest.mark.asyncio
async def test_playbook_recommendation_uses_live_landing_page_evidence(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
    monkeypatch,
):
    await seed_playbooks(db_session)
    headers = await get_auth_header(async_client, startup_tenant.email)

    async def fake_fetch(self, url: str):
        return {
            "fetched": True,
            "fetch_error": None,
            "final_url": url,
            "title": "Acme CRM for sales teams",
            "summary": "Book more demos with an AI pipeline assistant for B2B sales teams.",
            "hero": "AI CRM that helps sales teams book more demos",
            "supporting_points": [
                "Built for startup sales teams",
                "See every rep workflow in one pipeline",
            ],
            "ctas": ["Book demo", "Start free trial"],
            "audience_clues": ["sales teams", "startup sales teams"],
            "keyword_themes": ["crm", "sales pipeline", "demo booking"],
        }

    monkeypatch.setattr(ProductReasoningService, "_fetch_and_parse", fake_fetch)

    product_res = await async_client.post(
        "/api/products",
        json={
            "type": "saas",
            "category": "sales",
            "platforms": ["web"],
            "primary_goal": "new_users",
            "product_url": "https://example.com",
        },
        headers=headers,
    )
    product_id = product_res.json()["id"]

    db_session.add(
        ChannelConnectionRecord(
            tenant_id=startup_tenant.id,
            product_id=uuid.UUID(product_id),
            channel_type="google_ads",
            status="connected",
            execution_mode="api",
            account_name="Google Test Account",
            external_account_id="123-456-7890",
            auth_provider="google_oauth",
            scopes_granted=["https://www.googleapis.com/auth/adwords"],
            warnings=[],
            details={"billing_configured": True, "conversion_actions_present": True},
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    res = await async_client.get(f"/api/playbooks/recommendation?product_id={product_id}", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert "Fetched live landing-page evidence" in body["reasoning"]["landing_page_assessment"]
    assert "AI CRM that helps sales teams book more demos" in body["reasoning"]["usp"]
    assert body["reasoning"]["target_audiences"][0] == "sales teams"
    assert any(plan["channel"] == "google_ads" for plan in body["channel_targeting"])


@pytest.mark.asyncio
async def test_generate_creative_plan_endpoint_returns_fallback_plan(
    async_client: AsyncClient,
    db_session,
    startup_tenant: Tenant,
):
    await seed_playbooks(db_session)
    headers = await get_auth_header(async_client, startup_tenant.email)
    product_res = await async_client.post(
        "/api/products",
        json={
            "type": "mobile_app",
            "category": "education",
            "platforms": ["ios"],
            "primary_goal": "new_users",
            "product_url": "https://example.de/app",
            "product_description": "A language learning app for students and young professionals.",
        },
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
            details={"ad_account_id": "act_123", "page_id": "page_123", "funding_source_details": {"id": "card_123"}},
            encrypted_credentials="encrypted",
        )
    )
    await db_session.flush()

    res = await async_client.post(
        f"/api/playbooks/creative-plan/generate?product_id={product_id}",
        json={"selected_channels": ["meta_ads"], "prompt": "lean into UGC"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] in {"fallback", "llm"}
    assert body["creative_plan"]
    assert body["creative_plan"][0]["channel"] == "meta_ads"
