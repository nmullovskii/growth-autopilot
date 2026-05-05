import uuid
from datetime import datetime
from sqlalchemy import String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    type: Mapped[str] = mapped_column(String(50))
    category: Mapped[str] = mapped_column(String(50))
    platforms: Mapped[list] = mapped_column(JSON, default=list)
    primary_goal: Mapped[str] = mapped_column(String(50))
    product_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    product_description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    store_links: Mapped[dict] = mapped_column(JSON, default=dict)
    connected_channels: Mapped[list] = mapped_column(JSON, default=list)
    growth_goal: Mapped[str | None] = mapped_column(String(500), nullable=True)
    monthly_budget: Mapped[float] = mapped_column(Float, default=0.0)
    onboarding_context: Mapped[dict] = mapped_column(JSON, default=dict)
    playbook_recommendation: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
