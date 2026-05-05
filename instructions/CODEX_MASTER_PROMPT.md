# Growth Autopilot — Codex Master Build Prompt (v1)

This is the single, end-to-end instruction for an AI code generator to scaffold the full **Growth Autopilot** platform. Follow every section in order. Do not skip sections. Do not add features not listed. Do not add placeholder comments — write real, working code for every file.

---

## 0. Context and constraints

**Product:** Growth Autopilot — a two-sided AI growth platform for EU B2C mobile apps.

**Two user roles:**
- **Startup** — connects their app, picks a playbook (e.g., "Reddit + Meta"), sets budget, clicks Start.
- **Author** — builds and publishes slot-compatible agents that plug into playbooks and earn based on performance.

**v1 scope:** Daily-batch orchestration (not streaming). Three channels: Reddit (organic), Meta Ads (paid), Email (lifecycle). Two playbooks pre-seeded. No live marketplace UI — startups see curated playbooks only.

**Hard constraints:**
- Backend: Python 3.11+, FastAPI, LangGraph, SQLAlchemy 2.x, Pydantic v2, Redis, PostgreSQL.
- Frontend: Next.js 14 (App Router), TypeScript, Tailwind CSS, React Query v5, shadcn/ui components.
- Agent SDK: separate installable Python package.
- All agent code runs in isolated Kubernetes pods.
- EU AI Act compliance: full audit logging, risk registry, post-market monitoring.
- Never expose raw API credentials to agent code — proxied tools only.

---

## 1. Repository and folder structure

Create three top-level directories:

```
growth-autopilot-backend/
growth-autopilot-frontend/
agent-sdk/
```

### 1.1 Backend (`growth-autopilot-backend/`)

```
growth-autopilot-backend/
├── alembic/
│   ├── env.py
│   └── versions/
│       └── 0001_initial.py
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app factory
│   ├── config.py                  # Settings via pydantic-settings
│   ├── database.py                # SQLAlchemy async engine + session
│   ├── redis_client.py
│   │
│   ├── models/                    # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── tenant.py
│   │   ├── product.py
│   │   ├── playbook.py
│   │   ├── agent_spec.py
│   │   ├── playbook_run.py
│   │   ├── action_log.py
│   │   ├── audit_log.py
│   │   ├── billing_event.py
│   │   ├── risk_registry.py
│   │   ├── agent_run_metrics.py
│   │   └── playbook_run_metrics.py
│   │
│   ├── schemas/                   # Pydantic schemas (request/response)
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── tenant.py
│   │   ├── product.py
│   │   ├── playbook.py
│   │   ├── agent.py
│   │   ├── playbook_run.py
│   │   └── metrics.py
│   │
│   ├── routers/                   # FastAPI routers
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── products.py
│   │   ├── playbooks.py
│   │   ├── agents.py
│   │   ├── playbook_runs.py
│   │   ├── channels.py
│   │   └── metrics.py
│   │
│   ├── services/                  # Business logic
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── playbook_service.py
│   │   ├── agent_service.py
│   │   ├── review_pipeline.py
│   │   ├── billing_service.py
│   │   ├── scoring_service.py
│   │   └── post_market_monitor.py
│   │
│   ├── orchestrator/              # LangGraph orchestration engine
│   │   ├── __init__.py
│   │   ├── state.py               # PlaybookState dataclass
│   │   ├── graph_builder.py       # PlaybookGraphBuilder
│   │   ├── nodes/
│   │   │   ├── __init__.py
│   │   │   ├── load_context.py
│   │   │   ├── agent_node.py
│   │   │   ├── optimizer_node.py
│   │   │   └── hitl_node.py
│   │   └── scheduler.py           # APScheduler daily trigger
│   │
│   ├── policies/                  # PolicyEngine + PolicyBundles
│   │   ├── __init__.py
│   │   ├── engine.py
│   │   ├── reddit_policy.py
│   │   ├── meta_policy.py
│   │   └── email_policy.py
│   │
│   ├── security/
│   │   ├── __init__.py
│   │   ├── auth.py                # JWT + OAuth helpers
│   │   ├── rbac.py
│   │   └── supply_chain.py        # Agent code scanning
│   │
│   └── telemetry/
│       ├── __init__.py
│       └── otel.py                # OpenTelemetry setup
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_playbooks.py
│   ├── test_orchestrator.py
│   ├── test_policies.py
│   └── test_scoring.py
│
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

### 1.2 Frontend (`growth-autopilot-frontend/`)

```
growth-autopilot-frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx             # Root layout: sidebar + topbar shell
│   │   ├── page.tsx               # Landing / role selector (S0/A0)
│   │   ├── (auth)/
│   │   │   ├── signup/page.tsx    # S1/A1 unified signup
│   │   │   └── login/page.tsx
│   │   ├── (startup)/
│   │   │   ├── onboarding/page.tsx  # S2–S10 wizard
│   │   │   └── dashboard/
│   │   │       ├── page.tsx         # S11 live dashboard
│   │   │       └── [runId]/page.tsx
│   │   └── (author)/
│   │       ├── onboarding/page.tsx  # A2–A11 wizard
│   │       └── agents/
│   │           ├── page.tsx         # A12 my agents list
│   │           └── [agentId]/page.tsx  # A13–A15 detail tabs
│   │
│   ├── components/
│   │   ├── shell/
│   │   │   ├── Sidebar.tsx
│   │   │   ├── Topbar.tsx
│   │   │   └── AppShell.tsx
│   │   ├── ui/                    # shadcn primitives re-exported with brand tokens
│   │   │   ├── Button.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Table.tsx
│   │   │   ├── Modal.tsx
│   │   │   ├── Slider.tsx
│   │   │   └── Tabs.tsx
│   │   ├── metrics/
│   │   │   ├── MetricCard.tsx
│   │   │   ├── SpendChart.tsx
│   │   │   └── AgentTable.tsx
│   │   ├── playbook/
│   │   │   ├── PlaybookCard.tsx
│   │   │   └── SlotTimeline.tsx
│   │   ├── agent/
│   │   │   ├── AgentTemplateCard.tsx
│   │   │   ├── SandboxResults.tsx
│   │   │   └── PolicyChecklist.tsx
│   │   └── wizard/
│   │       ├── StepIndicator.tsx
│   │       └── WizardLayout.tsx
│   │
│   ├── lib/
│   │   ├── api.ts                 # Typed API client (fetch wrappers)
│   │   ├── auth.ts                # Auth helpers
│   │   └── utils.ts
│   │
│   ├── hooks/
│   │   ├── usePlaybookRun.ts
│   │   ├── useAgentMetrics.ts
│   │   └── usePolling.ts
│   │
│   ├── styles/
│   │   └── globals.css            # Design tokens as CSS variables
│   │
│   └── types/
│       └── index.ts               # Shared TypeScript types
│
├── tailwind.config.ts
├── next.config.ts
├── tsconfig.json
└── package.json
```

### 1.3 Agent SDK (`agent-sdk/`)

```
agent-sdk/
├── growth_agent_sdk/
│   ├── __init__.py
│   ├── base.py                    # BaseAgent, AgentOutput
│   ├── context.py                 # AgentRuntimeContext
│   ├── spec.py                    # AgentSpec Pydantic model
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base_proxy.py          # ToolProxy ABC
│   │   ├── reddit_proxy.py
│   │   ├── meta_proxy.py
│   │   └── email_proxy.py
│   └── policies/
│       ├── __init__.py
│       └── bundle.py              # PolicyBundle model
├── examples/
│   ├── reddit_seeder_agent.py
│   └── meta_optimizer_agent.py
├── pyproject.toml
└── README.md
```

---

## 2. Data models — SQLAlchemy ORM

All models use `Base = declarative_base()` from SQLAlchemy 2.x with async support.

### `models/tenant.py`
```python
class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    role: Mapped[str]  # "startup" | "author" | "admin"
    billing_plan: Mapped[str] = mapped_column(default="free")
    region: Mapped[str] = mapped_column(default="EU")
    hashed_password: Mapped[str | None]
    oauth_provider: Mapped[str | None]
    oauth_provider_id: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(default=True)
