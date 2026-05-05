"""
Meta Advantage+ Campaign Builder & Optimizer
Compatible slot type: tofu_paid

Full lifecycle:
  - Phase 1 (launch): creates an Advantage+ campaign, broad audience, uploads up to 10
    creatives so Meta's AI can test variations automatically.
  - Phase 2 (optimize): fetches 7-day insights, applies learning-phase guard, scales
    budget +20 % when CPA is 20 % below target, flags pause when CPA > 2× target.

Learning-phase guard: no budget changes until campaign has run ≥7 days AND accumulated
≥50 conversions (aligns with Meta's recommended patience before evaluation).
"""
from __future__ import annotations

from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput

_LEARNING_MIN_DAYS = 7
_LEARNING_MIN_CONVERSIONS = 50
_SCALE_FACTOR = 1.20           # +20 % budget when CPA is good
_SCALE_CPA_THRESHOLD = 0.80    # CPA must be ≤ 80 % of target to scale
_SCALE_MIN_CONVERSIONS = 20    # need at least 20 conversions before scaling
_PAUSE_CPA_MULTIPLIER = 2.0    # pause flag when CPA ≥ 2× target
_MIN_SPEND_FOR_PAUSE = 50.0    # don't pause before €50 spend
_MAX_CREATIVES = 10


