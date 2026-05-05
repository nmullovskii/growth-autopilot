from .base_proxy import ToolProxy


class MetaAdsToolProxy(ToolProxy):
    """Policy-aware Meta Ads tool proxy."""

    CHANNEL = "meta_ads"

    async def create_campaign(
        self,
        name: str,
        objective: str,
        budget: float,
        countries: list[str],
    ) -> dict:
        self._enforce_policy("create_campaign", {"name": name, "objective": objective})
        if budget <= 0:
            raise ValueError("Campaign budget must be positive")
        result = {
            "campaign_id": f"camp_{hash(name) % 100000}",
            "name": name,
            "objective": objective,
            "budget": budget,
            "countries": countries,
            "status": "active",
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.05)
        self._log_action("create_campaign", {"name": name, "budget": budget, "countries": countries}, result)
        return result

    async def create_adset(
        self,
        campaign_id: str,
        age_min: int,
        age_max: int,
        placements: list[str],
    ) -> dict:
        self._enforce_policy("create_adset", {"campaign_id": campaign_id})
        result = {
            "adset_id": f"adset_{hash(campaign_id) % 100000}",
            "campaign_id": campaign_id,
            "age_min": age_min,
            "age_max": age_max,
            "placements": placements,
            "status": "active",
        }
        self._log_action("create_adset", {"campaign_id": campaign_id, "age_min": age_min, "age_max": age_max}, result)
        return result

    async def create_ad_creative(
        self,
        adset_id: str,
        headline: str,
        body: str,
        image_url: str | None = None,
    ) -> dict:
        self._enforce_policy("create_ad_creative", {"adset_id": adset_id, "headline": headline, "body": body})
        result = {
            "creative_id": f"creative_{hash(headline) % 100000}",
            "adset_id": adset_id,
            "headline": headline,
            "body": body,
            "image_url": image_url,
            "status": "approved",
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.02)
        self._log_action("create_ad_creative", {"adset_id": adset_id, "headline": headline}, result)
        return result

    async def get_insights(self, campaign_id: str, date_range: dict) -> dict:
        self._enforce_policy("get_insights", {"campaign_id": campaign_id})
        insights = {
            "campaign_id": campaign_id,
            "date_range": date_range,
            "impressions": 12500,
            "clicks": 340,
            "spend": 85.50,
            "conversions": 28,
            "cpc": 0.25,
            "cpa": 3.05,
        }
        self._log_action("get_insights", {"campaign_id": campaign_id, "date_range": date_range}, insights)
        return insights

    async def update_campaign_budget(self, campaign_id: str, daily_budget: float) -> dict:
        self._enforce_policy("update_campaign_budget", {"campaign_id": campaign_id})
        result = {"campaign_id": campaign_id, "daily_budget": daily_budget, "status": "updated"}
        self._log_action("update_campaign_budget", {"campaign_id": campaign_id, "daily_budget": daily_budget}, result)
        return result

    async def pause_campaign(self, campaign_id: str) -> dict:
        self._enforce_policy("pause_campaign", {"campaign_id": campaign_id})
        result = {"campaign_id": campaign_id, "status": "PAUSED"}
        self._log_action("pause_campaign", {"campaign_id": campaign_id}, result)
        return result
