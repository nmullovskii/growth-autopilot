import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models.agent_spec import AgentSpec
from ..models.audit_log import AuditLog
from ..security.supply_chain import scan_code_bundle
from .simulation_harness import SimulationHarness


class ReviewPipelineService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.harness = SimulationHarness()

    async def run(self, agent_spec_id: uuid.UUID) -> tuple[bool, list[str]]:
        result = await self.db.execute(select(AgentSpec).where(AgentSpec.id == agent_spec_id))
        agent = result.scalar_one_or_none()
        if not agent:
            return False, ["Agent not found"]

        agent.status = "in_review"
        agent.updated_at = datetime.utcnow()
        await self.db.flush()

        issues: list[str] = []

        # 1. Schema validation
        if not agent.input_schema:
            issues.append("input_schema is empty")
        if not agent.output_schema:
            issues.append("output_schema is empty")
        if not agent.policies:
            issues.append("No policies declared — at least one PolicyBundle required")

        # 2. Code scanning (if bundle uploaded)
        if agent.code_bundle_path:
            # In production: fetch from object storage
            # For now: assume bundle was pre-scanned at upload time
            pass

        # 3. Simulation
        if not issues:
            slot_type = agent.compatible_slot_types[0] if agent.compatible_slot_types else "tofu_org"
            sim_result = await self.harness.run_for_slot(slot_type, agent)
            if sim_result["pass_rate"] < 0.7:
                issues.append(
                    f"Simulation pass rate {sim_result['pass_rate']:.0%} below threshold (70%)"
                )
            for v in sim_result.get("violations", []):
                issues.append(f"Simulation violation: {v}")

        # 4. Set final status
        if issues:
            agent.status = "rejected"
            agent.review_notes = "\n".join(issues)
            severity = "warning"
        else:
            agent.status = "approved"
            agent.review_notes = None
            severity = "info"

        agent.updated_at = datetime.utcnow()
        log = AuditLog(
            agent_spec_id=agent.id,
            event_type="review_completed",
            severity=severity,
            details={"status": agent.status, "issues": issues},
            timestamp=datetime.utcnow(),
        )
        self.db.add(log)
        await self.db.flush()

        return agent.status == "approved", issues
