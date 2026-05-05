import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.channel_connections import (
    ChannelConnectionResponse,
    ChannelConnectionValidateRequest,
    ChannelReadinessResponse,
    GoogleOAuthCallbackRequest,
    MetaOAuthCallbackRequest,
    OAuthStartRequest,
    OAuthStartResponse,
    YouTubeOAuthCallbackRequest,
)
from ..security.auth import get_current_tenant
from ..services.channel_connection_service import ChannelConnectionService

router = APIRouter(tags=["channel-connections"])


@router.get("/channel-connections", response_model=list[ChannelConnectionResponse])
async def list_channel_connections(
    product_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await ChannelConnectionService(db).list_connections(current_tenant.id, product_id)


@router.post("/channel-connections/meta/start-oauth", response_model=OAuthStartResponse)
async def start_meta_oauth(
    req: OAuthStartRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return ChannelConnectionService(db).meta.start_oauth(current_tenant.id, req.product_id, req.redirect_uri)


@router.get("/channel-connections/meta/callback", response_class=HTMLResponse)
async def meta_oauth_callback_redirect(
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    svc = ChannelConnectionService(db)
    tenant_id, product_id = svc.meta.read_state(state)
    payload = await svc.meta.exchange_code(
        type(
            "MetaOAuthRedirectPayload",
            (),
            {
                "code": code,
                "redirect_uri": None,
                "account_name": None,
                "ad_account_id": None,
                "page_id": None,
                "pixel_id": None,
                "instagram_actor_id": None,
            },
        )()
    )
    connection = await svc.upsert_connection(
        tenant_id=tenant_id,
        channel_type="meta_ads",
        product_id=product_id,
        startup_owned=True,
        **payload,
    )
    await svc.meta.sync_connection(connection)
    await svc.validate_connection(tenant_id, connection.id)
    return HTMLResponse("<html><body>Meta channel connected. You can return to Growth Autopilot.</body></html>")


@router.post("/channel-connections/meta/callback", response_model=ChannelConnectionResponse)
async def meta_oauth_callback(
    req: MetaOAuthCallbackRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = ChannelConnectionService(db)
    payload = await svc.meta.exchange_code(req)
    connection = await svc.upsert_connection(
        tenant_id=current_tenant.id,
        channel_type="meta_ads",
        product_id=req.product_id,
        startup_owned=True,
        **payload,
    )
    if req.code or connection.encrypted_credentials:
        try:
            await svc.meta.sync_connection(connection)
            return await svc.validate_connection(current_tenant.id, connection.id)
        except HTTPException as exc:
            if (
                not req.code
                and isinstance(exc.detail, str)
                and "Reconnect the channel" in exc.detail
            ):
                connection.status = "needs_setup"
                connection.warnings = [exc.detail]
                await db.flush()
                return connection
            raise

    connection.status = "needs_setup"
    connection.warnings = ["Complete Meta OAuth connection to finish setup."]
    await db.flush()
    return connection


@router.post("/channel-connections/google/start-oauth", response_model=OAuthStartResponse)
async def start_google_oauth(
    _: OAuthStartRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return ChannelConnectionService(db).google.start_oauth()


@router.post("/channel-connections/google/callback", response_model=ChannelConnectionResponse)
async def google_oauth_callback(
    req: GoogleOAuthCallbackRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = ChannelConnectionService(db)
    payload = svc.google.exchange_code(req)
    connection = await svc.upsert_connection(
        tenant_id=current_tenant.id,
        channel_type="google_ads",
        product_id=req.product_id,
        startup_owned=True,
        **payload,
    )
    return await svc.validate_connection(current_tenant.id, connection.id)


@router.post("/channel-connections/youtube/start-oauth", response_model=OAuthStartResponse)
async def start_youtube_oauth(
    _: OAuthStartRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return ChannelConnectionService(db).youtube.start_oauth()


@router.post("/channel-connections/youtube/callback", response_model=ChannelConnectionResponse)
async def youtube_oauth_callback(
    req: YouTubeOAuthCallbackRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = ChannelConnectionService(db)
    payload = svc.youtube.exchange_code(req)
    connection = await svc.upsert_connection(
        tenant_id=current_tenant.id,
        channel_type="youtube_channel",
        product_id=req.product_id,
        **payload,
    )
    return await svc.validate_connection(current_tenant.id, connection.id)


@router.post("/channel-connections/{connection_id}/validate", response_model=ChannelConnectionResponse)
async def validate_channel_connection(
    connection_id: uuid.UUID,
    req: ChannelConnectionValidateRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await ChannelConnectionService(db).validate_connection(
        current_tenant.id,
        connection_id,
        req.goal,
    )


@router.get("/channel-readiness", response_model=ChannelReadinessResponse)
async def get_channel_readiness(
    product_id: uuid.UUID | None = Query(None),
    goal: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await ChannelConnectionService(db).get_readiness(
        current_tenant.id,
        product_id,
        goal,
    )
