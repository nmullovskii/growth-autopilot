from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.channel_connections import ChannelConnectionRecord, MetaConnectionDetails
from ..schemas.meta_ads import (
    MetaAssetsResponse,
    MetaCampaignLaunchRequest,
    MetaCampaignLaunchResponse,
    MetaConnectionOverview,
)
from .audit_service import create_audit_log
from .crypto_service import CredentialCryptoService


class MetaMarketingApiClient:
    def __init__(self, access_token: str):
        self._access_token = access_token
        self._base_url = f"https://graph.facebook.com/{settings.meta_graph_api_version}"

    async def get(self, path: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
        merged = {"access_token": self._access_token, **(params or {})}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{self._base_url}/{path.lstrip('/')}", params=merged)
        return self._decode(response)

    async def post(self, path: str, *, data: dict[str, Any]) -> dict[str, Any]:
        payload = {"access_token": self._access_token, **data}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{self._base_url}/{path.lstrip('/')}", data=payload)
        return self._decode(response)

    @staticmethod
    def _decode(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Meta API returned a non-JSON response.",
            ) from exc

        if response.is_error:
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            message = error.get("message") or "Meta API request failed."
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=message,
            )
        return payload


class MetaAdsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.crypto = CredentialCryptoService()

    @staticmethod
    def overview() -> MetaConnectionOverview:
        return MetaConnectionOverview(
            officially_required_fields=[
                "Meta app ID and app secret on the backend",
                "OAuth access token with ads_management and ads_read",
                "Ad account ID",
                "Facebook Page ID for the ad creative",
            ],
            optional_fields=[
                "Pixel ID for website conversion optimization",
                "Instagram actor ID for Instagram-first creatives",
            ],
            removed_fields=[
                "Business ID",
                "Manual billing_configured checkbox",
                "Manual ad_account_active checkbox",
                "Manual app_id_present and app_secret_present flags",
                "Manual system_user_token_present flag",
                "Manual funds estimate and billing issue fields",
            ],
            required_scopes=[
                "ads_management",
                "ads_read",
                "pages_show_list",
                "pages_read_engagement",
            ],
            notes=[
                "Meta requires special_ad_categories on campaign creation, even when the value is an empty array.",
                "Budget, targeting, billing_event, and optimization_goal are required at the ad set level for this launch flow.",
                "A live launch is still subject to Meta ad review and account policy checks after API creation succeeds.",
            ],
        )

    async def exchange_code_for_token(self, code: str, redirect_uri: str | None) -> dict[str, Any]:
        if not settings.meta_app_id or not settings.meta_app_secret:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="META_APP_ID and META_APP_SECRET must be configured before connecting Meta.",
            )

        params = {
            "client_id": settings.meta_app_id,
            "client_secret": settings.meta_app_secret,
            "redirect_uri": redirect_uri or settings.meta_redirect_uri,
            "code": code,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"https://graph.facebook.com/{settings.meta_graph_api_version}/oauth/access_token",
                params=params,
            )
        return MetaMarketingApiClient._decode(response)

    async def list_assets(self, connection: ChannelConnectionRecord) -> MetaAssetsResponse:
        client = self._client_for_connection(connection)
        ad_accounts_payload = await client.get("me/adaccounts", params={"fields": "id,name"})
        pages_payload = await client.get("me/accounts", params={"fields": "id,name"})
        return MetaAssetsResponse(
            ad_accounts=[
                {"id": item["id"], "name": item.get("name", item["id"])}
                for item in ad_accounts_payload.get("data", [])
            ],
            pages=[
                {"id": item["id"], "name": item.get("name", item["id"])}
                for item in pages_payload.get("data", [])
            ],
        )

    async def sync_connection_details(
        self,
        connection: ChannelConnectionRecord,
        *,
        ad_account_id: str | None,
        page_id: str | None,
        pixel_id: str | None,
        instagram_actor_id: str | None,
    ) -> ChannelConnectionRecord:
        client = self._client_for_connection(connection)
        assets = await self.list_assets(connection)

        resolved_ad_account_id = self._pick_asset_id(ad_account_id, assets.ad_accounts, "ad account")
        resolved_page_id = self._pick_asset_id(page_id, assets.pages, "page")

        account = await client.get(
            resolved_ad_account_id,
            params={"fields": "id,name,account_status,currency,funding_source_details"},
        )
        page = await client.get(resolved_page_id, params={"fields": "id,name"})

        details = MetaConnectionDetails(
            ad_account_id=account["id"],
            page_id=page["id"],
            pixel_id=pixel_id,
            instagram_actor_id=instagram_actor_id,
            page_name=page.get("name"),
            ad_account_name=account.get("name"),
            account_status=account.get("account_status"),
            funding_source_details=account.get("funding_source_details"),
            currency=account.get("currency"),
        )
        connection.account_name = connection.account_name or account.get("name") or "Meta Ads Account"
        connection.external_account_id = account["id"]
        connection.details = details.model_dump()
        connection.last_sync_at = datetime.utcnow()
        connection.updated_at = connection.last_sync_at
        await self.db.flush()
        return connection

    async def validate_connection(self, connection: ChannelConnectionRecord) -> tuple[str, list[str]]:
        details = MetaConnectionDetails(**connection.details)
        client = self._client_for_connection(connection)
        warnings: list[str] = []

        if not details.ad_account_id:
            return "needs_setup", ["Select a Meta ad account before launch."]
        if not details.page_id:
            return "needs_setup", ["Select a Facebook Page before launch."]

        account = await client.get(
            details.ad_account_id,
            params={"fields": "id,name,account_status,currency,funding_source_details"},
        )
        page = await client.get(details.page_id, params={"fields": "id,name"})

        details.ad_account_name = account.get("name")
        details.account_status = account.get("account_status")
        details.currency = account.get("currency")
        details.funding_source_details = account.get("funding_source_details")
        details.page_name = page.get("name")
        connection.details = details.model_dump()
        connection.last_sync_at = datetime.utcnow()

        if account.get("account_status") not in {1, 3}:
            return "needs_setup", ["Meta ad account is not active for delivery."]
        if not account.get("funding_source_details"):
            return "needs_setup", ["Meta ad account has no funding source configured."]
        if not details.pixel_id:
            warnings.append("Pixel missing. Conversion optimization will be limited.")
        return ("connected_with_warnings" if warnings else "connected"), warnings

    async def launch_campaign(
        self,
        tenant_id: uuid.UUID,
        connection: ChannelConnectionRecord,
        req: MetaCampaignLaunchRequest,
    ) -> MetaCampaignLaunchResponse:
        details = MetaConnectionDetails(**connection.details)
        client = self._client_for_connection(connection)

        if not details.ad_account_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Meta ad account is missing.")
        if not details.page_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Meta Page is missing.")
        if not req.creative.image_hash and not req.creative.image_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Creative requires either image_hash or image_url.",
            )

        act_id = details.ad_account_id
        if not act_id.startswith("act_"):
            act_id = f"act_{act_id}"

        campaign = await client.post(
            f"{act_id}/campaigns",
            data={
                "name": req.campaign_name,
                "objective": req.objective,
                "status": req.campaign_status,
                "special_ad_categories": json.dumps(req.special_ad_categories),
            },
        )

        adset_payload: dict[str, Any] = {
            "name": req.adset_name,
            "campaign_id": campaign["id"],
            "daily_budget": str(req.daily_budget),
            "billing_event": req.billing_event,
            "optimization_goal": req.optimization_goal,
            "targeting": json.dumps(req.targeting.model_dump(exclude_none=True)),
            "status": req.campaign_status,
        }
        if req.promoted_object:
            adset_payload["promoted_object"] = json.dumps(req.promoted_object)
        adset = await client.post(f"{act_id}/adsets", data=adset_payload)

        link_data: dict[str, Any] = {
            "link": str(req.creative.destination_url),
            "message": req.creative.primary_text,
            "name": req.creative.headline,
            "call_to_action": {
                "type": req.creative.call_to_action_type,
                "value": {"link": str(req.creative.destination_url)},
            },
        }
        if req.creative.description:
            link_data["description"] = req.creative.description
        if req.creative.image_hash:
            link_data["image_hash"] = req.creative.image_hash
        if req.creative.image_url:
            link_data["image_url"] = str(req.creative.image_url)

        creative = await client.post(
            f"{act_id}/adcreatives",
            data={
                "name": req.creative_name,
                "object_story_spec": json.dumps(
                    {
                        "page_id": details.page_id,
                        "instagram_actor_id": details.instagram_actor_id,
                        "link_data": link_data,
                    }
                ),
            },
        )

        ad = await client.post(
            f"{act_id}/ads",
            data={
                "name": req.ad_name,
                "adset_id": adset["id"],
                "creative": json.dumps({"creative_id": creative["id"]}),
                "status": req.campaign_status,
            },
        )

        await create_audit_log(
            self.db,
            tenant_id=tenant_id,
            event_type="meta_campaign_launch",
            severity="info",
            details={
                "connection_id": str(connection.id),
                "campaign_id": campaign["id"],
                "adset_id": adset["id"],
                "creative_id": creative["id"],
                "ad_id": ad["id"],
                "product_id": str(req.product_id) if req.product_id else None,
            },
        )

        return MetaCampaignLaunchResponse(
            campaign_id=campaign["id"],
            adset_id=adset["id"],
            creative_id=creative["id"],
            ad_id=ad["id"],
            effective_status=req.campaign_status,
        )

    async def get_connection(self, tenant_id: uuid.UUID, product_id: uuid.UUID | None) -> ChannelConnectionRecord:
        result = await self.db.execute(
            select(ChannelConnectionRecord).where(
                ChannelConnectionRecord.tenant_id == tenant_id,
                ChannelConnectionRecord.channel_type == "meta_ads",
                ChannelConnectionRecord.product_id == product_id,
            )
        )
        connection = result.scalar_one_or_none()
        if connection is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meta connection not found.")
        return connection

    def _client_for_connection(self, connection: ChannelConnectionRecord) -> MetaMarketingApiClient:
        token_payload = self._token_payload(connection)
        access_token = token_payload.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meta access token is missing. Reconnect the channel.",
            )
        return MetaMarketingApiClient(access_token)

    def _token_payload(self, connection: ChannelConnectionRecord) -> dict[str, Any]:
        if not connection.encrypted_credentials:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meta credentials are missing. Reconnect the channel.",
            )
        decrypted = self.crypto.decrypt(connection.encrypted_credentials)
        if not decrypted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meta credentials could not be decrypted. Reconnect the channel.",
            )
        try:
            return json.loads(decrypted)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Stored Meta credentials are invalid. Reconnect the channel.",
            ) from exc

    @staticmethod
    def _pick_asset_id(selected_id: str | None, assets: list[dict[str, str]], label: str) -> str:
        if selected_id:
            return selected_id
        if not assets:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No accessible Meta {label}s were found for this token.",
            )
        return assets[0]["id"]