```

### `models/product.py`
```python
class Product(Base):
    __tablename__ = "products"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"))
    type: Mapped[str]           # "mobile_app" | "web_app" | "saas"
    category: Mapped[str]       # "education" | "productivity" | "health" | "finance" | "other"
    platforms: Mapped[list[str]] = mapped_column(JSON, default=list)  # ["ios", "android"]
    primary_goal: Mapped[str]   # "new_users" | "retention" | "paid_conversions"
    store_links: Mapped[dict] = mapped_column(JSON, default=dict)  # {ios, android, web}
    connected_channels: Mapped[list[str]] = mapped_column(JSON, default=list)
    growth_goal: Mapped[str | None]
    monthly_budget: Mapped[float] = mapped_column(default=0.0)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
```

### `models/playbook.py`
```python
class Playbook(Base):
    __tablename__ = "playbooks"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str]
    description: Mapped[str]
    target_segment: Mapped[str]   # "EU B2C Ed Mobile"
    default_goal: Mapped[str]     # "new_users"
    default_budget_min: Mapped[float]
    default_budget_max: Mapped[float]
    enabled: Mapped[bool] = mapped_column(default=True)
    slots: Mapped[list["Slot"]] = relationship(back_populates="playbook", order_by="Slot.position")

class Slot(Base):
    __tablename__ = "slots"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    playbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbooks.id"))
    position: Mapped[int]
    type: Mapped[str]  # "tofu_org" | "tofu_paid" | "social_influence" | "lifecycle" | "landing_optim"
    input_schema: Mapped[dict] = mapped_column(JSON)
    output_schema: Mapped[dict] = mapped_column(JSON)
    metric: Mapped[str]  # "CPA" | "ROAS" | "CPC"
    playbook: Mapped["Playbook"] = relationship(back_populates="slots")
```

### `models/agent_spec.py`
```python
class AgentSpec(Base):
    __tablename__ = "agent_specs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    version: Mapped[str] = mapped_column(default="1.0.0")
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"))
    name: Mapped[str]
    description: Mapped[str]
    role: Mapped[str]   # "channel_actor" | "optimizer" | "evaluator"
    compatible_slot_types: Mapped[list[str]] = mapped_column(JSON)
    channels: Mapped[list[str]] = mapped_column(JSON)
    input_schema: Mapped[dict] = mapped_column(JSON)
    output_schema: Mapped[dict] = mapped_column(JSON)
    runtime_config_schema: Mapped[dict] = mapped_column(JSON)
    tools_required: Mapped[list[str]] = mapped_column(JSON)
    policies: Mapped[list[str]] = mapped_column(JSON)
    runtime_config: Mapped[dict] = mapped_column(JSON, default=dict)
    code_bundle_path: Mapped[str | None]  # S3/GCS path to zipped agent code
    status: Mapped[str] = mapped_column(default="draft")
    # draft | submitted | in_review | approved | rejected | suspended
    review_notes: Mapped[str | None]
    composite_score: Mapped[float] = mapped_column(default=0.0)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)
```

### `models/playbook_run.py`
```python
class PlaybookRun(Base):
    __tablename__ = "playbook_runs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    playbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbooks.id"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id"))
    status: Mapped[str] = mapped_column(default="active")  # active | paused | completed | failed
    goals: Mapped[dict] = mapped_column(JSON, default=dict)
    budget_total: Mapped[float]
    budget_per_agent: Mapped[dict] = mapped_column(JSON, default=dict)  # agent_id -> float
    spent_per_agent: Mapped[dict] = mapped_column(JSON, default=dict)
    agent_assignments: Mapped[dict] = mapped_column(JSON, default=dict)  # slot_id -> agent_spec_id
    approved_content: Mapped[dict] = mapped_column(JSON, default=dict)
    langgraph_thread_id: Mapped[str | None]
    started_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)
```

### `models/action_log.py`
```python
class ActionLog(Base):
    __tablename__ = "action_logs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    playbook_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbook_runs.id"))
    agent_spec_id: Mapped[uuid.UUID]
    tenant_id: Mapped[uuid.UUID]
    channel: Mapped[str]
    action_type: Mapped[str]   # "create_post" | "create_campaign" | "send_email" etc
    inputs: Mapped[dict] = mapped_column(JSON)
    outputs: Mapped[dict] = mapped_column(JSON)
    policy_decision: Mapped[str]   # "allowed" | "blocked" | "modified"
    policy_violations: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str]   # "success" | "failed" | "blocked"
    error: Mapped[str | None]
    timestamp: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    span_id: Mapped[str | None]   # OpenTelemetry span ID
```

### `models/audit_log.py`
```python
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID | None]
    agent_spec_id: Mapped[uuid.UUID | None]
    playbook_run_id: Mapped[uuid.UUID | None]
    event_type: Mapped[str]  # "agent_action" | "policy_violation" | "incident" | "agent_suspended" etc
    severity: Mapped[str]    # "info" | "warning" | "critical"
    details: Mapped[dict] = mapped_column(JSON)
    timestamp: Mapped[datetime] = mapped_column(default=datetime.utcnow)
```

### `models/billing_event.py`
```python
class BillingEvent(Base):
    __tablename__ = "billing_events"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID]
    agent_spec_id: Mapped[uuid.UUID]
    playbook_run_id: Mapped[uuid.UUID]
    channel: Mapped[str]
    cost_type: Mapped[str]   # "ad_spend" | "compute" | "api_fee"
    amount: Mapped[float]
    currency: Mapped[str] = mapped_column(default="EUR")
    timestamp: Mapped[datetime] = mapped_column(default=datetime.utcnow)
```

### `models/risk_registry.py`
```python
class RiskRegistryEntry(Base):
    __tablename__ = "risk_registry"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str]   # "agent" | "playbook"
    entity_id: Mapped[uuid.UUID]
    risk_description: Mapped[str]
    likelihood: Mapped[str]    # "low" | "medium" | "high"
    impact: Mapped[str]
    mitigations: Mapped[list] = mapped_column(JSON, default=list)
    residual_risk: Mapped[str]
    last_review_date: Mapped[datetime]
    reviewer: Mapped[str | None]
