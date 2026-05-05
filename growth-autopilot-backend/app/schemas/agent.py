import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AgentCreate(BaseModel):
    name: str
    description: str
    role: str
    compatible_slot_types: list[str]
    channels: list[str]
    input_schema: dict = {}
    output_schema: dict = {}
    runtime_config_schema: dict = {}
    tools_required: list[str] = []
    policies: list[str] = []
    template_id: str | None = None


class AgentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class AgentConfigUpdate(BaseModel):
    runtime_config: dict


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: str
    author_id: uuid.UUID
    name: str
    description: str
    role: str
    compatible_slot_types: list[str]
    channels: list[str]
    input_schema: dict
    output_schema: dict
    runtime_config_schema: dict
    tools_required: list[str]
    policies: list[str]
    runtime_config: dict
    status: str
    review_notes: str | None
    composite_score: float
    created_at: datetime
    updated_at: datetime


class AgentSubmitResponse(BaseModel):
    agent_id: uuid.UUID
    status: str
    message: str


class SandboxRunRequest(BaseModel):
    mode: str = "sample"
    scenario_overrides: dict = {}


class SandboxRunResponse(BaseModel):
    run_id: str
    agent_id: uuid.UUID
    status: str
    pass_rate: float
    example_posts: list[dict] = []
    simulated_metrics: dict = {}
    policy_summary: dict = {}
    violations: list[dict] = []


class AgentTemplateResponse(BaseModel):
    id: str
    name: str
    description: str
    slot_type: str
    channels: list[str]
    primary_metric: str
    badge: str | None = None
