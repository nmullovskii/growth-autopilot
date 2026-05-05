import uuid
from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.agent_run_metrics import AgentRunMetrics
from ..models.agent_spec import AgentSpec
from ..models.audit_log import AuditLog
from ..models.playbook_run import PlaybookRun

POLICY_VIOLATION_THRESHOLD = 3
ERROR_RATE_THRESHOLD = 0.15
LOOKBACK_HOURS = 24


class PostMarketMonitoringService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_checks(self) -> None:
        await self._check_policy_violation_spikes()
        await self._check_error_rate_spikes()

    async def _check_policy_violation_spikes(self) -> None:
        cutoff = datetime.utcnow() - timedelta(hours=LOOKBACK_HOURS)
        result = await self.db.execute(
            select(
                AgentRunMetrics.agent_spec_id,
                func.sum(AgentRunMetrics.policy_violation_count).label("total_violations"),
            )
            .where(AgentRunMetrics.window_start >= cutoff)
            .group_by(AgentRunMetrics.agent_spec_id)
            .having(func.sum(AgentRunMetrics.policy_violation_count) >= POLICY_VIOLATION_THRESHOLD)
        )
        for row in result.all():
            await self.suspend_agent(
                row.agent_spec_id,
                reason=f"Policy violations ({row.total_violations}) exceeded threshold in last {LOOKBACK_HOURS}h",
            )

    async def _check_error_rate_spikes(self) -> None:
        cutoff = datetime.utcnow() - timedelta(hours=LOOKBACK_HOURS)
        result = await self.db.execute(
            select(AgentRunMetrics.agent_spec_id, AgentRunMetrics.error_rate)
            .where(
                AgentRunMetrics.window_start >= cutoff,
                AgentRunMetrics.error_rate >= ERROR_RATE_THRESHOLD,
            )
        )
        for row in result.all():
            log = AuditLog(
                agent_spec_id=row.agent_spec_id,
                event_type="high_error_rate_detected",
                severity="warning",
                details={"error_rate": row.error_rate, "threshold": ERROR_RATE_THRESHOLD},
                timestamp=datetime.utcnow(),
            )
            self.db.add(log)
        await self.db.flush()

    async def suspend_agent(self, agent_id: uuid.UUID, reason: str) -> None:
        result = await self.db.execute(select(AgentSpec).where(AgentSpec.id == agent_id))
        agent = result.scalar_one_or_none()
        if not agent or agent.status == "suspended":
            return

        agent.status = "suspended"
        agent.review_notes = reason
        agent.updated_at = datetime.utcnow()

        log = AuditLog(
            agent_spec_id=agent_id,
            event_type="agent_suspended",
            severity="critical",
            details={"reason": reason, "agent_name": agent.name},
            timestamp=datetime.utcnow(),
        )
        self.db.add(log)

        # Pause all active runs using this agent
        runs_result = await self.db.execute(
            select(PlaybookRun).where(PlaybookRun.status == "active")
        )
        for run in runs_result.scalars().all():
            assignments = run.agent_assignments or {}
            if str(agent_id) in assignments.values():
                run.status = "paused"
                run.updated_at = datetime.utcnow()
                pause_log = AuditLog(
                    tenant_id=run.tenant_id,
                    playbook_run_id=run.id,
                    event_type="playbook_run_paused",
                    severity="warning",
                    details={"reason": f"Agent {agent_id} suspended", "agent_id": str(agent_id)},
                    timestamp=datetime.utcnow(),
                )
                self.db.add(pause_log)

        await self.db.flush()
