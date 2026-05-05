import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class MetaAssetOption(BaseModel):
    id: str
    name: str


class MetaConnectionOverview(BaseModel):
    officially_required_fields: list[str]
    optional_fields: list[str]
    removed_fields: list[str]
    required_scopes: list[str]
    notes: list[str]


class MetaAssetsResponse(BaseModel):
    ad_accounts: list[MetaAssetOption] = Field(default_factory=list)
    pages: list[MetaAssetOption] = Field(default_factory=list)


class MetaTargetingRequest(BaseModel):
    countries: list[str] = Field(min_length=1)
    age_min: int | None = Field(default=None, ge=13, le=65)
    age_max: int | None = Field(default=None, ge=13, le=65)
    genders: list[int] = Field(default_factory=list)
    interests: list[dict[str, Any]] = Field(default_factory=list)
    locales: list[int] = Field(default_factory=list)
    publisher_platforms: list[str] = Field(default_factory=lambda: ["facebook", "instagram"])
    facebook_positions: list[str] = Field(default_factory=list)
    instagram_positions: list[str] = Field(default_factory=list)


class MetaCreativeRequest(BaseModel):
    primary_text: str = Field(min_length=1, max_length=5000)
    headline: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)
    destination_url: HttpUrl
    call_to_action_type: str = "LEARN_MORE"
    image_hash: str | None = None
    image_url: HttpUrl | None = None


class MetaCampaignLaunchRequest(BaseModel):
    product_id: uuid.UUID | None = None
    campaign_name: str = Field(min_length=1, max_length=255)
    campaign_status: Literal["ACTIVE", "PAUSED"] = "ACTIVE"
    objective: str = "OUTCOME_TRAFFIC"
    special_ad_categories: list[str] = Field(default_factory=list)
    adset_name: str = Field(min_length=1, max_length=255)
    daily_budget: int = Field(ge=100)
    billing_event: str = "IMPRESSIONS"
    optimization_goal: str = "LINK_CLICKS"
    targeting: MetaTargetingRequest
    creative_name: str = Field(min_length=1, max_length=255)
    creative: MetaCreativeRequest
    ad_name: str = Field(min_length=1, max_length=255)
    promoted_object: dict[str, Any] | None = None


class MetaCampaignLaunchResponse(BaseModel):
    campaign_id: str
    adset_id: str
    creative_id: str
    ad_id: str
    effective_status: str