```

### `models/agent_run_metrics.py`
```python
class AgentRunMetrics(Base):
    __tablename__ = "agent_run_metrics"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_spec_id: Mapped[uuid.UUID]
    playbook_run_id: Mapped[uuid.UUID]
    slot_type: Mapped[str]
    tenant_segment: Mapped[str]   # e.g. "EU EdTech"
    window_start: Mapped[datetime]
    window_end: Mapped[datetime]
    impressions: Mapped[int] = mapped_column(default=0)
    clicks: Mapped[int] = mapped_column(default=0)
    installs: Mapped[int] = mapped_column(default=0)
    revenue: Mapped[float] = mapped_column(default=0.0)
    ad_spend: Mapped[float] = mapped_column(default=0.0)
    compute_cost: Mapped[float] = mapped_column(default=0.0)
    api_cost: Mapped[float] = mapped_column(default=0.0)
    error_rate: Mapped[float] = mapped_column(default=0.0)
    latency_p95_ms: Mapped[float] = mapped_column(default=0.0)
    approval_override_rate: Mapped[float] = mapped_column(default=0.0)
    policy_violation_count: Mapped[int] = mapped_column(default=0)
    # Derived (computed and stored for fast reads)
    reach_efficiency: Mapped[float] = mapped_column(default=0.0)
    click_efficiency: Mapped[float] = mapped_column(default=0.0)
    cac: Mapped[float] = mapped_column(default=0.0)
    roas: Mapped[float] = mapped_column(default=0.0)
    composite_score: Mapped[float] = mapped_column(default=0.0)
```

---

## 3. Pydantic schemas

Write full Pydantic v2 schemas for all request and response bodies. Each schema must:
- Use `model_config = ConfigDict(from_attributes=True)` for ORM compat.
- Use `uuid.UUID` for IDs.
- Include `CreatedAt` / `UpdatedAt` in response schemas.

Key schemas to implement in `app/schemas/`:

**auth.py:** `SignupRequest`, `LoginRequest`, `TokenResponse`, `UserProfile`

**product.py:** `ProductCreate`, `ProductUpdate`, `ProductResponse`, `GrowthPlanUpdate`

**playbook.py:** `PlaybookResponse`, `SlotResponse`, `PlaybookRunCreate`, `PlaybookRunResponse`, `BudgetUpdate`, `PreviewContent`

**agent.py:** `AgentCreate`, `AgentUpdate`, `AgentResponse`, `AgentConfigUpdate`, `SandboxRunRequest`, `SandboxRunResponse`, `AgentSubmitResponse`, `AgentTemplateResponse`

**metrics.py:** `AgentPerformanceResponse`, `PlaybookRunMetricsResponse`, `CompositeScoreBreakdown`

---

## 4. FastAPI routers — all endpoints

### `routers/auth.py`
```
POST /api/auth/signup        → SignupRequest → TokenResponse
POST /api/auth/login         → LoginRequest → TokenResponse
GET  /api/auth/me            → UserProfile
```

### `routers/products.py`
```
POST /api/products                          → ProductCreate → ProductResponse
GET  /api/products/{product_id}             → ProductResponse
PUT  /api/products/{product_id}             → ProductUpdate → ProductResponse
PUT  /api/products/{product_id}/growth-plan → GrowthPlanUpdate → ProductResponse
```

### `routers/playbooks.py`
```
GET  /api/playbooks/recommended?product_id=  → list[PlaybookResponse]
GET  /api/playbooks/{playbook_id}            → PlaybookResponse
POST /api/playbooks/{playbook_id}/prepare-run → PlaybookRunResponse (draft)
GET  /api/playbooks/runs?product_id=         → list[PlaybookRunResponse]
```

### `routers/playbook_runs.py`
```
POST /api/playbook-runs                          → PlaybookRunCreate → PlaybookRunResponse
GET  /api/playbook-runs/{run_id}                 → PlaybookRunResponse
PUT  /api/playbook-runs/{run_id}                 → BudgetUpdate → PlaybookRunResponse
PUT  /api/playbook-runs/{run_id}/previews        → PreviewContent → PlaybookRunResponse
PUT  /api/playbook-runs/{run_id}/budget          → BudgetUpdate → PlaybookRunResponse
POST /api/playbook-runs/{run_id}/pause           → PlaybookRunResponse
POST /api/playbook-runs/{run_id}/resume          → PlaybookRunResponse
POST /api/playbook-runs/{run_id}/optimize        → PlaybookRunResponse
POST /api/playbook-runs/{run_id}/agents/{agent_id}/pause  → PlaybookRunResponse
POST /api/playbook-runs/{run_id}/agents/{agent_id}/resume → PlaybookRunResponse
```

### `routers/agents.py`
```
GET  /api/agent/templates?channel=&slot_type=   → list[AgentTemplateResponse]
POST /api/agents                                → AgentCreate → AgentResponse
GET  /api/agents?status=&channel=               → list[AgentResponse]
GET  /api/agents/{agent_id}                     → AgentResponse
PUT  /api/agents/{agent_id}                     → AgentUpdate → AgentResponse
PUT  /api/agents/{agent_id}/config              → AgentConfigUpdate → AgentResponse
POST /api/agents/{agent_id}/submit              → AgentSubmitResponse
POST /api/agents/{agent_id}/sandbox-runs        → SandboxRunRequest → SandboxRunResponse
GET  /api/agents/{agent_id}/sandbox-runs/{run_id} → SandboxRunResponse
GET  /api/agents/{agent_id}/performance?from=&to= → AgentPerformanceResponse
```

### `routers/channels.py`
```
GET  /api/channels/required?playbook_id=               → list[str]
POST /api/channels/{channel}/oauth/callback            → {status: "connected"}
GET  /api/channels/status?product_id=                  → dict[str, str]
```

### `routers/metrics.py` (admin / platform)
```
GET /api/admin/agents?status=  → list[AgentResponse]
GET /api/admin/incidents       → list[AuditLog]
GET /api/admin/risk-registry   → list[RiskRegistryEntry]
```

All protected endpoints use a `current_tenant: Tenant = Depends(get_current_tenant)` dependency. Admin endpoints additionally check `role == "admin"`.

---

## 5. Agent SDK — `agent-sdk/`

### `growth_agent_sdk/spec.py`
```python
from pydantic import BaseModel
from typing import Literal

class AgentSpec(BaseModel):
    id: str
    version: str
    author_id: str
    name: str
    description: str
    role: Literal["channel_actor", "optimizer", "evaluator"]
    compatible_slot_types: list[str]
    channels: list[str]
    input_schema: dict
    output_schema: dict
    runtime_config_schema: dict
    tools_required: list[str]
    policies: list[str]
```

### `growth_agent_sdk/context.py`
```python
from dataclasses import dataclass, field
from typing import Any
from .spec import AgentSpec

@dataclass
class AgentRuntimeContext:
    tenant_id: str
    product_id: str
    playbook_run_id: str
    agent_id: str
    slot_type: str
    state_snapshot: dict
    inputs: dict
    runtime_config: dict
    tools: dict[str, Any]      # proxy instances keyed by tool name
    policies: list[Any]
    logger: Any
    tracer: Any
    metrics: Any
```

### `growth_agent_sdk/base.py`
```python
from abc import ABC, abstractmethod
from pydantic import BaseModel
from .spec import AgentSpec
from .context import AgentRuntimeContext

class AgentOutput(BaseModel):
    actions_requested: list[dict]   # each: {tool, method, params}
    metrics_reported: dict
    state_updates: dict
    messages: list[str] = []

