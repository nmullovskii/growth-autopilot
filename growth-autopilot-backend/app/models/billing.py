from datetime import datetime
from typing import Literal

from pydantic import BaseModel

BillingReadinessStatus = Literal["ready", "warning", "blocked"]

NativeBillingPlatform = Literal["meta", "google_ads"]


class PlatformWallet(BaseModel):
    tenant_id: str
    credit_balance: float
    currency: str
    updated_at: datetime


class NativeBillingStatus(BaseModel):
    tenant_id: str
    platform: NativeBillingPlatform
    readiness_status: BillingReadinessStatus
    billing_mode: str | None = None
    payer_account_id: str | None = None
    issue_code: str | None = None
    issue_message: str | None = None
    available_funds_estimate: float | None = None
    currency: str | None = None
    last_checked_at: datetime


class SpendPlan(BaseModel):
    tenant_id: str
    playbook_run_id: str
    planned_meta_spend: float = 0.0
    planned_google_spend: float = 0.0
    planned_platform_credit_use: float = 0.0
    currency: str
    updated_at: datetime
