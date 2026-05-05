import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../agent-sdk"))

from growth_agent_sdk.policies.bundle import PolicyBundle

EMAIL_POLICY = PolicyBundle(
    id="email_policy",
    name="Email Marketing Policy",
    channel="email",
    allowed_actions=["send_campaign", "schedule_drip", "get_open_click_stats"],
    forbidden_patterns=[
        r"unsubscribe\s+to\s+stop",
        r"buy now",
        r"act immediately",
    ],
    max_frequency_per_period={
        "send_campaign": {"count": 2, "period": "24h"},
    },
    requires_disclosure=True,
)
