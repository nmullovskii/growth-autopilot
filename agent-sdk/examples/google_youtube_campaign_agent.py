"""
Google YouTube Ads Campaign Agent
Compatible slot type: video_paid

Creates skippable in-stream or in-feed video campaigns to capture demand and
retarget intent audiences. Complements the Search agent by covering top-of-funnel
discovery on YouTube.

Optimization loop:
  - Monitors cost-per-view and view-through conversions
  - Scales +20 % when CPV ≤ 80 % of target; recommends pause if CPV ≥ 2× target
"""
from __future__ import annotations

from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput

_SCALE_FACTOR = 1.20
_SCALE_CPV_THRESHOLD = 0.80
_PAUSE_CPV_MULTIPLIER = 2.0
_MIN_VIEWS_FOR_DECISION = 200
_LEARNING_MIN_DAYS = 7


class GoogleYouTubeCampaignAgent(BaseAgent):
    spec = AgentSpec(
        id="google-youtube-eu-mobile-v1",
        version="1.0.0",
        author_id="system",
        name="Google YouTube Ads Campaign Agent – EU Mobile",
        description=(
            "Launches a YouTube video campaign (skippable in-stream or in-feed) for EU "
            "mobile app discovery. Monitors cost-per-view and applies the same "
            "learning-phase-aware scaling rules as the Search agent."
        ),
        role="channel_actor",
        compatible_slot_types=["video_paid"],
        channels=["google_ads"],
        input_schema={
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "landing_page_url": {"type": "string"},
                "video_id": {
                    "type": "string",
                    "description": "YouTube video ID of the ad creative",
                },
                "target_countries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["DE", "FR", "NL"],
                },
                "daily_budget": {"type": "number"},
                "target_cpv": {
                    "type": "number",
                    "description": "Target cost-per-view in EUR (e.g. 0.05)",
                },
            },
            "required": ["product_name", "video_id", "daily_budget"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "ad_format": {"type": "string"},
                "optimization_action": {"type": "string"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "ad_format": {
                    "type": "string",
                    "enum": ["SKIPPABLE_IN_STREAM", "IN_FEED_VIDEO"],
                    "default": "SKIPPABLE_IN_STREAM",
                },
                "target_cpv_micros": {
                    "type": "integer",
                    "default": 50_000,
                    "description": "Target CPV in micros (default 50_000 = €0.05)",
                },
            },
        },
        tools_required=["google_ads_api"],
        policies=["google_ads_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        gads = context.tools["google_ads_api"]
        inputs = context.inputs
        config = context.runtime_config
        state = context.state_snapshot

        product_name: str = inputs["product_name"]
        video_id: str = inputs["video_id"]
        countries: list[str] = inputs.get("target_countries", ["DE", "FR", "NL"])
        daily_budget: float = float(inputs["daily_budget"])
        target_cpv: float | None = inputs.get("target_cpv")
        ad_format: str = config.get("ad_format", "SKIPPABLE_IN_STREAM")
        target_cpv_micros: int = int(config.get("target_cpv_micros", 50_000))

        # ── Phase 2: optimise existing campaign ─────────────────────────────
        if state.get("youtube_campaign_id"):
            return await self._optimization_pass(gads, state, target_cpv, daily_budget)

        # ── Phase 1: Launch ──────────────────────────────────────────────────
        campaign = await gads.create_youtube_campaign(
            name=f"{product_name} – EU YouTube {ad_format}",
            daily_budget_micros=int(daily_budget * 1_000_000),
            countries=countries,
            video_id=video_id,
            ad_format=ad_format,
            target_cpv_micros=target_cpv_micros,
        )

        return AgentOutput(
            actions_requested=[
                {"tool": "google_ads_api", "method": "create_youtube_campaign", "result": campaign}
            ],
            metrics_reported={
                "campaign_id": campaign["campaign_id"],
                "ad_format": ad_format,
                "daily_budget": daily_budget,
                "countries": countries,
                "optimization_action": "launch",
            },
            state_updates={
                "youtube_campaign_id": campaign["campaign_id"],
                "youtube_campaign_days_running": 0,
            },
            messages=[
                f"Launched YouTube {ad_format} campaign '{campaign['name']}' "
                f"targeting {countries} | budget €{daily_budget:.2f}/day"
            ],
        )

    async def _optimization_pass(
        self,
        gads,
        state: dict,
        target_cpv: float | None,
        daily_budget: float,
    ) -> AgentOutput:
        campaign_id: str = state["youtube_campaign_id"]
        days_running: int = state.get("youtube_campaign_days_running", 0)

        metrics = await gads.get_campaign_metrics(campaign_id, {"preset": "last_7d"})

        views: int = metrics.get("clicks", 0)  # Google API: clicks ≈ views for video
        cost_micros: int = metrics.get("cost_micros", 0)
        cpv_micros: int = cost_micros // max(views, 1)
        cpv = cpv_micros / 1_000_000

        actions = [{"tool": "google_ads_api", "method": "get_campaign_metrics", "result": metrics}]
        state_updates: dict = {}
        messages = [f"YouTube optimization check: CPV=€{cpv:.4f} | views={views} (7d)"]
        optimization_action = "hold"

        if days_running < _LEARNING_MIN_DAYS or views < _MIN_VIEWS_FOR_DECISION:
            messages.append(
                f"Learning phase ({days_running}d / {views} views). Budget unchanged."
            )
        elif target_cpv:
            if cpv < target_cpv * _SCALE_CPV_THRESHOLD and views >= _MIN_VIEWS_FOR_DECISION:
                new_budget_micros = int(daily_budget * _SCALE_FACTOR * 1_000_000)
                await gads.update_campaign_budget(campaign_id, new_budget_micros)
                actions.append({
                    "tool": "google_ads_api",
                    "method": "update_campaign_budget",
                    "result": {"campaign_id": campaign_id, "new_budget_micros": new_budget_micros},
                })
                optimization_action = "scale_up"
                state_updates["youtube_daily_budget"] = daily_budget * _SCALE_FACTOR
                messages.append(
                    f"CPV €{cpv:.4f} ≤ 80 % of target €{target_cpv:.4f}. Budget scaled +20 %."
                )
            elif cpv > target_cpv * _PAUSE_CPV_MULTIPLIER:
                optimization_action = "pause_recommended"
                state_updates["youtube_pause_flag"] = True
                messages.append(
                    f"CPV €{cpv:.4f} ≥ 2× target €{target_cpv:.4f}. Pause recommended."
                )

        return AgentOutput(
            actions_requested=actions,
            metrics_reported={
                "campaign_id": campaign_id,
                "cpv_7d": cpv,
                "views_7d": views,
                "optimization_action": optimization_action,
            },
            state_updates=state_updates,
            messages=messages,
        )
