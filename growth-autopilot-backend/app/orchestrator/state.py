from pydantic import BaseModel, Field
from typing import Any


class Event(BaseModel):
    type: str   # impression | click | install | revenue
    agent_id: str
    channel: str
    value: float
    timestamp: str


class PlaybookState(BaseModel):
    tenant_id: str
    product_id: str
    playbook_id: str
    playbook_run_id: str
    goals: dict
    budget_total: float
    budget_allocated_per_agent: dict[str, float] = Field(default_factory=dict)
    budget_spent_per_agent: dict[str, float] = Field(default_factory=dict)
    events_log: list[Event] = Field(default_factory=list)
    agent_outputs: dict[str, Any] = Field(default_factory=dict)
    approvals: dict[str, bool] = Field(default_factory=dict)
    slot_results: dict[str, Any] = Field(default_factory=dict)
    run_metadata: dict = Field(default_factory=dict)
