from __future__ import annotations

import json
import logging
import re
from collections import Counter
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

import httpx

from ..config import settings
from ..models.product import Product

logger = logging.getLogger(__name__)


STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "your", "you", "are", "our",
    "into", "have", "has", "will", "more", "than", "their", "about", "best", "get",
    "use", "using", "build", "made", "make", "page", "home", "free", "start", "www",
}


class _LandingPageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.meta: dict[str, str] = {}
        self.h1: list[str] = []
        self.h2: list[str] = []
        self.h3: list[str] = []
        self.paragraphs: list[str] = []
        self.buttons: list[str] = []
        self.links: list[str] = []
        self._current_tag: str | None = None
        self._current_attrs: dict[str, str] = {}
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): (value or "") for key, value in attrs}
        self._current_tag = tag.lower()
        self._current_attrs = attrs_dict
        self._buffer = []
        if self._current_tag == "meta":
            name = attrs_dict.get("name", "").lower()
            prop = attrs_dict.get("property", "").lower()
            content = attrs_dict.get("content", "").strip()
            if content and (name or prop):
                self.meta[name or prop] = content

    def handle_data(self, data: str) -> None:
        if self._current_tag:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        text = _clean_text(" ".join(self._buffer))
        if not text:
            self._current_tag = None
            self._current_attrs = {}
            self._buffer = []
            return

        if tag == "title":
            self.title = text
        elif tag == "h1":
            self.h1.append(text)
        elif tag == "h2":
            self.h2.append(text)
        elif tag == "h3":
            self.h3.append(text)
        elif tag == "p":
            self.paragraphs.append(text)
        elif tag == "button":
            self.buttons.append(text)
        elif tag == "a":
            href = self._current_attrs.get("href", "")
            if href and not href.startswith("#"):
                self.links.append(text)

        self._current_tag = None
        self._current_attrs = {}
        self._buffer = []


