from pydantic import BaseModel
from typing import Literal


class AgentSpec(BaseModel):
    id: str
    version: str
    author_id: str
    name: str
    description: str
    role: Literal["channel_actor", "optimizer", "evaluator"]
    compatible_slot_types: list[str]
    channels: list[str]
    input_schema: dict
    output_schema: dict
    runtime_config_schema: dict
    tools_required: list[str]
    policies: list[str]
