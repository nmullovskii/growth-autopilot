import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../agent-sdk"))

from growth_agent_sdk.policies.bundle import PolicyBundle

META_POLICY = PolicyBundle(
    id="meta_ads_policy",
    name="Meta Ads Policy",
    channel="meta_ads",
    allowed_actions=[
        "create_campaign", "create_adset", "create_ad_creative", "get_insights",
        "update_campaign_budget", "pause_campaign",
    ],
    forbidden_patterns=[
        r"guaranteed",
        r"risk-free",
        r"make money fast",
        r"100% free",
        r"no cost",
    ],
    max_frequency_per_period={
        "create_campaign": {"count": 10, "period": "24h"},
    },
    requires_disclosure=True,
)
