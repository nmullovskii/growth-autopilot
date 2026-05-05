from abc import ABC
from typing import Callable
from ..policies.bundle import PolicyBundle


class PolicyViolationError(Exception):
    def __init__(self, violations: list[str]):
        self.violations = violations
        super().__init__(f"Policy violations: {violations}")


class ToolProxy(ABC):
    def __init__(
        self,
        tenant_id: str,
        policies: list[PolicyBundle],
        billing_callback: Callable[[str, str, str, float], None],
        action_log_callback: Callable[[dict], None] | None = None,
    ):
        self.tenant_id = tenant_id
        self.policies = policies
        self.billing_callback = billing_callback
        self.action_log_callback = action_log_callback

    def _check_policy(self, action: str, params: dict) -> tuple[bool, list[str]]:
        all_violations: list[str] = []
        for policy in self.policies:
            violations = policy.get_violations(action, params)
            all_violations.extend(violations)
        return len(all_violations) == 0, all_violations

    def _enforce_policy(self, action: str, params: dict) -> None:
        ok, violations = self._check_policy(action, params)
        if not ok:
            if self.action_log_callback:
                self.action_log_callback({
                    "action": action,
                    "params": params,
                    "policy_decision": "blocked",
                    "policy_violations": violations,
                    "status": "blocked",
                })
            raise PolicyViolationError(violations)

    def _emit_billing(self, channel: str, cost_type: str, amount: float) -> None:
        self.billing_callback(self.tenant_id, channel, cost_type, amount)

    def _log_action(self, action: str, params: dict, result: dict, status: str = "success") -> None:
        if self.action_log_callback:
            self.action_log_callback({
                "action": action,
                "params": params,
                "result": result,
                "policy_decision": "allowed",
                "policy_violations": [],
                "status": status,
            })
