from .reddit_policy import REDDIT_POLICY
from .meta_policy import META_POLICY
from .email_policy import EMAIL_POLICY
from .google_ads_policy import GOOGLE_ADS_POLICY

POLICY_REGISTRY = {
    "reddit_policy": REDDIT_POLICY,
    "meta_ads_policy": META_POLICY,
    "email_policy": EMAIL_POLICY,
    "google_ads_policy": GOOGLE_ADS_POLICY,
}


class PolicyEngine:
    def get_bundles_for_agent(self, policy_ids: list[str]):
        return [POLICY_REGISTRY[pid] for pid in policy_ids if pid in POLICY_REGISTRY]

    def validate_action(
        self, policy_ids: list[str], action: str, params: dict
    ) -> tuple[bool, list[str]]:
        violations: list[str] = []
        for bundle in self.get_bundles_for_agent(policy_ids):
            bundle_violations = bundle.get_violations(action, params)
            violations.extend(bundle_violations)
        return len(violations) == 0, violations
