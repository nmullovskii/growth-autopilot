from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ExecutionDecision:
    mode: str
    reason: str
    blocked: bool = False
    required_approvals: list[str] = field(default_factory=list)


class ExecutionModeResolver:
    BROWSING_WHITELIST: set[str] = set()
    BROWSING_BLOCKLIST = {
        "meta_ads_manager",
        "google_ads_ui",
        "youtube_studio",
        "linkedin_messaging",
        "reddit_posting_unverified",
    }

    def resolve(
        self,
        *,
        action: str,
        channel_type: str | None = None,
        target_domain: str | None = None,
        customer_owned_tool: bool = False,
        low_risk: bool = False,
        api_supported: bool | None = None,
    ) -> ExecutionDecision:
        hardcoded_api_actions = {
            "meta_campaign_launch",
            "meta_budget_update",
            "google_search_campaign_launch",
            "google_youtube_ads_launch",
            "youtube_owned_channel_upload",
            "youtube_owned_channel_update",
        }
        hardcoded_human_actions = {
            "youtube_creator_outreach",
            "creator_negotiation",
            "paid_review_negotiation",
            "platform_messaging_without_api",
        }

        if action in hardcoded_api_actions or api_supported is True:
            return ExecutionDecision(mode="api", reason="Official API supports this action.")

        if action in hardcoded_human_actions:
            return ExecutionDecision(
                mode="human",
                reason="This workflow is policy-sensitive or relationship-driven.",
                blocked=True,
                required_approvals=["human_approval"],
            )

        if target_domain and target_domain in self.BROWSING_BLOCKLIST:
            return ExecutionDecision(
                mode="human",
                reason="Browsing fallback is explicitly disallowed for this surface.",
                blocked=True,
                required_approvals=["human_approval"],
            )

        if (
            customer_owned_tool
            and low_risk
            and target_domain
            and target_domain in self.BROWSING_WHITELIST
        ):
            return ExecutionDecision(
                mode="browsing",
                reason="No sufficient API exists and the domain is whitelisted for governed browsing.",
            )

        if channel_type == "youtube_channel" and action.startswith("creator_"):
            return ExecutionDecision(
                mode="human",
                reason="Creator workflows remain assisted-only in v1.",
                blocked=True,
                required_approvals=["human_approval"],
            )

        return ExecutionDecision(
            mode="human",
            reason="No approved API or browsing path is available for this action.",
            blocked=True,
            required_approvals=["human_approval"],
        )