class MetaAdvantagePlusAgent(BaseAgent):
    spec = AgentSpec(
        id="meta-advantage-plus-eu-mobile-v1",
        version="1.0.0",
        author_id="system",
        name="Meta Advantage+ Campaign Builder & Optimizer – EU Mobile",
        description=(
            "Creates a Meta Advantage+ campaign for EU mobile app installs using broad "
            "audience and multi-creative AI testing. Applies learning-phase-aware budget "
            "scaling and emits pause signals when CPA exceeds 2× target."
        ),
        role="channel_actor",
        compatible_slot_types=["tofu_paid"],
        channels=["meta_ads"],
        input_schema={
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "app_store_url": {"type": "string"},
                "target_countries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["DE", "FR", "NL"],
                },
                "age_min": {"type": "integer", "default": 18},
                "age_max": {"type": "integer", "default": 45},
                "daily_budget": {"type": "number"},
                "target_cpa": {"type": "number", "description": "Target CPA in EUR"},
                "creatives": {
                    "type": "array",
                    "description": "Up to 10 creative variants for AI testing",
                    "items": {
                        "type": "object",
                        "properties": {
                            "headline": {"type": "string"},
                            "body": {"type": "string"},
                            "image_url": {"type": "string"},
                        },
                    },
                    "maxItems": 10,
                },
                "pixel_configured": {"type": "boolean", "default": False},
                "capi_configured": {"type": "boolean", "default": False},
            },
            "required": ["product_name", "target_countries", "daily_budget"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "adset_id": {"type": "string"},
                "creative_ids": {"type": "array", "items": {"type": "string"}},
                "optimization_action": {
                    "type": "string",
                    "enum": ["launch", "hold", "scale_up", "pause_recommended"],
                },
                "signal_quality_warning": {"type": "string"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "optimization_goal": {
                    "type": "string",
                    "enum": ["APP_INSTALLS", "OFFSITE_CONVERSIONS"],
                    "default": "APP_INSTALLS",
                },
                "advantage_creative_enhancements": {"type": "boolean", "default": True},
                "placements": {
                    "type": "string",
                    "enum": ["ADVANTAGE_PLUS", "MANUAL"],
                    "default": "ADVANTAGE_PLUS",
                },
            },
        },
        tools_required=["meta_ads_api"],
        policies=["meta_ads_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        meta = context.tools["meta_ads_api"]
        inputs = context.inputs
        config = context.runtime_config
        state = context.state_snapshot

        product_name = inputs["product_name"]
        countries = inputs.get("target_countries", ["DE", "FR", "NL"])
        daily_budget = float(inputs["daily_budget"])
        target_cpa: float | None = inputs.get("target_cpa")
        creatives: list[dict] = inputs.get("creatives") or []
        pixel_ok: bool = inputs.get("pixel_configured", False)
        capi_ok: bool = inputs.get("capi_configured", False)
        age_min: int = inputs.get("age_min", 18)
        age_max: int = inputs.get("age_max", 45)
        opt_goal: str = config.get("optimization_goal", "APP_INSTALLS")

        actions: list[dict] = []
        state_updates: dict = {}
        messages: list[str] = []

        # Signal quality warning – fire regardless of phase
        signal_warning = ""
        if not pixel_ok and not capi_ok:
            signal_warning = (
                "Neither Meta Pixel nor Conversions API is configured. "
                "Campaign will run but optimisation quality will be significantly reduced. "
                "Install at least CAPI before scaling budget beyond €50/day."
            )
            messages.append(f"SIGNAL WARNING: {signal_warning}")

        existing_campaign_id: str | None = state.get("meta_campaign_id")

        # ── Phase 1: Launch ──────────────────────────────────────────────────
        if not existing_campaign_id:
            campaign = await meta.create_campaign(
                name=f"{product_name} – EU Advantage+ {opt_goal}",
                objective=opt_goal,
                budget=daily_budget,
                countries=countries,
            )
            actions.append({"tool": "meta_ads_api", "method": "create_campaign", "result": campaign})
            state_updates["meta_campaign_id"] = campaign["campaign_id"]
            state_updates["meta_campaign_days_running"] = 0
            messages.append(f"Created Advantage+ campaign '{campaign['name']}' targeting {countries}")

            adset = await meta.create_adset(
                campaign_id=campaign["campaign_id"],
                age_min=age_min,
                age_max=age_max,
                placements=["advantage_plus"],
            )
            actions.append({"tool": "meta_ads_api", "method": "create_adset", "result": adset})
            state_updates["meta_adset_id"] = adset["adset_id"]

            # Upload creative variants; fall back to a single default if none supplied
            creative_batch = (
                creatives[:_MAX_CREATIVES]
                if creatives
                else [{"headline": f"Try {product_name}", "body": f"Join EU learners on {product_name}."}]
            )
            creative_ids: list[str] = []
            for c in creative_batch:
                creative = await meta.create_ad_creative(
                    adset_id=adset["adset_id"],
                    headline=c.get("headline", f"Try {product_name}"),
                    body=c.get("body", ""),
                    image_url=c.get("image_url"),
                )
                creative_ids.append(creative["creative_id"])
                actions.append({"tool": "meta_ads_api", "method": "create_ad_creative", "result": creative})

            state_updates["meta_creative_ids"] = creative_ids
            messages.append(
                f"Uploaded {len(creative_ids)} creative variant(s) for Meta AI-driven testing"
            )

            return AgentOutput(
                actions_requested=actions,
                metrics_reported={
                    "campaign_id": campaign["campaign_id"],
                    "daily_budget": daily_budget,
                    "creatives_uploaded": len(creative_ids),
                    "countries": countries,
                    "optimization_action": "launch",
                },
                state_updates=state_updates,
                messages=messages,
            )

        # ── Phase 2: Optimization ────────────────────────────────────────────
        days_running: int = state.get("meta_campaign_days_running", 0)

        insights = await meta.get_insights(existing_campaign_id, {"preset": "last_7d"})
        actions.append({"tool": "meta_ads_api", "method": "get_insights", "result": insights})

        conversions: int = insights.get("conversions", 0)
        spend: float = float(insights.get("spend", 0.0))
        cpa_actual: float = float(insights.get("cpa") or (spend / max(conversions, 1)))

        optimization_action = "hold"

        if days_running < _LEARNING_MIN_DAYS or conversions < _LEARNING_MIN_CONVERSIONS:
            messages.append(
                f"Learning phase active ({days_running}d / {conversions} conversions). "
                f"Budget held at €{daily_budget:.2f}/day."
            )
        elif target_cpa is not None:
            if cpa_actual < target_cpa * _SCALE_CPA_THRESHOLD and conversions >= _SCALE_MIN_CONVERSIONS:
                new_budget = round(daily_budget * _SCALE_FACTOR, 2)
                await meta.update_campaign_budget(existing_campaign_id, new_budget)
                actions.append({
                    "tool": "meta_ads_api",
                    "method": "update_campaign_budget",
                    "result": {"campaign_id": existing_campaign_id, "new_daily_budget": new_budget},
                })
                optimization_action = "scale_up"
                state_updates["meta_daily_budget"] = new_budget
                messages.append(
                    f"CPA €{cpa_actual:.2f} is ≤80 % of target €{target_cpa:.2f}. "
                    f"Scaled daily budget {daily_budget} → {new_budget}."
                )

            elif cpa_actual > target_cpa * _PAUSE_CPA_MULTIPLIER and spend > _MIN_SPEND_FOR_PAUSE:
                optimization_action = "pause_recommended"
                state_updates["meta_pause_flag"] = True
                messages.append(
                    f"CPA €{cpa_actual:.2f} exceeds 2× target €{target_cpa:.2f} "
                    f"with €{spend:.2f} spend. Pause recommended."
                )
        else:
            messages.append(
                f"No target CPA set. Monitoring only. Current CPA: €{cpa_actual:.2f}"
            )

        return AgentOutput(
            actions_requested=actions,
            metrics_reported={
                "campaign_id": existing_campaign_id,
                "spend_7d": spend,
                "conversions_7d": conversions,
                "cpa_7d": cpa_actual,
                "optimization_action": optimization_action,
                "signal_quality_warning": signal_warning,
            },
            state_updates=state_updates,
            messages=messages,
        )
