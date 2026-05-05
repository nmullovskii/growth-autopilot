import uuid
from pydantic import BaseModel, ConfigDict


class AgentDailyMetrics(BaseModel):
    date: str
    impressions: int
    installs: int
    spend: float
    cac: float
    roas: float


class AgentSegmentMetrics(BaseModel):
    segment: str
    spend: float
    installs: int
    cpa: float
    roas: float
    reach_efficiency: float
    click_efficiency: float


class CompositeScoreBreakdown(BaseModel):
    total: float
    cac_component: float
    roas_component: float
    error_rate_component: float
    approval_override_component: float
    policy_violations_component: float


class AgentPerformanceResponse(BaseModel):
    agent_id: uuid.UUID
    from_date: str
    to_date: str
    daily_metrics: list[AgentDailyMetrics]
    by_segment: list[AgentSegmentMetrics]
    composite_score: CompositeScoreBreakdown
    total_spend: float
    total_installs: int
    avg_cpa: float
    avg_roas: float


class PlaybookRunMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    playbook_run_id: uuid.UUID
    tenant_id: uuid.UUID
    total_spend: float
    total_installs: int
    cpa: float
    roas: float
