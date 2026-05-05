import uuid
from datetime import datetime

from pydantic import BaseModel

from ..models.billing import NativeBillingStatus, PlatformWallet, SpendPlan


class BillingSnapshotResponse(BaseModel):
    platformCredits: PlatformWallet
    metaBilling: NativeBillingStatus
    googleBilling: NativeBillingStatus


class BillingReadinessCheckRequest(BaseModel):
    playbook_id: uuid.UUID | None = None
    playbook_run_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    budget_total: float | None = None


class BillingReadinessCheckResponse(BaseModel):
    ready_to_launch: bool
    blocking_issues: list[str]
    warnings: list[str]
    projected_platform_credit_use: float
    checked_at: datetime
    platformCredits: PlatformWallet
    metaBilling: NativeBillingStatus
    googleBilling: NativeBillingStatus
    spendPlan: SpendPlan | None = None
