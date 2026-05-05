from .base_proxy import ToolProxy


class GoogleAdsToolProxy(ToolProxy):
    """Policy-aware Google Ads tool proxy.

    All budget values are in micros (1 EUR = 1_000_000 micros) to match the
    Google Ads API wire format.
    """

    CHANNEL = "google_ads"

    async def create_search_campaign(
        self,
        name: str,
        daily_budget_micros: int,
        countries: list[str],
        bidding_strategy: str = "MAXIMIZE_CONVERSIONS",
        target_cpa_micros: int | None = None,
    ) -> dict:
        self._enforce_policy("create_search_campaign", {"name": name})
        if daily_budget_micros <= 0:
            raise ValueError("daily_budget_micros must be positive")
        result = {
            "campaign_id": f"gsc_{abs(hash(name)) % 1_000_000}",
            "name": name,
            "type": "SEARCH",
            "status": "ENABLED",
            "daily_budget_micros": daily_budget_micros,
            "countries": countries,
            "bidding_strategy": bidding_strategy,
            "target_cpa_micros": target_cpa_micros,
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.05)
        self._log_action("create_search_campaign", {"name": name, "budget_micros": daily_budget_micros}, result)
        return result

    async def create_ad_group(
        self,
        campaign_id: str,
        name: str,
        cpc_bid_micros: int = 500_000,
    ) -> dict:
        self._enforce_policy("create_ad_group", {"campaign_id": campaign_id, "name": name})
        result = {
            "ad_group_id": f"gag_{abs(hash(campaign_id + name)) % 1_000_000}",
            "campaign_id": campaign_id,
            "name": name,
            "cpc_bid_micros": cpc_bid_micros,
            "status": "ENABLED",
        }
        self._log_action("create_ad_group", {"campaign_id": campaign_id, "name": name}, result)
        return result

    async def add_keywords(
        self,
        ad_group_id: str,
        keywords: list[str],
        match_type: str = "EXACT",
    ) -> dict:
        self._enforce_policy("add_keywords", {"ad_group_id": ad_group_id, "keywords": " ".join(keywords)})
        result = {
            "ad_group_id": ad_group_id,
            "keyword_ids": [f"kw_{abs(hash(kw)) % 1_000_000}" for kw in keywords],
            "keywords": keywords,
            "match_type": match_type,
            "count": len(keywords),
        }
        self._log_action("add_keywords", {"ad_group_id": ad_group_id, "count": len(keywords), "match_type": match_type}, result)
        return result

    async def create_responsive_search_ad(
        self,
        ad_group_id: str,
        headlines: list[str],
        descriptions: list[str],
        final_url: str,
    ) -> dict:
        if len(headlines) < 3:
            raise ValueError("RSA requires at least 3 headlines (Google Ads minimum)")
        if len(descriptions) < 2:
            raise ValueError("RSA requires at least 2 descriptions")
        self._enforce_policy(
            "create_responsive_search_ad",
            {"ad_group_id": ad_group_id, "headline_0": headlines[0]},
        )
        result = {
            "ad_id": f"gad_{abs(hash(ad_group_id + final_url)) % 1_000_000}",
            "ad_group_id": ad_group_id,
            "type": "RESPONSIVE_SEARCH_AD",
            "headlines": headlines[:15],
            "descriptions": descriptions[:4],
            "final_url": final_url,
            "status": "ENABLED",
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.02)
        self._log_action("create_responsive_search_ad", {"ad_group_id": ad_group_id, "final_url": final_url}, result)
        return result

    async def create_youtube_campaign(
        self,
        name: str,
        daily_budget_micros: int,
        countries: list[str],
        video_id: str,
        ad_format: str = "SKIPPABLE_IN_STREAM",
        target_cpv_micros: int = 50_000,
    ) -> dict:
        self._enforce_policy("create_youtube_campaign", {"name": name, "video_id": video_id})
        if daily_budget_micros <= 0:
            raise ValueError("daily_budget_micros must be positive")
        result = {
            "campaign_id": f"gyt_{abs(hash(name + video_id)) % 1_000_000}",
            "name": name,
            "type": "VIDEO",
            "ad_format": ad_format,
            "status": "ENABLED",
            "daily_budget_micros": daily_budget_micros,
            "countries": countries,
            "video_id": video_id,
            "target_cpv_micros": target_cpv_micros,
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.05)
        self._log_action("create_youtube_campaign", {"name": name, "video_id": video_id, "format": ad_format}, result)
        return result

    async def update_campaign_budget(
        self,
        campaign_id: str,
        daily_budget_micros: int,
    ) -> dict:
        self._enforce_policy("update_campaign_budget", {"campaign_id": campaign_id})
        result = {"campaign_id": campaign_id, "daily_budget_micros": daily_budget_micros, "status": "updated"}
        self._log_action("update_campaign_budget", {"campaign_id": campaign_id, "budget_micros": daily_budget_micros}, result)
        return result

    async def pause_campaign(self, campaign_id: str) -> dict:
        self._enforce_policy("pause_campaign", {"campaign_id": campaign_id})
        result = {"campaign_id": campaign_id, "status": "PAUSED"}
        self._log_action("pause_campaign", {"campaign_id": campaign_id}, result)
        return result

    async def get_campaign_metrics(
        self,
        campaign_id: str,
        date_range: dict,
    ) -> dict:
        self._enforce_policy("get_campaign_metrics", {"campaign_id": campaign_id})
        metrics = {
            "campaign_id": campaign_id,
            "date_range": date_range,
            "impressions": 8_500,
            "clicks": 290,
            "conversions": 22,
            "cost_micros": 45_000_000,
            "cpc_micros": 155_172,
            "cpa_micros": 2_045_454,
            "view_through_conversions": 5,
        }
        self._log_action("get_campaign_metrics", {"campaign_id": campaign_id, "date_range": date_range}, metrics)
        return metrics
