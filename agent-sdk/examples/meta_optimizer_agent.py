"""
Example: Meta Ads Optimizer agent for EU mobile app installs.
Compatible with slot type: tofu_paid
"""
from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput


class MetaAdsOptimizerAgent(BaseAgent):
    spec = AgentSpec(
        id="meta-ads-optimizer-eu-mobile-v1",
        version="1.0.0",
        author_id="system",
        name="Meta Ads Optimizer – EU Mobile",
        description="Creates and optimizes Meta Ads campaigns for EU mobile app installs with ROAS-based budget allocation.",
        role="channel_actor",
        compatible_slot_types=["tofu_paid"],
        channels=["meta_ads"],
        input_schema={
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "app_store_url": {"type": "string"},
                "target_countries": {"type": "array", "items": {"type": "string"}},
                "age_min": {"type": "integer", "default": 18},
                "age_max": {"type": "integer", "default": 45},
                "daily_budget": {"type": "number"},
                "headline": {"type": "string"},
                "ad_body": {"type": "string"},
            },
            "required": ["product_name", "target_countries", "daily_budget"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "adset_id": {"type": "string"},
                "creative_id": {"type": "string"},
                "estimated_daily_reach": {"type": "integer"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "optimization_goal": {"type": "string", "default": "APP_INSTALLS"},
                "placements": {"type": "array", "default": ["feed", "stories"]},
            },
        },
        tools_required=["meta_ads_api"],
        policies=["meta_ads_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        meta = context.tools.get("meta_ads_api")
        inputs = context.inputs
        config = context.runtime_config

        product_name = inputs.get("product_name", "App")
        countries = inputs.get("target_countries", ["DE", "FR", "NL"])
        daily_budget = inputs.get("daily_budget", 50.0)
        age_min = inputs.get("age_min", 18)
        age_max = inputs.get("age_max", 45)
        headline = inputs.get("headline", f"Try {product_name} Today")
        ad_body = inputs.get("ad_body", f"Join thousands of users already benefiting from {product_name}.")
        placements = config.get("placements", ["feed", "stories"])

        campaign = await meta.create_campaign(
            name=f"{product_name} – EU Install Campaign",
            objective="APP_INSTALLS",
            budget=daily_budget * 30,
            countries=countries,
        )

        adset = await meta.create_adset(
            campaign_id=campaign["campaign_id"],
            age_min=age_min,
            age_max=age_max,
            placements=placements,
        )

        creative = await meta.create_ad_creative(
            adset_id=adset["adset_id"],
            headline=headline,
            body=ad_body,
        )

        estimated_reach = int(daily_budget * 400)

        return AgentOutput(
            actions_requested=[
                {"tool": "meta_ads_api", "method": "create_campaign", "result": campaign},
                {"tool": "meta_ads_api", "method": "create_adset", "result": adset},
                {"tool": "meta_ads_api", "method": "create_ad_creative", "result": creative},
            ],
            metrics_reported={
                "campaign_id": campaign["campaign_id"],
                "daily_budget": daily_budget,
                "estimated_reach": estimated_reach,
                "countries": countries,
            },
            state_updates={
                "meta_campaign_id": campaign["campaign_id"],
                "meta_adset_id": adset["adset_id"],
                "meta_creative_id": creative["creative_id"],
            },
            messages=[f"Created Meta Ads campaign '{campaign['name']}' targeting {countries}"],
        )
