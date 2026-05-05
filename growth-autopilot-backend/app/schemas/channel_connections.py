import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ..models.channel_connections import ChannelType, ConnectionStatus, ExecutionMode


class OAuthStartRequest(BaseModel):
    product_id: uuid.UUID | None = None
    redirect_uri: str | None = None
    requested_scopes: list[str] = Field(default_factory=list)


class MetaOAuthCallbackRequest(BaseModel):
    product_id: uuid.UUID | None = None
    code: str | None = None
    state: str | None = None
    redirect_uri: str | None = None
    account_name: str | None = None
    ad_account_id: str | None = None
    page_id: str | None = None
    pixel_id: str | None = None
    instagram_actor_id: str | None = None


class GoogleOAuthCallbackRequest(BaseModel):
    product_id: uuid.UUID | None = None
    code: str | None = None
    state: str | None = None
    account_name: str | None = None
    customer_id: str | None = None
    login_customer_id: str | None = None
    billing_configured: bool = False
    conversion_actions_present: bool = False
    developer_token_present: bool = False
    billing_mode: str | None = None
    billing_issue_code: str | None = None
    billing_issue_message: str | None = None
    available_funds_estimate: float | None = None
    currency: str | None = None


class YouTubeOAuthCallbackRequest(BaseModel):
    product_id: uuid.UUID | None = None
    code: str | None = None
    state: str | None = None
    account_name: str | None = None
    channel_id: str | None = None
    startup_owned: bool = True
    branding_ready: bool = False
    requested_scopes: list[str] = Field(default_factory=list)


class ChannelConnectionValidateRequest(BaseModel):
    product_id: uuid.UUID | None = None
    goal: str | None = None


class ChannelConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    product_id: uuid.UUID | None
    channel_type: ChannelType
    status: ConnectionStatus
    execution_mode: ExecutionMode
    account_name: str | None
    external_account_id: str | None
    auth_provider: str | None
    scopes_granted: list[str]
    warnings: list[str]
    details: dict[str, Any]
    startup_owned: bool
    last_validated_at: datetime | None
    last_sync_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OAuthStartResponse(BaseModel):
    status: str
    channel_type: ChannelType
    execution_mode: ExecutionMode
    redirect_url: str
    state: str
    requested_scopes: list[str]


class ChannelReadinessRow(BaseModel):
    channel: ChannelType
    status: ConnectionStatus
    blocking_issues: list[str] = Field(default_factory=list)
    recommended_next_step: str
    supported_playbooks: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    account_name: str | None = None
    setup_health: str
    last_sync_at: datetime | None = None


class ChannelReadinessResponse(BaseModel):
    connections: list[ChannelConnectionResponse]
    readiness_matrix: list[ChannelReadinessRow]
    eligible_playbooks: list[dict[str, Any]]
