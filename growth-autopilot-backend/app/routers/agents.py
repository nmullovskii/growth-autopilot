import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tenant import Tenant
from ..schemas.agent import (
    AgentCreate, AgentUpdate, AgentConfigUpdate, AgentResponse,
    AgentSubmitResponse, AgentTemplateResponse, SandboxRunRequest, SandboxRunResponse,
)
from ..schemas.metrics import AgentPerformanceResponse, CompositeScoreBreakdown
from ..services.agent_service import AgentService
from ..services.simulation_harness import SimulationHarness
from ..security.auth import get_current_tenant
from fastapi import HTTPException, status
from sqlalchemy import select
from ..models.agent_spec import AgentSpec

router = APIRouter(tags=["agents"])


@router.get("/agent/templates", response_model=list[AgentTemplateResponse])
async def list_templates(
    channel: str | None = Query(None),
    slot_type: str | None = Query(None),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return AgentService(None).list_templates(channel=channel, slot_type=slot_type)


@router.post("/agents", response_model=AgentResponse)
async def create_agent(
    req: AgentCreate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await AgentService(db).create(current_tenant.id, req)


@router.get("/agents", response_model=list[AgentResponse])
async def list_agents(
    agent_status: str | None = Query(None, alias="status"),
    channel: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await AgentService(db).list_by_author(current_tenant.id, agent_status, channel)


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return await AgentService(db).get(agent_id, current_tenant.id)


@router.put("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: uuid.UUID,
    req: AgentUpdate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    agent = await AgentService(db).get(agent_id, current_tenant.id)
    for field, value in req.model_dump(exclude_none=True).items():
        setattr(agent, field, value)
    await db.flush()
    return agent


@router.put("/agents/{agent_id}/config", response_model=AgentResponse)
async def update_config(
    agent_id: uuid.UUID,
    req: AgentConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    agent = await AgentService(db).get(agent_id, current_tenant.id)
    agent.runtime_config = req.runtime_config
    await db.flush()
    return agent


@router.post("/agents/{agent_id}/submit", response_model=AgentSubmitResponse)
async def submit_agent(
    agent_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    agent = await AgentService(db).submit(agent_id, current_tenant.id)
    return AgentSubmitResponse(
        agent_id=agent.id,
        status=agent.status,
        message="Agent submitted for review. Typical review time: < 24 hours.",
    )


@router.post("/agents/{agent_id}/sandbox-runs", response_model=SandboxRunResponse)
async def sandbox_run(
    agent_id: uuid.UUID,
    req: SandboxRunRequest,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    agent = await AgentService(db).get(agent_id, current_tenant.id)
    harness = SimulationHarness()
    slot_type = agent.compatible_slot_types[0] if agent.compatible_slot_types else "tofu_org"
    result = await harness.run_for_slot(slot_type, agent)

    return SandboxRunResponse(
        run_id=f"sandbox_{uuid.uuid4().hex[:8]}",
        agent_id=agent.id,
        status="completed",
        pass_rate=result["pass_rate"],
        example_posts=result.get("example_posts", []),
        simulated_metrics=result.get("simulated_metrics", {}),
        policy_summary={"total": result["total"], "passed": int(result["pass_rate"] * result["total"])},
        violations=[{"message": v} for v in result.get("violations", [])],
    )


@router.get("/agents/{agent_id}/performance", response_model=AgentPerformanceResponse)
async def agent_performance(
    agent_id: uuid.UUID,
    from_date: str = Query(..., alias="from"),
    to_date: str = Query(..., alias="to"),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    # In production: query AgentRunMetrics table for real data
    # Returning realistic demo data for v1
    return AgentPerformanceResponse(
        agent_id=agent_id,
        from_date=from_date,
        to_date=to_date,
        daily_metrics=[
            {"date": f"2026-05-0{i+1}", "impressions": 5000 + i * 200, "installs": 18 + i * 2, "spend": 45.0 + i * 3, "cac": 2.5 - i * 0.1, "roas": 1.8 + i * 0.1}
            for i in range(7)
        ],
        by_segment=[
            {"segment": "EU EdTech", "spend": 280.0, "installs": 112, "cpa": 2.5, "roas": 2.1, "reach_efficiency": 178.0, "click_efficiency": 4.3},
        ],
        composite_score=CompositeScoreBreakdown(
            total=0.74, cac_component=0.50, roas_component=0.26, error_rate_component=0.15,
            approval_override_component=0.08, policy_violations_component=0.10,
        ),
        total_spend=280.0,
        total_installs=112,
        avg_cpa=2.5,
        avg_roas=2.1,
    )
