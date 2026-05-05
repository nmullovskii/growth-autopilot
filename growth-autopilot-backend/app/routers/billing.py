import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.billing import (
    BillingReadinessCheckRequest,
    BillingReadinessCheckResponse,
    BillingSnapshotResponse,
)
from ..security.auth import get_current_tenant
from ..services.billing_service import BillingService

router = APIRouter(tags=["billing"])


@router.get("/billing/platform-wallet")
async def get_platform_wallet(
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await BillingService(db).get_platform_wallet(current_tenant.id)


@router.get("/billing/native-status", response_model=BillingSnapshotResponse)
async def get_native_status(
    product_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = BillingService(db)
    wallet = await svc.get_platform_wallet(current_tenant.id)
    native = await svc.get_native_statuses(current_tenant.id, product_id)
    return BillingSnapshotResponse(
        platformCredits=wallet,
        metaBilling=native["meta"],
        googleBilling=native["google_ads"],
    )


@router.get("/billing/spend-plan/{playbook_run_id}")
async def get_spend_plan(
    playbook_run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await BillingService(db).get_spend_plan(current_tenant.id, playbook_run_id)


@router.post("/billing/check-readiness", response_model=BillingReadinessCheckResponse)
async def check_billing_readiness(
    req: BillingReadinessCheckRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = BillingService(db)
    if req.playbook_run_id is not None:
        spend_plan = await svc.get_spend_plan(current_tenant.id, req.playbook_run_id)
        run = await svc._get_run(req.playbook_run_id, current_tenant.id)
        result = await svc.check_readiness(
            tenant_id=current_tenant.id,
            playbook_id=run.playbook_id,
            product_id=run.product_id,
            budget_total=run.budget_total,
            playbook_run_id=run.id,
        )
        result["spendPlan"] = spend_plan
        return BillingReadinessCheckResponse(**result)

    if req.playbook_id is None or req.product_id is None or req.budget_total is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="playbook_id, product_id, and budget_total are required when playbook_run_id is absent.",
        )

    result = await svc.check_readiness(
        tenant_id=current_tenant.id,
        playbook_id=req.playbook_id,
        product_id=req.product_id,
        budget_total=req.budget_total,
    )
    return BillingReadinessCheckResponse(**result)
