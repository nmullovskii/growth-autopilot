from __future__ import annotations

import json
import secrets
import uuid
import base64
import hashlib
import hmac
from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.channel_connections import (
    ChannelConnectionRecord,
    GoogleAdsConnectionDetails,
    MetaConnectionDetails,
    YouTubeConnectionDetails,
)
from ..models.playbook import Playbook
from ..models.product import Product
from ..schemas.channel_connections import ChannelReadinessResponse, ChannelReadinessRow
from .audit_service import create_audit_log
from .crypto_service import CredentialCryptoService
from .execution_mode_resolver import ExecutionModeResolver
from .meta_ads_service import MetaAdsService
from .playbook_eligibility import PlaybookEligibilityService


def _default_meta_scopes() -> list[str]:
    return ["ads_management", "ads_read", "pages_show_list", "pages_read_engagement"]


def _default_google_scopes() -> list[str]:
    return ["https://www.googleapis.com/auth/adwords"]


def _default_youtube_scopes() -> list[str]:
    return [
        "https://www.googleapis.com/auth/youtube.readonly",
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube",
    ]


class MetaConnectionService:
    def __init__(self, db: AsyncSession):
        self._resolver = ExecutionModeResolver()
        self._meta_ads = MetaAdsService(db)

    def start_oauth(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID | None,
        redirect_uri: str | None = None,
    ) -> dict[str, Any]:
        state = self._encode_state(tenant_id, product_id)
        client_id = settings.meta_app_id
        callback_uri = redirect_uri or settings.meta_redirect_uri
        return {
            "status": "pending" if client_id else "manual_setup_required",
            "channel_type": "meta_ads",
            "execution_mode": self._resolver.resolve(action="meta_campaign_launch").mode,
            "redirect_url": (
                f"https://www.facebook.com/{settings.meta_graph_api_version}/dialog/oauth"
                f"?client_id={client_id}&redirect_uri={callback_uri}&state={state}"
                f"&scope={','.join(_default_meta_scopes())}"
                if client_id
                else ""
            ),
            "state": state,
            "requested_scopes": _default_meta_scopes(),
        }

    def read_state(self, state: str) -> tuple[uuid.UUID, uuid.UUID | None]:
        payload_encoded, signature = state.split(".", 1)
        expected = hmac.new(
            settings.secret_key.encode(),
            payload_encoded.encode(),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Meta OAuth state.")
        raw = base64.urlsafe_b64decode(payload_encoded + "=" * (-len(payload_encoded) % 4))
        payload = json.loads(raw.decode())
        return uuid.UUID(payload["tenant_id"]), uuid.UUID(payload["product_id"]) if payload.get("product_id") else None

    def _encode_state(self, tenant_id: uuid.UUID, product_id: uuid.UUID | None) -> str:
        raw = json.dumps(
            {"tenant_id": str(tenant_id), "product_id": str(product_id) if product_id else None},
            separators=(",", ":"),
        ).encode()
        payload_encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        signature = hmac.new(
            settings.secret_key.encode(),
            payload_encoded.encode(),
            hashlib.sha256,
        ).hexdigest()
        return f"{payload_encoded}.{signature}"

    async def exchange_code(self, payload) -> dict[str, Any]:
        token_payload = (
            await self._meta_ads.exchange_code_for_token(payload.code, payload.redirect_uri)
            if payload.code
            else None
        )
        details = MetaConnectionDetails(
            ad_account_id=payload.ad_account_id,
            page_id=payload.page_id,
            pixel_id=payload.pixel_id,
            instagram_actor_id=payload.instagram_actor_id,
        )
        return {
            "account_name": payload.account_name or "Meta Ads Account",
            "external_account_id": payload.ad_account_id,
            "auth_provider": "meta_oauth",
            "scopes_granted": _default_meta_scopes(),
            "details": details.model_dump(),
            **({"token_payload": token_payload} if token_payload else {}),
        }

    async def sync_connection(self, connection: ChannelConnectionRecord) -> ChannelConnectionRecord:
        details = MetaConnectionDetails(**connection.details)
        return await self._meta_ads.sync_connection_details(
            connection,
            ad_account_id=details.ad_account_id,
            page_id=details.page_id,
            pixel_id=details.pixel_id,
            instagram_actor_id=details.instagram_actor_id,
        )

    async def validate_ad_account_ready(self, connection: ChannelConnectionRecord) -> tuple[str, list[str]]:
        return await self._meta_ads.validate_connection(connection)

    def check_billing_status(self, connection: ChannelConnectionRecord) -> dict[str, Any]:
        details = MetaConnectionDetails(**connection.details)
        return {
            "billing_configured": bool(details.funding_source_details),
            "billing_mode": None,
            "issue_code": None,
            "issue_message": None,
            "available_funds_estimate": None,
            "currency": details.currency,
        }


class GoogleAdsConnectionService:
    def __init__(self):
        self._resolver = ExecutionModeResolver()

    def start_oauth(self) -> dict[str, Any]:
        state = secrets.token_urlsafe(24)
        return {
            "status": "manual_setup_required",
            "channel_type": "google_ads",
            "execution_mode": self._resolver.resolve(action="google_search_campaign_launch").mode,
            "redirect_url": "",
            "state": state,
            "requested_scopes": _default_google_scopes(),
        }

    def exchange_code(self, payload) -> dict[str, Any]:
        details = GoogleAdsConnectionDetails(
            customer_id=payload.customer_id,
            login_customer_id=payload.login_customer_id,
            developer_token_present=payload.developer_token_present,
            oauth_client_connected=True,
            conversion_actions_present=payload.conversion_actions_present,
            billing_configured=payload.billing_configured,
            billing_mode=payload.billing_mode,
            billing_issue_code=payload.billing_issue_code,
            billing_issue_message=payload.billing_issue_message,
            available_funds_estimate=payload.available_funds_estimate,
            currency=payload.currency,
        )
        return {
            "account_name": payload.account_name or "Google Ads Account",
            "external_account_id": payload.customer_id,
            "auth_provider": "google_oauth",
            "scopes_granted": _default_google_scopes(),
            "details": details.model_dump(),
            "token_payload": (
                {"authorization_code": payload.code}
                if payload.code
                else {"connection_mode": "manual_setup"}
            ),
        }

    def list_accessible_customers(self) -> list[dict[str, str]]:
        return [{"id": "123-456-7890", "name": "Demo Google Ads Account"}]

    def validate_customer(self, connection: ChannelConnectionRecord) -> tuple[str, list[str]]:
        warnings: list[str] = []
        details = GoogleAdsConnectionDetails(**connection.details)

        if not details.customer_id or not details.billing_configured:
            return "needs_setup", ["Google Ads billing and a selected customer ID are required."]
        if not details.conversion_actions_present:
            warnings.append("Conversion actions missing. Optimization will be weaker.")
        return ("connected_with_warnings" if warnings else "connected"), warnings

    def list_conversion_actions(self) -> list[dict[str, str]]:
        return [{"id": "signup", "name": "Sign Up"}]

    def check_billing_status(self, connection: ChannelConnectionRecord) -> dict[str, Any]:
        details = GoogleAdsConnectionDetails(**connection.details)
        return {
            "billing_configured": details.billing_configured,
            "billing_mode": details.billing_mode,
            "issue_code": details.billing_issue_code,
            "issue_message": details.billing_issue_message,
            "available_funds_estimate": details.available_funds_estimate,
            "currency": details.currency,
        }


class YouTubeConnectionService:
    def __init__(self):
        self._resolver = ExecutionModeResolver()

    def start_oauth(self) -> dict[str, Any]:
        state = secrets.token_urlsafe(24)
        return {
            "status": "manual_setup_required",
            "channel_type": "youtube_channel",
            "execution_mode": self._resolver.resolve(action="youtube_owned_channel_upload").mode,
            "redirect_url": "",
            "state": state,
            "requested_scopes": _default_youtube_scopes(),
        }

    def exchange_code(self, payload) -> dict[str, Any]:
        scopes = payload.requested_scopes or _default_youtube_scopes()
        details = YouTubeConnectionDetails(
            channel_id=payload.channel_id,
            upload_scope_present="https://www.googleapis.com/auth/youtube.upload" in scopes,
            readonly_scope_present="https://www.googleapis.com/auth/youtube.readonly" in scopes,
            manage_scope_present="https://www.googleapis.com/auth/youtube" in scopes,
            startup_owned=payload.startup_owned,
            branding_ready=payload.branding_ready,
        )
        return {
            "account_name": payload.account_name or "YouTube Channel",
            "external_account_id": payload.channel_id,
            "auth_provider": "google_oauth",
            "scopes_granted": scopes,
            "details": details.model_dump(),
            "startup_owned": payload.startup_owned,
            "token_payload": (
                {"authorization_code": payload.code}
                if payload.code
                else {"connection_mode": "manual_setup"}
            ),
        }

    def get_channel_info(self) -> dict[str, str]:
        return {"channel_id": "demo-channel", "title": "Demo Startup Channel"}

    def validate_scopes(self, connection: ChannelConnectionRecord) -> tuple[str, list[str]]:
        details = YouTubeConnectionDetails(**connection.details)
        warnings: list[str] = []

        if not details.startup_owned:
            return "unsupported_for_goal", ["Only startup-owned channels support direct automation in v1."]
        if not details.readonly_scope_present:
            return "needs_setup", ["At least readonly scope is required."]
        if not details.upload_scope_present:
            warnings.append("Upload scope missing. Upload workflows will be disabled.")
        if not details.branding_ready:
            warnings.append("Channel branding not marked ready.")
        return ("connected_with_warnings" if warnings else "connected"), warnings


class ChannelConnectionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.crypto = CredentialCryptoService()
        self.meta = MetaConnectionService(db)
        self.google = GoogleAdsConnectionService()
        self.youtube = YouTubeConnectionService()
        self.eligibility = PlaybookEligibilityService()

    async def list_connections(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID | None = None,
    ) -> list[ChannelConnectionRecord]:
        query = select(ChannelConnectionRecord).where(ChannelConnectionRecord.tenant_id == tenant_id)
        if product_id is not None:
            query = query.where(
                (ChannelConnectionRecord.product_id == product_id)
                | (ChannelConnectionRecord.product_id.is_(None))
            )
        result = await self.db.execute(query.order_by(ChannelConnectionRecord.created_at.asc()))
        return list(result.scalars().all())

    async def _get_connection(self, tenant_id: uuid.UUID, connection_id: uuid.UUID) -> ChannelConnectionRecord:
        result = await self.db.execute(
            select(ChannelConnectionRecord).where(
                ChannelConnectionRecord.id == connection_id,
                ChannelConnectionRecord.tenant_id == tenant_id,
            )
        )
        connection = result.scalar_one_or_none()
        if connection is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
        return connection

    async def _validate_product(self, tenant_id: uuid.UUID, product_id: uuid.UUID | None) -> Product | None:
        if product_id is None:
            return None
        result = await self.db.execute(
            select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id)
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return product

    async def upsert_connection(
        self,
        *,
        tenant_id: uuid.UUID,
        channel_type: str,
        product_id: uuid.UUID | None,
        account_name: str | None,
        external_account_id: str | None,
        auth_provider: str | None,
        scopes_granted: list[str],
        details: dict[str, Any],
        startup_owned: bool = True,
        token_payload: dict[str, Any] | None = None,
    ) -> ChannelConnectionRecord:
        await self._validate_product(tenant_id, product_id)
        existing = await self.db.execute(
            select(ChannelConnectionRecord).where(
                ChannelConnectionRecord.tenant_id == tenant_id,
                ChannelConnectionRecord.channel_type == channel_type,
                ChannelConnectionRecord.product_id == product_id,
            )
        )
        connection = existing.scalar_one_or_none()
        now = datetime.utcnow()
        encrypted_credentials = (
            self.crypto.encrypt(json.dumps(token_payload)) if token_payload else None
        )

        if connection is None:
            connection = ChannelConnectionRecord(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                product_id=product_id,
                channel_type=channel_type,
                status="needs_setup",
                execution_mode="api",
                account_name=account_name,
                external_account_id=external_account_id,
                auth_provider=auth_provider,
                scopes_granted=scopes_granted,
                warnings=[],
                details=details,
                encrypted_credentials=encrypted_credentials,
                startup_owned=startup_owned,
                last_sync_at=now,
                created_at=now,
                updated_at=now,
            )
            self.db.add(connection)
        else:
            connection.account_name = account_name
            connection.external_account_id = external_account_id
            connection.auth_provider = auth_provider
            connection.scopes_granted = scopes_granted
            connection.details = details
            connection.startup_owned = startup_owned
            connection.last_sync_at = now
            connection.updated_at = now
            if encrypted_credentials:
                connection.encrypted_credentials = encrypted_credentials

        await self.db.flush()
        await create_audit_log(
            self.db,
            tenant_id=tenant_id,
            event_type="channel_token_created",
            severity="info",
            details={
                "channel_type": channel_type,
                "connection_id": str(connection.id),
                "product_id": str(product_id) if product_id else None,
            },
        )
        return connection

    async def sync_product_channels(self, tenant_id: uuid.UUID, product_id: uuid.UUID | None) -> None:
        if product_id is None:
            return
        product = await self._validate_product(tenant_id, product_id)
        if product is None:
            return
        connections = await self.list_connections(tenant_id, product_id)
        product.connected_channels = sorted(
            {
                connection.channel_type
                for connection in connections
                if connection.status in {"connected", "connected_with_warnings"}
            }
        )
        await self.db.flush()

    async def validate_connection(
        self,
        tenant_id: uuid.UUID,
        connection_id: uuid.UUID,
        goal: str | None = None,
    ) -> ChannelConnectionRecord:
        connection = await self._get_connection(tenant_id, connection_id)
        if not connection.encrypted_credentials:
            connection.status = "needs_setup"
            connection.warnings = (
                ["Complete Meta OAuth connection before launch."]
                if connection.channel_type == "meta_ads"
                else ["Credentials are missing."]
            )
            return connection

        if connection.channel_type == "meta_ads":
            status_value, warnings = await self.meta.validate_ad_account_ready(connection)
        elif connection.channel_type in {"google_ads", "youtube_ads"}:
            status_value, warnings = self.google.validate_customer(connection)
        elif connection.channel_type == "youtube_channel":
            if goal == "creator_outreach":
                status_value, warnings = (
                    "unsupported_for_goal",
                    ["Creator outreach is not autonomous in v1."],
                )
            else:
                status_value, warnings = self.youtube.validate_scopes(connection)
        else:
            status_value, warnings = ("error", ["Unsupported channel type."])

        connection.status = status_value
        connection.warnings = warnings
        connection.last_validated_at = datetime.utcnow()
        connection.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.sync_product_channels(tenant_id, connection.product_id)
        await create_audit_log(
            self.db,
            tenant_id=tenant_id,
            event_type="channel_validation",
            severity="info",
            details={
                "channel_type": connection.channel_type,
                "connection_id": str(connection.id),
                "status": connection.status,
                "warnings": connection.warnings,
            },
        )
        return connection

    async def get_readiness(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID | None = None,
        goal: str | None = None,
    ) -> ChannelReadinessResponse:
        connections = await self.list_connections(tenant_id, product_id)
        playbooks_result = await self.db.execute(select(Playbook).where(Playbook.enabled == True))
        playbooks = list(playbooks_result.scalars().all())
        supported = self.eligibility.supported_playbooks(playbooks, connections)

        supported_names_by_channel: dict[str, list[str]] = {
            "meta_ads": [],
            "google_ads": [],
            "youtube_ads": [],
            "youtube_channel": [],
        }
        for playbook, _ in supported:
            slot_types = {slot.type for slot in playbook.slots}
            if "tofu_paid" in slot_types:
                supported_names_by_channel["meta_ads"].append(playbook.name)
            if {"search_paid", "video_paid"} & slot_types:
                supported_names_by_channel["google_ads"].append(playbook.name)
                if "video_paid" in slot_types:
                    supported_names_by_channel["youtube_ads"].append(playbook.name)
            if "owned_channel" in slot_types:
                supported_names_by_channel["youtube_channel"].append(playbook.name)

        matrix: list[ChannelReadinessRow] = []
        for channel_type in ["meta_ads", "google_ads", "youtube_ads", "youtube_channel"]:
            connection = next((conn for conn in connections if conn.channel_type == channel_type), None)
            if channel_type == "youtube_ads" and connection is None:
                connection = next((conn for conn in connections if conn.channel_type == "google_ads"), None)
            if connection is None:
                blocking = ["Channel not connected."]
                next_step = "Connect this channel to unlock channel-specific playbooks."
                setup_health = "Not connected."
                status_value = "unsupported_for_goal" if goal == "creator_outreach" and channel_type == "youtube_channel" else "not_connected"
                if channel_type == "youtube_channel" and goal == "creator_outreach":
                    blocking = ["Creator outreach remains human-approved in v1."]
                    next_step = "Use CRM + human task workflow instead."
                    setup_health = "Unsupported for creator outreach."
                matrix.append(
                    ChannelReadinessRow(
                        channel=channel_type,
                        status=status_value,
                        blocking_issues=blocking,
                        recommended_next_step=next_step,
                        supported_playbooks=supported_names_by_channel[channel_type],
                        warnings=[],
                        setup_health=setup_health,
                    )
                )
                continue

            blocking = []
            if connection.status in {"needs_setup", "error"}:
                blocking = connection.warnings or ["This channel still needs setup."]

            if connection.channel_type == "meta_ads":
                setup_health = (
                    "Connected. Pixel missing."
                    if "Pixel missing. Optimization quality will be weaker." in connection.warnings
                    else "Connected. Ready for campaign launch."
                )
            elif connection.channel_type in {"google_ads", "youtube_ads"}:
                setup_health = (
                    "Connected. Conversion tracking ready."
                    if "Conversion actions missing. Optimization will be weaker." not in connection.warnings
                    else "Connected. Conversion tracking missing."
                )
            else:
                setup_health = (
                    "Connected. Upload scope granted."
                    if connection.details.get("upload_scope_present")
                    else "Connected. Upload scope missing."
                )

            matrix.append(
                ChannelReadinessRow(
                    channel=channel_type,
                    status=connection.status,
                    blocking_issues=blocking,
                    recommended_next_step=(
                        "Eligible for matching playbooks."
                        if connection.status in {"connected", "connected_with_warnings"}
                        else "Finish the remaining setup items."
                    ),
                    supported_playbooks=supported_names_by_channel[channel_type],
                    warnings=connection.warnings,
                    account_name=connection.account_name,
                    setup_health=setup_health,
                    last_sync_at=connection.last_sync_at,
                )
            )

        eligible_playbooks = [
            {
                "id": str(playbook.id),
                "name": playbook.name,
                "description": playbook.description,
                "warnings": result.warnings,
            }
            for playbook, result in supported
        ]

        return ChannelReadinessResponse(
            connections=connections,
            readiness_matrix=matrix,
            eligible_playbooks=eligible_playbooks,
        )
