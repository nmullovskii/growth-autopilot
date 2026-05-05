from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.audit_log import AuditLog


async def create_audit_log(
    db: AsyncSession,
    *,
    event_type: str,
    severity: str,
    tenant_id,
    details: dict,
    playbook_run_id=None,
    agent_spec_id=None,
) -> AuditLog:
    entry = AuditLog(
        tenant_id=tenant_id,
        playbook_run_id=playbook_run_id,
        agent_spec_id=agent_spec_id,
        event_type=event_type,
        severity=severity,
        details=details,
        timestamp=datetime.utcnow(),
    )
    db.add(entry)
    await db.flush()
    return entry