def _clean_text(value: str) -> str:
    text = unescape(value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _first_non_empty(*values: str | None) -> str:
    for value in values:
        cleaned = _clean_text(value or "")
        if cleaned:
            return cleaned
    return ""


class ProductReasoningService:
    ENGINE_VERSION = "2026-05-05-llm-v2"
    SUPPORTED_OBJECTIVES: list[dict[str, str]] = [
        {"id": "test_cpa", "label": "Test CPA", "description": "Validate acquisition efficiency against a real conversion target."},
        {"id": "drive_signups", "label": "Drive Signups Or Installs", "description": "Maximize first-conversion volume such as signups, installs, or free trials."},
        {"id": "drive_revenue", "label": "Drive Revenue", "description": "Push for purchases or qualified pipeline where the product and tracking are ready."},
        {"id": "grow_awareness", "label": "Grow Awareness", "description": "Expand top-of-funnel reach when the category or product still needs discovery."},
        {"id": "build_brand", "label": "Build Brand", "description": "Improve message recall and distinctiveness through repeated, memorable exposure."},
        {"id": "grow_audience", "label": "Grow Audience", "description": "Create retargetable attention and audience pools before hard response optimization."},
        {"id": "validate_positioning", "label": "Validate Positioning", "description": "Test whether the promise, audience, and message are compelling enough."},
        {"id": "learn_demand", "label": "Learn Demand", "description": "Use paid channels to measure search pull, market language, and audience intent."},
    ]

    async def analyze(self, product: Product) -> dict[str, Any]:
        context = product.onboarding_context or {}
        landing = await self._landing_signals(product)
        full_text = " ".join(
            str(value)
            for value in [
                product.type,
                product.category,
                product.primary_goal,
                product.product_description,
                product.growth_goal,
                context.get("audience"),
                context.get("usp"),
                context.get("positioning"),
                landing["title"],
                landing["hero"],
                landing["summary"],
                " ".join(landing["supporting_points"]),
                " ".join(landing["ctas"]),
                " ".join(context.get("key_features", []) or []),
                " ".join(context.get("benefits", []) or []),
            ]
            if value
        ).lower()

        fallback = self._build_fallback_reasoning(product, context, full_text, landing)
        llm_reasoning = await self._llm_reason(product, context, full_text, landing, fallback)
        if llm_reasoning:
            merged = dict(fallback)
            merged.update(llm_reasoning)
            result = self._normalize_reasoning_result(merged, fallback)
            result["_meta"] = {"reasoning_mode": "llm", "engine_version": self.ENGINE_VERSION}
            return result
        fallback["_meta"] = {"reasoning_mode": "fallback", "engine_version": self.ENGINE_VERSION}
        return fallback

    def _build_fallback_reasoning(
        self,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        landing: dict[str, Any],
    ) -> dict[str, Any]:
        budget = float(product.monthly_budget or 0.0)
        maturity = self._infer_maturity(product, full_text, landing, budget)
        audience = self._target_audiences(context, full_text, landing)
        positioning = self._positioning(product, context, full_text, audience, landing)
        usp = self._usp(product, context, landing)
        primary_objective = self._primary_objective(product, context, full_text, maturity, budget, landing)
        budget_assessment = self._budget_assessment(budget, primary_objective)
        creative_readiness = self._creative_readiness(context, landing)
        recommended_channels = self._recommend_channels(
            product=product,
            full_text=full_text,
            maturity=maturity,
            primary_objective=primary_objective,
            budget=budget,
            creative_readiness=creative_readiness,
            landing=landing,
        )
        targeting = self._targeting_plan(
            product=product,
            context=context,
            full_text=full_text,
            primary_objective=primary_objective,
            channels=recommended_channels,
            audience=audience,
            landing=landing,
        )
        return {
            "landing_page_assessment": landing["assessment"],
            "landing_evidence": {
                "url": landing["url"],
                "fetched": landing["fetched"],
                "title": landing["title"],
                "hero": landing["hero"],
                "summary": landing["summary"],
                "ctas": landing["ctas"][:4],
                "supporting_points": landing["supporting_points"][:4],
                "fetch_error": landing["fetch_error"],
            },
            "maturity": maturity,
            "usp": usp,
            "positioning": positioning,
            "target_audiences": audience,
            "primary_objective": primary_objective,
            "objective_options": list(self.SUPPORTED_OBJECTIVES),
            "budget_assessment": budget_assessment,
            "creative_readiness": creative_readiness,
            "channel_rationale": self._channel_rationale(recommended_channels, primary_objective, landing),
            "recommended_channels": recommended_channels,
            "channel_targeting": targeting,
            "risks": self._risks(maturity, primary_objective, creative_readiness, budget, landing),
        }

    async def _llm_reason(
        self,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        landing: dict[str, Any],
        fallback: dict[str, Any],
    ) -> dict[str, Any] | None:
        if not settings.openai_api_key:
            return None

        payload = {
            "model": settings.openai_reasoning_model,
            "reasoning": {"effort": settings.openai_reasoning_effort},
            "instructions": (
                "You are a senior growth strategist. Analyze the provided product and landing-page evidence. "
                "Return only structured JSON that is concrete, non-generic, and grounded in the supplied evidence. "
                "Do not invent channels beyond meta_ads, google_ads, youtube_ads. "
                "If evidence is weak, say so directly in the text fields instead of hallucinating specifics."
            ),
            "input": self._build_llm_prompt(product, context, full_text, landing, fallback),
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "product_reasoning",
                    "strict": True,
                    "schema": self._llm_schema(),
                }
            },
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers={
                        "Authorization": f"Bearer {settings.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
        except Exception as exc:
            logger.warning("OpenAI reasoning request failed; using fallback reasoning: %s", exc)
            return None

        text = self._extract_response_text(response.json())
        if not text:
            logger.warning("OpenAI reasoning response did not contain extractable text; using fallback reasoning")
            return None
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("OpenAI reasoning response was not valid JSON; using fallback reasoning: %s", exc)
            return None
        return parsed if isinstance(parsed, dict) else None

    def _build_llm_prompt(
        self,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        landing: dict[str, Any],
        fallback: dict[str, Any],
    ) -> str:
        evidence = {
            "product": {
                "type": product.type,
                "category": product.category,
                "primary_goal": product.primary_goal,
                "growth_goal": product.growth_goal,
                "monthly_budget": product.monthly_budget,
                "product_url": product.product_url,
                "product_description": product.product_description,
            },
            "onboarding_context": context,
            "landing": {
                "fetched": landing["fetched"],
                "fetch_error": landing["fetch_error"],
                "title": landing["title"],
                "hero": landing["hero"],
                "summary": landing["summary"],
                "supporting_points": landing["supporting_points"],
                "ctas": landing["ctas"],
                "audience_clues": landing["audience_clues"],
                "keyword_themes": landing["keyword_themes"],
                "assessment": landing["assessment"],
            },
            "fallback_baseline": fallback,
            "full_text_corpus": full_text,
        }
        return (
            "Analyze this product and produce a real, evidence-based growth reasoning decision before channel setup.\n"
            "Use the live landing-page evidence when available. If the page fetch failed, rely on the remaining evidence and say that clearly.\n\n"
            f"{json.dumps(evidence, ensure_ascii=True)}"
        )

    def _llm_schema(self) -> dict[str, Any]:
        channel_targeting_schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "channel": {"type": "string", "enum": ["meta_ads", "google_ads", "youtube_ads"]},
                "objective": {"type": "string"},
                "audiences": {"type": "array", "items": {"type": "string"}},
                "geo": {"type": "array", "items": {"type": "string"}},
                "language": {"type": "string"},
                "bidding_strategy": {"type": "string"},
                "keyword_themes": {"type": "array", "items": {"type": "string"}},
                "creative_angles": {"type": "array", "items": {"type": "string"}},
                "explanation": {"type": "string"},
            },
            "required": [
                "channel", "objective", "audiences", "geo", "language",
                "bidding_strategy", "keyword_themes", "creative_angles", "explanation",
            ],
        }
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "landing_page_assessment": {"type": "string"},
                "maturity": {"type": "string"},
                "usp": {"type": "string"},
                "positioning": {"type": "string"},
                "target_audiences": {"type": "array", "items": {"type": "string"}},
                "primary_objective": {
                    "type": "string",
                    "enum": [
                        "test_cpa", "drive_signups", "drive_revenue", "grow_awareness",
                        "build_brand", "grow_audience", "validate_positioning", "learn_demand",
                    ],
                },
                "objective_options": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "id": {"type": "string"},
                            "label": {"type": "string"},
                            "description": {"type": "string"},
                        },
                        "required": ["id", "label", "description"],
                    },
                },
                "budget_assessment": {"type": "string"},
                "creative_readiness": {"type": "string"},
                "channel_rationale": {"type": "string"},
                "recommended_channels": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "channel": {"type": "string", "enum": ["meta_ads", "google_ads", "youtube_ads"]},
                            "reason": {"type": "string"},
                        },
                        "required": ["channel", "reason"],
                    },
                },
                "channel_targeting": {"type": "array", "items": channel_targeting_schema},
                "risks": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "landing_page_assessment", "maturity", "usp", "positioning", "target_audiences",
                "primary_objective", "objective_options", "budget_assessment", "creative_readiness",
                "channel_rationale", "recommended_channels", "channel_targeting", "risks",
            ],
        }

    def _extract_response_text(self, payload: dict[str, Any]) -> str:
        if isinstance(payload.get("output_text"), str) and payload["output_text"].strip():
            return payload["output_text"].strip()
        output = payload.get("output") or []
        for item in output:
            if item.get("type") != "message":
                continue
            for content in item.get("content", []):
                text = content.get("text")
                if isinstance(text, str) and text.strip():
                    return text.strip()
        return ""

    def _normalize_reasoning_result(self, reasoning: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
        merged = dict(fallback)
        merged.update(reasoning)
        if not merged.get("objective_options"):
            merged["objective_options"] = list(self.SUPPORTED_OBJECTIVES)
        if not isinstance(merged.get("recommended_channels"), list):
            merged["recommended_channels"] = fallback["recommended_channels"]
        if not isinstance(merged.get("channel_targeting"), list):
            merged["channel_targeting"] = fallback["channel_targeting"]
        if not isinstance(merged.get("target_audiences"), list):
            merged["target_audiences"] = fallback["target_audiences"]
        if not isinstance(merged.get("risks"), list):
            merged["risks"] = fallback["risks"]
        return merged

    async def _landing_signals(self, product: Product) -> dict[str, Any]:
        context = product.onboarding_context or {}
        raw_url = product.product_url or context.get("website_url") or context.get("landing_url")
        url = self._normalize_fetch_url(raw_url)
        cached_parser_data = self._cached_landing_evidence(context, url)
        parser_data = cached_parser_data or (await self._fetch_and_parse(url) if url else None)
        parser_data = self._normalize_parser_data(parser_data)

        hero = _first_non_empty(
            context.get("landing_page_headline"),
            parser_data["hero"],
            product.product_description,
        )
        summary = _first_non_empty(
            context.get("landing_page_summary"),
            parser_data["summary"],
            product.product_description,
        )
        title = _first_non_empty(
            parser_data["title"],
            context.get("landing_page_headline"),
            self._brand_from_product(product),
        )
        ctas = list(dict.fromkeys(parser_data["ctas"] + self._context_ctas(context)))
        supporting_points = list(
            dict.fromkeys(
                parser_data["supporting_points"]
                + [str(item).strip() for item in context.get("benefits", []) or [] if str(item).strip()]
            )
        )[:6]
        audience_clues = list(dict.fromkeys(parser_data["audience_clues"] + self._context_audience_clues(context)))[:6]
        keyword_themes = parser_data["keyword_themes"][:8]

        if cached_parser_data and parser_data["fetched"]:
            assessment = (
                f"Using saved landing-page evidence for {parser_data['final_url'] or url}. "
                f"Title: {title or 'n/a'}. Hero message: {hero or 'n/a'}."
            )
        elif parser_data["fetched"]:
            assessment = (
                f"Fetched live landing-page evidence from {parser_data['final_url']}. "
                f"Title: {title or 'n/a'}. Hero message: {hero or 'n/a'}."
            )
        elif url:
            assessment = (
                "A product URL is present, but the live page could not be fetched in this environment. "
                "Reasoning falls back to stored product and onboarding inputs."
            )
        else:
            assessment = "No product URL is stored yet, so reasoning relies on product metadata only."

        return {
            "url": url,
            "title": title,
            "hero": hero,
            "summary": summary,
            "supporting_points": supporting_points,
            "ctas": ctas,
            "audience_clues": audience_clues,
            "keyword_themes": keyword_themes,
            "assessment": assessment,
            "fetched": parser_data["fetched"],
            "fetch_error": parser_data["fetch_error"],
        }

    async def _fetch_and_parse(self, url: str) -> dict[str, Any]:
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            return {"fetched": False, "fetch_error": "invalid_url"}

        try:
            async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "GrowthAutopilotBot/1.0"})
                response.raise_for_status()
        except Exception as exc:
            return {"fetched": False, "fetch_error": str(exc)}

        parser = _LandingPageParser()
        parser.feed(response.text)

        title = _first_non_empty(
            parser.meta.get("og:title"),
            parser.meta.get("twitter:title"),
            parser.title,
            parser.h1[0] if parser.h1 else "",
        )
        summary = _first_non_empty(
            parser.meta.get("description"),
            parser.meta.get("og:description"),
            parser.meta.get("twitter:description"),
            parser.paragraphs[0] if parser.paragraphs else "",
        )
        hero = _first_non_empty(parser.h1[0] if parser.h1 else "", title)
        supporting_points = [text for text in (parser.h2 + parser.h3 + parser.paragraphs[1:4]) if text][:6]
        ctas = self._extract_ctas(parser.buttons + parser.links)
        visible_text = " ".join([title, summary, hero, *supporting_points, *ctas]).lower()

        return {
            "fetched": True,
            "fetch_error": None,
            "final_url": str(response.url),
            "title": title,
            "summary": summary,
            "hero": hero,
            "supporting_points": supporting_points,
            "ctas": ctas,
            "audience_clues": self._extract_audience_clues(visible_text),
            "keyword_themes": self._extract_keyword_themes(visible_text),
        }

    def _normalize_parser_data(self, parser_data: dict[str, Any] | None) -> dict[str, Any]:
        base = {
            "fetched": False,
            "fetch_error": None,
            "final_url": None,
            "title": "",
            "summary": "",
            "hero": "",
            "supporting_points": [],
            "ctas": [],
            "audience_clues": [],
            "keyword_themes": [],
        }
        if not parser_data:
            return base
        normalized = dict(base)
        normalized.update(parser_data)
        return normalized

    def _cached_landing_evidence(self, context: dict[str, Any], url: str | None) -> dict[str, Any] | None:
        cached = context.get("_retrieved_landing_evidence")
        if not isinstance(cached, dict):
            return None
        cached_url = self._normalize_fetch_url(cached.get("final_url") or cached.get("url"))
        if not cached_url or cached_url != url:
            return None
        if not cached.get("fetched"):
            return None
        return cached

    def _normalize_fetch_url(self, value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        candidate = value.strip()
        if not candidate:
            return None
        if candidate.startswith(("http://", "https://")):
            return candidate
        if candidate.startswith("//"):
            return f"https:{candidate}"
        if " " in candidate:
            return None
        if "." in candidate and not candidate.startswith(("/", "#")):
            return f"https://{candidate}"
        return None

    def _extract_ctas(self, values: list[str]) -> list[str]:
        action_words = ("start", "try", "book", "schedule", "sign up", "get", "join", "request", "watch", "install", "buy")
        ctas: list[str] = []
        for value in values:
            cleaned = _clean_text(value)
            if cleaned and any(word in cleaned.lower() for word in action_words):
                ctas.append(cleaned)
        return list(dict.fromkeys(ctas))[:6]

    def _extract_audience_clues(self, text: str) -> list[str]:
        clues: list[str] = []
        patterns = [
            r"\bfor ([a-z0-9 ,&\-]{3,60})",
            r"\bbuilt for ([a-z0-9 ,&\-]{3,60})",
            r"\bhelps ([a-z0-9 ,&\-]{3,60})",
        ]
        for pattern in patterns:
            for match in re.findall(pattern, text):
                cleaned = _clean_text(match)
                if cleaned and cleaned not in clues:
                    clues.append(cleaned)
        return clues[:5]

    def _extract_keyword_themes(self, text: str) -> list[str]:
        tokens = re.findall(r"[a-z][a-z0-9\-]{2,}", text.lower())
        counts = Counter(token for token in tokens if token not in STOPWORDS)
        return [token.replace("-", " ") for token, _ in counts.most_common(8)]

    def _context_ctas(self, context: dict[str, Any]) -> list[str]:
        values = context.get("cta_examples") or context.get("ctas") or []
        return [str(value).strip() for value in values if str(value).strip()]

    def _context_audience_clues(self, context: dict[str, Any]) -> list[str]:
        values = context.get("target_audiences") or context.get("icp_segments") or []
        return [str(value).strip() for value in values if str(value).strip()]

    def _infer_maturity(self, product: Product, full_text: str, landing: dict[str, Any], budget: float) -> str:
        context = product.onboarding_context or {}
        explicit = context.get("product_stage") or context.get("maturity")
        if explicit:
            return str(explicit)
        if any(token in full_text for token in ["waitlist", "coming soon", "beta", "early access"]):
            return "pre_launch"
        if any(token in " ".join(landing["ctas"]).lower() for token in ["book demo", "contact sales", "request demo", "get started"]):
            return "post_launch"
        if any(token in full_text for token in ["trusted by", "customers", "teams", "case study", "pricing"]):
            return "scaling" if budget >= 3000 else "post_launch"
        if not landing["fetched"] and budget < 1000:
            return "pre_launch"
        return "post_launch"

    def _target_audiences(self, context: dict[str, Any], full_text: str, landing: dict[str, Any]) -> list[str]:
        explicit = context.get("target_audiences") or context.get("icp_segments") or []
        audiences = [str(item).strip() for item in explicit if str(item).strip()]
        if audiences:
            return audiences[:4]

        derived = [value for value in landing["audience_clues"] if len(value.split()) <= 8]
        if derived:
            return derived[:4]

        if any(token in full_text for token in ["team", "sales", "recruiter", "founder", "marketer", "business"]):
            return ["high-intent professionals and business buyers"]
        if any(token in full_text for token in ["student", "teacher", "parent", "creator", "gamer"]):
            return ["consumer audience segments with clear identity traits"]
        return ["broad in-market users who match the core problem"]

    def _positioning(
        self,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        audience: list[str],
        landing: dict[str, Any],
    ) -> str:
        if context.get("positioning"):
            return str(context["positioning"])
        promise = landing["hero"] or landing["title"] or self._brand_from_product(product) or "The product"
        support = landing["summary"] or ", ".join(landing["supporting_points"][:2])
        return f"{promise} is positioned for {audience[0]}. Supporting message: {support or 'not enough live copy was found'}."

    def _usp(self, product: Product, context: dict[str, Any], landing: dict[str, Any]) -> str:
        explicit = context.get("usp") or context.get("unique_value_prop")
        if explicit:
            return str(explicit)
        points = [landing["hero"], landing["summary"], *landing["supporting_points"]]
        meaningful = [point for point in points if point]
        if meaningful:
            return " | ".join(meaningful[:2])
        return f"USP falls back to the {product.category.replace('_', ' ')} category because live evidence was thin."

    def _primary_objective(
        self,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        maturity: str,
        budget: float,
        landing: dict[str, Any],
    ) -> str:
        goal = str(context.get("growth_objective") or context.get("goal") or product.growth_goal or product.primary_goal or "").lower()
        ctas = " ".join(landing["ctas"]).lower()
        if any(token in goal for token in ["brand", "awareness"]):
            return "grow_awareness"
        if "audience" in goal:
            return "grow_audience"
        if any(token in goal for token in ["revenue", "sales", "purchase", "pipeline"]):
            return "drive_revenue"
        if any(token in goal for token in ["position", "message", "fit"]):
            return "validate_positioning"
        if any(token in goal for token in ["cpa", "cac", "efficiency"]):
            return "test_cpa"
        if any(token in ctas for token in ["book demo", "contact sales", "request demo", "talk to sales"]):
            return "drive_revenue"
        if any(token in ctas for token in ["join waitlist", "request access", "coming soon"]):
            return "validate_positioning"
        if maturity == "pre_launch":
            return "validate_positioning" if budget < 1000 else "grow_awareness"
        if any(token in full_text for token in ["pricing", "buy", "purchase", "plans"]):
            return "drive_revenue"
        if budget < 1000:
            return "test_cpa"
        return "drive_signups"

    def _budget_assessment(self, budget: float, primary_objective: str) -> str:
        if budget <= 0:
            return "No monthly budget is set yet, so the recommendation should be treated as exploratory."
        if budget < 1000:
            return "Budget is tight, so the plan should prove one channel before attempting a broader mix."
        if budget < 3000:
            return "Budget supports one primary channel plus a supporting intent-capture or validation channel."
        if primary_objective in {"grow_awareness", "build_brand"} and budget < 5000:
            return "Awareness is possible, but YouTube only makes sense if the product already has usable video creative."
        return "Budget supports a more deliberate channel mix and stronger learning loops."

    def _creative_readiness(self, context: dict[str, Any], landing: dict[str, Any]) -> str:
        assets = context.get("creative_assets") or context.get("available_assets") or []
        has_video_asset = any("video" in str(asset).lower() for asset in assets)
        page_mentions_video = any(token in " ".join(landing["supporting_points"]).lower() for token in ["watch", "video", "demo"])
        if has_video_asset or page_mentions_video:
            return "video_ready"
        if landing["hero"] or landing["summary"]:
            return "static_ready"
        return "low"

    def _recommend_channels(
        self,
        *,
        product: Product,
        full_text: str,
        maturity: str,
        primary_objective: str,
        budget: float,
        creative_readiness: str,
        landing: dict[str, Any],
    ) -> list[dict[str, str]]:
        channels: list[dict[str, str]] = []
        is_b2b = any(token in full_text for token in ["b2b", "enterprise", "teams", "business", "demo", "sales"])
        has_search_demand = bool(landing["keyword_themes"]) or any(
            token in full_text for token in ["software", "tool", "platform", "solution", "compare", "pricing"]
        )
        wants_meta = product.type == "mobile_app" or not is_b2b or primary_objective in {"grow_awareness", "grow_audience", "drive_signups", "test_cpa"}
        wants_google = is_b2b or has_search_demand or primary_objective in {"drive_revenue", "test_cpa", "learn_demand", "validate_positioning"}
        wants_youtube = budget >= 2500 and creative_readiness == "video_ready" and primary_objective in {"grow_awareness", "build_brand", "grow_audience", "drive_signups"}

        if wants_meta:
            reason = (
                f"Meta fits because the live message '{landing['hero'] or landing['title']}' needs broad creative testing."
                if landing["hero"] or landing["title"]
                else "Meta fits because the product likely benefits from broad audience testing and fast creative feedback."
            )
            channels.append({"channel": "meta_ads", "reason": reason})
        if wants_google:
            reason = (
                f"Google fits because the page language suggests searchable demand around {', '.join(landing['keyword_themes'][:3])}."
                if landing["keyword_themes"]
                else "Google fits because the offer looks intent-driven enough to test search and demand capture."
            )
            channels.append({"channel": "google_ads", "reason": reason})
        if wants_youtube:
            channels.append(
                {
                    "channel": "youtube_ads",
                    "reason": "YouTube is justified because the product appears to have enough narrative or demo potential for video distribution.",
                }
            )

        if budget < 1000 and len(channels) > 1:
            return channels[:1]
        if maturity == "pre_launch" and primary_objective == "validate_positioning":
            return [item for item in channels if item["channel"] in {"meta_ads", "google_ads"}][:1] or channels[:1]
        return channels[:3]

    def _targeting_plan(
        self,
        *,
        product: Product,
        context: dict[str, Any],
        full_text: str,
        primary_objective: str,
        channels: list[dict[str, str]],
        audience: list[str],
        landing: dict[str, Any],
    ) -> list[dict[str, Any]]:
        countries = self._infer_geo(product, context)
        language = self._infer_language(product, context, full_text)
        keyword_themes = self._keyword_themes(product, context, audience, landing)
        creative_angles = self._creative_angles(primary_objective, landing)
        plans: list[dict[str, Any]] = []

        for item in channels:
            channel = item["channel"]
            if channel == "meta_ads":
                plans.append(
                    {
                        "channel": channel,
                        "objective": self._meta_objective(primary_objective, product),
                        "audiences": audience,
                        "geo": countries,
                        "language": language,
                        "bidding_strategy": "start broad around the inferred audience, then tighten only after creative and conversion signal appear",
                        "keyword_themes": [],
                        "creative_angles": creative_angles,
                        "explanation": f"Meta targeting starts from audience hypotheses found in the landing page and tests them against broad delivery.",
                    }
                )
            elif channel == "google_ads":
                plans.append(
                    {
                        "channel": channel,
                        "objective": "conversions" if primary_objective == "drive_revenue" else "qualified_clicks_then_conversions",
                        "audiences": ["problem-aware searchers and high-intent category demand"],
                        "geo": countries,
                        "language": language,
                        "bidding_strategy": "launch with exact and phrase match around proven page language, then migrate to stronger conversion bidding once signal quality is good",
                        "keyword_themes": keyword_themes,
                        "creative_angles": creative_angles[:2],
                        "explanation": "Google targeting is derived from the words the landing page already uses to describe the problem and offer.",
                    }
                )
            elif channel == "youtube_ads":
                plans.append(
                    {
                        "channel": channel,
                        "objective": "video_views" if primary_objective in {"grow_awareness", "build_brand", "grow_audience"} else "video_action",
                        "audiences": audience,
                        "geo": countries,
                        "language": language,
                        "bidding_strategy": "optimize first for efficient qualified reach, then introduce stronger action goals once view-through and site behaviour justify it",
                        "keyword_themes": keyword_themes[:3],
                        "creative_angles": creative_angles,
                        "explanation": "YouTube should convert the live page promise into a short demo, proof, or transformation story.",
                    }
                )
        return plans

    def _channel_rationale(self, channels: list[dict[str, str]], primary_objective: str, landing: dict[str, Any]) -> str:
        labels = ", ".join(item["channel"] for item in channels)
        proof = landing["hero"] or landing["title"] or "the current product inputs"
        return f"Recommended channels are {labels} because they best match the objective {primary_objective} and the live offer signal '{proof}'."

    def _risks(
        self,
        maturity: str,
        primary_objective: str,
        creative_readiness: str,
        budget: float,
        landing: dict[str, Any],
    ) -> list[str]:
        risks: list[str] = []
        if not landing["fetched"] and landing["url"]:
            risks.append("The live landing page could not be fetched, so reasoning is less evidence-backed than intended.")
        if maturity == "pre_launch":
            risks.append("Pre-launch products should prioritize message learning before over-optimizing around CPA.")
        if creative_readiness == "low":
            risks.append("Creative readiness looks low, so Meta and YouTube recommendations may underperform until assets improve.")
        if budget < 1000 and primary_objective in {"grow_awareness", "build_brand"}:
            risks.append("The current monthly budget is light for sustained awareness or brand-led goals.")
        return risks

    def _infer_geo(self, product: Product, context: dict[str, Any]) -> list[str]:
        explicit = context.get("primary_geo") or context.get("countries")
        if isinstance(explicit, list) and explicit:
            return [str(item) for item in explicit[:5]]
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

    def _infer_language(self, product: Product, context: dict[str, Any], full_text: str) -> str:
        if context.get("primary_language"):
            return str(context["primary_language"])
        if context.get("language"):
            return str(context["language"])
        if any(token in full_text for token in ["deutsch", "german"]):
            return "German"
        if any(token in full_text for token in ["francais", "french"]):
            return "French"
        return "English"

    def _keyword_themes(
        self,
        product: Product,
        context: dict[str, Any],
        audience: list[str],
        landing: dict[str, Any],
    ) -> list[str]:
        explicit = context.get("seed_keywords") or context.get("keyword_themes") or []
        if explicit:
            return [str(item).strip() for item in explicit[:6] if str(item).strip()]
        if landing["keyword_themes"]:
            return landing["keyword_themes"][:6]
        category = product.category.replace("_", " ").strip()
        brand = self._brand_from_product(product)
        fallback = [
            f"{category} software" if category else "",
            f"{category} app" if category else "",
            f"{category} for {audience[0]}",
            brand or "",
        ]
        return [value for value in fallback if value][:5]

    def _creative_angles(self, primary_objective: str, landing: dict[str, Any]) -> list[str]:
        live_angles = [landing["hero"], landing["summary"], *landing["supporting_points"]]
        cleaned = [value for value in live_angles if value][:4]
        if cleaned:
            return cleaned
        if primary_objective in {"grow_awareness", "build_brand"}:
            return [
                "problem agitation with a memorable hook",
                "clear before-and-after transformation",
                "proof-led narrative with customer or founder credibility",
            ]
        return [
            "core pain point to promised outcome",
            "demo of the fastest path to value",
            "proof point close to the CTA",
        ]

    def _meta_objective(self, primary_objective: str, product: Product) -> str:
        if primary_objective in {"grow_awareness", "build_brand", "grow_audience"}:
            return "awareness"
        if primary_objective == "drive_revenue":
            return "sales"
        if product.type == "mobile_app":
            return "app_promotion"
        return "leads"

    def _brand_from_product(self, product: Product) -> str | None:
        url = product.product_url or product.store_links.get("web") or ""
        host = urlparse(url).hostname or ""
        parts = [part for part in host.split(".") if part and part not in {"www", "com", "co", "app", "io"}]
        if parts:
            return parts[0].replace("-", " ")
        return None
