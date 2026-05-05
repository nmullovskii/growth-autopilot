from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.billing import NativeBillingStatus, PlatformWallet, SpendPlan
from ..models.channel_connections import ChannelConnectionRecord
from ..models.playbook import Playbook
from ..models.playbook_run import PlaybookRun
from .audit_service import create_audit_log


class BillingService:
    DEFAULT_PLATFORM_CREDITS = 500.0
    DEFAULT_CURRENCY = "EUR"

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_platform_wallet(self, tenant_id: uuid.UUID) -> PlatformWallet:
        return PlatformWallet(
            tenant_id=str(tenant_id),
            credit_balance=self.DEFAULT_PLATFORM_CREDITS,
            currency=self.DEFAULT_CURRENCY,
            updated_at=datetime.utcnow(),
        )

    async def get_native_statuses(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID | None = None,
    ) -> dict[str, NativeBillingStatus]:
        connections = await self._get_connections(tenant_id, product_id)
        meta = self._build_native_status(
            tenant_id=tenant_id,
            platform="meta",
            connection=next((conn for conn in connections if conn.channel_type == "meta_ads"), None),
        )
        google = self._build_native_status(
            tenant_id=tenant_id,
            platform="google_ads",
            connection=next((conn for conn in connections if conn.channel_type == "google_ads"), None),
        )
        return {"meta": meta, "google_ads": google}

    async def get_spend_plan(self, tenant_id: uuid.UUID, playbook_run_id: uuid.UUID) -> SpendPlan:
        run = await self._get_run(playbook_run_id, tenant_id)
        playbook = await self._get_playbook(run.playbook_id)
        return self._build_spend_plan(
            tenant_id=tenant_id,
            playbook_run_id=run.id,
            playbook=playbook,
            budget_total=run.budget_total,
        )

    async def check_readiness(
        self,
        *,
        tenant_id: uuid.UUID,
        playbook_id: uuid.UUID,
        product_id: uuid.UUID,
        budget_total: float,
        playbook_run_id: uuid.UUID | None = None,
        audit: bool = True,
    ) -> dict[str, object]:
        playbook = await self._get_playbook(playbook_id)
        wallet = await self.get_platform_wallet(tenant_id)
        native_statuses = await self.get_native_statuses(tenant_id, product_id)
        spend_plan = self._build_spend_plan(
            tenant_id=tenant_id,
            playbook_run_id=playbook_run_id or uuid.uuid4(),
            playbook=playbook,
            budget_total=budget_total,
        )

        blocking_issues: list[str] = []
        warnings: list[str] = []

        if wallet.credit_balance < spend_plan.planned_platform_credit_use:
            blocking_issues.append("Insufficient platform credits for the projected orchestration cost.")

        required_platforms = self._required_native_platforms(playbook)
        for platform in required_platforms:
            native = native_statuses[platform]
            if native.readiness_status == "blocked":
                label = "Meta billing" if platform == "meta" else "Google Ads billing"
                blocking_issues.append(f"{label} is blocked.")
            elif native.readiness_status == "warning" and native.issue_message:
                warnings.append(native.issue_message)

        checked_at = datetime.utcnow()

        if audit:
            await create_audit_log(
                self.db,
                tenant_id=tenant_id,
                playbook_run_id=playbook_run_id,
                event_type="billing_readiness_check",
                severity="info",
                details={
                    "playbook_id": str(playbook_id),
                    "product_id": str(product_id),
                    "budget_total": budget_total,
                    "blocking_issues": blocking_issues,
                    "warnings": warnings,
                },
            )

        return {
            "ready_to_launch": not blocking_issues,
            "blocking_issues": blocking_issues,
            "warnings": warnings,
            "projected_platform_credit_use": spend_plan.planned_platform_credit_use,
            "checked_at": checked_at,
            "platformCredits": wallet,
            "metaBilling": native_statuses["meta"],
            "googleBilling": native_statuses["google_ads"],
            "spendPlan": spend_plan,
        }

    async def _get_connections(
        self,
        tenant_id: uuid.UUID,
        product_id: uuid.UUID | None,
    ) -> list[ChannelConnectionRecord]:
        query = select(ChannelConnectionRecord).where(ChannelConnectionRecord.tenant_id == tenant_id)
        if product_id is not None:
            query = query.where(
                (ChannelConnectionRecord.product_id == product_id)
                | (ChannelConnectionRecord.product_id.is_(None))
            )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def _get_playbook(self, playbook_id: uuid.UUID) -> Playbook:
        result = await self.db.execute(select(Playbook).where(Playbook.id == playbook_id))
        playbook = result.scalar_one_or_none()
        if playbook is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playbook not found")
        return playbook

    async def _get_run(self, playbook_run_id: uuid.UUID, tenant_id: uuid.UUID) -> PlaybookRun:
        result = await self.db.execute(
            select(PlaybookRun).where(
                PlaybookRun.id == playbook_run_id,
                PlaybookRun.tenant_id == tenant_id,
            )
        )
        run = result.scalar_one_or_none()
        if run is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playbook run not found")
        return run

    def _build_native_status(
        self,
        *,
        tenant_id: uuid.UUID,
        platform: str,
        connection: ChannelConnectionRecord | None,
    ) -> NativeBillingStatus:
        if connection is None:
            return NativeBillingStatus(
                tenant_id=str(tenant_id),
                platform=platform,
                readiness_status="blocked",
                issue_code="not_connected",
                issue_message="No connected billing-ready account.",
                currency=self.DEFAULT_CURRENCY,
                last_checked_at=datetime.utcnow(),
            )

        details = connection.details or {}
        billing_configured = (
            bool(details.get("funding_source_details"))
            if platform == "meta"
            else bool(details.get("billing_configured"))
        )
        billing_mode = details.get("billing_mode")
        available_funds_estimate = details.get("available_funds_estimate")
        currency = details.get("currency") or self.DEFAULT_CURRENCY
        issue_code = details.get("billing_issue_code")
        issue_message = details.get("billing_issue_message")

        if not billing_configured:
            return NativeBillingStatus(
                tenant_id=str(tenant_id),
                platform=platform,
                readiness_status="blocked",
                billing_mode=billing_mode,
                payer_account_id=connection.external_account_id,
                issue_code=issue_code or "billing_not_configured",
                issue_message=issue_message or "Billing is not configured in the connected ad account.",
                available_funds_estimate=available_funds_estimate,
                currency=currency,
                last_checked_at=datetime.utcnow(),
            )

        if issue_message:
            return NativeBillingStatus(
                tenant_id=str(tenant_id),
                platform=platform,
                readiness_status="warning",
                billing_mode=billing_mode,
                payer_account_id=connection.external_account_id,
                issue_code=issue_code,
                issue_message=issue_message,
                available_funds_estimate=available_funds_estimate,
                currency=currency,
                last_checked_at=datetime.utcnow(),
            )

        return NativeBillingStatus(
            tenant_id=str(tenant_id),
            platform=platform,
            readiness_status="ready",
            billing_mode=billing_mode,
            payer_account_id=connection.external_account_id,
            available_funds_estimate=available_funds_estimate,
            currency=currency,
            last_checked_at=datetime.utcnow(),
        )

    def _build_spend_plan(
        self,
        *,
        tenant_id: uuid.UUID,
        playbook_run_id: uuid.UUID,
        playbook: Playbook,
        budget_total: float,
    ) -> SpendPlan:
        meta_slots = sum(1 for slot in playbook.slots if slot.type == "tofu_paid")
        google_slots = sum(1 for slot in playbook.slots if slot.type in {"search_paid", "video_paid"})
        paid_slot_total = meta_slots + google_slots

        planned_meta_spend = 0.0
        planned_google_spend = 0.0
        if paid_slot_total > 0:
            per_slot_budget = budget_total / paid_slot_total
            planned_meta_spend = per_slot_budget * meta_slots
            planned_google_spend = per_slot_budget * google_slots

        projected_platform_credit_use = round(max(25.0, len(playbook.slots) * 20.0), 2)

        return SpendPlan(
            tenant_id=str(tenant_id),
            playbook_run_id=str(playbook_run_id),
            planned_meta_spend=round(planned_meta_spend, 2),
            planned_google_spend=round(planned_google_spend, 2),
            planned_platform_credit_use=projected_platform_credit_use,
            currency=self.DEFAULT_CURRENCY,
            updated_at=datetime.utcnow(),
        )

    def _required_native_platforms(self, playbook: Playbook) -> set[str]:
        required: set[str] = set()
        for slot in playbook.slots:
            if slot.type == "tofu_paid":
                required.add("meta")
            if slot.type in {"search_paid", "video_paid"}:
                required.add("google_ads")
        return required
