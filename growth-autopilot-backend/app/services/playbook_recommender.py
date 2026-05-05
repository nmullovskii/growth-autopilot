from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from ..models.channel_connections import (
    ChannelConnectionRecord,
    GoogleAdsConnectionDetails,
    MetaConnectionDetails,
    YouTubeConnectionDetails,
)
from ..models.playbook import Playbook, Slot
from ..models.product import Product
from .playbook_eligibility import PlaybookEligibilityService
from .product_reasoning import ProductReasoningService


@dataclass(slots=True)
class CandidateEvaluation:
    playbook: Playbook
    score: float
    eligible: bool
    fit_reason: str
    blocking_issues: list[str]
    warnings: list[str]
    channels: list[str]


class PlaybookRecommenderService:
    def __init__(self, eligibility: PlaybookEligibilityService | None = None):
        self.eligibility = eligibility or PlaybookEligibilityService()
        self.reasoner = ProductReasoningService()

    async def recommend(
        self,
        product: Product,
        playbooks: list[Playbook],
        connections: list[ChannelConnectionRecord],
    ) -> dict[str, Any]:
        profile = self._build_product_profile(product)
        reasoning = await self.reasoner.analyze(product)
        reasoning_meta = reasoning.pop("_meta", {}) if isinstance(reasoning, dict) else {}
        evaluated = [
            self._evaluate_playbook(playbook, profile, reasoning, connections)
            for playbook in playbooks
            if playbook.enabled
        ]
        if not evaluated:
            raise ValueError("No enabled playbooks are available for recommendation")

        eligible = [candidate for candidate in evaluated if candidate.eligible]
        ranked_pool = eligible or evaluated
        ranked_pool.sort(key=lambda candidate: candidate.score, reverse=True)

        recommended = ranked_pool[0]
        alternates = [candidate for candidate in ranked_pool[1:] if candidate.playbook.id != recommended.playbook.id][:2]
        slot_plan = self._build_slot_plan(recommended.playbook, profile, reasoning, connections)
        targeting = self._build_targeting(profile, product, reasoning)
        channels = self._build_channel_plan(recommended.playbook, slot_plan, reasoning)
        onboarding_steps = self._build_onboarding_steps(channels)
        campaign_setup = self._build_campaign_setup(
            product,
            profile,
            reasoning,
            channels,
            slot_plan,
            connections,
        )
        creative_plan = self._build_creative_plan(product, profile, reasoning, channels)
        summary = self._build_summary(profile, reasoning, recommended, targeting)

        return {
            "product_id": product.id,
            "profile": profile,
            "reasoning": reasoning,
            "recommended_playbook": self._serialize_candidate(recommended),
            "alternates": [self._serialize_candidate(candidate) for candidate in alternates],
            "channels": channels,
            "slots": slot_plan["slots"],
            "initial_budget_split": slot_plan["budget_split"],
            "targeting": targeting,
            "channel_targeting": reasoning["channel_targeting"],
            "onboarding_steps": onboarding_steps,
            "campaign_setup": campaign_setup,
            "creative_plan": creative_plan,
            "summary": summary,
            "confirmation_prompt": (
                f"It looks like this is a {profile['product_type']} for {profile['audience']}, "
                f"with maturity {reasoning['maturity']}, and the primary objective is {reasoning['primary_objective']}. "
                "Does that sound right?"
            ),
            "explanations": {
                "why_this_plan": recommended.fit_reason,
                "channel_rationale": reasoning["channel_rationale"],
                "meta_objective": slot_plan["meta_explanation"],
                "google_objective": slot_plan["google_explanation"],
                "targeting": targeting["explanation"],
                "reasoning_mode": reasoning_meta.get("reasoning_mode", "fallback"),
                "reasoning_engine_version": reasoning_meta.get("engine_version", "unknown"),
            },
            "launch_ready": recommended.eligible,
        }

    async def sort_playbooks(
        self,
        product: Product,
        playbooks: list[Playbook],
        connections: list[ChannelConnectionRecord],
    ) -> list[Playbook]:
        profile = self._build_product_profile(product)
        reasoning = await self.reasoner.analyze(product)
        reasoning.pop("_meta", None)
        evaluated = [
            self._evaluate_playbook(playbook, profile, reasoning, connections)
            for playbook in playbooks
        ]
        eligible = [candidate for candidate in evaluated if candidate.eligible]
        eligible.sort(key=lambda candidate: candidate.score, reverse=True)
        return [candidate.playbook for candidate in eligible]

    def _build_product_profile(self, product: Product) -> dict[str, Any]:
        context = product.onboarding_context or {}
        full_text = " ".join(
            str(value)
            for value in [
                product.type,
                product.category,
                product.product_description,
                product.growth_goal,
                context.get("audience"),
                context.get("monetization"),
            ]
            if value
        ).lower()

        budget_range = context.get("monthly_marketing_budget_range") or self._budget_range(product.monthly_budget)
        primary_goal = context.get("primary_goal_next_30_days") or self._goal_from_product(product, full_text)
        stage = context.get("product_stage") or self._stage_from_product(product, primary_goal)
        product_type = context.get("product_type") or self._infer_product_type(product, full_text)
        is_b2b = bool(context.get("is_b2b")) if "is_b2b" in context else self._infer_is_b2b(full_text, product_type)
        audience_type = self._infer_audience_type(full_text, is_b2b)
        audience = context.get("audience") or self._infer_audience_label(audience_type, full_text)
        cta_type = context.get("cta_type") or self._infer_cta(product, primary_goal)
        geo = context.get("primary_geo") or self._infer_geo(product)
        language = context.get("primary_language") or self._infer_language(product, full_text)
        monetization = context.get("monetization") or self._infer_monetization(product, full_text, is_b2b)

        return {
            "product_type": product_type,
            "is_b2b": is_b2b,
            "audience": audience,
            "audience_type": audience_type,
            "primary_goal_next_30_days": primary_goal,
            "stage": stage,
            "budget_range": budget_range,
            "cta_type": cta_type,
            "primary_geo": geo,
            "primary_language": language,
            "monetization": monetization,
        }

    def _evaluate_playbook(
        self,
        playbook: Playbook,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        connections: list[ChannelConnectionRecord],
    ) -> CandidateEvaluation:
        eligibility = self.eligibility.evaluate_playbook(playbook, connections)
        channels = self._channels_for_playbook(playbook)
        slot_types = {slot.type for slot in playbook.slots}
        metadata = self._playbook_metadata(playbook)
        recommended_channel_codes = {
            item["channel"] for item in reasoning.get("recommended_channels", [])
        }
        playbook_channel_codes = self._channel_codes_for_playbook(playbook)

        score = 0.0
        score += metadata["goal_fit"].get(profile["primary_goal_next_30_days"], 0)
        score += metadata["budget_fit"].get(profile["budget_range"], 0)
        score += metadata["stage_fit"].get(profile["stage"], 0)
        score += metadata["product_fit"].get(profile["product_type"], 0)
        score += metadata["audience_fit"].get(profile["audience_type"], 0)

        if profile["is_b2b"] and "search_paid" in slot_types:
            score += 16
        if profile["is_b2b"] and "tofu_paid" in slot_types and "search_paid" not in slot_types:
            score -= 10
        if profile["product_type"] == "mobile_app" and "tofu_paid" in slot_types:
            score += 12
        if profile["product_type"] == "online_course" and "video_paid" in slot_types:
            score += 18
        if profile["primary_goal_next_30_days"] == "revenue" and "search_paid" in slot_types:
            score += 14
        if profile["primary_goal_next_30_days"] == "feedback_and_learning" and len(channels) == 1:
            score += 10
        if profile["budget_range"] == "<500" and len(channels) > 1:
            score -= 25
        if profile["budget_range"] in {"2000_10000", ">10000"} and "video_paid" in slot_types:
            score += 10
        if playbook_channel_codes == recommended_channel_codes:
            score += 28
        elif playbook_channel_codes.issubset(recommended_channel_codes):
            score += 18
        elif playbook_channel_codes & recommended_channel_codes:
            score += 10
        else:
            score -= 16
        if reasoning["primary_objective"] in {"grow_awareness", "build_brand", "grow_audience"} and "video_paid" in slot_types:
            score += 8
        if reasoning["primary_objective"] in {"drive_revenue", "test_cpa", "learn_demand"} and "search_paid" in slot_types:
            score += 10
        if reasoning["primary_objective"] in {"drive_signups", "test_cpa", "grow_awareness"} and "tofu_paid" in slot_types:
            score += 8

        fit_reason = self._build_fit_reason(profile, reasoning, playbook, channels)
        return CandidateEvaluation(
            playbook=playbook,
            score=score + (8 if eligibility.eligible else -12),
            eligible=eligibility.eligible,
            fit_reason=fit_reason,
            blocking_issues=eligibility.blocking_issues,
            warnings=eligibility.warnings,
            channels=channels,
        )

    def _playbook_metadata(self, playbook: Playbook) -> dict[str, dict[str, int]]:
        slot_types = {slot.type for slot in playbook.slots}
        has_meta = "tofu_paid" in slot_types
        has_search = "search_paid" in slot_types
        has_video = "video_paid" in slot_types
        has_owned = "owned_channel" in slot_types

        if has_owned:
            return {
                "goal_fit": {"awareness": 18, "feedback_and_learning": 12},
                "budget_fit": {"<500": 20, "500_2000": 16},
                "stage_fit": {"pre_launch": 10, "just_launched": 12, "growing": 8},
                "product_fit": {"content_community": 24, "online_course": 12},
                "audience_fit": {"niche_communities": 14, "individuals": 8},
            }
        if has_meta and has_search:
            return {
                "goal_fit": {"signups_or_installs": 26, "revenue": 24, "awareness": 10},
                "budget_fit": {"500_2000": 22, "2000_10000": 26, ">10000": 24},
                "stage_fit": {"just_launched": 20, "growing": 22, "pre_launch": 8},
                "product_fit": {"mobile_app": 24, "saas": 18, "ecommerce": 18, "web_app": 16},
                "audience_fit": {"individuals": 14, "professionals": 10, "companies": 12},
            }
        if has_video and has_search:
            return {
                "goal_fit": {"awareness": 26, "signups_or_installs": 20, "revenue": 10},
                "budget_fit": {"2000_10000": 24, ">10000": 26, "500_2000": 10},
                "stage_fit": {"just_launched": 18, "growing": 18, "pre_launch": 8},
                "product_fit": {"online_course": 24, "content_community": 20, "mobile_app": 12},
                "audience_fit": {"individuals": 12, "niche_communities": 14},
            }
        if has_search:
            return {
                "goal_fit": {"signups_or_installs": 18, "revenue": 24, "feedback_and_learning": 6},
                "budget_fit": {"<500": 24, "500_2000": 18, "2000_10000": 12},
                "stage_fit": {"pre_launch": 16, "just_launched": 14, "growing": 10},
                "product_fit": {"saas": 22, "web_app": 20, "ecommerce": 18, "mobile_app": 8},
                "audience_fit": {"companies": 18, "professionals": 18, "individuals": 8},
            }
        return {
            "goal_fit": {"signups_or_installs": 24, "feedback_and_learning": 18, "awareness": 14},
            "budget_fit": {"<500": 22, "500_2000": 20, "2000_10000": 10},
            "stage_fit": {"pre_launch": 18, "just_launched": 16, "growing": 8},
            "product_fit": {"mobile_app": 24, "web_app": 12, "online_course": 10},
            "audience_fit": {"individuals": 14, "niche_communities": 8},
        }

    def _build_fit_reason(
        self,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        playbook: Playbook,
        channels: list[str],
    ) -> str:
        channel_label = ", ".join(channels)
        product_label = self._humanize_product_type(profile["product_type"])
        objective_label = self._humanize_objective(reasoning["primary_objective"])
        budget_label = self._humanize_budget_range(profile["budget_range"])
        return (
            f"Because this looks like {self._with_indefinite_article(product_label)} for {profile['audience']}, "
            f"the current objective is {objective_label}, and the budget is {budget_label}, "
            f"the best starting plan is {playbook.name}. "
            f"This uses {channel_label} to get you useful results in the next 30 days without unnecessary complexity."
        )

    def _build_summary(
        self,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        recommended: CandidateEvaluation,
        targeting: dict[str, Any],
    ) -> str:
        channel_label = ", ".join(recommended.channels)
        countries = ", ".join(targeting["countries"])
        product_label = self._humanize_product_type(profile["product_type"])
        objective_label = self._humanize_objective(reasoning["primary_objective"])
        budget_label = self._humanize_budget_range(profile["budget_range"])
        return (
            f"This looks like {self._with_indefinite_article(product_label)} for {profile['audience']}. "
            f"The priority now is {objective_label}, with {budget_label} to work with. "
            f"So the recommended starting plan is {recommended.playbook.name}, using {channel_label} "
            f"in {countries} in {targeting['language']}."
        )

    def _build_targeting(
        self,
        profile: dict[str, Any],
        product: Product,
        reasoning: dict[str, Any],
    ) -> dict[str, Any]:
        keywords = self._build_google_keywords(product, profile)
        channel_targeting = reasoning.get("channel_targeting", [])
        meta_plan = next((plan for plan in channel_targeting if plan["channel"] == "meta_ads"), None)
        audience_scope = "broad" if not profile["is_b2b"] else "role-based but still broad"
        return {
            "countries": profile["primary_geo"],
            "language": profile["primary_language"],
            "audience_scope": audience_scope,
            "meta_targeting": (
                meta_plan["explanation"]
                if meta_plan
                else (
                    "Start broad with light age or region limits only, so Meta can learn from real converters."
                    if not profile["is_b2b"]
                    else "Start with broad professional audiences and simple retargeting instead of narrow interest stacks."
                )
            ),
            "google_keywords": keywords,
            "explanation": (
                f"We'll show ads in {', '.join(profile['primary_geo'])} to people who read {profile['primary_language']}, "
                "because that matches the product presentation we have. Channel-level targeting is derived from the "
                "pre-channel product reasoning step, then simplified here for launch setup."
            ),
        }

    def _build_channel_plan(
        self,
        playbook: Playbook,
        slot_plan: dict[str, Any],
        reasoning: dict[str, Any],
    ) -> list[dict[str, str]]:
        by_channel: dict[str, dict[str, str]] = {}
        reasoning_by_channel = {
            plan["channel"]: plan for plan in reasoning.get("channel_targeting", [])
        }
        for slot in slot_plan["slots"]:
            if slot["channel"] == "meta_ads":
                by_channel["meta_ads"] = {
                    "channel": "meta_ads",
                    "role": "demand creation",
                    "objective": slot["objective"],
                    "success_metric": slot.get("conversion_event") or "signup",
                    "explanation": reasoning_by_channel.get("meta_ads", {}).get(
                        "explanation",
                        slot_plan["meta_explanation"],
                    ),
                }
            elif slot["channel"] == "google_ads":
                by_channel["google_ads"] = {
                    "channel": "google_ads",
                    "role": "intent capture",
                    "objective": slot["objective"],
                    "success_metric": slot.get("conversion_action") or "conversion",
                    "explanation": reasoning_by_channel.get("google_ads", {}).get(
                        "explanation",
                        slot_plan["google_explanation"],
                    ),
                }
            elif slot["channel"] == "youtube_ads":
                by_channel["youtube_ads"] = {
                    "channel": "youtube_ads",
                    "role": "video discovery",
                    "objective": slot["objective"],
                    "success_metric": "video views",
                    "explanation": reasoning_by_channel.get("youtube_ads", {}).get(
                        "explanation",
                        "YouTube expands discovery when budget and creative quality are high enough to support it.",
                    ),
                }
            elif slot["channel"] == "youtube_channel":
                by_channel["youtube_channel"] = {
                    "channel": "youtube_channel",
                    "role": "owned distribution",
                    "objective": slot["objective"],
                    "success_metric": "channel growth",
                    "explanation": "Owned-channel publishing makes sense when the startup already controls the audience and content pipeline.",
                }
        return list(by_channel.values())

    def _build_onboarding_steps(self, channels: list[dict[str, str]]) -> list[dict[str, Any]]:
        channel_codes = [item["channel"] for item in channels]
        channel_labels = ", ".join(self._channel_label(channel) for channel in channel_codes)
        return [
            {
                "id": "connect_channels",
                "title": "Connect channels",
                "description": f"Connect the accounts needed for {channel_labels or 'this playbook'} and confirm access.",
                "channels": channel_codes,
            },
            {
                "id": "finalize_channel_setup",
                "title": "Finalize targeting and campaign setup",
                "description": "Review the prefilled API launch inputs for each selected channel, keep the recommended targeting, and fill any missing account or tracking fields before creative work starts.",
                "channels": channel_codes,
            },
            {
                "id": "create_channel_creatives",
                "title": "Create creatives per channel",
                "description": "Build the channel-native creatives next: UGC and statics for Meta, RSA copy for Google Search, and short video scripts for YouTube.",
                "channels": channel_codes,
            },
            {
                "id": "review_and_approve",
                "title": "Review and approve",
                "description": "Check the launch package channel by channel, edit anything sensitive, and approve the first batch.",
                "channels": channel_codes,
            },
            {
                "id": "launch_campaign",
                "title": "Launch campaign",
                "description": "Launch the approved package with the recommended budget split and keep the first batch paused until final confirmation.",
                "channels": channel_codes,
            },
        ]

    def _build_campaign_setup(
        self,
        product: Product,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        channels: list[dict[str, str]],
        slot_plan: dict[str, Any],
        connections: list[ChannelConnectionRecord],
    ) -> list[dict[str, Any]]:
        connections_by_channel = {conn.channel_type: conn for conn in connections}
        targeting_by_channel = {
            item["channel"]: item for item in reasoning.get("channel_targeting", [])
        }
        slots_by_channel = {
            item["channel"]: item
            for item in slot_plan.get("slots", [])
            if item.get("channel") and item["channel"] != "optimizer"
        }
        budget_split = slot_plan.get("budget_split", {})
        destination_url = product.product_url or product.store_links.get("web") or product.store_links.get("ios") or ""

        setup: list[dict[str, Any]] = []
        for item in channels:
            channel = item["channel"]
            targeting = targeting_by_channel.get(channel, {})
            slot = slots_by_channel.get(channel, {})
            share = budget_split.get(slot.get("agent_id", ""), 0.0)
            if channel == "meta_ads":
                setup.append(
                    self._meta_campaign_setup(
                        product,
                        profile,
                        item,
                        targeting,
                        share,
                        connections_by_channel.get("meta_ads"),
                        destination_url,
                    )
                )
            elif channel == "google_ads":
                setup.append(
                    self._google_campaign_setup(
                        product,
                        profile,
                        item,
                        targeting,
                        slot,
                        share,
                        connections_by_channel.get("google_ads"),
                        destination_url,
                    )
                )
            elif channel == "youtube_ads":
                setup.append(
                    self._youtube_campaign_setup(
                        product,
                        profile,
                        item,
                        targeting,
                        share,
                        connections_by_channel.get("youtube_ads"),
                        destination_url,
                    )
                )
        return setup

    def _build_creative_plan(
        self,
        product: Product,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        channels: list[dict[str, str]],
    ) -> list[dict[str, Any]]:
        targeting_by_channel = {
            item["channel"]: item for item in reasoning.get("channel_targeting", [])
        }
        plans: list[dict[str, Any]] = []
        for item in channels:
            channel = item["channel"]
            targeting = targeting_by_channel.get(channel, {})
            if channel == "meta_ads":
                plans.append(self._meta_creative_plan(product, profile, reasoning, targeting))
            elif channel == "google_ads":
                plans.append(self._google_creative_plan(product, profile, reasoning, targeting))
            elif channel == "youtube_ads":
                plans.append(self._youtube_creative_plan(product, profile, reasoning, targeting))
        return plans

    def _build_slot_plan(
        self,
        playbook: Playbook,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        connections: list[ChannelConnectionRecord],
    ) -> dict[str, Any]:
        slots: list[dict[str, Any]] = []
        actionable_slots: list[dict[str, Any]] = []
        google_connection = next((conn for conn in connections if conn.channel_type == "google_ads"), None)
        targeting_by_channel = {
            plan["channel"]: plan for plan in reasoning.get("channel_targeting", [])
        }

        for slot in sorted(playbook.slots, key=lambda current: current.position):
            template_id = slot.input_schema.get("x_agent_template_id", "")
            config = self._slot_config(
                slot,
                template_id,
                profile,
                reasoning,
                google_connection,
                targeting_by_channel,
            )
            slots.append(config)
            if config["channel"] != "optimizer":
                actionable_slots.append(config)

        budget_split = self._budget_split(actionable_slots, profile)
        return {
            "slots": slots,
            "budget_split": budget_split,
            "meta_explanation": self._meta_explanation(profile),
            "google_explanation": self._google_explanation(profile, google_connection),
        }

    def _slot_config(
        self,
        slot: Slot,
        template_id: str,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        google_connection: ChannelConnectionRecord | None,
        targeting_by_channel: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        if slot.type == "tofu_paid":
            meta_plan = targeting_by_channel.get("meta_ads", {})
            objective = meta_plan.get("objective") or self._meta_objective(profile)
            conversion_event = "install" if profile["cta_type"] == "download_app" else "signup"
            return {
                "slot_type": slot.type,
                "channel": "meta_ads",
                "agent_id": template_id,
                "objective": objective,
                "conversion_event": conversion_event,
            }
        if slot.type == "search_paid":
            google_plan = targeting_by_channel.get("google_ads", {})
            conversion_action = "purchase" if profile["primary_goal_next_30_days"] == "revenue" else "signup"
            objective = (
                "maximize_clicks"
                if self._should_start_clicks(profile, google_connection)
                else google_plan.get("objective", "conversions")
            )
            return {
                "slot_type": slot.type,
                "channel": "google_ads",
                "agent_id": template_id,
                "objective": objective,
                "conversion_action": conversion_action,
            }
        if slot.type == "video_paid":
            youtube_plan = targeting_by_channel.get("youtube_ads", {})
            return {
                "slot_type": slot.type,
                "channel": "youtube_ads",
                "agent_id": template_id,
                "objective": youtube_plan.get("objective")
                or ("video_views" if reasoning["primary_objective"] in {"grow_awareness", "build_brand", "grow_audience"} else "video_action"),
            }
        if slot.type == "owned_channel":
            return {
                "slot_type": slot.type,
                "channel": "youtube_channel",
                "agent_id": template_id,
                "objective": "channel_growth",
            }
        return {
            "slot_type": slot.type,
            "channel": "optimizer",
            "agent_id": template_id,
            "objective": "budget_reallocation",
        }

    def _budget_split(self, slots: list[dict[str, Any]], profile: dict[str, Any]) -> dict[str, float]:
        actionable = [slot for slot in slots if slot["channel"] != "optimizer"]
        if not actionable:
            return {}
        if len(actionable) == 1:
            return {actionable[0]["agent_id"]: 1.0}

        channels = {slot["channel"] for slot in actionable}
        if channels == {"meta_ads", "google_ads"}:
            if profile["primary_goal_next_30_days"] == "revenue" or profile["is_b2b"]:
                return {
                    slot["agent_id"]: (0.4 if slot["channel"] == "meta_ads" else 0.6)
                    for slot in actionable
                }
            return {
                slot["agent_id"]: 0.5
                for slot in actionable
            }
        if channels == {"google_ads", "youtube_ads"}:
            return {
                slot["agent_id"]: (0.6 if slot["channel"] == "youtube_ads" else 0.4)
                for slot in actionable
            }
        even_split = round(1 / len(actionable), 2)
        split = {slot["agent_id"]: even_split for slot in actionable}
        remainder = round(1.0 - sum(split.values()), 2)
        split[actionable[0]["agent_id"]] = round(split[actionable[0]["agent_id"]] + remainder, 2)
        return split

    def _serialize_candidate(self, candidate: CandidateEvaluation) -> dict[str, Any]:
        return {
            "playbook": candidate.playbook,
            "score": round(candidate.score, 2),
            "eligible": candidate.eligible,
            "channels": candidate.channels,
            "fit_reason": candidate.fit_reason,
            "blocking_issues": candidate.blocking_issues,
            "warnings": candidate.warnings,
        }

    def _channel_codes_for_playbook(self, playbook: Playbook) -> set[str]:
        codes: set[str] = set()
        for slot in playbook.slots:
            if slot.type == "tofu_paid":
                codes.add("meta_ads")
            elif slot.type == "search_paid":
                codes.add("google_ads")
            elif slot.type == "video_paid":
                codes.add("youtube_ads")
            elif slot.type == "owned_channel":
                codes.add("youtube_channel")
        return codes

    def _channels_for_playbook(self, playbook: Playbook) -> list[str]:
        labels: list[str] = []
        for slot in playbook.slots:
            if slot.type == "tofu_paid":
                labels.append("Meta Ads")
            elif slot.type == "search_paid":
                labels.append("Google Search")
            elif slot.type == "video_paid":
                labels.append("YouTube Ads")
            elif slot.type == "owned_channel":
                labels.append("YouTube Channel")
        return labels

    def _goal_from_product(self, product: Product, full_text: str) -> str:
        context_goal = str((product.onboarding_context or {}).get("goal") or "").lower()
        if context_goal in {"awareness", "signups_or_installs", "revenue", "feedback_and_learning"}:
            return context_goal
        if any(token in context_goal for token in ["brand", "awareness", "audience"]):
            return "awareness"
        if any(token in context_goal for token in ["revenue", "sales", "purchase", "pipeline"]):
            return "revenue"
        if any(token in context_goal for token in ["cpa", "learn", "position", "message", "fit", "feedback"]):
            return "feedback_and_learning"
        if product.primary_goal == "paid_conversions":
            return "revenue"
        if product.primary_goal == "retention":
            return "feedback_and_learning"
        if any(token in full_text for token in ["waitlist", "beta", "feedback", "learn"]):
            return "feedback_and_learning"
        if any(token in full_text for token in ["buy", "checkout", "order", "purchase", "subscribe"]):
            return "revenue"
        return "signups_or_installs"

    def _humanize_product_type(self, product_type: str) -> str:
        labels = {
            "mobile_app": "mobile app",
            "web_app": "web app",
            "online_course": "online course",
            "content_community": "content or community product",
            "saas": "SaaS product",
            "ecommerce": "commerce product",
            "other": "product",
        }
        return labels.get(product_type, product_type.replace("_", " "))

    def _humanize_objective(self, objective: str) -> str:
        labels = {
            "test_cpa": "proving efficient acquisition",
            "drive_signups": "driving signups",
            "drive_revenue": "driving revenue",
            "grow_awareness": "growing awareness",
            "build_brand": "building the brand",
            "grow_audience": "growing the audience",
            "validate_positioning": "validating the positioning",
            "learn_demand": "learning where demand is strongest",
        }
        return labels.get(objective, objective.replace("_", " "))

    def _humanize_budget_range(self, budget_range: str) -> str:
        labels = {
            "<500": "a budget under 500",
            "500_2000": "a budget between 500 and 2,000",
            "2000_10000": "a budget between 2,000 and 10,000",
            ">10000": "a budget above 10,000",
        }
        return labels.get(budget_range, budget_range.replace("_", " "))

    def _with_indefinite_article(self, phrase: str) -> str:
        if not phrase:
            return "a product"
        article = "an" if phrase[0].lower() in {"a", "e", "i", "o", "u"} else "a"
        return f"{article} {phrase}"

    def _stage_from_product(self, product: Product, primary_goal: str) -> str:
        if primary_goal == "feedback_and_learning" and product.monthly_budget <= 500:
            return "pre_launch"
        if product.monthly_budget >= 5000:
            return "growing"
        return "just_launched"

    def _budget_range(self, monthly_budget: float) -> str:
        if monthly_budget <= 0 or monthly_budget < 500:
            return "<500"
        if monthly_budget < 2000:
            return "500_2000"
        if monthly_budget <= 10000:
            return "2000_10000"
        return ">10000"

    def _infer_product_type(self, product: Product, full_text: str) -> str:
        category = product.category.lower()
        if product.type == "mobile_app" or any(platform in {"ios", "android"} for platform in product.platforms):
            return "mobile_app"
        if any(token in full_text or token in category for token in ["course", "education", "lesson", "academy"]):
            return "online_course"
        if any(token in full_text or token in category for token in ["shop", "store", "ecommerce", "dtc", "brand"]):
            return "ecommerce"
        if any(token in full_text or token in category for token in ["community", "creator", "content", "newsletter"]):
            return "content_community"
        if product.type in {"saas", "web_app"}:
            return "saas" if self._infer_is_b2b(full_text, product.type) else "web_app"
        return "other"

    def _infer_is_b2b(self, full_text: str, product_type: str) -> bool:
        if product_type == "saas" and any(token in full_text for token in ["team", "sales", "workflow", "crm", "b2b", "enterprise"]):
            return True
        return any(token in full_text for token in ["for teams", "for businesses", "sales team", "enterprise", "company"])

    def _infer_audience_type(self, full_text: str, is_b2b: bool) -> str:
        if is_b2b:
            return "companies" if "company" in full_text or "business" in full_text else "professionals"
        if any(token in full_text for token in ["crypto", "gamers", "gaming", "creators", "community"]):
            return "niche_communities"
        return "individuals"

    def _infer_audience_label(self, audience_type: str, full_text: str) -> str:
        if audience_type == "companies":
            return "companies and teams"
        if audience_type == "professionals":
            return "professionals in a specific role"
        if audience_type == "niche_communities":
            return "a niche community"
        if "student" in full_text:
            return "students"
        if "parent" in full_text:
            return "parents"
        return "individual users"

    def _infer_cta(self, product: Product, primary_goal: str) -> str:
        if product.type == "mobile_app":
            return "download_app"
        if primary_goal == "revenue":
            return "buy_now"
        if primary_goal == "feedback_and_learning":
            return "join_waitlist"
        return "sign_up"

    def _infer_geo(self, product: Product) -> list[str]:
        url = product.product_url or product.store_links.get("web") or product.store_links.get("ios") or ""
        host = urlparse(url).hostname or ""
        if host.endswith(".de"):
            return ["Germany"]
        if host.endswith(".fr"):
            return ["France"]
        if host.endswith(".es"):
            return ["Spain"]
        if host.endswith(".it"):
            return ["Italy"]
        if host.endswith(".co.uk") or host.endswith(".uk"):
            return ["United Kingdom"]
        return ["United States", "United Kingdom", "Canada"]

    def _infer_language(self, product: Product, full_text: str) -> str:
        context = product.onboarding_context or {}
        if "language" in context:
            return str(context["language"])
        if any(token in full_text for token in ["deutsch", "german"]):
            return "German"
        if any(token in full_text for token in ["francais", "french"]):
            return "French"
        return "English"

    def _infer_monetization(self, product: Product, full_text: str, is_b2b: bool) -> str:
        if any(token in full_text for token in ["marketplace", "take rate", "commission"]):
            return "marketplace_platform"
        if any(token in full_text for token in ["free", "freemium", "upgrade", "premium"]):
            return "freemium_subscription"
        if any(token in full_text for token in ["one-time", "lifetime", "buy once"]):
            return "one_time_purchase"
        if is_b2b or product.type in {"saas", "web_app"}:
            return "subscription_saas"
        return "free_app_with_optional_paid_upgrades"

    def _meta_objective(self, profile: dict[str, Any]) -> str:
        goal = profile["primary_goal_next_30_days"]
        if goal == "awareness":
            return "awareness"
        if goal == "revenue":
            return "sales"
        if goal == "feedback_and_learning":
            return "engagement"
        if profile["cta_type"] == "download_app":
            return "app_promotion"
        return "leads"

    def _meta_explanation(self, profile: dict[str, Any]) -> str:
        objective = self._meta_objective(profile)
        action = "buy" if profile["primary_goal_next_30_days"] == "revenue" else "sign up"
        return (
            f"On Meta, we'll optimize for {objective} so the system tries to find people likely to {action}, "
            "not just cheap clicks."
        )

    def _google_explanation(
        self,
        profile: dict[str, Any],
        google_connection: ChannelConnectionRecord | None,
    ) -> str:
        action = "purchase" if profile["primary_goal_next_30_days"] == "revenue" else "sign-up"
        if self._should_start_clicks(profile, google_connection):
            return (
                f"We'll start Google with click-focused bidding while data is sparse, but the goal is still to teach "
                f"it that a {action} is the win and move to conversion optimization as soon as tracking is ready."
            )
        return f"We'll teach Google that a {action} is the win, then let it find more people likely to complete that action."

    def _should_start_clicks(
        self,
        profile: dict[str, Any],
        google_connection: ChannelConnectionRecord | None,
    ) -> bool:
        if profile["stage"] == "pre_launch":
            return True
        if google_connection is None:
            return profile["stage"] != "growing"
        return not google_connection.details.get("conversion_actions_present", False)

    def _build_google_keywords(self, product: Product, profile: dict[str, Any]) -> list[str]:
        base_terms: list[str] = []
        category = product.category.replace("_", " ").strip()
        if category:
            base_terms.append(category)

        description = (product.product_description or "").lower()
        if "language" in description:
            base_terms.extend(["language learning app", "learn a language app"])
        elif "course" in description or profile["product_type"] == "online_course":
            base_terms.extend([f"{category} course", f"best {category} classes"])
        elif profile["product_type"] == "saas":
            base_terms.extend([f"{category} software", f"{category} tool", f"best {category} platform"])
        elif profile["product_type"] == "ecommerce":
            base_terms.extend([f"buy {category}", f"{category} online"])
        else:
            base_terms.extend([f"{category} app", f"best {category} app"])

        brand = self._brand_from_product(product)
        if brand:
            base_terms.insert(0, brand)

        cleaned: list[str] = []
        seen: set[str] = set()
        for term in base_terms:
            normalized = " ".join(part for part in term.split() if part)
            if normalized and normalized not in seen:
                seen.add(normalized)
                cleaned.append(normalized)
            if len(cleaned) == 6:
                break
        return cleaned

    def _brand_from_product(self, product: Product) -> str | None:
        url = product.product_url or product.store_links.get("web") or ""
        host = urlparse(url).hostname or ""
        parts = [part for part in host.split(".") if part and part not in {"www", "com", "co", "app", "io"}]
        if parts:
            return parts[0].replace("-", " ")
        return None

    def _channel_label(self, channel: str) -> str:
        labels = {
            "meta_ads": "Meta Ads",
            "google_ads": "Google Search",
            "youtube_ads": "YouTube Ads",
            "youtube_channel": "YouTube Channel",
        }
        return labels.get(channel, channel.replace("_", " "))

    def _meta_campaign_setup(
        self,
        product: Product,
        profile: dict[str, Any],
        channel_plan: dict[str, Any],
        targeting: dict[str, Any],
        budget_share: float,
        connection: ChannelConnectionRecord | None,
        destination_url: str,
    ) -> dict[str, Any]:
        details = MetaConnectionDetails(**(connection.details or {})) if connection else MetaConnectionDetails()
        required_inputs = [
            "campaign.name",
            "campaign.objective",
            "campaign.status",
            "campaign.special_ad_categories",
            "adset.name",
            "adset.daily_budget",
            "adset.billing_event",
            "adset.optimization_goal",
            "adset.targeting.countries",
            "creative_context.page_id",
            "creative_context.destination_url",
            "ad.name",
        ]
        optional_inputs = [
            "ad_account_id",
            "creative_context.instagram_actor_id",
            "adset.promoted_object.pixel_id",
            "adset.targeting.age_min",
            "adset.targeting.age_max",
            "adset.targeting.publisher_platforms",
        ]
        pending_user_inputs: list[str] = []
        if not details.ad_account_id:
            pending_user_inputs.append("ad_account_id")
        if not details.page_id:
            pending_user_inputs.append("creative_context.page_id")
        if not destination_url:
            pending_user_inputs.append("creative_context.destination_url")

        return {
            "channel": "meta_ads",
            "step_title": "Finalize Meta targeting and launch inputs",
            "objective": channel_plan["objective"],
            "explanation": "These defaults mirror the current Meta launch payload and keep the campaign paused until creative is attached and approved.",
            "prefill": {
                "ad_account_id": details.ad_account_id,
                "campaign": {
                    "name": self._campaign_name(product, "Meta"),
                    "objective": self._meta_api_objective(profile),
                    "status": "PAUSED",
                    "special_ad_categories": [],
                },
                "adset": {
                    "name": self._adset_name(targeting),
                    "daily_budget": self._daily_budget_minor_units(product.monthly_budget, budget_share),
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": self._meta_optimization_goal(profile),
                    "targeting": {
                        "countries": [self._country_code(country) for country in targeting.get("geo", [])],
                        "age_min": self._meta_age_range(profile)[0],
                        "age_max": self._meta_age_range(profile)[1],
                        "publisher_platforms": ["facebook", "instagram"],
                    },
                    "promoted_object": (
                        {"pixel_id": details.pixel_id}
                        if details.pixel_id
                        else None
                    ),
                },
                "creative_context": {
                    "page_id": details.page_id,
                    "instagram_actor_id": details.instagram_actor_id,
                    "destination_url": destination_url or None,
                    "call_to_action_type": self._meta_call_to_action(profile),
                },
                "ad": {
                    "name": f"{self._campaign_name(product, 'Meta')} | Ad 1",
                },
            },
            "required_inputs": required_inputs,
            "optional_inputs": optional_inputs,
            "pending_user_inputs": pending_user_inputs,
            "pending_creative_inputs": [
                "creative.name",
                "creative.primary_text",
                "creative.headline",
                "creative.description",
                "creative.image_hash_or_image_url",
            ],
        }

    def _google_campaign_setup(
        self,
        product: Product,
        profile: dict[str, Any],
        channel_plan: dict[str, Any],
        targeting: dict[str, Any],
        slot: dict[str, Any],
        budget_share: float,
        connection: ChannelConnectionRecord | None,
        destination_url: str,
    ) -> dict[str, Any]:
        details = GoogleAdsConnectionDetails(**(connection.details or {})) if connection else GoogleAdsConnectionDetails()
        bidding_strategy = "MAXIMIZE_CLICKS" if slot.get("objective") == "maximize_clicks" else "MAXIMIZE_CONVERSIONS"
        pending_user_inputs: list[str] = []
        if not details.customer_id:
            pending_user_inputs.append("customer_id")
        if not destination_url:
            pending_user_inputs.append("landing_page.final_url")
        if not details.conversion_actions_present:
            pending_user_inputs.append("conversion_tracking_action")

        return {
            "channel": "google_ads",
            "step_title": "Finalize Google Search targeting and campaign inputs",
            "objective": channel_plan["objective"],
            "explanation": "These defaults prepare a paused Search campaign with geo, budget, bidding, and keyword themes prefilled from the product reasoning.",
            "prefill": {
                "customer_id": details.customer_id,
                "login_customer_id": details.login_customer_id,
                "campaign": {
                    "name": self._campaign_name(product, "Search"),
                    "advertising_channel_type": "SEARCH",
                    "status": "PAUSED",
                },
                "campaign_budget": {
                    "amount_micros": self._daily_budget_micros(product.monthly_budget, budget_share),
                },
                "bidding": {
                    "strategy": bidding_strategy,
                    "conversion_action": slot.get("conversion_action"),
                },
                "targeting": {
                    "geo_targets": targeting.get("geo", []),
                    "language": targeting.get("language"),
                    "keyword_themes": targeting.get("keyword_themes", [])[:8],
                },
                "ad_group": {
                    "name": self._ad_group_name(targeting),
                    "match_types": ["EXACT", "PHRASE"],
                },
                "landing_page": {
                    "final_url": destination_url or None,
                },
            },
            "required_inputs": [
                "customer_id",
                "campaign.name",
                "campaign.advertising_channel_type",
                "campaign.status",
                "campaign_budget.amount_micros",
                "bidding.strategy",
                "targeting.geo_targets",
                "targeting.language",
                "ad_group.name",
                "landing_page.final_url",
            ],
            "optional_inputs": [
                "login_customer_id",
                "bidding.conversion_action",
                "targeting.keyword_themes",
            ],
            "pending_user_inputs": pending_user_inputs,
            "pending_creative_inputs": [
                "responsive_search_ad.headlines",
                "responsive_search_ad.descriptions",
                "responsive_search_ad.path_1",
                "responsive_search_ad.path_2",
            ],
        }

    def _youtube_campaign_setup(
        self,
        product: Product,
        profile: dict[str, Any],
        channel_plan: dict[str, Any],
        targeting: dict[str, Any],
        budget_share: float,
        connection: ChannelConnectionRecord | None,
        destination_url: str,
    ) -> dict[str, Any]:
        details = YouTubeConnectionDetails(**(connection.details or {})) if connection else YouTubeConnectionDetails()
        pending_user_inputs: list[str] = []
        if not destination_url:
            pending_user_inputs.append("landing_page.final_url")

        return {
            "channel": "youtube_ads",
            "step_title": "Finalize YouTube targeting and campaign inputs",
            "objective": channel_plan["objective"],
            "explanation": "These defaults prepare a paused YouTube campaign so the next step can focus on creating a single strong video idea and uploading the matching asset.",
            "prefill": {
                "channel_id": details.channel_id,
                "campaign": {
                    "name": self._campaign_name(product, "YouTube"),
                    "advertising_channel_type": "VIDEO",
                    "status": "PAUSED",
                    "subtype": "VIDEO_VIEWS" if channel_plan["objective"] == "video_views" else "VIDEO_ACTION",
                },
                "campaign_budget": {
                    "amount_micros": self._daily_budget_micros(product.monthly_budget, budget_share),
                },
                "targeting": {
                    "geo_targets": targeting.get("geo", []),
                    "language": targeting.get("language"),
                    "audiences": targeting.get("audiences", [])[:4],
                },
                "landing_page": {
                    "final_url": destination_url or None,
                },
            },
            "required_inputs": [
                "campaign.name",
                "campaign.advertising_channel_type",
                "campaign.status",
                "campaign.subtype",
                "campaign_budget.amount_micros",
                "targeting.geo_targets",
                "targeting.language",
                "landing_page.final_url",
            ],
            "optional_inputs": [
                "channel_id",
                "targeting.audiences",
            ],
            "pending_user_inputs": pending_user_inputs,
            "pending_creative_inputs": [
                "video_asset.video_id_or_upload",
                "video_ad.headline",
                "video_ad.description",
                "video_ad.call_to_action",
            ],
        }

    def _meta_creative_plan(
        self,
        product: Product,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        targeting: dict[str, Any],
    ) -> dict[str, Any]:
        offer = self._offer_line(product, reasoning)
        audience = self._primary_audience(profile, reasoning)
        destination_url = product.product_url or product.store_links.get("web") or product.store_links.get("ios") or ""
        angle = self._creative_angle(targeting, 0, "A simple benefit people can feel fast")
        proof_angle = self._creative_angle(targeting, 1, "Show how the old way feels slow and frustrating")
        cta = self._meta_call_to_action(profile)
        return {
            "channel": "meta_ads",
            "objective": targeting.get("objective", "conversions"),
            "explanation": "Meta creative should do the heavy lifting: broad delivery, strong hook in the first seconds, sound-off readability, and clearly different formats for the same promise.",
            "creative_principles": [
                "UGC-style and native-looking beats polished ad creative in feeds.",
                "Every video should feel clear with sound off: big overlay, captions, one idea.",
                "Test materially different formats, not tiny wording tweaks.",
            ],
            "next_actions": [
                "Record one phone-shot founder or customer video with the first script.",
                "Design one static comparison or PAS image with a single overlay sentence.",
                "Keep the first creative batch paused until copy and image/video assets are attached.",
            ],
            "variants": [
                {
                    "variant_id": "meta_ugc_1",
                    "format": "9:16 UGC video",
                    "archetype": "ugc_talk_to_camera",
                    "stage": "cold",
                    "hook_type": "direct_problem_callout",
                    "hook_line": f"Still trying to fix {angle.lower()} but never finding something that sticks?",
                    "hook_visual": "Front camera selfie shot, quick zoom-in on the first sentence, bold overlay headline on screen.",
                    "main_idea": offer,
                    "copy_blocks": {
                        "overlay_headline": offer,
                        "primary_text": f"Stop wasting time on tools that feel heavier than the problem. {offer} Built for {audience}.",
                        "headline": self._headline_from_offer(offer),
                        "description": "Simple setup. Clear next step.",
                        "cta_line": self._cta_line(profile),
                        "script_beats": [
                            "Hook: call out the problem in one sentence.",
                            f"Agitate: explain why the old way makes {audience} quit or delay action.",
                            f"Solution: show the product solving {angle.lower()} in a quick demo moment.",
                            f"Direct: {self._cta_line(profile)}",
                        ],
                    },
                    "production_notes": [
                        "Keep it under 25 seconds.",
                        "Use subtitles and one large headline in the first two seconds.",
                        "Do not add more than one core claim to this asset.",
                    ],
                    "why_this_should_work": "This gives Meta a native-feeling UGC asset that can act as both messaging and targeting signal.",
                },
                {
                    "variant_id": "meta_pas_1",
                    "format": "Feed static",
                    "archetype": "problem_agitation_solution",
                    "stage": "cold",
                    "hook_type": "problem_callout",
                    "hook_line": f"Tired of {proof_angle.lower()}?",
                    "hook_visual": "Clean static with one large sentence on a bright background and one product screenshot.",
                    "main_idea": angle,
                    "copy_blocks": {
                        "overlay_headline": f"Stop {proof_angle.lower()}",
                        "primary_text": f"{offer} for {audience}. No long setup, no bloated workflow, just the next useful step.",
                        "headline": self._headline_from_offer(offer),
                        "description": "Built for fast action.",
                        "cta_line": self._cta_line(profile),
                    },
                    "production_notes": [
                        "Use one sentence overlay, not a paragraph.",
                        "Keep the screenshot legible on mobile.",
                    ],
                    "why_this_should_work": "This gives the same message in a genuinely different visual format so Advantage-style delivery has more room to learn.",
                },
                {
                    "variant_id": "meta_compare_1",
                    "format": "Carousel or split-screen static",
                    "archetype": "competitive_comparison",
                    "stage": "warm",
                    "hook_type": "pattern_interrupt",
                    "hook_line": "Old way vs better way",
                    "hook_visual": "Split-screen with 'before' on the left and the product outcome on the right.",
                    "main_idea": "Show how the current default workflow wastes time compared with the product flow.",
                    "copy_blocks": {
                        "primary_text": f"Show the difference in one glance: the old way on one side, {offer.lower()} on the other.",
                        "headline": "See the difference fast",
                        "description": "One message. One comparison.",
                        "cta_line": self._cta_line(profile),
                    },
                    "production_notes": [
                        "Keep the left/right comparison factual and easy to scan.",
                        "If no direct competitor comparison is safe, compare against the old manual way instead.",
                    ],
                    "why_this_should_work": "Comparison creatives help warm viewers understand the payoff quickly without relying on long copy.",
                },
            ],
        }

    def _google_creative_plan(
        self,
        product: Product,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        targeting: dict[str, Any],
    ) -> dict[str, Any]:
        offer = self._offer_line(product, reasoning)
        audience = self._primary_audience(profile, reasoning)
        keyword = self._keyword_seed(targeting, product)
        geo = targeting.get("geo", [])
        local_hint = geo[0] if geo else None
        base_headlines = [
            f"{keyword} for {audience}",
            self._headline_from_offer(offer),
            f"Need {keyword.lower()} that fits real life?",
            f"Start with {offer.lower()}",
            f"{keyword} without extra busywork",
            f"Simple setup for {audience}",
            f"Try a faster way to {keyword.lower()}",
            self._cta_line(profile),
        ]
        if local_hint:
            base_headlines.append(f"{local_hint} {keyword}")
        return {
            "channel": "google_ads",
            "objective": targeting.get("objective", "qualified_clicks_then_conversions"),
            "explanation": "Google Search copy should stay simple and intent-matched: say what the product helps with, why it is better, and what the click gets the user next.",
            "creative_principles": [
                "Use 8-10 distinct headlines instead of repeating one phrase.",
                "Anchor every line to user benefit, not internal features.",
                "Keep message match tight with the landing page promise.",
            ],
            "next_actions": [
                "Approve one RSA set now, then create a second angle as a structured test.",
                "Keep search terms tightly themed and avoid dumping broad research keywords into the first batch.",
            ],
            "variants": [
                {
                    "variant_id": "google_rsa_1",
                    "format": "Responsive Search Ad",
                    "archetype": "benefit_led_rsa",
                    "stage": "cold",
                    "hook_type": "keyword_plus_benefit",
                    "hook_line": base_headlines[0],
                    "main_idea": offer,
                    "copy_blocks": {
                        "headlines": base_headlines[:10],
                        "descriptions": [
                            f"{offer} Built for {audience} who want a simpler next step. {self._cta_line(profile)}",
                            f"Skip the bloated workflow and get to the useful part faster. {self._cta_line(profile)}",
                            f"Clear value, simple setup, and a landing page that matches the ad message. {self._cta_line(profile)}",
                            f"Start with one focused solution instead of more research tabs. {self._cta_line(profile)}",
                        ],
                    },
                    "production_notes": [
                        "Keep headlines distinct by formula: keyword, benefit, problem-solution, question.",
                        "Do not claim proof you cannot support on the landing page.",
                    ],
                    "why_this_should_work": "This RSA uses the landing-page promise directly so searchers get a fast, high-intent answer.",
                },
                {
                    "variant_id": "google_rsa_2",
                    "format": "Responsive Search Ad",
                    "archetype": "problem_solution_rsa",
                    "stage": "cold",
                    "hook_type": "problem_solution",
                    "hook_line": f"Still dealing with {self._creative_angle(targeting, 0, keyword).lower()}?",
                    "main_idea": "Turn the search problem into one clear next step.",
                    "copy_blocks": {
                        "headlines": [
                            f"Still dealing with {keyword.lower()} problems?",
                            f"Fix {keyword.lower()} faster",
                            f"{offer}",
                            f"Built for {audience}",
                            f"A simpler way to {keyword.lower()}",
                            f"Stop wasting time on slow tools",
                            f"Clearer results, less setup",
                            self._cta_line(profile),
                        ],
                        "descriptions": [
                            f"If the current way feels too slow or fragmented, {offer.lower()}. {self._cta_line(profile)}",
                            f"Use one focused solution built for {audience}. {self._cta_line(profile)}",
                            f"Search ad message and landing page promise stay tightly aligned so intent stays strong.",
                        ],
                    },
                    "production_notes": [
                        "Use this as a distinct angle, not a synonym rewrite of the first RSA.",
                    ],
                    "why_this_should_work": "A problem-solution RSA often wins when search demand is active but users still need a reason to switch.",
                    "remix_of": "google_rsa_1",
                },
            ],
        }

    def _youtube_creative_plan(
        self,
        product: Product,
        profile: dict[str, Any],
        reasoning: dict[str, Any],
        targeting: dict[str, Any],
    ) -> dict[str, Any]:
        offer = self._offer_line(product, reasoning)
        audience = self._primary_audience(profile, reasoning)
        angle = self._creative_angle(targeting, 0, "a frustrating old workflow")
        return {
            "channel": "youtube_ads",
            "objective": targeting.get("objective", "video_views"),
            "explanation": "YouTube needs one clear idea per asset. Hook fast, show the brand early, connect the problem to a short demo, then direct the viewer to one next action.",
            "creative_principles": [
                "Use the ABCD flow: attract, brand, connect, direct.",
                "Keep cold-audience scripts in the 15-30 second range.",
                "Make every script understandable on subtitles alone.",
            ],
            "next_actions": [
                "Pick one script and produce a single mobile-first cut first.",
                "Show the product or brand in the first 5-7 seconds.",
            ],
            "variants": [
                {
                    "variant_id": "youtube_story_1",
                    "format": "15-30 second video",
                    "archetype": "problem_solution_story",
                    "stage": "cold",
                    "hook_type": "viewer_situation",
                    "hook_line": f"You want {angle.lower()}, but the usual way takes too much effort, right?",
                    "hook_visual": "Open on the frustrating old workflow, then cut quickly to the product on a phone or laptop.",
                    "main_idea": offer,
                    "copy_blocks": {
                        "brand_moment_second": 4,
                        "cta_line": self._cta_line(profile),
                        "script_beats": [
                            "Attract: name the viewer's situation in the first line.",
                            f"Brand: mention the product by second 4 while showing the interface.",
                            f"Connect: show how {offer.lower()} removes the hard part for {audience}.",
                            f"Direct: {self._cta_line(profile)}",
                        ],
                    },
                    "production_notes": [
                        "Use one hook line and one benefit, not a list of features.",
                        "Caption the whole script and keep visuals vertical-first where possible.",
                    ],
                    "why_this_should_work": "This follows the standard YouTube hook-brand-connect-direct flow without asking the viewer to process too much.",
                },
                {
                    "variant_id": "youtube_demo_1",
                    "format": "15-30 second video",
                    "archetype": "before_after_demo",
                    "stage": "warm",
                    "hook_type": "pattern_interrupt",
                    "hook_line": "Here is the before and after in 20 seconds.",
                    "hook_visual": "Fast split-screen montage: messy old way first, cleaner product flow second.",
                    "main_idea": "Show the transformation visually instead of explaining it with heavy copy.",
                    "copy_blocks": {
                        "brand_moment_second": 3,
                        "cta_line": self._cta_line(profile),
                        "script_beats": [
                            "Attract: promise the before/after quickly.",
                            "Brand: show the product name and interface early.",
                            "Connect: let the visual transition carry the story.",
                            f"Direct: {self._cta_line(profile)}",
                        ],
                    },
                    "production_notes": [
                        "Use clear on-screen labels for 'before' and 'after'.",
                        "Do not overload this with feature narration.",
                    ],
                    "why_this_should_work": "This gives YouTube a visually legible transformation story that can still work on mute.",
                    "remix_of": "youtube_story_1",
                },
            ],
        }

    def _campaign_name(self, product: Product, channel_label: str) -> str:
        brand = self._brand_from_product(product)
        product_label = brand.title() if brand else self._humanize_product_type(self._infer_product_type(product, ""))
        return f"{product_label} | {channel_label} | Launch"

    def _adset_name(self, targeting: dict[str, Any]) -> str:
        geo = targeting.get("geo", [])
        geo_label = geo[0] if geo else "Core"
        return f"{geo_label} | Broad"

    def _ad_group_name(self, targeting: dict[str, Any]) -> str:
        keyword_themes = targeting.get("keyword_themes", [])
        return keyword_themes[0].title() if keyword_themes else "Core Intent"

    def _daily_budget_minor_units(self, monthly_budget: float, share: float) -> int:
        effective_share = share if share > 0 else 1.0
        daily_budget = max((monthly_budget * effective_share) / 30, 1.0)
        return max(int(round(daily_budget * 100)), 100)

    def _daily_budget_micros(self, monthly_budget: float, share: float) -> int:
        effective_share = share if share > 0 else 1.0
        daily_budget = max((monthly_budget * effective_share) / 30, 1.0)
        return int(round(daily_budget * 1_000_000))

    def _meta_api_objective(self, profile: dict[str, Any]) -> str:
        mapping = {
            "awareness": "OUTCOME_AWARENESS",
            "sales": "OUTCOME_SALES",
            "engagement": "OUTCOME_ENGAGEMENT",
            "app_promotion": "OUTCOME_APP_PROMOTION",
            "leads": "OUTCOME_LEADS",
        }
        return mapping.get(self._meta_objective(profile), "OUTCOME_TRAFFIC")

    def _meta_optimization_goal(self, profile: dict[str, Any]) -> str:
        if profile["cta_type"] == "download_app":
            return "APP_INSTALLS"
        if profile["primary_goal_next_30_days"] == "revenue":
            return "OFFSITE_CONVERSIONS"
        return "LINK_CLICKS"

    def _meta_call_to_action(self, profile: dict[str, Any]) -> str:
        if profile["cta_type"] == "download_app":
            return "INSTALL_MOBILE_APP"
        if profile["primary_goal_next_30_days"] == "revenue":
            return "SHOP_NOW"
        return "LEARN_MORE"

    def _meta_age_range(self, profile: dict[str, Any]) -> tuple[int, int]:
        if profile["audience_type"] in {"companies", "professionals"}:
            return (24, 55)
        if profile["product_type"] == "mobile_app":
            return (18, 40)
        return (18, 54)

    def _country_code(self, country: str) -> str:
        codes = {
            "Germany": "DE",
            "Austria": "AT",
            "Switzerland": "CH",
            "France": "FR",
            "Spain": "ES",
            "Italy": "IT",
            "Netherlands": "NL",
            "Belgium": "BE",
            "United Kingdom": "GB",
            "Ireland": "IE",
            "Portugal": "PT",
            "Poland": "PL",
            "Romania": "RO",
            "Sweden": "SE",
            "Norway": "NO",
            "Denmark": "DK",
            "Finland": "FI",
            "United States": "US",
            "Canada": "CA",
            "Australia": "AU",
            "New Zealand": "NZ",
        }
        return codes.get(country, country)

    def _offer_line(self, product: Product, reasoning: dict[str, Any]) -> str:
        usp = reasoning.get("usp") or ""
        if usp:
            return usp.rstrip(".")
        description = (product.product_description or "").strip()
        if description:
            return description.rstrip(".")
        return "A clearer way to solve the core problem"

    def _primary_audience(self, profile: dict[str, Any], reasoning: dict[str, Any]) -> str:
        audiences = reasoning.get("target_audiences", [])
        return audiences[0] if audiences else profile["audience"]

    def _creative_angle(self, targeting: dict[str, Any], index: int, fallback: str) -> str:
        angles = targeting.get("creative_angles", [])
        if index < len(angles):
            return str(angles[index])
        return fallback

    def _headline_from_offer(self, offer: str) -> str:
        words = offer.split()
        if len(words) <= 8:
            return offer
        return " ".join(words[:8])

    def _keyword_seed(self, targeting: dict[str, Any], product: Product) -> str:
        keyword_themes = targeting.get("keyword_themes", [])
        if keyword_themes:
            return str(keyword_themes[0]).title()
        category = product.category.replace("_", " ").strip()
        return category.title() if category else "Your category"

    def _cta_line(self, profile: dict[str, Any]) -> str:
        if profile["cta_type"] == "download_app":
            return "Install the app today."
        if profile["primary_goal_next_30_days"] == "revenue":
            return "See pricing and start now."
        if profile["primary_goal_next_30_days"] == "feedback_and_learning":
            return "Join the waitlist today."
        return "Start free today."
