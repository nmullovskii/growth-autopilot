"""
Google Search Campaign Architecture Agent
Compatible slot type: search_paid

2026 best-practice structure:
  - 2 campaigns: Exact Match + Phrase Match (separate budgets via budget_split)
  - Up to 3 tightly-themed ad groups per campaign, each with 8 intent-filtered keywords
  - Responsive Search Ads: ≥3 headlines, ≥2 descriptions per ad group
  - Bidding: MaxConversions + tCPA when conversion data exists, MaxClicks otherwise
  - Phase 2 (optimization): learning-phase guard, +20 % budget when CPA ≤ 80 % target,
    pause flag when CPA ≥ 2× target

Keyword filtering: removes informational queries (how to, what is, guide, tutorial, …)
so budget flows only to transactional intent.
"""
from __future__ import annotations

import re

from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput

_INFORMATIONAL = re.compile(
    r"\b(what is|what are|how to|how do|guide|tutorial|meaning of|definition|history of|"
    r"examples of|vs\b|versus|review of|wiki)\b",
    re.IGNORECASE,
)
_TRANSACTIONAL_PREFIXES = [
    "buy", "download", "install", "get", "try", "sign up", "start",
    "free trial", "best", "top", "app", "software", "tool",
]
_LEARNING_MIN_CONVERSIONS = 30
_LEARNING_MIN_DAYS = 7
_SCALE_CPA_THRESHOLD = 0.80
_SCALE_FACTOR = 1.20
_PAUSE_CPA_MULTIPLIER = 2.0
_MIN_CONVERSIONS_FOR_DECISION = 20
_MAX_AD_GROUPS = 3
_KEYWORDS_PER_AG = 8


def _generate_keywords(product_name: str, seed: list[str]) -> list[str]:
    """Expand seed keywords with transactional prefix variants."""
    base = seed if seed else [product_name.lower()]
    result = list(base)
    for term in base[:5]:
        for prefix in _TRANSACTIONAL_PREFIXES[:6]:
            result.append(f"{prefix} {term}")
    # deduplicate while preserving order
    seen: set[str] = set()
    out: list[str] = []
    for kw in result:
        if kw not in seen:
            seen.add(kw)
            out.append(kw)
    return out[:50]


def _filter_transactional(keywords: list[str]) -> list[str]:
    filtered = [kw for kw in keywords if not _INFORMATIONAL.search(kw)]
    return filtered if filtered else keywords  # fallback: keep all


