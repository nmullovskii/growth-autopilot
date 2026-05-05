from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentRuntimeContext:
    tenant_id: str
    product_id: str
    playbook_run_id: str
    agent_id: str
    slot_type: str
    state_snapshot: dict
    inputs: dict
    runtime_config: dict
    tools: dict[str, Any]
    policies: list[Any]
    logger: Any
    tracer: Any
    metrics: Any
