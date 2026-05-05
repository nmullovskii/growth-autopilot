import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.meta_ads import (
    MetaAssetsResponse,
    MetaCampaignLaunchRequest,
    MetaCampaignLaunchResponse,
    MetaConnectionOverview,
)
from ..security.auth import get_current_tenant
from ..services.meta_ads_service import MetaAdsService

router = APIRouter(tags=["meta-ads"])


@router.get("/meta/overview", response_model=MetaConnectionOverview)
async def get_meta_overview():
    return MetaAdsService.overview()


@router.get("/meta/assets", response_model=MetaAssetsResponse)
async def get_meta_assets(
    product_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = MetaAdsService(db)
    connection = await svc.get_connection(current_tenant.id, product_id)
    return await svc.list_assets(connection)


@router.post("/meta/campaigns/launch", response_model=MetaCampaignLaunchResponse)
async def launch_meta_campaign(
    req: MetaCampaignLaunchRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = MetaAdsService(db)
    connection = await svc.get_connection(current_tenant.id, req.product_id)
    return await svc.launch_campaign(current_tenant.id, connection, req)
