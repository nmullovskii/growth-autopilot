import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    type: str
    category: str
    platforms: list[str] = Field(default_factory=list)
    primary_goal: str
    product_url: str | None = None
    product_description: str | None = None
    onboarding_context: dict = Field(default_factory=dict)


class ProductUpdate(BaseModel):
    product_url: str | None = None
    product_description: str | None = None
    store_links: dict | None = None
    connected_channels: list[str] | None = None
    growth_goal: str | None = None
    monthly_budget: float | None = None
    onboarding_context: dict | None = None
    playbook_recommendation: dict | None = None


class GrowthPlanUpdate(BaseModel):
    growth_goal: str
    monthly_budget: float


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    type: str
    category: str
    platforms: list[str]
    primary_goal: str
    product_url: str | None
    product_description: str | None
    store_links: dict
    connected_channels: list[str]
    growth_goal: str | None
    monthly_budget: float
    onboarding_context: dict
    playbook_recommendation: dict
    created_at: datetime
