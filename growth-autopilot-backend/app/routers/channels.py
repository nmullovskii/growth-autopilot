import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.product import Product
from ..models.playbook import Slot
from ..models.tenant import Tenant
from ..security.auth import get_current_tenant

router = APIRouter(tags=["channels"])

SLOT_TO_CHANNELS = {
    "tofu_org": ["reddit"],
    "tofu_paid": ["meta_ads"],
    "search_paid": ["google_ads"],
    "video_paid": ["google_ads"],
    "owned_channel": ["youtube_channel"],
    "lifecycle": ["email"],
    "social_influence": ["instagram", "twitter"],
    "landing_optim": [],
}


@router.get("/channels/required", response_model=list[str])
async def required_channels(
    playbook_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(select(Slot).where(Slot.playbook_id == playbook_id))
    slots = result.scalars().all()
    channels: set[str] = set()
    for slot in slots:
        channels.update(SLOT_TO_CHANNELS.get(slot.type, []))
    return sorted(channels)


@router.post("/channels/{channel}/oauth/callback")
async def oauth_callback(
    channel: str,
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.tenant_id == current_tenant.id)
    )
    product = result.scalar_one_or_none()
    if product and channel not in product.connected_channels:
        product.connected_channels = [*product.connected_channels, channel]
        await db.flush()
    return {"status": "connected", "channel": channel}


@router.get("/channels/status", response_model=dict)
async def channel_status(
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.tenant_id == current_tenant.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        return {}
    return {ch: "connected" for ch in product.connected_channels}
