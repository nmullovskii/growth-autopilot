import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.playbook import (
    CreativePlanGenerateRequest,
    CreativePlanGenerateResponse,
    PlaybookRecommendationResponse,
    PlaybookResponse,
    PlaybookRunResponse,
    ReasoningCopilotRequest,
    ReasoningCopilotResponse,
)
from ..services.playbook_service import PlaybookService
from ..security.auth import get_current_tenant

router = APIRouter(tags=["playbooks"])


@router.get("/playbooks/recommended", response_model=list[PlaybookResponse])
async def recommended_playbooks(
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).get_recommended(product_id, current_tenant.id)


@router.get("/playbooks/recommendation", response_model=PlaybookRecommendationResponse)
async def get_playbook_recommendation(
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).get_recommendation(product_id, current_tenant.id)


@router.post("/playbooks/recommendation/copilot", response_model=ReasoningCopilotResponse)
async def copilot_playbook_recommendation(
    req: ReasoningCopilotRequest,
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).copilot_recommendation(product_id, current_tenant.id, req)


@router.post("/playbooks/creative-plan/generate", response_model=CreativePlanGenerateResponse)
async def generate_creative_plan(
    req: CreativePlanGenerateRequest,
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).generate_creative_plan(product_id, current_tenant.id, req)


@router.get("/playbooks/{playbook_id}", response_model=PlaybookResponse)
async def get_playbook(
    playbook_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).get(playbook_id)


@router.post("/playbooks/{playbook_id}/prepare-run", response_model=PlaybookRunResponse)
async def prepare_run(
    playbook_id: uuid.UUID,
    product_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).prepare_run(playbook_id, current_tenant.id, product_id)


@router.get("/playbooks/runs", response_model=list[PlaybookRunResponse])
async def list_runs(
    product_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).list_runs(current_tenant.id, product_id)