class BaseAgent(ABC):
    spec: AgentSpec

    @abstractmethod
    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        ...
```

### `growth_agent_sdk/tools/base_proxy.py`
```python
from abc import ABC, abstractmethod
from ..policies.bundle import PolicyBundle

class ToolProxy(ABC):
    def __init__(self, tenant_id: str, policies: list[PolicyBundle], billing_callback):
        self.tenant_id = tenant_id
        self.policies = policies
        self.billing_callback = billing_callback

    def _check_policy(self, action: str, params: dict) -> bool:
        for policy in self.policies:
            if not policy.validate_action(action, params):
                return False
        return True

    def _emit_billing(self, channel: str, cost_type: str, amount: float):
        self.billing_callback(self.tenant_id, channel, cost_type, amount)
```

### `growth_agent_sdk/tools/reddit_proxy.py`
```python
class RedditToolProxy(ToolProxy):
    async def discover_subreddits(self, keywords: list[str], region: str) -> list[dict]:
        # validate policy, call Reddit API via PRAW, return list
        ...

    async def create_post(self, subreddit: str, title: str, body: str, flair: str | None = None) -> dict:
        # check RedditPolicy (frequency, content), create post, log to ActionLog
        ...

    async def comment(self, post_id: str, text: str) -> dict:
        # check policy, post comment
        ...

    async def get_post_metrics(self, post_id: str) -> dict:
        # return upvotes, comments, crossposts
        ...
```

### `growth_agent_sdk/tools/meta_proxy.py`
```python
class MetaAdsToolProxy(ToolProxy):
    async def create_campaign(self, name: str, objective: str, budget: float, countries: list[str]) -> dict:
        ...

    async def create_adset(self, campaign_id: str, age_min: int, age_max: int, placements: list[str]) -> dict:
        ...

    async def create_ad_creative(self, adset_id: str, headline: str, body: str, image_url: str | None) -> dict:
        ...

    async def get_insights(self, campaign_id: str, date_range: dict) -> dict:
        # returns impressions, clicks, spend, conversions
        ...
```

### `growth_agent_sdk/tools/email_proxy.py`
```python
class EmailToolProxy(ToolProxy):
    async def send_campaign(self, subject: str, body_html: str, audience_segment: str) -> dict:
        ...

    async def schedule_drip(self, sequence: list[dict], trigger: str) -> dict:
        ...

    async def get_open_click_stats(self, campaign_id: str) -> dict:
        ...
```

### `growth_agent_sdk/policies/bundle.py`
```python
from pydantic import BaseModel

class PolicyBundle(BaseModel):
    id: str
    name: str
    channel: str
    allowed_actions: list[str]
    forbidden_patterns: list[str]
    max_frequency_per_period: dict    # {action: {count: int, period: str}}
    requires_disclosure: bool

    def validate_action(self, action: str, params: dict) -> bool:
        if action not in self.allowed_actions:
            return False
        import re
        for pattern in self.forbidden_patterns:
            for v in params.values():
                if isinstance(v, str) and re.search(pattern, v, re.IGNORECASE):
                    return False
        return True
```

---

## 6. Orchestration engine — LangGraph

### `orchestrator/state.py`
```python
from pydantic import BaseModel, Field
from typing import Any

class Event(BaseModel):
    type: str   # "impression" | "click" | "install" | "revenue"
    agent_id: str
    channel: str
    value: float
    timestamp: str

class PlaybookState(BaseModel):
    tenant_id: str
    product_id: str
    playbook_id: str
    playbook_run_id: str
    goals: dict
    budget_total: float
    budget_allocated_per_agent: dict[str, float] = Field(default_factory=dict)
    budget_spent_per_agent: dict[str, float] = Field(default_factory=dict)
    events_log: list[Event] = Field(default_factory=list)
    agent_outputs: dict[str, Any] = Field(default_factory=dict)
    approvals: dict[str, bool] = Field(default_factory=dict)
    slot_results: dict[str, Any] = Field(default_factory=dict)
    run_metadata: dict = Field(default_factory=dict)
```

### `orchestrator/graph_builder.py`
```python
from langgraph.graph import StateGraph, END
from .state import PlaybookState
from .nodes.load_context import load_context_node
from .nodes.agent_node import make_agent_node
from .nodes.optimizer_node import optimizer_node

class PlaybookGraphBuilder:
    def build(self, playbook, slots, agent_assignments: dict) -> StateGraph:
        """
        playbook: Playbook ORM object
        slots: ordered list of Slot ORM objects
        agent_assignments: {slot_id: AgentSpec}
        Returns a compiled LangGraph graph.
        """
        graph = StateGraph(PlaybookState)
        graph.add_node("load_context", load_context_node)
        graph.set_entry_point("load_context")

        prev_node = "load_context"
        for slot in slots:
            agent_spec = agent_assignments.get(str(slot.id))
            if not agent_spec:
                continue
            node_name = f"agent_{slot.type}"
            graph.add_node(node_name, make_agent_node(slot, agent_spec))
            graph.add_edge(prev_node, node_name)
            prev_node = node_name

        graph.add_node("optimizer", optimizer_node)
        graph.add_edge(prev_node, "optimizer")
        graph.add_edge("optimizer", END)

        return graph.compile()
```

### `orchestrator/nodes/agent_node.py`
```python
import importlib
from ..state import PlaybookState

def make_agent_node(slot, agent_spec):
    async def agent_node(state: PlaybookState) -> dict:
        # 1. Build AgentRuntimeContext from state
        # 2. Import agent class from code bundle
        # 3. Call agent.run(context)
        # 4. Execute each requested action via ToolProxy
        # 5. Log to ActionLog and BillingEvent
        # 6. Return state updates
        ...
    return agent_node
```

### `orchestrator/nodes/optimizer_node.py`
```python
import random
from ..state import PlaybookState

def optimizer_node(state: PlaybookState) -> dict:
    """
    Epsilon-greedy multi-armed bandit budget reallocation.
    Uses events_log to estimate per-agent CAC, then
    shifts budget toward better-performing agents.
    epsilon = 0.15
    """
    epsilon = 0.15
    agent_ids = list(state.budget_allocated_per_agent.keys())
    if not agent_ids or random.random() < epsilon:
        return {}   # explore: no change

    # compute installs per agent from events_log
    installs_per_agent = {aid: 0 for aid in agent_ids}
    spend_per_agent = dict(state.budget_spent_per_agent)
    for event in state.events_log:
        if event.type == "install":
            installs_per_agent[event.agent_id] = installs_per_agent.get(event.agent_id, 0) + 1

    # pick best agent
    def cac(aid):
        spent = spend_per_agent.get(aid, 0)
        inst = installs_per_agent.get(aid, 0)
        return spent / max(inst, 1)

    best = min(agent_ids, key=cac)
    total = sum(state.budget_allocated_per_agent.values())
    new_alloc = {aid: total * 0.2 for aid in agent_ids}
    new_alloc[best] += total * (0.8 - 0.2 * (len(agent_ids) - 1))
    return {"budget_allocated_per_agent": new_alloc}
```

### `orchestrator/scheduler.py`
```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()

