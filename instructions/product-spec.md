<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# based on the above and the attached report and all the ui instructions - create final ultimate instruction for codex to create first version of product

Here is a **single, end‑to‑end instruction set for Codex** to implement **v1 of the product**: UX, backend, agentic orchestration, security/RAI, and performance monitoring, aligned with the market/analogs report and previous designs.[^1][^2][^3][^4][^5]

Use this as the master spec for scaffolding repositories, services, and code.

***

## 1. Product scope and target

**Goal for v1:**

Build a production‑ready **“Growth Autopilot”** for **EU B2C mobile apps (education/productivity)** that:[^1]

- Lets **startups**: connect their app, choose a ready‑made *playbook* (e.g., “Reddit Launch”, “Reddit + Meta”), set budget, and click “Start” to get users.
- Lets **authors**: build and publish **slot‑compatible agents** (e.g., Reddit Seeder, Meta Ads Optimizer) that plug into playbooks and get ranked/paid based on performance.[^1]
- Hides the raw marketplace from SMBs at day 1 (they see **playbooks**, not a catalog of agents).[^1]

***

## 2. Tech stack and repos

Codex: create **two main repos** and one shared package.

### 2.1 Repos

1. `growth-autopilot-backend`
    - Language: Python 3.11+
    - Core libs: FastAPI, LangGraph, Pydantic, SQLAlchemy, Redis, Postgres, OpenTelemetry.[^2][^3][^6][^7]
2. `growth-autopilot-frontend`
    - Language: TypeScript
    - Stack: React (or Next.js), Tailwind/Chakra, React Query, WebSockets for live updates.
3. `agent-sdk` (shared package)
    - Python package with `AgentSpec`, `AgentRuntimeContext`, `BaseAgent`, and safe tool wrappers for Reddit/Meta/Email, etc.[^6][^2][^1]

### 2.2 Environments

- All agents run as containers in **Kubernetes Agent Sandbox** style: one pod per agent with strong isolation, non‑root, networkPolicy restricting egress.[^8][^1]
- Use one shared **state store** (Postgres + Redis) for playbook state and metrics.

***

## 3. Core domains and data models

Codex: in the backend repo, define these Pydantic/ORM models.

### 3.1 Tenants and products

- `Tenant`
    - `id`, `name`, `billing_plan`, `region`, `created_at`.
- `Product`
    - `id`, `tenant_id`, `type` ("mobile_app", "web_app"), `category`, `store_links` (iOS/Android/web), `connected_channels` (Reddit, Meta, Email, etc.).[^1]


### 3.2 Playbooks and slots

- `Playbook`
    - `id`, `name`, `description`, `target_segment` (e.g., "EU B2C Ed Mobile"), `default_goal` ("new_users"), `default_budget_range`, `enabled`.
- `Slot`
    - `id`, `playbook_id`, `position` (order), `type` (`"tofu_org"`, `"tofu_paid"`, `"social_influence"`, `"lifecycle"`, `"landing_optim"`),[^1]
    - `input_schema` (JSONSchema), `output_schema`, `metric` (e.g., `"CPA"`, `"ROAS"`, `"CPC"`).

Each slot is a **typed contract**: same interface and metrics for all agents plugged into this slot.[^1]

### 3.3 Agents and specs

- `AgentSpec` (DB model + Pydantic schema; also the manifest authors submit):[^1]
    - `id`, `version`, `author_id`, `role` (`"channel_actor"`, `"optimizer"`, `"evaluator"`).
    - `compatible_slot_types` (e.g., `["tofu_org"]`).
    - `channels` (`["reddit"]`, `["meta_ads"]`, etc.).
    - `input_schema`, `output_schema`, `runtime_config_schema`.
    - `tools_required` (e.g., `["reddit_api"]`).
    - `policies` (e.g., `["reddit_policy"]`).
    - `status` (`"draft"`, `"submitted"`, `"in_review"`, `"approved"`, `"rejected"`, `"suspended"`).
- `AgentRuntimeContext` (Python class in `agent-sdk`):
    - `tenant_id`, `product_id`, `playbook_run_id`, `agent_id`,
    - `slot_type`, `state_snapshot`, `inputs`,
    - `tools` (proxy clients), `policies`, `logger`, `tracer`, `metrics`.

