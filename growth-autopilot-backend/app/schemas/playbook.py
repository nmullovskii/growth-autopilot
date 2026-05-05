import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    playbook_id: uuid.UUID
    position: int
    type: str
    input_schema: dict
    output_schema: dict
    metric: str


class PlaybookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    target_segment: str
    default_goal: str
    default_budget_min: float
    default_budget_max: float
    enabled: bool
    slots: list[SlotResponse] = []


class PlaybookRunCreate(BaseModel):
    playbook_id: uuid.UUID
    product_id: uuid.UUID
    budget_total: float
    goals: dict = Field(default_factory=dict)
    budget_per_agent: dict[str, float] = Field(default_factory=dict)


class BudgetUpdate(BaseModel):
    budget_per_agent: dict[str, float]
    budget_total: float | None = None


class PreviewContent(BaseModel):
    approved_content: dict


class PlaybookRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    playbook_id: uuid.UUID
    tenant_id: uuid.UUID
    product_id: uuid.UUID
    status: str
    goals: dict
    budget_total: float
    budget_per_agent: dict
    spent_per_agent: dict
    agent_assignments: dict
    approved_content: dict
    run_metadata: dict = Field(default_factory=dict)
    started_at: datetime
    updated_at: datetime


class ProductProfileResponse(BaseModel):
    product_type: str
    is_b2b: bool
    audience: str
    audience_type: str
    primary_goal_next_30_days: str
    stage: str
    budget_range: str
    cta_type: str
    primary_geo: list[str]
    primary_language: str
    monetization: str


class RecommendedChannelResponse(BaseModel):
    channel: str
    role: str
    objective: str
    success_metric: str
    explanation: str


class RecommendedSlotResponse(BaseModel):
    slot_type: str
    channel: str
    agent_id: str
    objective: str
    conversion_event: str | None = None
    conversion_action: str | None = None


class PlaybookCandidateResponse(BaseModel):
    playbook: PlaybookResponse
    score: float
    eligible: bool
    channels: list[str]
    fit_reason: str
    blocking_issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class GrowthObjectiveOptionResponse(BaseModel):
    id: str
    label: str
    description: str


class ProductReasoningResponse(BaseModel):
    landing_page_assessment: str
    landing_evidence: dict = Field(default_factory=dict)
    maturity: str
    usp: str
    positioning: str
    target_audiences: list[str] = Field(default_factory=list)
    primary_objective: str
    objective_options: list[GrowthObjectiveOptionResponse] = Field(default_factory=list)
    budget_assessment: str
    creative_readiness: str
    channel_rationale: str
    recommended_channels: list[dict] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class TargetingRecommendationResponse(BaseModel):
    countries: list[str]
    language: str
    audience_scope: str
    meta_targeting: str
    google_keywords: list[str] = Field(default_factory=list)
    explanation: str


class ChannelTargetingPlanResponse(BaseModel):
    channel: str
    objective: str
    audiences: list[str] = Field(default_factory=list)
    geo: list[str] = Field(default_factory=list)
    language: str
    bidding_strategy: str
    keyword_themes: list[str] = Field(default_factory=list)
    creative_angles: list[str] = Field(default_factory=list)
    explanation: str


class OnboardingStepResponse(BaseModel):
    id: str
    title: str
    description: str
    status: str = "recommended"
    channels: list[str] = Field(default_factory=list)


class ChannelCampaignSetupResponse(BaseModel):
    channel: str
    step_title: str
    objective: str
    explanation: str
    prefill: dict = Field(default_factory=dict)
    required_inputs: list[str] = Field(default_factory=list)
    optional_inputs: list[str] = Field(default_factory=list)
    pending_user_inputs: list[str] = Field(default_factory=list)
    pending_creative_inputs: list[str] = Field(default_factory=list)


class ChannelCreativeVariantResponse(BaseModel):
    variant_id: str
    format: str
    archetype: str
    stage: str
    hook_type: str
    hook_line: str
    hook_visual: str | None = None
    main_idea: str
    copy_blocks: dict = Field(default_factory=dict)
    production_notes: list[str] = Field(default_factory=list)
    why_this_should_work: str
    remix_of: str | None = None


class ChannelCreativePlanResponse(BaseModel):
    channel: str
    objective: str
    explanation: str
    asset_generation_recommendation: str = "text_only"
    recommended_model: str | None = None
    asset_brief: str | None = None
    creative_principles: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    variants: list[ChannelCreativeVariantResponse] = Field(default_factory=list)


class PlaybookRecommendationResponse(BaseModel):
    product_id: uuid.UUID
    profile: ProductProfileResponse
    reasoning: ProductReasoningResponse
    recommended_playbook: PlaybookCandidateResponse
    alternates: list[PlaybookCandidateResponse] = Field(default_factory=list)
    channels: list[RecommendedChannelResponse] = Field(default_factory=list)
    slots: list[RecommendedSlotResponse] = Field(default_factory=list)
    initial_budget_split: dict[str, float] = Field(default_factory=dict)
    targeting: TargetingRecommendationResponse
    channel_targeting: list[ChannelTargetingPlanResponse] = Field(default_factory=list)
    onboarding_steps: list[OnboardingStepResponse] = Field(default_factory=list)
    campaign_setup: list[ChannelCampaignSetupResponse] = Field(default_factory=list)
    creative_plan: list[ChannelCreativePlanResponse] = Field(default_factory=list)
    summary: str
    confirmation_prompt: str
    explanations: dict = Field(default_factory=dict)
    launch_ready: bool


class ReasoningCopilotRequest(BaseModel):
    target_id: str
    scope: str
    current_value: str
    prompt: str


class ReasoningCopilotResponse(BaseModel):
    mode: str
    message: str
    recommendation: PlaybookRecommendationResponse | None = None


class CreativePlanGenerateRequest(BaseModel):
    selected_channels: list[str] = Field(default_factory=list)
    prompt: str = ""


class CreativePlanGenerateResponse(BaseModel):
    product_id: uuid.UUID
    creative_plan: list[ChannelCreativePlanResponse] = Field(default_factory=list)
    mode: str
    model: str | None = None