def start_scheduler(run_all_active_playbooks_fn):
    scheduler.add_job(
        run_all_active_playbooks_fn,
        CronTrigger(hour=6, minute=0),  # daily at 06:00 UTC
        id="daily_playbook_run",
        replace_existing=True,
    )
    scheduler.start()
```

---

## 7. PolicyEngine and bundles

### `policies/engine.py`
```python
from .reddit_policy import REDDIT_POLICY
from .meta_policy import META_POLICY
from .email_policy import EMAIL_POLICY

POLICY_REGISTRY = {
    "reddit_policy": REDDIT_POLICY,
    "meta_ads_policy": META_POLICY,
    "email_policy": EMAIL_POLICY,
}

class PolicyEngine:
    def get_bundles_for_agent(self, policy_ids: list[str]):
        return [POLICY_REGISTRY[pid] for pid in policy_ids if pid in POLICY_REGISTRY]

    def validate_action(self, policy_ids: list[str], action: str, params: dict) -> tuple[bool, list[str]]:
        violations = []
        for bundle in self.get_bundles_for_agent(policy_ids):
            if not bundle.validate_action(action, params):
                violations.append(f"{bundle.name}: action '{action}' blocked")
        return len(violations) == 0, violations
```

### `policies/reddit_policy.py`
```python
from growth_agent_sdk.policies.bundle import PolicyBundle

REDDIT_POLICY = PolicyBundle(
    id="reddit_policy",
    name="Reddit Platform Policy",
    channel="reddit",
    allowed_actions=["discover_subreddits", "create_post", "comment", "get_post_metrics"],
    forbidden_patterns=[
        r"buy now",
        r"click here to win",
        r"DM me",
        r"guaranteed returns",
    ],
    max_frequency_per_period={"create_post": {"count": 5, "period": "24h"}, "comment": {"count": 20, "period": "24h"}},
    requires_disclosure=True,
)
```

### `policies/meta_policy.py`
```python
META_POLICY = PolicyBundle(
    id="meta_ads_policy",
    name="Meta Ads Policy",
    channel="meta_ads",
    allowed_actions=["create_campaign", "create_adset", "create_ad_creative", "get_insights"],
    forbidden_patterns=[r"guaranteed", r"risk-free", r"make money fast"],
    max_frequency_per_period={"create_campaign": {"count": 10, "period": "24h"}},
    requires_disclosure=True,
)
```

---

## 8. Scoring service

### `services/scoring_service.py`
```python
def compute_composite_score(metrics: dict, weights: dict | None = None) -> float:
    """
    metrics keys: cac, roas, error_rate, approval_override_rate, policy_violation_count
    Lower CAC and violations = higher score.
    ROAS higher = better.
    Score range: 0.0 – 1.0
    """
    w = weights or {"cac": 0.3, "roas": 0.3, "error_rate": 0.15, "approval_override_rate": 0.15, "policy_violations": 0.1}

    def normalize_inverse(val, reference=100.0):
        return max(0.0, 1.0 - val / reference)

    def normalize(val, reference=10.0):
        return min(1.0, val / reference)

    score = (
        w["cac"] * normalize_inverse(metrics.get("cac", 0), reference=5.0) +
        w["roas"] * normalize(metrics.get("roas", 0), reference=4.0) +
        w["error_rate"] * normalize_inverse(metrics.get("error_rate", 0), reference=0.1) +
        w["approval_override_rate"] * normalize_inverse(metrics.get("approval_override_rate", 0), reference=0.2) +
        w["policy_violations"] * normalize_inverse(metrics.get("policy_violation_count", 0), reference=5.0)
    )
    return round(score, 4)
```

---

## 9. Post-market monitoring

### `services/post_market_monitor.py`
```python
class PostMarketMonitoringService:
    def __init__(self, db_session, audit_log_service, agent_service):
        ...

    async def run_checks(self):
        """Called by scheduler daily (or every hour for critical checks)."""
        await self._check_policy_violation_spikes()
        await self._check_error_rate_spikes()
        await self._check_budget_anomalies()

    async def _check_policy_violation_spikes(self):
        # Query AgentRunMetrics for agents with policy_violation_count > threshold
        # For each: write AuditLog entry (severity=critical), auto-suspend agent, notify author
        ...

    async def suspend_agent(self, agent_id: str, reason: str):
        # Set agent status = "suspended"
        # Write AuditLog
        # Pause all active playbook runs using this agent
        ...
```

---

## 10. Review pipeline

### `services/review_pipeline.py`
```python
class ReviewPipelineService:
    async def run(self, agent_spec_id: str):
        """Triggered on POST /api/agents/{id}/submit"""
        # 1. Schema validation: verify input_schema, output_schema, policies exist
        # 2. Code scanning: check code bundle for forbidden imports
        #    forbidden = ["subprocess", "os.system", "requests.get (raw)", "socket"]
        # 3. Dependency check: parse requirements.txt, flag unpinned or CVE-listed packages
        # 4. Simulation: run SimulationHarness with 10 synthetic scenarios
        # 5. If all pass: set status="approved"
        # 6. If any fail: set status="rejected", write review_notes with reasons
        ...

FORBIDDEN_IMPORTS = {"subprocess", "socket", "ctypes", "importlib.util"}
FORBIDDEN_DOMAINS = {"pastebin.com", "ngrok.io", "requestbin.com"}
```

---

## 11. Simulation harness

### `services/simulation_harness.py`
```python
SYNTHETIC_SCENARIOS = {
    "tofu_org": [
        {"subreddit": "r/learnprogramming", "budget": 500, "tone": "Friendly", "region": "EU"},
        {"subreddit": "r/edtech", "budget": 300, "tone": "Professional", "region": "EU"},
        # ... 8 more scenarios
    ],
    "tofu_paid": [
        {"countries": ["DE", "FR", "NL"], "daily_budget": 50, "age_range": "18-34"},
        # ... 9 more scenarios
    ],
    "lifecycle": [
        {"trigger": "signup", "offer": "7-day free trial"},
        # ... 8 more
    ],
}

class SimulationHarness:
    async def run(self, agent_spec, scenarios: list[dict]) -> dict:
        results = []
        for scenario in scenarios:
            # Run agent against scenario in dry-run mode (no real API calls)
            # Evaluate: compliance, content quality, budget adherence
            result = await self._run_single(agent_spec, scenario)
            results.append(result)

        pass_rate = sum(1 for r in results if r["passed"]) / len(results)
        violations = [r for r in results if r["violations"]]
        return {"pass_rate": pass_rate, "violations": violations, "total": len(results)}
