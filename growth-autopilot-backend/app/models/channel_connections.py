import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

ChannelType = Literal["meta_ads", "google_ads", "youtube_ads", "youtube_channel"]

ConnectionStatus = Literal[
    "not_connected",
    "needs_setup",
    "connected",
    "connected_with_warnings",
    "unsupported_for_goal",
    "error",
]

ExecutionMode = Literal["api", "browsing", "human"]


class ChannelConnection(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    channel_type: ChannelType
    status: ConnectionStatus
    execution_mode: ExecutionMode
    account_name: str | None = None
    external_account_id: str | None = None
    auth_provider: str | None = None
    scopes_granted: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class MetaConnectionDetails(BaseModel):
    ad_account_id: str | None = None
    page_id: str | None = None
    pixel_id: str | None = None
    instagram_actor_id: str | None = None
    page_name: str | None = None
    ad_account_name: str | None = None
    account_status: int | None = None
    funding_source_details: dict | None = None
    currency: str | None = None


class GoogleAdsConnectionDetails(BaseModel):
    customer_id: str | None = None
    login_customer_id: str | None = None
    developer_token_present: bool = False
    oauth_client_connected: bool = False
    conversion_actions_present: bool = False
    billing_configured: bool = False
    billing_mode: str | None = None
    billing_issue_code: str | None = None
    billing_issue_message: str | None = None
    available_funds_estimate: float | None = None
    currency: str | None = None


class YouTubeConnectionDetails(BaseModel):
    channel_id: str | None = None
    upload_scope_present: bool = False
    readonly_scope_present: bool = False
    manage_scope_present: bool = False
    startup_owned: bool = False
    branding_ready: bool = False


class ChannelConnectionRecord(Base):
    __tablename__ = "channel_connections"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("products.id"), nullable=True, index=True)
    channel_type: Mapped[str] = mapped_column(String(50), index=True)
    status: Mapped[str] = mapped_column(String(50), default="not_connected", index=True)
    execution_mode: Mapped[str] = mapped_column(String(20), default="api")
    account_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_account_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    scopes_granted: Mapped[list] = mapped_column(JSON, default=list)
    warnings: Mapped[list] = mapped_column(JSON, default=list)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    encrypted_credentials: Mapped[str | None] = mapped_column(Text, nullable=True)
    startup_owned: Mapped[bool] = mapped_column(Boolean, default=True)
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
