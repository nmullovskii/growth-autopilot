from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.agent_spec import AgentSpec
from ..models.audit_log import AuditLog
from ..models.risk_registry import RiskRegistryEntry
from ..models.tenant import Tenant
from ..security.auth import get_current_tenant
from ..security.rbac import Role, require_role
from fastapi import Query

router = APIRouter(tags=["admin"])


@router.get("/admin/agents")
async def admin_list_agents(
    agent_status: str | None = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = require_role(Role.ADMIN),
):
    q = select(AgentSpec)
    if agent_status:
        q = q.where(AgentSpec.status == agent_status)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/admin/incidents")
async def admin_incidents(
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = require_role(Role.ADMIN),
):
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.severity.in_(["warning", "critical"]))
        .order_by(AuditLog.timestamp.desc())
        .limit(100)
    )
    return result.scalars().all()


@router.get("/admin/risk-registry")
async def admin_risk_registry(
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = require_role(Role.ADMIN),
):
    result = await db.execute(select(RiskRegistryEntry).order_by(RiskRegistryEntry.last_review_date.desc()))
    return result.scalars().all()