```

---

## 12. Frontend — design tokens and global CSS

### `src/styles/globals.css`

Define all design tokens as CSS custom properties. Reference the brandbook exactly:

```css
:root {
  /* Neutrals */
  --color-bg-body: #050509;
  --color-bg-surface: #0B0B12;
  --color-bg-surface-alt: #11111A;
  --color-border-subtle: #1D1D28;
  --color-border-strong: #29293A;
  --color-text-primary: #FFFFFF;
  --color-text-secondary: #A5A5C0;
  --color-text-muted: #6C6C85;

  /* Brand */
  --color-brand-primary: #5C7CFF;
  --color-brand-primary-soft: rgba(92, 124, 255, 0.16);
  --color-brand-gradient-start: #5C7CFF;
  --color-brand-gradient-end: #9C5CFF;

  /* Semantic */
  --color-success: #3BD179;
  --color-warning: #FFB74D;
  --color-danger: #FF5C7A;
  --color-info: #4AC9FF;
  --color-success-soft: rgba(59, 209, 121, 0.12);
  --color-warning-soft: rgba(255, 183, 77, 0.12);
  --color-danger-soft: rgba(255, 92, 122, 0.12);

  /* Spacing */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 40px;

  /* Radius */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 16px;

  /* Shadows */
  --shadow-soft: 0 18px 45px rgba(0, 0, 0, 0.45);
  --shadow-focus: 0 0 0 1px var(--color-brand-primary), 0 0 0 4px var(--color-brand-primary-soft);

  /* Motion */
  --motion-fast: 120ms;
  --motion-normal: 180ms;
  --motion-slow: 280ms;
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in: cubic-bezier(0.7, 0, 0.84, 0);

  /* Typography */
  --font-family-base: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-size-xs: 12px;
  --font-size-sm: 14px;
  --font-size-md: 16px;
  --font-size-lg: 18px;
  --font-size-xl: 24px;
}

body {
  background-color: var(--color-bg-body);
  color: var(--color-text-primary);
  font-family: var(--font-family-base);
  font-size: var(--font-size-md);
  line-height: 1.5;
}
```

### `tailwind.config.ts`

Extend Tailwind with brand tokens:

```typescript
import type { Config } from "tailwindcss";

export default {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: { body: "#050509", surface: "#0B0B12", alt: "#11111A" },
        brand: { primary: "#5C7CFF", end: "#9C5CFF" },
        text: { primary: "#FFFFFF", secondary: "#A5A5C0", muted: "#6C6C85" },
        border: { subtle: "#1D1D28", strong: "#29293A" },
        success: "#3BD179",
        warning: "#FFB74D",
        danger: "#FF5C7A",
        info: "#4AC9FF",
      },
      borderRadius: { sm: "4px", md: "8px", lg: "16px" },
      boxShadow: {
        soft: "0 18px 45px rgba(0,0,0,0.45)",
        focus: "0 0 0 1px #5C7CFF, 0 0 0 4px rgba(92,124,255,0.16)",
      },
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
} satisfies Config;
```

---

## 13. Frontend — key components

### `components/shell/AppShell.tsx`
Full-page layout: left sidebar (240px, collapsible), top bar (56px), main content area.

Sidebar sections:
- Logo + "Growth Autopilot" wordmark
- Nav items (role-dependent):
  - Startup: Overview, My Campaigns, Analytics, Billing
  - Author: Overview, My Agents, Performance, Billing
  - Admin: Overview, Agents, Incidents, Risk Registry
- Bottom: user avatar + account menu
- Active item: pill with `bg-brand-primary/16` and left 3px accent bar in `brand-primary`

Top bar:
- Left: breadcrumb page title
- Right: 2-3 global metric pills (Median CAC, Active Campaigns), notifications bell, avatar

### `components/ui/Button.tsx`
Three variants mapping to brandbook:
- `primary`: gradient background `#5C7CFF → #9C5CFF`, hover scales 1.01, adds shadow-soft
- `secondary`: `bg-surface-alt` border `border-subtle`
- `ghost`: transparent, hover `bg-brand-primary/16`

### `components/metrics/MetricCard.tsx`
```typescript
interface MetricCardProps {
  label: string;
  value: string | number;
  unit?: string;
  trend?: number;       // positive = up
  trendLabel?: string;
}
```
Card with `bg-surface`, `radius-md`, optional top border for emphasis. Value in `text-xl font-semibold`, label in `text-sm text-muted`.

### `components/metrics/SpendChart.tsx`
Recharts (or Chart.js) area+line chart:
- Area: installs, fill gradient from `#5C7CFF` to transparent
- Line: spend in `#FFB74D`
- Grid lines: `rgba(255,255,255,0.08)`
- Axis labels: `color-text-muted`
- Tooltip dark: `bg-surface` border `border-subtle`

### `components/wizard/WizardLayout.tsx`
```typescript
interface WizardLayoutProps {
  steps: { id: string; label: string }[];
  currentStep: number;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  onBack?: () => void;
  onNext: () => void;
  nextLabel?: string;
  isNextDisabled?: boolean;
}
```
Shows step indicator at top (horizontal dots or numbered pills). Primary CTA at bottom right. Back ghost button at bottom left.

---

## 14. Frontend — page implementations

### Landing page (`app/page.tsx`)
Full-screen dark layout. Two large CTA cards side by side:
- "I'm a startup → Get users" → href="/signup?role=startup"
- "I'm an agent builder → Publish agents" → href="/signup?role=author"
Hero headline: "Growth on autopilot." Subheading: "Curated AI playbooks for EU mobile apps. Press start, get users."

### Signup (`app/(auth)/signup/page.tsx`)
Role pre-selected from query param. OAuth buttons (Google, Apple for startup; Google, GitHub for author). Email field. Legal copy. On submit: call `POST /api/auth/signup`, store JWT in httpOnly cookie, redirect to respective onboarding.

### Startup onboarding (`app/(startup)/onboarding/page.tsx`)
Multi-step wizard, 6 steps matching S2–S10 from startup-flow.md. State managed locally with `useReducer`. API calls on each "Continue":
- S2 Basics: product type, category, platform, goal → `POST /api/products`
- S3 Connect: app store links → `PUT /api/products/{id}`
- S4 Budget: budget slider, goal text → `PUT /api/products/{id}/growth-plan`
- S5 Playbooks: 3 cards from `GET /api/playbooks/recommended` → `POST /api/playbooks/{id}/prepare-run`
- S6 Channels: connect OAuth per channel
- S7+S8 Config+Preview: unified config form → `POST /api/playbooks/{id}/runs/draft` then preview accordions
- S9 Budget split: sliders per channel → `PUT /api/playbook-runs/{id}/budget`
- S10 Confirm: modal → `POST /api/playbook-runs` to activate → redirect to dashboard

### Live dashboard (`app/(startup)/dashboard/page.tsx`)
Polling every 30s via `usePolling` hook (`GET /api/playbook-runs/{id}`).
- 4 MetricCards: Spend, Users, CPA, Goal progress
- SpendChart: 7 days of installs + spend
- AgentTable: one row per agent with status toggle, spend, installs, CPA, composite score
- "Pause all" button calls `POST /api/playbook-runs/{id}/pause`
- Optimization hint banner (conditional): shift budget button calls `POST /api/playbook-runs/{id}/optimize`

### Author onboarding (`app/(author)/onboarding/page.tsx`)
Steps A2–A11 from author-flow.md:
- A2 Role confirmation
- A3 Profile (display name, org, URL, policy checkbox)
- A4 Template vs scratch
- A5 Template gallery: grid with filter chips, calls `GET /api/agent/templates`
- A6 Agent name + description + goal
- A7 Behavior config: slider, toggles, collapsed code editor tab
- A8–A9 Sandbox: trigger `POST /api/agents/{id}/sandbox-runs`, show loading → results (posts, metrics, policy summary)
- A10 Policy checklist: per-channel checkboxes → `POST /api/agents/{id}/submit`
- A11 Confirmation screen

