import uuid
from sqlalchemy import String, Float, Boolean, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base


class Playbook(Base):
    __tablename__ = "playbooks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(1000))
    target_segment: Mapped[str] = mapped_column(String(255))
    default_goal: Mapped[str] = mapped_column(String(100))
    default_budget_min: Mapped[float] = mapped_column(Float)
    default_budget_max: Mapped[float] = mapped_column(Float)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    slots: Mapped[list["Slot"]] = relationship(
        "Slot", back_populates="playbook", order_by="Slot.position", lazy="selectin"
    )


class Slot(Base):
    __tablename__ = "slots"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    playbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbooks.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(50))
    input_schema: Mapped[dict] = mapped_column(JSON)
    output_schema: Mapped[dict] = mapped_column(JSON)
    metric: Mapped[str] = mapped_column(String(20))
    playbook: Mapped["Playbook"] = relationship("Playbook", back_populates="slots")