class GoogleSearchCampaignAgent(BaseAgent):
    spec = AgentSpec(
        id="google-search-eu-mobile-v1",
        version="1.0.0",
        author_id="system",
        name="Google Search Campaign Architecture – EU Mobile",
        description=(
            "Builds an exact-match + phrase-match Search campaign structure with intent-filtered "
            "keywords and Responsive Search Ads. Uses tCPA bidding when conversion data is "
            "available; falls back to Maximize Clicks for data collection."
        ),
        role="channel_actor",
        compatible_slot_types=["search_paid"],
        channels=["google_ads"],
        input_schema={
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "landing_page_url": {"type": "string"},
                "target_countries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["DE", "FR", "NL"],
                },
                "daily_budget": {"type": "number"},
                "seed_keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": [],
                    "description": "Optional seed terms; agent generates expansions automatically",
                },
                "headlines": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 3,
                    "maxItems": 15,
                },
                "descriptions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 2,
                    "maxItems": 4,
                },
                "target_cpa": {"type": "number", "description": "Target CPA in EUR"},
                "has_conversion_data": {
                    "type": "boolean",
                    "default": False,
                    "description": "True when ≥30 conversions are already tracked",
                },
            },
            "required": ["product_name", "landing_page_url", "daily_budget"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "exact_campaign_id": {"type": "string"},
                "phrase_campaign_id": {"type": "string"},
                "ad_group_ids": {"type": "array", "items": {"type": "string"}},
                "keywords_added": {"type": "integer"},
                "ads_created": {"type": "integer"},
                "bidding_strategy": {"type": "string"},
                "optimization_action": {"type": "string"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "budget_split": {
                    "type": "number",
                    "default": 0.6,
                    "description": "Fraction of daily budget allocated to exact match",
                },
                "max_ad_groups": {"type": "integer", "default": 3},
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
        landing_url: str = inputs["landing_page_url"]
        countries: list[str] = inputs.get("target_countries", ["DE", "FR", "NL"])
        daily_budget: float = float(inputs["daily_budget"])
        seed_kws: list[str] = inputs.get("seed_keywords", [])
        headlines: list[str] = inputs.get("headlines") or [
            f"{product_name} – Try Free",
            f"Best {product_name} App",
            f"Download {product_name} Today",
            f"{product_name} – EU Edition",
            f"Start {product_name} Free Trial",
            f"Award-winning {product_name}",
        ]
        descriptions: list[str] = inputs.get("descriptions") or [
            f"Join thousands of EU users on {product_name}. Start your free trial today.",
            f"Available in DE, FR, NL and across Europe. No credit card required.",
        ]
        target_cpa: float | None = inputs.get("target_cpa")
        has_conv: bool = inputs.get("has_conversion_data", False)
        budget_split: float = float(config.get("budget_split", 0.6))
        max_ag: int = int(config.get("max_ad_groups", _MAX_AD_GROUPS))

        # ── Phase 2: optimise existing campaigns ────────────────────────────
        if state.get("google_exact_campaign_id") and state.get("google_phrase_campaign_id"):
            return await self._optimization_pass(gads, state, target_cpa, daily_budget)

        # ── Phase 1: Launch ──────────────────────────────────────────────────
        actions: list[dict] = []
        state_updates: dict = {}
        messages: list[str] = []

        all_kws = _filter_transactional(_generate_keywords(product_name, seed_kws))

        bidding = "MAXIMIZE_CONVERSIONS" if has_conv else "MAXIMIZE_CLICKS"
        target_cpa_micros: int | None = int(target_cpa * 1_000_000) if (target_cpa and has_conv) else None

        budget_exact_micros = int(daily_budget * budget_split * 1_000_000)
        budget_phrase_micros = int(daily_budget * (1.0 - budget_split) * 1_000_000)

        exact_camp = await gads.create_search_campaign(
            name=f"{product_name} – Exact Match",
            daily_budget_micros=budget_exact_micros,
            countries=countries,
            bidding_strategy=bidding,
            target_cpa_micros=target_cpa_micros,
        )
        actions.append({"tool": "google_ads_api", "method": "create_search_campaign", "result": exact_camp})
        state_updates["google_exact_campaign_id"] = exact_camp["campaign_id"]
        messages.append(f"Created exact match campaign '{exact_camp['name']}'")

        phrase_camp = await gads.create_search_campaign(
            name=f"{product_name} – Phrase Match",
            daily_budget_micros=budget_phrase_micros,
            countries=countries,
            bidding_strategy=bidding,
            target_cpa_micros=target_cpa_micros,
        )
        actions.append({"tool": "google_ads_api", "method": "create_search_campaign", "result": phrase_camp})
        state_updates["google_phrase_campaign_id"] = phrase_camp["campaign_id"]
        messages.append(f"Created phrase match campaign '{phrase_camp['name']}'")

        # Chunk keywords into themed groups (up to max_ag groups × 2 campaigns)
        kw_chunks = [
            all_kws[i : i + _KEYWORDS_PER_AG]
            for i in range(0, min(len(all_kws), max_ag * _KEYWORDS_PER_AG), _KEYWORDS_PER_AG)
        ][:max_ag]

        ad_group_ids: list[str] = []
        total_kws = 0
        ads_created = 0

        for i, chunk in enumerate(kw_chunks):
            for camp, match_type in [
                (exact_camp, "EXACT"),
                (phrase_camp, "PHRASE"),
            ]:
                ag = await gads.create_ad_group(
                    campaign_id=camp["campaign_id"],
                    name=f"AG{i + 1} – {chunk[0][:25]}",
                )
                actions.append({"tool": "google_ads_api", "method": "create_ad_group", "result": ag})
                ad_group_ids.append(ag["ad_group_id"])

                kw_result = await gads.add_keywords(
                    ad_group_id=ag["ad_group_id"],
                    keywords=chunk,
                    match_type=match_type,
                )
                actions.append({"tool": "google_ads_api", "method": "add_keywords", "result": kw_result})
                total_kws += len(chunk)

                rsa = await gads.create_responsive_search_ad(
                    ad_group_id=ag["ad_group_id"],
                    headlines=headlines[:15],
                    descriptions=descriptions[:4],
                    final_url=landing_url,
                )
                actions.append({"tool": "google_ads_api", "method": "create_responsive_search_ad", "result": rsa})
                ads_created += 1

        state_updates["google_ad_group_ids"] = ad_group_ids
        state_updates["google_campaign_days_running"] = 0
        messages.append(
            f"Built {len(ad_group_ids)} ad groups across 2 campaigns | "
            f"{total_kws} keywords | {ads_created} RSAs | bidding={bidding}"
        )
        if not has_conv:
            messages.append(
                "Using Maximize Clicks to seed conversion data. "
                "Switch to Maximize Conversions + tCPA once ≥30 conversions are tracked."
            )

        return AgentOutput(
            actions_requested=actions,
            metrics_reported={
                "exact_campaign_id": exact_camp["campaign_id"],
                "phrase_campaign_id": phrase_camp["campaign_id"],
                "keywords_added": total_kws,
                "ad_groups_created": len(ad_group_ids),
                "ads_created": ads_created,
                "bidding_strategy": bidding,
                "optimization_action": "launch",
            },
            state_updates=state_updates,
            messages=messages,
        )

    async def _optimization_pass(
        self,
        gads,
        state: dict,
        target_cpa: float | None,
        daily_budget: float,
    ) -> AgentOutput:
        """Daily check for existing campaigns."""
        campaign_id: str = state["google_exact_campaign_id"]
        days_running: int = state.get("google_campaign_days_running", 0)

        metrics = await gads.get_campaign_metrics(campaign_id, {"preset": "last_7d"})

        conversions: int = metrics.get("conversions", 0)
        cost_micros: int = metrics.get("cost_micros", 0)
        raw_cpa_micros: int = metrics.get("cpa_micros") or (cost_micros // max(conversions, 1))
        cpa = raw_cpa_micros / 1_000_000

        actions = [{"tool": "google_ads_api", "method": "get_campaign_metrics", "result": metrics}]
        state_updates: dict = {}
        messages = [f"Optimization check: CPA=€{cpa:.2f} | conversions={conversions} (7d)"]
        optimization_action = "hold"

        if days_running < _LEARNING_MIN_DAYS or conversions < _LEARNING_MIN_CONVERSIONS:
            messages.append(
                f"Learning phase ({days_running}d / {conversions} conversions). Budget unchanged."
            )
        elif target_cpa and conversions >= _MIN_CONVERSIONS_FOR_DECISION:
            if cpa < target_cpa * _SCALE_CPA_THRESHOLD:
                new_budget_micros = int(daily_budget * _SCALE_FACTOR * 1_000_000)
                await gads.update_campaign_budget(campaign_id, new_budget_micros)
                actions.append({
                    "tool": "google_ads_api",
                    "method": "update_campaign_budget",
                    "result": {"campaign_id": campaign_id, "new_budget_micros": new_budget_micros},
                })
                optimization_action = "scale_up"
                state_updates["google_daily_budget"] = daily_budget * _SCALE_FACTOR
                messages.append(
                    f"CPA €{cpa:.2f} ≤ 80 % of target €{target_cpa:.2f}. Budget scaled +20 %."
                )
            elif cpa > target_cpa * _PAUSE_CPA_MULTIPLIER:
                optimization_action = "pause_recommended"
                state_updates["google_pause_flag"] = True
                messages.append(
                    f"CPA €{cpa:.2f} ≥ 2× target €{target_cpa:.2f}. Pause recommended."
                )

        return AgentOutput(
            actions_requested=actions,
            metrics_reported={
                "campaign_id": campaign_id,
                "cpa_7d": cpa,
                "conversions_7d": conversions,
                "optimization_action": optimization_action,
            },
            state_updates=state_updates,
            messages=messages,
        )