### My Agents list (`app/(author)/agents/page.tsx`)
Table with filter bar (status, channel). Columns: name, status badge, slot type, products using, avg CPA/ROAS, composite score badge. Row click → agent detail.

### Agent detail (`app/(author)/agents/[agentId]/page.tsx`)
Four tabs (shadcn Tabs):
- Overview: status, channels, slots, 4 metric cards, action buttons
- Performance: date range picker, SpendChart, breakdown table by segment
- Configuration: prefilled A7 form, "Run sandbox test" shortcut
- Logs: table of recent ActionLog entries (timestamp, action, status, policy decision)

---

## 15. API client (`src/lib/api.ts`)

Create a typed fetch wrapper for all endpoints:

```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `API error ${res.status}`);
  }
  return res.json();
}

export const api = {
  auth: {
    signup: (body: SignupRequest) => apiFetch<TokenResponse>("/api/auth/signup", { method: "POST", body: JSON.stringify(body) }),
    me: () => apiFetch<UserProfile>("/api/auth/me"),
  },
  products: {
    create: (body: ProductCreate) => apiFetch<ProductResponse>("/api/products", { method: "POST", body: JSON.stringify(body) }),
    update: (id: string, body: ProductUpdate) => apiFetch<ProductResponse>(`/api/products/${id}`, { method: "PUT", body: JSON.stringify(body) }),
    setGrowthPlan: (id: string, body: GrowthPlanUpdate) => apiFetch<ProductResponse>(`/api/products/${id}/growth-plan`, { method: "PUT", body: JSON.stringify(body) }),
  },
  playbooks: {
    recommended: (productId: string) => apiFetch<PlaybookResponse[]>(`/api/playbooks/recommended?product_id=${productId}`),
    prepareRun: (playbookId: string) => apiFetch<PlaybookRunResponse>(`/api/playbooks/${playbookId}/prepare-run`, { method: "POST" }),
  },
  playbookRuns: {
    create: (body: PlaybookRunCreate) => apiFetch<PlaybookRunResponse>("/api/playbook-runs", { method: "POST", body: JSON.stringify(body) }),
    get: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}`),
    pause: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/pause`, { method: "POST" }),
    resume: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/resume`, { method: "POST" }),
    optimize: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/optimize`, { method: "POST" }),
    pauseAgent: (runId: string, agentId: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${runId}/agents/${agentId}/pause`, { method: "POST" }),
  },
  agents: {
    templates: (params?: { channel?: string; slot_type?: string }) => apiFetch<AgentTemplateResponse[]>(`/api/agent/templates?${new URLSearchParams(params as any)}`),
    create: (body: AgentCreate) => apiFetch<AgentResponse>("/api/agents", { method: "POST", body: JSON.stringify(body) }),
    list: (params?: { status?: string; channel?: string }) => apiFetch<AgentResponse[]>(`/api/agents?${new URLSearchParams(params as any)}`),
    get: (id: string) => apiFetch<AgentResponse>(`/api/agents/${id}`),
    update: (id: string, body: AgentUpdate) => apiFetch<AgentResponse>(`/api/agents/${id}`, { method: "PUT", body: JSON.stringify(body) }),
    submit: (id: string) => apiFetch<AgentSubmitResponse>(`/api/agents/${id}/submit`, { method: "POST" }),
    sandboxRun: (id: string, body: SandboxRunRequest) => apiFetch<SandboxRunResponse>(`/api/agents/${id}/sandbox-runs`, { method: "POST", body: JSON.stringify(body) }),
    performance: (id: string, from: string, to: string) => apiFetch<AgentPerformanceResponse>(`/api/agents/${id}/performance?from=${from}&to=${to}`),
  },
};
```

---

## 16. Security implementation

### JWT auth (`app/security/auth.py`)
- Use `python-jose` for JWT with HS256.
- Token expiry: 30 minutes access, 7 days refresh.
- Store refresh token in httpOnly cookie.
- `get_current_tenant` FastAPI dependency validates access token from `Authorization: Bearer` header.

### RBAC (`app/security/rbac.py`)
```python
from enum import Enum
from functools import wraps
from fastapi import HTTPException

class Role(str, Enum):
    STARTUP = "startup"
    AUTHOR = "author"
    ADMIN = "admin"

def require_role(*roles: Role):
    def dependency(current_tenant = Depends(get_current_tenant)):
        if current_tenant.role not in [r.value for r in roles]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_tenant
    return Depends(dependency)
```

### Code scanning (`app/security/supply_chain.py`)
On agent code bundle upload:
1. Unzip to temp dir.
2. AST-parse all `.py` files using `ast` module.
3. Walk all `Import` and `ImportFrom` nodes.
4. Reject if any module in `FORBIDDEN_IMPORTS`.
5. Scan string literals for domains matching `FORBIDDEN_DOMAINS`.
6. Parse `requirements.txt` and flag packages without pinned versions.

---

## 17. OpenTelemetry setup

### `app/telemetry/otel.py`
```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

def setup_telemetry(app):
    provider = TracerProvider()
    exporter = OTLPSpanExporter(endpoint="http://otel-collector:4317", insecure=True)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
```

Instrument every LangGraph node call with a span:
```python
tracer = trace.get_tracer("growth-autopilot")

with tracer.start_as_current_span("agent_node") as span:
    span.set_attribute("agent.id", str(agent_spec.id))
    span.set_attribute("tenant.id", tenant_id)
    span.set_attribute("slot.type", slot.type)
    result = await agent.run(context)
