import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class RiskRegistryEntry(Base):
    __tablename__ = "risk_registry"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str] = mapped_column(String(20))
    entity_id: Mapped[uuid.UUID] = mapped_column(index=True)
    risk_description: Mapped[str] = mapped_column(Text)
    likelihood: Mapped[str] = mapped_column(String(10))
    impact: Mapped[str] = mapped_column(String(10))
    mitigations: Mapped[list] = mapped_column(JSON, default=list)
    residual_risk: Mapped[str] = mapped_column(String(10))
    last_review_date: Mapped[datetime] = mapped_column(DateTime)
    reviewer: Mapped[str | None] = mapped_column(String(255), nullable=True)
