import uuid
from datetime import datetime
from sqlalchemy import String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class AgentSpec(Base):
    __tablename__ = "agent_specs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(1000))
    role: Mapped[str] = mapped_column(String(50))
    compatible_slot_types: Mapped[list] = mapped_column(JSON)
    channels: Mapped[list] = mapped_column(JSON)
    input_schema: Mapped[dict] = mapped_column(JSON)
    output_schema: Mapped[dict] = mapped_column(JSON)
    runtime_config_schema: Mapped[dict] = mapped_column(JSON)
    tools_required: Mapped[list] = mapped_column(JSON)
    policies: Mapped[list] = mapped_column(JSON)
    runtime_config: Mapped[dict] = mapped_column(JSON, default=dict)
    code_bundle_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    composite_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
