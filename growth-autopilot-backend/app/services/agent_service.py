import uuid
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from ..models.agent_spec import AgentSpec
from ..models.audit_log import AuditLog
from ..schemas.agent import AgentCreate, AgentUpdate, AgentConfigUpdate

AGENT_TEMPLATES = [
    # ── Tier S: Core paid channels ──────────────────────────────────────────
    {
        "id": "cross-channel-orchestrator-v1",
        "name": "Cross-channel Budget Optimizer",
        "description": (
            "The platform brain: reallocates budget across Meta, Google, and Reddit "
            "using softmax scoring on live CPA/ROAS. Protects learning-phase agents "
            "from premature cuts."
        ),
        "slot_type": "optimizer",
        "channels": ["meta_ads", "google_ads", "reddit"],
        "primary_metric": "ROAS",
        "badge": "New",
    },
    {
        "id": "meta-advantage-plus-eu-mobile-v1",
        "name": "Meta Advantage+ Campaign Builder & Optimizer – EU Mobile",
        "description": (
            "Creates a Meta Advantage+ campaign for EU mobile app installs with broad "
            "audience, multi-creative AI testing (up to 10 variants), and learning-phase-aware "
            "budget scaling. Pauses when CPA exceeds 2× target."
        ),
        "slot_type": "tofu_paid",
        "channels": ["meta_ads"],
        "primary_metric": "ROAS",
        "badge": "New",
    },
    {
        "id": "google-search-eu-mobile-v1",
        "name": "Google Search Campaign Architecture – EU Mobile",
        "description": (
            "Builds an exact-match + phrase-match search campaign with intent-filtered "
            "keywords and Responsive Search Ads. Uses tCPA when conversion data is available; "
            "MaxClicks otherwise for data collection."
        ),
        "slot_type": "search_paid",
        "channels": ["google_ads"],
        "primary_metric": "CPA",
        "badge": "New",
    },
    {
        "id": "google-youtube-eu-mobile-v1",
        "name": "Google YouTube Ads Campaign Agent – EU Mobile",
        "description": (
            "Launches a skippable in-stream or in-feed YouTube campaign for EU mobile app "
            "discovery. Monitors CPV and applies the same budget-scaling logic as the "
            "Search agent."
        ),
        "slot_type": "video_paid",
        "channels": ["google_ads"],
        "primary_metric": "CPV",
        "badge": "New",
    },
    {
        "id": "youtube-owned-channel-publisher-v1",
        "name": "YouTube Owned-Channel Publisher",
        "description": (
            "Uploads and updates videos on a startup-owned YouTube channel, manages "
            "descriptions and disclosures, and reads analytics through the YouTube API."
        ),
        "slot_type": "owned_channel",
        "channels": ["youtube_channel"],
        "primary_metric": "Views",
        "badge": "New",
    },
    # ── Tier A: Organic channels ─────────────────────────────────────────────
    {
        "id": "reddit-seeder-eu-edtech-v1",
        "name": "Reddit Launch Seeder – EU EdTech",
        "description": "Discovers relevant subreddits and posts authentic launch content for EU EdTech apps.",
        "slot_type": "tofu_org",
        "channels": ["reddit"],
        "primary_metric": "CPA",
        "badge": "Popular",
    },
    {
        "id": "meta-ads-optimizer-eu-mobile-v1",
        "name": "Meta Ads Optimizer – EU Mobile (Classic)",
        "description": (
            "Original Meta Ads agent: creates campaigns for EU mobile app installs. "
            "Use the Advantage+ variant for better 2026 performance."
        ),
        "slot_type": "tofu_paid",
        "channels": ["meta_ads"],
        "primary_metric": "ROAS",
        "badge": None,
    },
    # ── Lifecycle ────────────────────────────────────────────────────────────
    {
        "id": "lifecycle-email-eu-v1",
        "name": "Lifecycle Email – EU Onboarding",
        "description": "Sends targeted onboarding drip sequences to improve activation and retention.",
        "slot_type": "lifecycle",
        "channels": ["email"],
        "primary_metric": "CPC",
        "badge": None,
    },
]


class AgentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def list_templates(self, channel: str | None = None, slot_type: str | None = None) -> list[dict]:
        templates = AGENT_TEMPLATES
        if channel:
            templates = [t for t in templates if channel in t["channels"]]
        if slot_type:
            templates = [t for t in templates if t["slot_type"] == slot_type]
        return templates

    async def create(self, author_id: uuid.UUID, req: AgentCreate) -> AgentSpec:
        agent = AgentSpec(
            id=uuid.uuid4(),
            author_id=author_id,
            name=req.name,
            description=req.description,
            role=req.role,
            compatible_slot_types=req.compatible_slot_types,
            channels=req.channels,
            input_schema=req.input_schema,
            output_schema=req.output_schema,
            runtime_config_schema=req.runtime_config_schema,
            tools_required=req.tools_required,
            policies=req.policies,
            status="draft",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self.db.add(agent)
        await self.db.flush()
        return agent

    async def get(self, agent_id: uuid.UUID, author_id: uuid.UUID) -> AgentSpec:
        result = await self.db.execute(
            select(AgentSpec).where(AgentSpec.id == agent_id, AgentSpec.author_id == author_id)
        )
        agent = result.scalar_one_or_none()
        if not agent:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
        return agent

    async def list_by_author(
        self, author_id: uuid.UUID, agent_status: str | None, channel: str | None
    ) -> list[AgentSpec]:
        q = select(AgentSpec).where(AgentSpec.author_id == author_id)
        if agent_status:
            q = q.where(AgentSpec.status == agent_status)
        if channel:
            q = q.where(AgentSpec.channels.contains([channel]))
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def submit(self, agent_id: uuid.UUID, author_id: uuid.UUID) -> AgentSpec:
        agent = await self.get(agent_id, author_id)
        if agent.status not in ("draft", "rejected"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot submit agent with status '{agent.status}'",
            )
        agent.status = "submitted"
        agent.updated_at = datetime.utcnow()
        log = AuditLog(
            agent_spec_id=agent.id,
            event_type="agent_submitted",
            severity="info",
            details={"agent_id": str(agent.id), "name": agent.name},
            timestamp=datetime.utcnow(),
        )
        self.db.add(log)
        await self.db.flush()
        return agent
