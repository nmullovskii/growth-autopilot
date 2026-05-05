import uuid
from datetime import datetime
from sqlalchemy import Float, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class PlaybookRunMetrics(Base):
    __tablename__ = "playbook_run_metrics"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    playbook_run_id: Mapped[uuid.UUID] = mapped_column(index=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(index=True)
    window_start: Mapped[datetime] = mapped_column(DateTime)
    window_end: Mapped[datetime] = mapped_column(DateTime)
    total_spend: Mapped[float] = mapped_column(Float, default=0.0)
    total_installs: Mapped[int] = mapped_column(Integer, default=0)
    total_impressions: Mapped[int] = mapped_column(Integer, default=0)
    cpa: Mapped[float] = mapped_column(Float, default=0.0)
    roas: Mapped[float] = mapped_column(Float, default=0.0)
