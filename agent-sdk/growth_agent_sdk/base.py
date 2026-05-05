from abc import ABC, abstractmethod
from pydantic import BaseModel
from .spec import AgentSpec
from .context import AgentRuntimeContext


class AgentOutput(BaseModel):
    actions_requested: list[dict]
    metrics_reported: dict
    state_updates: dict
    messages: list[str] = []


class BaseAgent(ABC):
    spec: AgentSpec

    @abstractmethod
    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        ...
