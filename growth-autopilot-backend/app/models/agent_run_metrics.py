import uuid
from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class AgentRunMetrics(Base):
    __tablename__ = "agent_run_metrics"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_spec_id: Mapped[uuid.UUID] = mapped_column(index=True)
    playbook_run_id: Mapped[uuid.UUID] = mapped_column()
    slot_type: Mapped[str] = mapped_column(String(50))
    tenant_segment: Mapped[str] = mapped_column(String(100))
    window_start: Mapped[datetime] = mapped_column(DateTime, index=True)
    window_end: Mapped[datetime] = mapped_column(DateTime)
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    installs: Mapped[int] = mapped_column(Integer, default=0)
    revenue: Mapped[float] = mapped_column(Float, default=0.0)
    ad_spend: Mapped[float] = mapped_column(Float, default=0.0)
    compute_cost: Mapped[float] = mapped_column(Float, default=0.0)
    api_cost: Mapped[float] = mapped_column(Float, default=0.0)
    error_rate: Mapped[float] = mapped_column(Float, default=0.0)
    latency_p95_ms: Mapped[float] = mapped_column(Float, default=0.0)
    approval_override_rate: Mapped[float] = mapped_column(Float, default=0.0)
    policy_violation_count: Mapped[int] = mapped_column(Integer, default=0)
    reach_efficiency: Mapped[float] = mapped_column(Float, default=0.0)
    click_efficiency: Mapped[float] = mapped_column(Float, default=0.0)
    cac: Mapped[float] = mapped_column(Float, default=0.0)
    roas: Mapped[float] = mapped_column(Float, default=0.0)
    composite_score: Mapped[float] = mapped_column(Float, default=0.0)
