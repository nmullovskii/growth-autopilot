import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../agent-sdk"))

from growth_agent_sdk.policies.bundle import PolicyBundle

GOOGLE_ADS_POLICY = PolicyBundle(
    id="google_ads_policy",
    name="Google Ads Policy",
    channel="google_ads",
    allowed_actions=[
        "create_search_campaign",
        "create_ad_group",
        "add_keywords",
        "create_responsive_search_ad",
        "create_youtube_campaign",
        "update_campaign_budget",
        "pause_campaign",
        "get_campaign_metrics",
    ],
    forbidden_patterns=[
        # Google Ads prohibited content – superlatives and unsubstantiated claims
        r"#1 in the world",
        r"best in the world",
        r"guaranteed results",
        r"guaranteed income",
        r"make money fast",
        r"get rich",
        r"risk-free investment",
        # Counterfeit / dangerous goods signals
        r"replica",
        r"fake",
        # Clickbait / sensationalism
        r"you won't believe",
        r"shocking",
    ],
    max_frequency_per_period={
        "create_search_campaign": {"count": 20, "period": "24h"},
        "create_youtube_campaign": {"count": 10, "period": "24h"},
    },
    requires_disclosure=False,
)