Codex: define a base class:

```python
class BaseAgent(ABC):
    spec: AgentSpec

    @abstractmethod
    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        ...
```

`AgentOutput` must match `output_schema` and contain **requested actions** (posts, campaigns) + metrics.

***

## 4. Orchestration engine (LangGraph “brain”)

Codex: implement a **Playbook Orchestrator Service** using LangGraph.[^3][^2][^6][^1]

### 4.1 Playbook state

Create `PlaybookState` for LangGraph:

```python
class PlaybookState(BaseModel):
    tenant_id: str
    product_id: str
    playbook_id: str
    playbook_run_id: str

    goals: dict   # target users, CPA targets, etc.
    budget_total: float
    budget_allocated_per_agent: dict[str, float]
    budget_spent_per_agent: dict[str, float]

    events_log: list[Event]         # impressions, clicks, installs, revenue
    agent_outputs: dict[str, Any]   # last outputs per agent
    approvals: dict[str, bool]      # step_id -> approved
    run_metadata: dict              # timestamps, status, errors
```

Persist this state with LangGraph’s state store to allow resume/replay.[^9][^2][^6]

### 4.2 Graph structure

Codex: implement a generic `PlaybookGraphBuilder`:

- Input: `Playbook`, its `Slots`, and selected `AgentSpecs` per slot.
- Output: a **LangGraph graph** where:
    - Initial node: `LoadContextNode` → populates `PlaybookState` with tenant/product/goal/budget.
    - For each slot:
        - `AgentNode(slot_type)` → loads correct `AgentSpec`, instantiates agent via `agent-sdk`, calls `run(context)`.
        - Edges: linear for v1 (TOFU Reddit → TOFU Meta → Lifecycle Email).
    - Optional `OptimizerNode` that reallocates budget using a simple **multi‑armed bandit** (epsilon‑greedy) across agents in the same slot.[^1]

Codex: implement **v1** with daily batches (not streaming):

- Once per day (or on “Start campaign”), scheduler triggers `PlaybookGraph` for each active playbook.
- Graph runs through each slot → agents produce actions → ToolProxies execute actions on channels.[^1]

***

## 5. Tool proxies and channel connectors

Codex: in `agent-sdk`, implement **policy‑aware tools** instead of giving raw SDKs to agents.[^10][^8][^1]

### 5.1 ToolProxy design

For each channel:

- `RedditToolProxy`
    - Methods: `discover_subreddits`, `create_post`, `comment`, `get_post_metrics`.
    - Internal: calls Reddit API; enforces posting frequency, prohibited communities/content, rate limits.[^1]
- `MetaAdsToolProxy`
    - Methods: `create_campaign`, `create_adset`, `create_ad_creative`, `get_insights`.
    - Enforces ad policies, budget caps, audience constraints.[^1]
- `EmailToolProxy`
    - Methods: `send_campaign`, `schedule_drip`, `get_open_click_stats`.

Each proxy:

- Validates actions against **PolicyBundles** (see section 7).
- Logs all actions and results to `ActionLog` and metrics system.


### 5.2 Billing integration

Every tool call:

- Emits a `BillingEvent` with:
    - `tenant_id`, `agent_id`, `channel`, `cost_type` (`"ad_spend"`, `"compute"`, `"api_fee"`), `amount`.
- Billing service aggregates per tenant and per agent for invoicing and author revenue share.[^1]

***

## 6. UX flows implemented in code

Codex: implement backend APIs + frontend screens for **both roles**, matching previous click‑by‑click designs and report.[^1]

### 6.1 Author UI backend endpoints

Implement in FastAPI:

- `POST /api/auth/signup` (role = author).
- `GET /api/author/profile`, `PUT /api/author/profile`.
- `GET /api/agent/templates` (predefined template metadata).
- `POST /api/agents` (create from template or scratch; uploads AgentSpec manifest + code bundle).
- `POST /api/agents/{id}/submit` (mark as `submitted` → kicks off review pipeline).
- `GET /api/agents` (list with status, usage, CPA, ROAS).
- `GET /api/agents/{id}` + performance metrics (CPA, reach efficiency).

