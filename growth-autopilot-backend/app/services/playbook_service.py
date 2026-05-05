import uuid
from datetime import datetime
import logging
import hashlib
import json
import re
from typing import Any
import httpx
from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from ..config import settings
from ..models.channel_connections import ChannelConnectionRecord
from ..models.playbook import Playbook, Slot
from ..models.playbook_run import PlaybookRun
from ..models.product import Product
from ..schemas.playbook import PlaybookResponse
from ..schemas.playbook import PlaybookRunCreate, BudgetUpdate
from ..schemas.playbook import ReasoningCopilotRequest
from ..schemas.playbook import CreativePlanGenerateRequest
from .audit_service import create_audit_log
from .billing_service import BillingService
from .playbook_eligibility import PlaybookEligibilityService
from .playbook_recommender import PlaybookRecommenderService
from .product_reasoning import ProductReasoningService

logger = logging.getLogger(__name__)


class PlaybookService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.eligibility = PlaybookEligibilityService()
        self.recommender = PlaybookRecommenderService(self.eligibility)
        self.billing = BillingService(db)

    async def get_recommended(self, product_id: uuid.UUID, tenant_id: uuid.UUID) -> list[Playbook]:
        product = await self._get_product(product_id, tenant_id)
        playbooks_result = await self.db.execute(
            select(Playbook).where(Playbook.enabled == True).limit(10)
        )
        playbooks = list(playbooks_result.scalars().all())
        connections = await self._get_connections_for_product(tenant_id, product_id)
        return await self.recommender.sort_playbooks(product, playbooks, connections)

    async def get_recommendation(self, product_id: uuid.UUID, tenant_id: uuid.UUID) -> dict:
        product = await self._get_product(product_id, tenant_id)
        playbooks_result = await self.db.execute(select(Playbook).where(Playbook.enabled == True))
        playbooks = list(playbooks_result.scalars().all())
        connections = await self._get_connections_for_product(tenant_id, product_id)
        cache_key = self._recommendation_cache_key(product, playbooks, connections)

        cached = self._cached_recommendation(product, cache_key)
        if cached is not None:
            return cached

        recommendation = await self.recommender.recommend(product, playbooks, connections)
        product.onboarding_context = self._persistable_onboarding_context(product, recommendation)
        product.playbook_recommendation = self._persistable_recommendation(recommendation, cache_key)
        await self.db.flush()
        return recommendation

    async def generate_creative_plan(
        self,
        product_id: uuid.UUID,
        tenant_id: uuid.UUID,
        req: CreativePlanGenerateRequest,
    ) -> dict[str, Any]:
        product = await self._get_product(product_id, tenant_id)
        recommendation = await self.get_recommendation(product_id, tenant_id)
        creative_plan = recommendation.get("creative_plan", [])
        selected = set(req.selected_channels or [])
        base_plan = [
            item for item in creative_plan
            if not selected or item.get("channel") in selected
        ]

        generated = None
        if settings.openai_api_key and base_plan:
            generated = await self._openai_creative_plan(product, recommendation, base_plan, req)

        return {
            "product_id": product.id,
            "creative_plan": generated or base_plan,
            "mode": "llm" if generated else "fallback",
            "model": settings.openai_creative_model if generated else None,
        }

    async def copilot_recommendation(
        self,
        product_id: uuid.UUID,
        tenant_id: uuid.UUID,
        req: ReasoningCopilotRequest,
    ) -> dict[str, Any]:
        product = await self._get_product(product_id, tenant_id)
        playbooks_result = await self.db.execute(select(Playbook).where(Playbook.enabled == True))
        playbooks = list(playbooks_result.scalars().all())
        connections = await self._get_connections_for_product(tenant_id, product_id)
        cache_key = self._recommendation_cache_key(product, playbooks, connections)
        recommendation = await self.get_recommendation(product_id, tenant_id)
        current_response = self._persistable_recommendation(recommendation, cache_key)["_response"]
        mode = self._copilot_mode(req.prompt)

        if mode == "question":
            message = await self._copilot_question_response(product, current_response, req)
            return {
                "mode": "question",
                "message": message,
                "recommendation": None,
            }

        tuned = await self._copilot_edit_response(product, current_response, req)
        updated_response = self._apply_tuned_response(current_response, tuned, req)
        product.playbook_recommendation = self._persistable_recommendation(updated_response, cache_key)

        context = dict(product.onboarding_context or {})
        history = list(context.get("_reasoning_copilot_history", []))
        history.append(
            {
                "at": datetime.utcnow().isoformat(),
                "target_id": req.target_id,
                "scope": req.scope,
                "prompt": req.prompt,
                "mode": "edit",
            }
        )
        context["_reasoning_copilot_history"] = history[-30:]
        product.onboarding_context = context
        await self.db.flush()

        return {
            "mode": "edit",
            "message": tuned.get("reply") or "Saved the reasoning change.",
            "recommendation": updated_response,
        }

    async def get(self, playbook_id: uuid.UUID) -> Playbook:
        result = await self.db.execute(select(Playbook).where(Playbook.id == playbook_id))
        playbook = result.scalar_one_or_none()
        if not playbook:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playbook not found")
        return playbook

    async def prepare_run(self, playbook_id: uuid.UUID, tenant_id: uuid.UUID, product_id: uuid.UUID) -> PlaybookRun:
        playbook = await self.get(playbook_id)
        run = PlaybookRun(
            id=uuid.uuid4(),
            playbook_id=playbook.id,
            tenant_id=tenant_id,
            product_id=product_id,
            status="draft",
            budget_total=playbook.default_budget_min,
            started_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self.db.add(run)
        await self.db.flush()
        return run

    async def activate_run(self, req: PlaybookRunCreate, tenant_id: uuid.UUID) -> PlaybookRun:
        await self._assert_playbook_eligible(req.playbook_id, tenant_id, req.product_id)
        readiness = await self.billing.check_readiness(
            tenant_id=tenant_id,
            playbook_id=req.playbook_id,
            product_id=req.product_id,
            budget_total=req.budget_total,
            audit=True,
        )
        if not readiness["ready_to_launch"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Playbook launch is blocked by billing guardrails.",
            )
        run = PlaybookRun(
            id=uuid.uuid4(),
            playbook_id=req.playbook_id,
            tenant_id=tenant_id,
            product_id=req.product_id,
            status="active",
            goals=req.goals,
            budget_total=req.budget_total,
            budget_per_agent=req.budget_per_agent,
            run_metadata={
                "launch_warnings": readiness["warnings"],
                "platform_credit_projection": readiness["projected_platform_credit_use"],
                "spend_plan": readiness["spendPlan"].model_dump(mode="json"),
            },
            started_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self.db.add(run)
        await self.db.flush()
        await create_audit_log(
            self.db,
            tenant_id=tenant_id,
            playbook_run_id=run.id,
            event_type="campaign_launch",
            severity="info",
            details={"playbook_id": str(req.playbook_id), "budget_total": req.budget_total},
        )
        return run

    async def get_run(self, run_id: uuid.UUID, tenant_id: uuid.UUID) -> PlaybookRun:
        result = await self.db.execute(
            select(PlaybookRun).where(PlaybookRun.id == run_id, PlaybookRun.tenant_id == tenant_id)
        )
        run = result.scalar_one_or_none()
        if not run:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playbook run not found")
        return run

    async def pause_run(self, run_id: uuid.UUID, tenant_id: uuid.UUID) -> PlaybookRun:
        run = await self.get_run(run_id, tenant_id)
        run.status = "paused"
        run.updated_at = datetime.utcnow()
        await self.db.flush()
        await create_audit_log(
            self.db,
            tenant_id=tenant_id,
            playbook_run_id=run_id,
            event_type="playbook_run_paused",
            severity="info",
            details={"run_id": str(run_id)},
        )
        return run

    async def resume_run(self, run_id: uuid.UUID, tenant_id: uuid.UUID) -> PlaybookRun:
        run = await self.get_run(run_id, tenant_id)
        readiness = await self.billing.check_readiness(
            tenant_id=tenant_id,
            playbook_id=run.playbook_id,
            product_id=run.product_id,
            budget_total=run.budget_total,
            playbook_run_id=run.id,
            audit=False,
        )
        if not readiness["ready_to_launch"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Run cannot resume until billing blockers are cleared.",
            )
        run.status = "active"
        run.updated_at = datetime.utcnow()
        await self.db.flush()
        return run

    async def list_runs(self, tenant_id: uuid.UUID, product_id: uuid.UUID | None) -> list[PlaybookRun]:
        q = select(PlaybookRun).where(PlaybookRun.tenant_id == tenant_id)
        if product_id:
            q = q.where(PlaybookRun.product_id == product_id)
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def _get_product(self, product_id: uuid.UUID, tenant_id: uuid.UUID) -> Product:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return product

    async def _get_connections_for_product(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID,
    ) -> list[ChannelConnectionRecord]:
        try:
            result = await self.db.execute(
                select(ChannelConnectionRecord).where(
                    ChannelConnectionRecord.tenant_id == tenant_id,
                    (ChannelConnectionRecord.product_id == product_id)
                    | (ChannelConnectionRecord.product_id.is_(None)),
                )
            )
            return list(result.scalars().all())
        except ProgrammingError as exc:
            if "channel_connections" in str(exc).lower() and "does not exist" in str(exc).lower():
                logger.warning(
                    "channel_connections table is missing; returning empty connection set until migrations run"
                )
                return []
            raise

    async def _assert_playbook_eligible(
        self,
        playbook_id: uuid.UUID,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID,
    ) -> None:
        playbook = await self.get(playbook_id)
        await self._get_product(product_id, tenant_id)
        connections = await self._get_connections_for_product(tenant_id, product_id)
        eligibility = self.eligibility.evaluate_playbook(playbook, connections)
        if not eligibility.eligible:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=eligibility.blocking_issues[0]
                if eligibility.blocking_issues
                else "Playbook is not eligible for launch until channel setup is complete.",
            )

    def _copilot_mode(self, prompt: str) -> str:
        normalized = (prompt or "").strip().lower()
        question_starters = ("why", "how", "what", "which", "explain", "reason")
        if normalized.endswith("?") or normalized.startswith(question_starters):
            return "question"
        return "edit"

    async def _copilot_question_response(
        self,
        product: Product,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> str:
        if settings.openai_api_key:
            reply = await self._openai_copilot_question(product, recommendation, req)
            if reply:
                return reply
        return (
            f"The current {req.scope.lower()} is based on the saved product context, current recommendation, "
            f"and any live landing-page evidence available. Current input: {req.current_value}"
        )

    async def _copilot_edit_response(
        self,
        product: Product,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> dict[str, Any]:
        if settings.openai_api_key:
            reply = await self._openai_copilot_edit(product, recommendation, req)
            if reply:
                return reply
        return self._fallback_copilot_edit(recommendation, req)

    async def _openai_copilot_question(
        self,
        product: Product,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> str | None:
        payload = {
            "model": settings.openai_reasoning_model,
            "reasoning": {"effort": settings.openai_reasoning_effort},
            "instructions": (
                "You are a growth strategist explaining recommendation logic to a product user. "
                "Answer their question directly, briefly, and using only the supplied product and recommendation context."
            ),
            "input": self._copilot_prompt(product, recommendation, req),
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "reasoning_copilot_question",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {"reply": {"type": "string"}},
                        "required": ["reply"],
                    },
                }
            },
        }

        parsed = await self._post_openai_json(payload)
        return parsed.get("reply") if isinstance(parsed, dict) else None

    async def _openai_copilot_edit(
        self,
        product: Product,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> dict[str, Any] | None:
        payload = {
            "model": settings.openai_reasoning_model,
            "reasoning": {"effort": settings.openai_reasoning_effort},
            "instructions": (
                "You are a growth strategist editing an existing recommendation based on user instructions. "
                "Return only the fields that need to change as a patch. Keep unchanged fields out of the patch. "
                "Ground edits in the existing recommendation and user request. Distinguish between additive edits and full replacements. "
                "Do not copy raw user command phrasing into output fields. Return clean, user-facing values only. "
                "Do not invent unsupported channels."
            ),
            "input": self._copilot_prompt(product, recommendation, req),
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "reasoning_copilot_edit",
                    "strict": True,
                    "schema": self._copilot_edit_schema(),
                }
            },
        }

        parsed = await self._post_openai_json(payload)
        return parsed if isinstance(parsed, dict) else None

    async def _post_openai_json(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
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
            logger.warning("OpenAI copilot request failed: %s", exc)
            return None

        text = self._extract_response_text(response.json())
        if not text:
            return None
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None

    async def _openai_creative_plan(
        self,
        product: Product,
        recommendation: dict[str, Any],
        creative_plan: list[dict[str, Any]],
        req: CreativePlanGenerateRequest,
    ) -> list[dict[str, Any]] | None:
        payload = {
            "model": settings.openai_creative_model,
            "reasoning": {"effort": settings.openai_creative_effort},
            "instructions": (
                "You are a performance creative strategist. Generate channel-native creative plans only for the supplied channels. "
                "Meta should prioritize UGC, statics, and comparison formats. Google Search should produce strong RSA copy. "
                "YouTube should produce short ABCD-style scripts. "
                "When a channel would benefit from generated imagery or video production, set asset_generation_recommendation to "
                "'needs_image_model' or 'needs_video_model' and name the recommended model. "
                "Return clean structured JSON only. Keep claims truthful and avoid inventing proof."
            ),
            "input": json.dumps(
                {
                    "product": {
                        "type": product.type,
                        "category": product.category,
                        "primary_goal": product.primary_goal,
                        "growth_goal": product.growth_goal,
                        "monthly_budget": product.monthly_budget,
                        "product_url": product.product_url,
                        "product_description": product.product_description,
                        "onboarding_context": product.onboarding_context or {},
                    },
                    "recommendation_summary": recommendation.get("summary"),
                    "reasoning": recommendation.get("reasoning", {}),
                    "channel_targeting": recommendation.get("channel_targeting", []),
                    "base_creative_plan": creative_plan,
                    "user_prompt": req.prompt,
                },
                ensure_ascii=True,
            ),
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "creative_plan_generation",
                    "strict": True,
                    "schema": self._creative_plan_generation_schema(),
                }
            },
        }

        parsed = await self._post_openai_json(payload)
        if not isinstance(parsed, dict):
            return None
        plans = parsed.get("creative_plan")
        return plans if isinstance(plans, list) else None

    def _creative_plan_generation_schema(self) -> dict[str, Any]:
        variant_schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "variant_id": {"type": "string"},
                "format": {"type": "string"},
                "archetype": {"type": "string"},
                "stage": {"type": "string"},
                "hook_type": {"type": "string"},
                "hook_line": {"type": "string"},
                "hook_visual": {"type": ["string", "null"]},
                "main_idea": {"type": "string"},
                "copy_blocks": {"type": "object", "additionalProperties": True},
                "production_notes": {"type": "array", "items": {"type": "string"}},
                "why_this_should_work": {"type": "string"},
                "remix_of": {"type": ["string", "null"]},
            },
            "required": [
                "variant_id", "format", "archetype", "stage", "hook_type", "hook_line",
                "hook_visual", "main_idea", "copy_blocks", "production_notes",
                "why_this_should_work", "remix_of",
            ],
        }
        plan_schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "channel": {"type": "string", "enum": ["meta_ads", "google_ads", "youtube_ads"]},
                "objective": {"type": "string"},
                "explanation": {"type": "string"},
                "asset_generation_recommendation": {
                    "type": "string",
                    "enum": ["text_only", "needs_image_model", "needs_video_model"],
                },
                "recommended_model": {"type": ["string", "null"]},
                "asset_brief": {"type": ["string", "null"]},
                "creative_principles": {"type": "array", "items": {"type": "string"}},
                "next_actions": {"type": "array", "items": {"type": "string"}},
                "variants": {"type": "array", "items": variant_schema},
            },
            "required": [
                "channel", "objective", "explanation", "asset_generation_recommendation",
                "recommended_model", "asset_brief", "creative_principles", "next_actions", "variants",
            ],
        }
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "creative_plan": {"type": "array", "items": plan_schema},
            },
            "required": ["creative_plan"],
        }

    def _copilot_prompt(
        self,
        product: Product,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> str:
        payload = {
            "product": {
                "type": product.type,
                "category": product.category,
                "primary_goal": product.primary_goal,
                "growth_goal": product.growth_goal,
                "monthly_budget": product.monthly_budget,
                "product_url": product.product_url,
                "product_description": product.product_description,
            },
            "target": {
                "id": req.target_id,
                "scope": req.scope,
                "current_value": req.current_value,
            },
            "current_recommendation": recommendation,
            "user_prompt": req.prompt,
        }
        return json.dumps(payload, ensure_ascii=True)

    def _copilot_edit_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "reply": {"type": "string"},
                "patch": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "product_text": {"type": "string"},
                        "usp": {"type": "string"},
                        "positioning": {"type": "string"},
                        "landing_page_assessment": {"type": "string"},
                        "budget_assessment": {"type": "string"},
                        "target_audiences": {"type": "array", "items": {"type": "string"}},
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
                        "channel_targeting": {
                            "type": "array",
                            "items": {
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
                            },
                        },
                        "summary": {"type": "string"},
                        "confirmation_prompt": {"type": "string"},
                    },
                    "required": [],
                },
            },
            "required": ["reply", "patch"],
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

    def _fallback_copilot_edit(
        self,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> dict[str, Any]:
        prompt = req.prompt.strip()
        patch: dict[str, Any] = {}
        target_id = req.target_id
        intent = self._copilot_edit_intent(prompt)
        reasoning = recommendation.get("reasoning", {})

        if target_id == "product":
            current_summary = reasoning.get("landing_evidence", {}).get("summary") or ""
            current_usp = reasoning.get("usp") or ""
            cleaned = self._clean_copy_instruction(prompt)
            patch["product_text"] = self._merge_copy_value(current_summary, cleaned, intent)
            if cleaned:
                patch["usp"] = self._merge_copy_value(current_usp, cleaned, intent)
        elif target_id == "audience_focus":
            patch["target_audiences"] = self._merge_list_by_intent(
                reasoning.get("target_audiences", []),
                self._parse_audience_items(prompt),
                intent,
            )
        elif target_id == "recommended_channels":
            patch["recommended_channels"] = self._parse_channel_reasons(
                prompt,
                reasoning.get("recommended_channels", []),
                intent,
            )
        elif target_id.endswith("_audience"):
            channel = target_id.rsplit("_", 1)[0]
            current_targeting = next(
                (item for item in recommendation.get("channel_targeting", []) if item.get("channel") == channel),
                {},
            )
            patch["channel_targeting"] = self._patched_channel_targeting(
                recommendation,
                channel,
                {
                    "audiences": self._merge_list_by_intent(
                        current_targeting.get("audiences", []),
                        self._parse_audience_items(prompt),
                        intent,
                    )
                },
            )
        elif target_id.endswith("_geo"):
            channel = target_id.rsplit("_", 1)[0]
            current_targeting = next(
                (item for item in recommendation.get("channel_targeting", []) if item.get("channel") == channel),
                {},
            )
            patch["channel_targeting"] = self._patched_channel_targeting(
                recommendation,
                channel,
                self._parse_geo_patch(prompt, current_targeting.get("geo", []), intent),
            )
        elif target_id.endswith("_signal"):
            channel = target_id.rsplit("_", 1)[0]
            current_targeting = next(
                (item for item in recommendation.get("channel_targeting", []) if item.get("channel") == channel),
                {},
            )
            patch["channel_targeting"] = self._patched_channel_targeting(
                recommendation,
                channel,
                {
                    "keyword_themes": self._merge_list_by_intent(
                        current_targeting.get("keyword_themes", []),
                        self._parse_signal_items(prompt),
                        intent,
                    )
                },
            )

        return {
            "reply": f"Saved your change for {req.scope.lower()}.",
            "patch": patch,
        }

    def _apply_tuned_response(
        self,
        recommendation: dict[str, Any],
        tuned: dict[str, Any],
        req: ReasoningCopilotRequest,
    ) -> dict[str, Any]:
        updated = json.loads(json.dumps(recommendation))
        patch = self._normalize_copilot_patch(recommendation, req, tuned.get("patch") or {})
        reasoning = updated.setdefault("reasoning", {})
        landing_evidence = reasoning.setdefault("landing_evidence", {})

        if patch.get("product_text"):
            landing_evidence["summary"] = patch["product_text"]
            reasoning["landing_page_assessment"] = patch.get("landing_page_assessment") or patch["product_text"]
        if patch.get("usp"):
            reasoning["usp"] = patch["usp"]
        if patch.get("positioning"):
            reasoning["positioning"] = patch["positioning"]
        if patch.get("landing_page_assessment"):
            reasoning["landing_page_assessment"] = patch["landing_page_assessment"]
        if patch.get("budget_assessment"):
            reasoning["budget_assessment"] = patch["budget_assessment"]
        if patch.get("target_audiences"):
            reasoning["target_audiences"] = patch["target_audiences"]
        if patch.get("recommended_channels"):
            reasoning["recommended_channels"] = patch["recommended_channels"]
        if patch.get("channel_targeting"):
            updated["channel_targeting"] = patch["channel_targeting"]
        if patch.get("summary"):
            updated["summary"] = patch["summary"]
        if patch.get("confirmation_prompt"):
            updated["confirmation_prompt"] = patch["confirmation_prompt"]

        updated["channel_targeting"] = self._aligned_channel_targeting(
            updated.get("channel_targeting", []),
            reasoning.get("recommended_channels", []),
        )
        updated["channels"] = self._synchronize_channels(
            updated.get("channels", []),
            reasoning.get("recommended_channels", []),
            updated.get("channel_targeting", []),
        )
        if not patch.get("summary"):
            updated["summary"] = self._rebuild_summary_from_reasoning(updated)
        if not patch.get("confirmation_prompt"):
            updated["confirmation_prompt"] = (
                tuned.get("reply")
                or f"Updated {req.scope.lower()} based on your instruction."
            )
        return updated

    def _aligned_channel_targeting(
        self,
        channel_targeting: list[dict[str, Any]],
        recommended_channels: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        by_channel = {item["channel"]: item for item in channel_targeting if item.get("channel")}
        ordered: list[dict[str, Any]] = []
        for item in recommended_channels:
            channel = item.get("channel")
            if not channel:
                continue
            if channel in by_channel:
                ordered.append(by_channel[channel])
            else:
                ordered.append(
                    {
                        "channel": channel,
                        "objective": "optimize",
                        "audiences": [],
                        "geo": [],
                        "language": "English",
                        "bidding_strategy": "lowest_cost",
                        "keyword_themes": [],
                        "creative_angles": [],
                        "explanation": item.get("reason", ""),
                    }
                )
        return ordered or channel_targeting

    def _synchronize_channels(
        self,
        current_channels: list[dict[str, Any]],
        recommended_channels: list[dict[str, Any]],
        channel_targeting: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        by_channel = {item.get("channel"): item for item in current_channels if item.get("channel")}
        targeting_by_channel = {item.get("channel"): item for item in channel_targeting if item.get("channel")}
        synchronized: list[dict[str, Any]] = []

        for item in recommended_channels:
            channel = item.get("channel")
            if not channel:
                continue
            current = by_channel.get(channel, {})
            targeting = targeting_by_channel.get(channel, {})
            synchronized.append(
                {
                    "channel": channel,
                    "role": current.get("role") or self._default_channel_role(channel),
                    "objective": targeting.get("objective") or current.get("objective") or "optimize",
                    "success_metric": current.get("success_metric") or "conversion",
                    "explanation": targeting.get("explanation") or item.get("reason") or current.get("explanation") or "",
                }
            )
        return synchronized or current_channels

    def _default_channel_role(self, channel: str) -> str:
        if channel == "meta_ads":
            return "demand creation"
        if channel == "google_ads":
            return "intent capture"
        return "video demand"

    def _rebuild_summary_from_reasoning(self, recommendation: dict[str, Any]) -> str:
        reasoning = recommendation.get("reasoning", {})
        channels = ", ".join(
            item.get("channel", "").replace("_", " ")
            for item in reasoning.get("recommended_channels", [])
            if item.get("channel")
        )
        audiences = ", ".join(reasoning.get("target_audiences", [])[:2])
        objective = reasoning.get("primary_objective", "optimize").replace("_", " ")
        return (
            f"Focus on {objective} for {audiences or 'the selected audience'}"
            + (f", using {channels}." if channels else ".")
        )

    def _normalize_copilot_patch(
        self,
        recommendation: dict[str, Any],
        req: ReasoningCopilotRequest,
        patch: dict[str, Any],
    ) -> dict[str, Any]:
        normalized = dict(patch)
        target_id = req.target_id
        intent = self._copilot_edit_intent(req.prompt)
        reasoning = recommendation.get("reasoning", {})

        if target_id == "product":
            cleaned = self._clean_copy_instruction(
                normalized.get("product_text")
                or normalized.get("usp")
                or req.prompt
            )
            current_summary = reasoning.get("landing_evidence", {}).get("summary") or ""
            current_usp = reasoning.get("usp") or ""
            normalized["product_text"] = self._merge_copy_value(current_summary, cleaned, intent)
            normalized["usp"] = self._merge_copy_value(current_usp, cleaned, intent)

        if "target_audiences" in normalized:
            normalized["target_audiences"] = self._merge_list_by_intent(
                reasoning.get("target_audiences", []),
                self._clean_list_items(normalized.get("target_audiences", [])),
                intent,
            )

        if "recommended_channels" in normalized:
            normalized["recommended_channels"] = self._normalize_recommended_channels(
                reasoning.get("recommended_channels", []),
                normalized.get("recommended_channels", []),
                intent,
            )

        if "channel_targeting" in normalized:
            normalized["channel_targeting"] = self._normalize_channel_targeting_patch(
                recommendation.get("channel_targeting", []),
                normalized.get("channel_targeting", []),
                intent,
            )

        return normalized

    def _copilot_edit_intent(self, prompt: str) -> str:
        lowered = (prompt or "").lower()
        if any(token in lowered for token in ("replace", "overwrite", "instead", "switch", "remove current", "only", "change to", "set to")):
            return "replace"
        if any(token in lowered for token in ("too", "also", "add", "include", "plus", "append", "along with", "keep current")):
            return "add"
        return "replace"

    def _clean_copy_instruction(self, prompt: str) -> str:
        text = (prompt or "").strip()
        substitutions = [
            r"^(please\s+)?(set|add|include|append|change|replace|update|make|use|switch)\s+",
            r"\s+(too|also|please)$",
            r"\s+(for|into)\s+this$",
        ]
        cleaned = text
        for pattern in substitutions:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.strip(" .,:;-")
        if cleaned and cleaned[0].islower():
            cleaned = cleaned[0].upper() + cleaned[1:]
        return cleaned

    def _merge_copy_value(self, current: str, incoming: str, intent: str) -> str:
        if not incoming:
            return current
        if intent == "add" and current:
            if incoming.lower() in current.lower():
                return current
            separator = " " if current.endswith((".", "!", "?")) else ". "
            return f"{current}{separator}{incoming}"
        return incoming

    def _merge_list_by_intent(self, current: list[str], incoming: list[str], intent: str) -> list[str]:
        incoming_clean = self._clean_list_items(incoming)
        if not incoming_clean:
            return current
        if intent == "add":
            return list(dict.fromkeys([*current, *incoming_clean]))
        return incoming_clean

    def _clean_list_items(self, items: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in items:
            value = self._clean_copy_instruction(str(item))
            value = value.strip(" .,:;-")
            if not value:
                continue
            if value.lower() in {"set", "add", "include", "replace", "update", "too", "also"}:
                continue
            cleaned.append(value)
        return cleaned[:8]

    def _parse_audience_items(self, prompt: str) -> list[str]:
        candidates = self._parse_list_prompt(prompt)
        return self._clean_list_items(candidates)

    def _parse_signal_items(self, prompt: str) -> list[str]:
        candidates = self._parse_list_prompt(prompt)
        return self._clean_list_items(candidates)

    def _normalize_recommended_channels(
        self,
        current_channels: list[dict[str, Any]],
        incoming_channels: list[dict[str, Any]],
        intent: str,
    ) -> list[dict[str, Any]]:
        current_by_channel = {
            item.get("channel"): item
            for item in current_channels
            if item.get("channel")
        }
        incoming_ordered = [
            item for item in incoming_channels
            if item.get("channel") in {"meta_ads", "google_ads", "youtube_ads"}
        ]
        if not incoming_ordered:
            return current_channels

        if intent == "add":
            merged = list(current_channels)
            existing = {item.get("channel") for item in current_channels}
            for item in incoming_ordered:
                if item.get("channel") in existing:
                    continue
                merged.append(
                    {
                        "channel": item["channel"],
                        "reason": item.get("reason") or "Added based on user instruction.",
                    }
                )
            return merged

        return [
            {
                "channel": item["channel"],
                "reason": item.get("reason")
                or current_by_channel.get(item["channel"], {}).get("reason")
                or "Updated based on user instruction.",
            }
            for item in incoming_ordered
        ]

    def _normalize_channel_targeting_patch(
        self,
        current_targeting: list[dict[str, Any]],
        incoming_targeting: list[dict[str, Any]],
        intent: str,
    ) -> list[dict[str, Any]]:
        current_by_channel = {
            item.get("channel"): json.loads(json.dumps(item))
            for item in current_targeting
            if item.get("channel")
        }
        next_targeting: list[dict[str, Any]] = []

        for incoming in incoming_targeting:
            channel = incoming.get("channel")
            if not channel:
                continue
            base = current_by_channel.get(channel, {})
            merged = {**base, **incoming}
            if "audiences" in incoming:
                merged["audiences"] = self._merge_list_by_intent(
                    base.get("audiences", []),
                    incoming.get("audiences", []),
                    intent,
                )
            if "geo" in incoming:
                merged["geo"] = self._merge_list_by_intent(
                    base.get("geo", []),
                    incoming.get("geo", []),
                    intent,
                )
            if "keyword_themes" in incoming:
                merged["keyword_themes"] = self._merge_list_by_intent(
                    base.get("keyword_themes", []),
                    incoming.get("keyword_themes", []),
                    intent,
                )
            if "creative_angles" in incoming:
                merged["creative_angles"] = self._merge_list_by_intent(
                    base.get("creative_angles", []),
                    incoming.get("creative_angles", []),
                    intent,
                )
            next_targeting.append(merged)

        return next_targeting or current_targeting

    def _parse_list_prompt(self, prompt: str) -> list[str]:
        cleaned = [
            item.strip(" .")
            for item in prompt.replace("\n", ",").split(",")
            if item.strip(" .")
        ]
        return cleaned[:6]

    def _parse_channel_reasons(
        self,
        prompt: str,
        current_channels: list[dict[str, Any]],
        intent: str,
    ) -> list[dict[str, Any]]:
        normalized = prompt.lower()
        ordered: list[str] = []
        for channel in ("meta_ads", "google_ads", "youtube_ads"):
            label = channel.replace("_ads", "").replace("_", " ")
            if channel in normalized or label in normalized:
                ordered.append(channel)
        if not ordered:
            return current_channels

        current_by_channel = {item.get("channel"): item for item in current_channels if item.get("channel")}
        incoming = [
            {
                "channel": channel,
                "reason": (
                    current_by_channel.get(channel, {}).get("reason")
                    if intent == "add"
                    else "Updated based on user instruction."
                ) or "Updated based on user instruction.",
            }
            for channel in ordered
        ]
        return self._normalize_recommended_channels(current_channels, incoming, intent)

    def _patched_channel_targeting(
        self,
        recommendation: dict[str, Any],
        channel: str,
        patch: dict[str, Any],
    ) -> list[dict[str, Any]]:
        current = json.loads(json.dumps(recommendation.get("channel_targeting", [])))
        for item in current:
            if item.get("channel") == channel:
                item.update({key: value for key, value in patch.items() if value})
        return current

    def _parse_geo_patch(self, prompt: str, current_geo: list[str] | None = None, intent: str = "replace") -> dict[str, Any]:
        language = None
        lowered = prompt.lower()
        for candidate in ("english", "german", "french", "spanish", "italian", "dutch"):
            if candidate in lowered:
                language = candidate.capitalize()
                break

        known_geos = [
            "Germany", "Austria", "Switzerland", "France", "Spain", "Italy", "Netherlands",
            "Belgium", "United Kingdom", "Ireland", "Portugal", "Poland", "Czech Republic",
            "Romania", "Bulgaria", "Hungary", "Sweden", "Norway", "Denmark", "Finland",
            "United States", "Canada", "Australia", "New Zealand",
        ]
        geo = [
            country
            for country in known_geos
            if country.lower() in lowered
        ]

        if not geo:
            geo = self._parse_list_prompt(prompt.split("language")[0].strip())
            geo = [item for item in geo if len(item.split()) <= 3]

        geo = self._merge_list_by_intent(current_geo or [], geo, intent)

        return {
            "geo": geo,
            **({"language": language} if language else {}),
        }

    def _cached_recommendation(self, product: Product, cache_key: str) -> dict | None:
        stored = product.playbook_recommendation or {}
        if stored.get("_cache_key") != cache_key:
            return None
        response = stored.get("_response")
        return response if isinstance(response, dict) else None

    def _recommendation_cache_key(
        self,
        product: Product,
        playbooks: list[Playbook],
        connections: list[ChannelConnectionRecord],
    ) -> str:
        payload = {
            "reasoning_runtime": {
                "engine_version": ProductReasoningService.ENGINE_VERSION,
                "openai_enabled": bool(settings.openai_api_key),
                "openai_model": settings.openai_reasoning_model,
                "openai_effort": settings.openai_reasoning_effort,
            },
            "product": {
                "id": str(product.id),
                "type": product.type,
                "category": product.category,
                "platforms": product.platforms,
                "primary_goal": product.primary_goal,
                "product_url": product.product_url,
                "product_description": product.product_description,
                "growth_goal": product.growth_goal,
                "monthly_budget": product.monthly_budget,
                "onboarding_context": self._sanitized_onboarding_context(product.onboarding_context or {}),
            },
            "playbooks": [
                {
                    "id": str(playbook.id),
                    "name": playbook.name,
                    "enabled": playbook.enabled,
                    "slots": [
                        {
                            "id": str(slot.id),
                            "position": slot.position,
                            "type": slot.type,
                            "metric": slot.metric,
                            "input_schema": slot.input_schema,
                            "output_schema": slot.output_schema,
                        }
                        for slot in playbook.slots
                    ],
                }
                for playbook in playbooks
            ],
            "connections": [
                {
                    "product_id": str(connection.product_id) if connection.product_id else None,
                    "channel_type": connection.channel_type,
                    "status": connection.status,
                    "execution_mode": connection.execution_mode,
                    "details": connection.details,
                    "warnings": connection.warnings,
                    "startup_owned": connection.startup_owned,
                }
                for connection in connections
            ],
        }
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return digest

    def _sanitized_onboarding_context(self, context: dict) -> dict:
        return {
            key: value
            for key, value in context.items()
            if not str(key).startswith("_")
        }

    def _persistable_recommendation(self, recommendation: dict, cache_key: str) -> dict:
        recommended = recommendation["recommended_playbook"]
        recommended_playbook = recommended["playbook"]
        response = {
            "product_id": str(recommendation["product_id"]),
            "profile": recommendation["profile"],
            "reasoning": recommendation["reasoning"],
            "recommended_playbook": self._serializable_candidate(recommended),
            "alternates": [
                self._serializable_candidate(candidate) for candidate in recommendation["alternates"]
            ],
            "channels": recommendation["channels"],
            "slots": recommendation["slots"],
            "initial_budget_split": recommendation["initial_budget_split"],
            "targeting": recommendation["targeting"],
            "channel_targeting": recommendation["channel_targeting"],
            "onboarding_steps": recommendation.get("onboarding_steps", []),
            "campaign_setup": recommendation.get("campaign_setup", []),
            "creative_plan": recommendation.get("creative_plan", []),
            "summary": recommendation["summary"],
            "confirmation_prompt": recommendation["confirmation_prompt"],
            "explanations": recommendation["explanations"],
            "launch_ready": recommendation["launch_ready"],
        }
        return {
            "_cache_key": cache_key,
            "_generated_at": datetime.utcnow().isoformat(),
            "_response": response,
            "reasoning_mode": recommendation["explanations"].get("reasoning_mode", "fallback"),
            "reasoning_engine_version": recommendation["explanations"].get("reasoning_engine_version", "unknown"),
            "playbook_id": str(self._playbook_field(recommended_playbook, "id")),
            "playbook_name": self._playbook_field(recommended_playbook, "name"),
            "summary": recommendation["summary"],
            "launch_ready": recommendation["launch_ready"],
            "profile": recommendation["profile"],
            "reasoning": recommendation["reasoning"],
            "targeting": recommendation["targeting"],
            "channel_targeting": recommendation["channel_targeting"],
            "onboarding_steps": recommendation.get("onboarding_steps", []),
            "campaign_setup": recommendation.get("campaign_setup", []),
            "creative_plan": recommendation.get("creative_plan", []),
            "channels": recommendation["channels"],
            "slots": recommendation["slots"],
            "initial_budget_split": recommendation["initial_budget_split"],
            "alternates": [
                {
                    "playbook_id": str(self._playbook_field(candidate["playbook"], "id")),
                    "playbook_name": self._playbook_field(candidate["playbook"], "name"),
                    "score": candidate["score"],
                    "eligible": candidate["eligible"],
                }
                for candidate in recommendation["alternates"]
            ],
        }

    def _persistable_onboarding_context(self, product: Product, recommendation: dict) -> dict:
        current = dict(product.onboarding_context or {})
        landing_evidence = recommendation.get("reasoning", {}).get("landing_evidence", {})
        if isinstance(landing_evidence, dict) and landing_evidence.get("fetched"):
            current["_retrieved_landing_evidence"] = landing_evidence
        return current

    def _serializable_candidate(self, candidate: dict) -> dict:
        return {
            "playbook": PlaybookResponse.model_validate(candidate["playbook"]).model_dump(mode="json"),
            "score": candidate["score"],
            "eligible": candidate["eligible"],
            "channels": candidate["channels"],
            "fit_reason": candidate["fit_reason"],
            "blocking_issues": candidate.get("blocking_issues", []),
            "warnings": candidate.get("warnings", []),
        }

    def _playbook_field(self, playbook: Any, field: str) -> Any:
        if isinstance(playbook, dict):
            return playbook.get(field)
        return getattr(playbook, field)
