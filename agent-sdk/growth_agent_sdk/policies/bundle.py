import re
from pydantic import BaseModel


class PolicyBundle(BaseModel):
    id: str
    name: str
    channel: str
    allowed_actions: list[str]
    forbidden_patterns: list[str]
    max_frequency_per_period: dict
    requires_disclosure: bool

    def validate_action(self, action: str, params: dict) -> bool:
        if action not in self.allowed_actions:
            return False
        for pattern in self.forbidden_patterns:
            for v in params.values():
                if isinstance(v, str) and re.search(pattern, v, re.IGNORECASE):
                    return False
        return True

    def get_violations(self, action: str, params: dict) -> list[str]:
        violations = []
        if action not in self.allowed_actions:
            violations.append(f"Action '{action}' not in allowed_actions for {self.name}")
            return violations
        for pattern in self.forbidden_patterns:
            for k, v in params.items():
                if isinstance(v, str) and re.search(pattern, v, re.IGNORECASE):
                    violations.append(
                        f"Forbidden pattern '{pattern}' matched in param '{k}' for {self.name}"
                    )
        return violations