Frontend: implement the steps we defined (A1–A12): quick signup, agent templates, behavior config, sandbox test, policy checklist, review status.

### 6.2 Startup UI backend endpoints

Implement:

- `POST /api/auth/signup` (role = startup).
- `POST /api/products` (app profile).
- `GET /api/playbooks/recommended?product_id=...` (3 playbooks for target segment).[^1]
- `POST /api/playbooks/{id}/runs` (start campaign with budget + basic inputs).
- `GET /api/playbook-runs/{id}` (live dashboard: spend, installs, CPA, per‑agent stats).
- `POST /api/playbook-runs/{id}/agents/{agent_id}/pause` / `resume`.

Frontend: implement flows S2–S11: product basics, connect channels, pick playbook, fill minimal inputs, preview creatives, confirm budget, show live metrics.

***

## 7. Security, compliance, and RAI layer

Codex: implement a **PolicyEngine** and **RiskRegistry** as core services, aligned with EU AI Act guidance.[^4][^5][^11][^12][^13][^1]

### 7.1 Policy bundles per channel

Define:

```python
class PolicyBundle(BaseModel):
    id: str
    name: str
    channel: str
    allowed_actions: list[str]
    forbidden_patterns: list[str]      # regex or rules
    max_frequency_per_period: dict
    requires_disclosure: bool
```

Codex:

- Implement `RedditPolicy`, `MetaAdsPolicy`, `EmailPolicy`.
- Attach them to `AgentSpec.policies`.
- ToolProxies must consult these policies before executing any external action; on violation, **block** and log an incident.[^8][^10][^1]


### 7.2 Static and dynamic checks

Implement:

- **Static review pipeline** (`ReviewPipelineService`):
    - Verify AgentSpec (schemas, tools, policies).
    - Scan code for forbidden imports/domains, dependency issues, high‑risk patterns.[^10][^8][^1]
    - Run sandbox simulations (see section 8).
- **Runtime guards** in ToolProxies:
    - Check budgets, frequency, content safety; escalate to HITL node if needed.[^14][^1]


### 7.3 EU AI Act \& RAI

Codex:

- Create `RiskRegistry` table: per agent/playbook: risks, mitigations, last review date.[^11][^13]
- Implement `PostMarketMonitoringService`:
    - Consumes logs and metrics.
    - Detects incidents (policy violations, anomalies).
    - Auto‑suspends agents; writes incident reports for compliance.[^5][^12]
- Ensure **logging**:
    - All agent actions, inputs/outputs, policy decisions with timestamps and IDs → `AuditLog`.[^12][^10][^1]

***

## 8. Evaluation, monitoring, and performance scoring

Codex: implement a full **observability + economic performance pipeline**.[^7][^15][^16][^17][^1]

### 8.1 MonitoringStore and metrics

Define time‑series tables:

- `AgentRunMetrics`
    - `agent_id`, `slot_type`, `tenant_segment`,
    - `time_window_start`, `time_window_end`,
    - `impressions`, `clicks`, `installs`, `revenue`,
    - `ad_spend`, `compute_cost`, `api_cost`,
    - `error_rate`, `latency_p95`, `approval_override_rate`.
- `PlaybookRunMetrics`
    - `playbook_run_id`, `tenant_id`, `total_spend`, `total_installs`, `CPA`, `ROAS`.

Codex:

- Integrate **OpenTelemetry** around LangGraph: each agent/tool call is a span tagged with IDs; export metrics into MonitoringStore.[^7][^10]


### 8.2 Economic KPIs per agent

For each `(agent_id, slot_type, segment, window)` compute and store:[^15][^16][^17][^1]

- `ReachEfficiency = impressions / (ad_spend + compute_cost + api_cost)`
- `ClickEfficiency = clicks / total_cost`
- `CAC = total_cost / installs` (or new customers)
- `ROAS = revenue / total_cost`
- `CostPerSuccessfulSession = total_cost / successful_sessions` (if defined)

Expose via API:

- `GET /api/agents/{id}/performance` → returns metrics and charts.


