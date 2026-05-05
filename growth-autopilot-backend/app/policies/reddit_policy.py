import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../agent-sdk"))

from growth_agent_sdk.policies.bundle import PolicyBundle

REDDIT_POLICY = PolicyBundle(
    id="reddit_policy",
    name="Reddit Platform Policy",
    channel="reddit",
    allowed_actions=["discover_subreddits", "create_post", "comment", "get_post_metrics"],
    forbidden_patterns=[
        r"buy now",
        r"click here to win",
        r"DM me",
        r"guaranteed returns",
        r"make money fast",
        r"100% guaranteed",
    ],
    max_frequency_per_period={
        "create_post": {"count": 5, "period": "24h"},
        "comment": {"count": 20, "period": "24h"},
    },
    requires_disclosure=True,
)