```

---

## 18. Docker and infrastructure

### `growth-autopilot-backend/Dockerfile`
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `growth-autopilot-backend/docker-compose.yml`
```yaml
version: "3.9"
services:
  backend:
    build: .
    ports: ["8000:8000"]
    env_file: .env
    depends_on: [postgres, redis]

  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: growth_autopilot
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes: [pg_data:/var/lib/postgresql/data]
    ports: ["5432:5432"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  otel-collector:
    image: otel/opentelemetry-collector:latest
    ports: ["4317:4317"]

volumes:
  pg_data:
```

### Kubernetes pod spec for agent sandboxing (`k8s/agent-pod-template.yaml`)
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: agent-runner
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
  containers:
    - name: agent
      image: growth-autopilot/agent-runner:latest
      resources:
        limits:
          cpu: "500m"
          memory: "512Mi"
        requests:
          cpu: "100m"
          memory: "128Mi"
      env:
        - name: TOOL_PROXY_URL
          value: "http://tool-proxy-svc:8080"
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: agent-network-policy
spec:
  podSelector:
    matchLabels:
      role: agent-runner
  policyTypes: [Egress]
  egress:
    - to:
        - ipBlock:
            cidr: 0.0.0.0/0
            except:
              - 10.0.0.0/8
              - 172.16.0.0/12
              - 192.168.0.0/16
      ports:
        - port: 443
          protocol: TCP
```

---

## 19. Database migration (`alembic/versions/0001_initial.py`)

Generate the full `op.create_table()` calls for all models defined in section 2. Use `server_default=sa.text("gen_random_uuid()")` for UUID primary keys. Include all indexes:
- `tenants`: index on `email`
- `products`: index on `tenant_id`
- `agent_specs`: index on `author_id`, `status`, `composite_score`
- `playbook_runs`: index on `tenant_id`, `status`
- `action_logs`: index on `playbook_run_id`, `timestamp`
- `audit_logs`: index on `event_type`, `severity`, `timestamp`
- `agent_run_metrics`: index on `agent_spec_id`, `window_start`

---

## 20. Seed data

### `alembic/versions/0002_seed_data.py`

Seed two playbooks with their slots:

**Playbook 1: "Fast Launch (Reddit + Meta)"**
- Slot 1: `tofu_org`, position=1, metric=CPA — Reddit Seeder slot
- Slot 2: `tofu_paid`, position=2, metric=ROAS — Meta Ads slot
- Slot 3: `lifecycle`, position=3, metric=CPC — Email slot

**Playbook 2: "Organic Only (Reddit + Influencers)"**
- Slot 1: `tofu_org`, position=1, metric=CPA
- Slot 2: `social_influence`, position=2, metric=CPC

Seed two agent spec templates (status=`approved`, author_id=system):
- "Reddit Launch Seeder – EU EdTech" (slot: tofu_org, channel: reddit)
- "Meta Ads Optimizer – EU Mobile" (slot: tofu_paid, channel: meta_ads)

---

## 21. Tests

### `tests/conftest.py`
Use `pytest-asyncio` with an async test DB session (SQLite in-memory for speed). Fixtures:
- `async_client`: async FastAPI TestClient
- `db_session`: async DB session with rollback per test
- `startup_tenant`, `author_tenant`, `admin_tenant`: pre-created tenant fixtures
- `sample_product`, `sample_playbook`, `sample_agent_spec`: domain fixtures

### Required test coverage
- `test_auth.py`: signup, login, JWT validation, role enforcement
- `test_playbooks.py`: recommended playbooks, run creation, pause/resume, budget update
- `test_orchestrator.py`: graph build, epsilon-greedy optimizer, state persistence
- `test_policies.py`: RedditPolicy block/allow, MetaPolicy, PolicyEngine
- `test_scoring.py`: `compute_composite_score` edge cases, ranking order

---

## 22. `app/config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost/growth_autopilot"
    redis_url: str = "redis://localhost:6379"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    meta_app_id: str = ""
    meta_app_secret: str = ""
    sendgrid_api_key: str = ""
    otel_exporter_endpoint: str = "http://otel-collector:4317"

    class Config:
        env_file = ".env"

settings = Settings()
```

---

## 23. `app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import auth, products, playbooks, playbook_runs, agents, channels, metrics
from .telemetry.otel import setup_telemetry
from .orchestrator.scheduler import start_scheduler
from .services.post_market_monitor import PostMarketMonitoringService

app = FastAPI(title="Growth Autopilot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth")
app.include_router(products.router, prefix="/api")
app.include_router(playbooks.router, prefix="/api")
app.include_router(playbook_runs.router, prefix="/api")
app.include_router(agents.router, prefix="/api")
app.include_router(channels.router, prefix="/api")
app.include_router(metrics.router, prefix="/api")

@app.on_event("startup")
async def on_startup():
    setup_telemetry(app)
    start_scheduler(run_all_active_playbooks)
```

---

## 24. `pyproject.toml` (backend)

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "growth-autopilot-backend"
version = "1.0.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.111",
    "uvicorn[standard]>=0.29",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.29",
    "alembic>=1.13",
    "pydantic>=2.7",
    "pydantic-settings>=2.2",
    "redis>=5.0",
    "langgraph>=0.1",
    "langchain-core>=0.2",
    "apscheduler>=3.10",
    "python-jose[cryptography]>=3.3",
    "passlib[bcrypt]>=1.7",
    "opentelemetry-sdk>=1.24",
    "opentelemetry-exporter-otlp-proto-grpc>=1.24",
    "opentelemetry-instrumentation-fastapi>=0.45b0",
    "praw>=7.7",              # Reddit SDK
    "facebook-business>=19",  # Meta SDK
    "sendgrid>=6.11",
    "growth-agent-sdk",       # local package
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
    "pytest-cov>=5.0",
]
```

---

## 25. `package.json` (frontend)

```json
{
  "name": "growth-autopilot-frontend",
  "version": "1.0.0",
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "type-check": "tsc --noEmit"
  },
  "dependencies": {
    "next": "14.2.3",
    "react": "^18.3",
    "react-dom": "^18.3",
    "@tanstack/react-query": "^5.40",
    "recharts": "^2.12",
    "lucide-react": "^0.383",
    "clsx": "^2.1",
    "tailwind-merge": "^2.3"
  },
  "devDependencies": {
    "typescript": "^5.4",
    "@types/react": "^18.3",
    "@types/node": "^20",
    "tailwindcss": "^3.4",
    "postcss": "^8",
    "autoprefixer": "^10",
    "eslint": "^8",
    "eslint-config-next": "14.2.3"
  }
}
```

---

## 26. Final implementation order for Codex

Build in this exact sequence to avoid broken imports:

1. `agent-sdk/` — all files (no external deps on backend)
2. `growth-autopilot-backend/app/config.py`
3. `growth-autopilot-backend/app/database.py`
4. `growth-autopilot-backend/app/models/` — all models
5. `growth-autopilot-backend/alembic/` — env.py + 0001_initial + 0002_seed
6. `growth-autopilot-backend/app/schemas/` — all schemas
7. `growth-autopilot-backend/app/security/` — auth + rbac
8. `growth-autopilot-backend/app/policies/` — engine + bundles
9. `growth-autopilot-backend/app/services/` — all services
10. `growth-autopilot-backend/app/orchestrator/` — state, nodes, builder, scheduler
11. `growth-autopilot-backend/app/routers/` — all routers
12. `growth-autopilot-backend/app/main.py`
13. `growth-autopilot-backend/tests/` — all tests
14. `growth-autopilot-frontend/tailwind.config.ts` + `src/styles/globals.css`
15. `growth-autopilot-frontend/src/types/index.ts`
16. `growth-autopilot-frontend/src/lib/api.ts`
17. `growth-autopilot-frontend/src/components/ui/`
18. `growth-autopilot-frontend/src/components/shell/`
19. `growth-autopilot-frontend/src/components/metrics/` + `wizard/` + `playbook/` + `agent/`
20. `growth-autopilot-frontend/src/app/` — all pages

---

## 27. Quality gates — Codex must satisfy all before declaring done

- [ ] `pytest` passes with >80% coverage on services, policies, orchestrator, scoring
- [ ] `tsc --noEmit` passes with zero type errors on frontend
- [ ] All API endpoints return correct status codes for happy path and error cases
- [ ] `PolicyEngine.validate_action` blocks all patterns in reddit_policy.FORBIDDEN_PATTERNS
- [ ] `compute_composite_score` returns value in [0.0, 1.0] for all input ranges
- [ ] `PlaybookGraphBuilder.build` produces a valid compiled LangGraph graph for any 1-3 slot playbook
- [ ] Docker Compose starts backend + postgres + redis with `docker compose up` and `/api/auth/signup` returns 200
- [ ] Frontend: no hardcoded hex colors — all styling uses CSS variables or Tailwind brand tokens from config
- [ ] All SQL queries use parameterized inputs (no string interpolation)
- [ ] AuditLog is written for every: agent submit, policy violation, agent suspend, playbook pause
