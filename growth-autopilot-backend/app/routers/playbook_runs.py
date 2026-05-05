import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.playbook import PlaybookRunCreate, PlaybookRunResponse, BudgetUpdate, PreviewContent
from ..services.billing_service import BillingService
from ..services.playbook_service import PlaybookService
from ..security.auth import get_current_tenant

router = APIRouter(tags=["playbook-runs"])


@router.post("/playbook-runs", response_model=PlaybookRunResponse)
async def create_run(
    req: PlaybookRunCreate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).activate_run(req, current_tenant.id)


@router.get("/playbook-runs/{run_id}", response_model=PlaybookRunResponse)
async def get_run(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).get_run(run_id, current_tenant.id)


@router.put("/playbook-runs/{run_id}/previews", response_model=PlaybookRunResponse)
async def update_previews(
    run_id: uuid.UUID,
    req: PreviewContent,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = PlaybookService(db)
    run = await svc.get_run(run_id, current_tenant.id)
    run.approved_content = req.approved_content
    await db.flush()
    return run


@router.put("/playbook-runs/{run_id}/budget", response_model=PlaybookRunResponse)
async def update_budget(
    run_id: uuid.UUID,
    req: BudgetUpdate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = PlaybookService(db)
    run = await svc.get_run(run_id, current_tenant.id)
    run.budget_per_agent = req.budget_per_agent
    if req.budget_total is not None:
        run.budget_total = req.budget_total
    await db.flush()
    return run


@router.post("/playbook-runs/{run_id}/pause", response_model=PlaybookRunResponse)
async def pause_run(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).pause_run(run_id, current_tenant.id)


@router.post("/playbook-runs/{run_id}/resume", response_model=PlaybookRunResponse)
async def resume_run(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await PlaybookService(db).resume_run(run_id, current_tenant.id)


@router.post("/playbook-runs/{run_id}/optimize", response_model=PlaybookRunResponse)
async def optimize_run(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = PlaybookService(db)
    run = await svc.get_run(run_id, current_tenant.id)
    readiness = await BillingService(db).check_readiness(
        tenant_id=current_tenant.id,
        playbook_id=run.playbook_id,
        product_id=run.product_id,
        budget_total=run.budget_total,
        playbook_run_id=run.id,
        audit=False,
    )
    if not readiness["ready_to_launch"]:
        run.status = "paused"
        run.run_metadata = {
            **run.run_metadata,
            "billing_alert": readiness["blocking_issues"],
        }
        await db.flush()
        return run
    # Trigger epsilon-greedy reallocation (simplified inline for v1)
    if run.budget_per_agent:
        total = sum(run.budget_per_agent.values())
        agent_ids = list(run.budget_per_agent.keys())
        if agent_ids:
            best = agent_ids[0]
            new_alloc = {aid: total * 0.2 for aid in agent_ids}
            new_alloc[best] += total * (0.8 - 0.2 * (len(agent_ids) - 1))
            run.budget_per_agent = new_alloc
    await db.flush()
    return run


@router.post("/playbook-runs/{run_id}/agents/{agent_id}/pause", response_model=PlaybookRunResponse)
async def pause_agent(
    run_id: uuid.UUID,
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = PlaybookService(db)
    run = await svc.get_run(run_id, current_tenant.id)
    paused = run.run_metadata.get("paused_agents", [])
    if agent_id not in paused:
        paused.append(agent_id)
    run.run_metadata = {**run.run_metadata, "paused_agents": paused}
    await db.flush()
    return run


@router.post("/playbook-runs/{run_id}/agents/{agent_id}/resume", response_model=PlaybookRunResponse)
async def resume_agent(
    run_id: uuid.UUID,
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    svc = PlaybookService(db)
    run = await svc.get_run(run_id, current_tenant.id)
    paused = [a for a in run.run_metadata.get("paused_agents", []) if a != agent_id]
    run.run_metadata = {**run.run_metadata, "paused_agents": paused}
    await db.flush()
    return run