### 8.3 Composite performance score

Codex: implement a scoring function:

```python
CompositePerformanceScore = 
    w1 * normalized(CAC) +
    w2 * normalized(ROAS) +
    w3 * normalized(error_rate) +
    w4 * normalized(approval_override_rate) +
    w5 * normalized(policy_violation_count)
```

- Lower CAC and error/violation rates should increase score (normalize accordingly).
- Use this score to:
    - Rank agents within each slot.
    - Power “Top agents” lists in catalog and auto‑selection for new playbooks.[^1]

***

## 9. Simulation, sandboxing, and tests

Codex: build a **SimulationHarness** and **SandboxRunner** as per the report and security guidance.[^18][^14][^8][^1]

### 9.1 Simulation harness

- For each slot type (e.g., Reddit, Meta):
    - Provide synthetic data: typical subreddit sets, pseudo performance data, fake user cohorts.
    - Define evaluation metrics: compliance, content quality, simulated CTR.
- When author submits an agent:
    - Run 10–20 synthetic scenarios.
    - Ensure:
        - No policy violations.
        - Outputs within quality thresholds.
        - Budget and frequency respected.[^14][^18][^1]


### 9.2 Kubernetes sandbox

Codex:

- Launch each agent in a dedicated Kubernetes pod with:
    - `networkPolicy` restricting non‑whitelisted egress.
    - `resourceQuota` (CPU/mem) to avoid DoS.
    - Non‑root user.[^8][^1]
- Provide environment variables only for **proxied tools**, not raw secrets.

***

## 10. GTM‑ready features and dashboards

Codex: ensure v1 ships with **minimum GTM‑critical surfaces**:[^1]

- Startup dashboard:
    - For each running playbook:
        - “Users acquired this period”, “CPA”, “Projected installs vs goal”.
        - Breakdown by agent: spend, CPA, CompositePerformanceScore.
- Author dashboard:
    - For each agent:
        - “Products using this agent”, “Spend managed”, “Avg CPA/ROAS”, “Rank in slot”.
        - Revenue share earned.
- Admin dashboard:
    - Incident list (policy violations, anomalies).
    - Agent status (submitted/in_review/approved/suspended).
    - RiskRegistry entries and last audit date.

These dashboards must be wired to the metrics and logs defined above to prove **real growth impact** to early design partners.[^1]

***

If you want, I can next turn this into **concrete folder structure + example code stubs** (FastAPI routers, LangGraph graph definitions, Agent SDK classes) so Codex can generate actual files and wire them up with minimal human editing.

<div align="center">⁂</div>

[^1]: Analogi-i-rynochnyi-kontekst.pdf

[^2]: https://www.langchain.com/langgraph

[^3]: https://langfuse.com/blog/2025-03-19-ai-agent-comparison

[^4]: https://www.pearlcohen.com/new-guidance-under-the-eu-ai-act-ahead-of-its-next-enforcement-date/

[^5]: https://artificialintelligenceact.eu/article/26/

[^6]: https://openagent.bot/agents/langgraph/

[^7]: https://blog.sentry.io/ai-agent-observability-developers-guide-to-agent-monitoring/

[^8]: https://www.sysdig.com/learn-cloud-native/top-8-ai-security-best-practices

[^9]: https://www.ibm.com/think/topics/langgraph

[^10]: https://www.sentinelone.com/cybersecurity-101/data-and-ai/ai-security-best-practices/

[^11]: https://www.legalithm.com/en/blog/eu-ai-act-compliance-checklist-2026

[^12]: https://www.digitalapplied.com/blog/eu-ai-act-2026-compliance-european-business-guide

[^13]: https://ecosire.com/blog/eu-ai-act-compliance-2026

[^14]: https://www.tigera.io/learn/guides/llm-security/ai-safety/

[^15]: https://blog.thinkpol.ai/posts/07-ai-monitoring-roi-business-value/

[^16]: https://www.mindstudio.ai/blog/calculating-ai-agent-roi

[^17]: https://dev.to/kuldeep_paul/top-10-metrics-to-monitor-for-reliable-ai-agent-performance-4b36

[^18]: https://arxiv.org/abs/2507.21504

