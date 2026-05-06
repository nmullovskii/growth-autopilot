# Growth Autopilot: Current Project State

Last updated: 2026-05-06
Audience: new technical team members and their Codex agents
Scope: current codebase state, working infrastructure, dormant components, and the missing work required to launch campaigns end-to-end via Meta and Google APIs

## Purpose of this document

This file is the operational context document for the repo as it exists today.

Use it to answer four questions quickly:

1. What is already implemented and usable?
2. What exists only as scaffolding, simulation, or product intent?
3. What infrastructure/components are present but not yet integrated into the live path?
4. What must be built next to support real campaign launch and optimization through Meta and Google APIs?

This document is intentionally based on the current repository state, not just on product-spec markdown.

## Repo layout

- `growth-autopilot-backend/`
  FastAPI backend, SQLAlchemy models, migrations, playbook logic, billing guardrails, channel-connection flows, orchestration scaffolding, metrics/policy services.
- `growth-autopilot-frontend/`
  Next.js frontend with startup onboarding/campaign flow and author/agent UI.
- `agent-sdk/`
  Shared Python SDK with `BaseAgent`, `AgentRuntimeContext`, tool proxies, policies, and built-in example agents.
- `instructions/`
  Product docs/specs/design guidance. Some files are mature docs, some are still prompt-like spec artifacts from earlier scaffolding.

## Executive summary

The project is no longer a static prototype only. It now has:

- a real FastAPI backend,
- a real Next.js frontend,
- database models and Alembic migrations,
- auth,
- product onboarding,
- recommended playbooks,
- startup channel connection flows,
- billing/readiness guardrails,
- agent authoring scaffolding,
- a Meta Marketing API launch endpoint,
- a LangGraph-based orchestration skeleton,
- a shared agent SDK with built-in example agents and policy-aware tool proxies.

However, the product is still in a hybrid state:

- some critical paths are production-shaped and partially functional,
- some paths are demo/simulated,
- some important services exist but are not wired into runtime execution,
- end-to-end campaign launch from playbook run to live external channel execution is not complete.

The most important reality:

- Meta API support is the furthest along and includes a real campaign creation path.
- Google Ads support exists mostly as connection/readiness scaffolding plus simulated/proxy agent logic, not a real Google Ads API integration.
- LangGraph orchestration exists structurally, but it is not yet the live execution engine for startup campaigns.

## What is working today

### Backend foundation

The backend is a real FastAPI application:

- entrypoint: `growth-autopilot-backend/app/main.py`
- configuration: `growth-autopilot-backend/app/config.py`
- DB wiring: `growth-autopilot-backend/app/database.py`
- migrations: `growth-autopilot-backend/alembic/`

Current backend capabilities include:

- JWT auth and role-aware tenant retrieval
- tenant/product persistence
- playbook catalog seed on startup
- product-based playbook recommendation
- playbook run creation/pause/resume/basic budget editing
- channel connection storage and validation
- billing readiness checks
- Meta setup overview + asset listing + live campaign launch endpoint
- agent template listing, draft agent creation, sandbox simulation, submission state changes

### Frontend foundation

The frontend is a real Next.js app, not only the older static `index.html` prototype.

The strongest implemented startup UI is:

- `growth-autopilot-frontend/src/components/startup/StartupChannelActivationWizard.tsx`

This wizard already covers:

- product setup
- recommendation/reasoning flow
- channel activation setup
- creative planning guidance
- launch preparation

It is backed by real API calls in:

- `growth-autopilot-frontend/src/lib/api.ts`

### Playbook catalog and recommendation

The backend seeds a deterministic playbook catalog from built-in agent templates:

- `growth-autopilot-backend/app/services/seed.py`

Current built-in playbooks include:

- `Meta First Campaign`
- `Google Search Starter`
- `Paid Launch: Meta + Search`
- `Video + Demand Capture: YouTube Ads + Search`
- `Owned Channel Activation`

This means the product already has a concrete catalog and no longer depends only on static mock data.

### Channel connection model

There is a proper `channel_connections` persistence layer:

- model: `growth-autopilot-backend/app/models/channel_connections.py`
- router: `growth-autopilot-backend/app/routers/channel_connections.py`
- service: `growth-autopilot-backend/app/services/channel_connection_service.py`

Current supported channel types:

- `meta_ads`
- `google_ads`
- `youtube_ads`
- `youtube_channel`

Status model already supports:

- `not_connected`
- `needs_setup`
- `connected`
- `connected_with_warnings`
- `unsupported_for_goal`
- `error`

### Meta integration: current reality

Meta is the most advanced paid channel implementation.

What exists today:

- OAuth start flow with generated redirect URL
- OAuth callback handling
- encrypted credential storage
- connection sync against Meta assets
- account/page/pixel/Instagram actor detail storage
- connection validation
- asset listing endpoint
- live campaign launch endpoint

Key files:

- `growth-autopilot-backend/app/services/meta_ads_service.py`
- `growth-autopilot-backend/app/routers/meta_ads.py`
- `growth-autopilot-backend/app/services/channel_connection_service.py`
- `instructions/meta-channel-setup-overview.md`

The live Meta launch flow can currently create:

- campaign
- ad set
- ad creative
- ad

through the Graph/Marketing API, using:

- ad account ID
- page ID
- creative payload
- targeting payload
- daily budget

This is a real external API path, not just simulation.

### Google support: current reality

Google support exists, but it is not equivalent to Meta yet.

What exists today:

- Google Ads connection record and details model
- Google start/callback endpoints
- readiness validation rules
- product/channel recommendation logic for Google playbooks
- a Google Ads tool proxy in the SDK
- built-in example agents for search and YouTube campaigns

Key limitation:

- the current Google connection path is effectively manual setup metadata capture, not a real OAuth-to-live-API integration.

`GoogleAdsConnectionService` currently returns `manual_setup_required` and does not perform live Google token exchange or Google Ads API operations.

The SDK `GoogleAdsToolProxy` currently returns structured simulated results and logs/billing callbacks, but it does not call the real Google Ads API.

### Agent SDK and built-in agents

The shared SDK is real and useful:

- base classes: `agent-sdk/growth_agent_sdk/base.py`
- runtime context: `agent-sdk/growth_agent_sdk/context.py`
- spec model: `agent-sdk/growth_agent_sdk/spec.py`
- tool proxies: `agent-sdk/growth_agent_sdk/tools/`

Built-in example agents exist for:

- Meta optimizer
- Meta Advantage+
- Google Search
- Google YouTube Ads
- Reddit seeding
- YouTube owned channel publishing
- cross-channel orchestration

The backend registry resolves these built-ins here:

- `growth-autopilot-backend/app/agents/registry.py`

### Policy layer

There is already a real policy abstraction:

- `growth-autopilot-backend/app/policies/engine.py`
- `growth-autopilot-backend/app/policies/meta_policy.py`
- `growth-autopilot-backend/app/policies/google_ads_policy.py`
- `growth-autopilot-backend/app/policies/reddit_policy.py`
- `growth-autopilot-backend/app/policies/email_policy.py`

Tool proxies can enforce policy bundles before executing actions.

This is important because the safety/control model is not absent; it is present but only partially exercised in the live system.

## What is implemented but not truly live yet

This section matters most for new contributors. Several components look complete at first glance, but are not yet part of the real execution path.

### LangGraph orchestration is present but not operationalized

Files:

- `growth-autopilot-backend/app/orchestrator/graph_builder.py`
- `growth-autopilot-backend/app/orchestrator/state.py`
- `growth-autopilot-backend/app/orchestrator/nodes/`
- `growth-autopilot-backend/app/orchestrator/scheduler.py`

What exists:

- `PlaybookState`
- graph builder
- `load_context` node
- generic agent node factory
- optimizer node
- scheduler helper

What is missing:

- no runtime service that turns `PlaybookRun` records into actual LangGraph executions
- no linkage from `/api/playbook-runs` creation into graph compilation/execution
- no durable LangGraph checkpointer/state store integration
- `langgraph_thread_id` exists on `PlaybookRun`, but is not actively used
- scheduler is defined, but not started from `app/main.py`

Important conclusion:

- LangGraph is in the repo and is part of the intended architecture, but startup campaigns are not currently being run through it in production flow.

### Built-in agents are only partly real

The orchestration node factory tries to dispatch to real built-in agents. That is good. But the actual runtime behavior depends on the tool proxy beneath each agent.

Current split:

- Meta built-ins can conceptually sit on a real API-backed surface, but are not yet wired to reuse the live backend `MetaAdsService`.
- Google built-ins sit on a proxy that is still simulated.
- unknown/custom author agents fall back to structured simulation automatically.

So agent execution today is best described as:

- framework exists,
- built-in agent examples exist,
- end-to-end campaign execution is not yet consistently backed by real channel APIs.

### Review pipeline exists but is not wired into submission workflow

Files:

- `growth-autopilot-backend/app/services/review_pipeline.py`
- `growth-autopilot-backend/app/routers/agents.py`

Current state:

- agent submission changes status to `submitted`
- review pipeline service exists
- simulation harness exists
- audit logging exists

Missing:

- `submit` does not trigger `ReviewPipelineService.run(...)`
- no background worker/review queue
- no storage/upload flow for real code bundles
- no object storage integration for agent bundles

### Post-market monitoring exists but is dormant

Files:

- `growth-autopilot-backend/app/services/post_market_monitor.py`
- `growth-autopilot-backend/app/orchestrator/scheduler.py`

Current state:

- anomaly detection logic exists for policy-violation spikes and error-rate spikes
- agent suspension logic exists
- run pausing logic exists

Missing:

- scheduler not started
- no evidence of periodic `run_checks()` invocation from app startup
- limited real metrics ingestion to make these checks meaningful today

### Kubernetes/agent sandbox infrastructure exists only as a placeholder

File:

- `growth-autopilot-backend/k8s/agent-pod-template.yaml`

Current state:

- there is explicit intent for sandboxed agent execution infrastructure

Missing:

- no runtime that provisions pods per agent run
- no job runner / queue / executor manager in backend
- no deployment integration path in the codebase

### Telemetry exists, but only baseline setup is visible

Files:

- `growth-autopilot-backend/app/telemetry/otel.py`

Current state:

- OpenTelemetry tracer setup exists
- backend startup initializes OTLP exporter

Missing:

- broad span coverage in services/nodes
- correlation between playbook runs, agent runs, tool calls, and external API events

## Current product truth by major area

### Startup flow

Current truth:

- strong UI exists
- backend API exists
- recommendations and readiness logic are implemented
- launch preparation is much further along than actual autonomous campaign execution

The startup path is best described as:

- product and channel setup: mostly real
- campaign recommendation: real
- creative planning: partly real, partly LLM/fallback guided
- actual live autonomous playbook execution: not complete

### Author flow

Current truth:

- author-facing templates and agent CRUD are real
- sandbox results are simulated but useful
- submission state changes are real
- performance reporting is currently demo-style data in the router

The author path is best described as:

- good scaffolding for the product concept
- not yet a full marketplace runtime

### Billing/readiness

Current truth:

- readiness guardrails are real and important
- launch can be blocked if billing/channel setup is incomplete

This is already part of the live decision path and should be preserved as the real execution layer matures.

## Current Meta API status

### What is already good

- The codebase has a real Meta Marketing API client in `MetaAdsService`.
- OAuth and connection persistence are implemented.
- Asset resolution and validation are implemented.
- Campaign creation uses real API semantics.
- Tests cover the launch request shape and connection flow.

### What is still missing for a full platform-grade Meta path

1. Playbook-run integration
   A startup can create a `PlaybookRun`, but the playbook run does not currently invoke Meta campaign launch automatically through LangGraph or a dedicated execution service.

2. Mapping from playbook/agent outputs to real launch payloads
   There is no normalized translator that takes agent output and turns it into `MetaCampaignLaunchRequest`.

3. Creative asset pipeline
   The current launch endpoint expects image hash or image URL in the request. There is no integrated creative upload/storage workflow to generate Meta-ready image assets from the frontend flow.

4. Live insights ingestion
   There is no clear scheduled loop that pulls Meta performance data back into:
   - `PlaybookRun`
   - `AgentRunMetrics`
   - `PlaybookRunMetrics`
   - optimizer state

5. Budget/optimization loop
   The optimizer node exists, but it is not connected to a live cycle that:
   - reads actual Meta insights,
   - updates budget allocation,
   - pushes budget changes back to Meta campaigns.

6. Existing-campaign lifecycle
   There is not yet a clean persistence model tying:
   - playbook run
   - slot
   - agent
   - external Meta campaign/adset/ad ids
   together for later pause/resume/update/reporting.

7. Approval/HITL integration
   HITL node scaffolding exists, but content approval is not yet part of the actual Meta launch execution chain.

### Recommended next steps for Meta

Build in this order:

1. Add a `PlaybookExecutionService` that compiles/runs a graph for each active run.
2. Persist agent-to-external-object mappings for Meta campaign/adset/ad IDs.
3. Introduce a translator from agent output to `MetaCampaignLaunchRequest`.
4. Store creative assets and support Meta image upload/hash generation.
5. Add a Meta insights sync job and write back metrics to run/agent tables.
6. Add budget update/pause endpoints in the service layer and connect optimizer decisions to them.

## Current Google API status

### What is already good

- Product language, playbooks, frontend flow, readiness model, and built-in agents all include Google as a first-class concept.
- Eligibility logic already understands `search_paid` and `video_paid`.
- There is a shared proxy abstraction for Google Ads actions.

### What is not real yet

1. Real OAuth
   `GoogleAdsConnectionService.start_oauth()` currently returns `manual_setup_required`.

2. Real token exchange/storage
   There is no implemented Google OAuth exchange comparable to Meta.

3. Real Google Ads API client
   There is no backend Google Ads service equivalent to `MetaAdsService`.

4. Real launch path
   The SDK proxy methods like:
   - `create_search_campaign`
   - `create_ad_group`
   - `add_keywords`
   - `create_responsive_search_ad`
   - `create_youtube_campaign`
   return structured simulated results, not live API calls.

5. Real account discovery and validation
   Accessible customer listing and conversion action listing are placeholders.

6. Real metrics ingestion
   No implemented Google Ads performance sync loop exists.

### Recommended next steps for Google

Build in this order:

1. Implement a real `GoogleAdsService` in the backend.
2. Add real OAuth/token storage for Google Ads.
3. Replace manual callback payload assumptions with real Google account discovery.
4. Replace the SDK proxy’s simulated operations with real Google Ads API calls or route them through the backend service.
5. Add launch payload schemas for search and YouTube campaign types.
6. Add metrics sync, campaign budget update, pause/resume, and error handling.

## Key architecture gaps blocking true end-to-end campaign automation

These are the main blockers between current state and a genuine autonomous growth platform.

### 1. No unified execution service

There is no single service that:

- selects active runs,
- compiles their playbook graph,
- executes each node,
- persists state,
- writes audit/metrics records,
- retries failures,
- resumes runs on schedule.

This is the highest-leverage missing backend component.

### 2. No bridge between `PlaybookRun` and external campaign objects

The DB tracks runs and budgets, but not a proper normalized set of external campaign resources across channels.

Needed next:

- external campaign table or run metadata contract for:
  - channel
  - external account id
  - campaign id
  - ad group/ad set id
  - creative id
  - status
  - last sync timestamp

### 3. Metrics pipeline is incomplete

There are metrics models and services, but not a complete loop that:

- ingests live channel insights,
- attributes them to playbook run + agent + slot,
- updates optimizer inputs,
- powers frontend reporting with real numbers.

### 4. Agent runtime is not yet separated cleanly from API integrations

Right now there is a split brain:

- backend has a real `MetaAdsService`
- SDK proxies perform direct/simulated action behavior

The team should choose one pattern:

- either agents call backend-owned channel services,
- or SDK proxies become thin real adapters around approved external APIs with shared credential/state resolution.

Do not keep both in parallel long-term.

### 5. Review/compliance loop is not closed

Policies exist.
Review pipeline exists.
Post-market monitoring exists.
Audit logging exists.

But they are not yet part of one closed operational lifecycle.

Needed next:

- submit -> review job -> approved/rejected
- approved agents only in runnable catalog
- runtime metrics feed monitoring
- monitoring can suspend agents and pause dependent runs

## Existing infrastructure/components that must not be ignored

These are important because they already exist and should be extended, not rebuilt from scratch.

### LangGraph stack

Already exists:

- graph builder
- state model
- nodes
- `langgraph` dependency

Interpretation:

- do not replace it casually with a bespoke orchestrator unless there is a strong reason.
- the better next move is to wire the current LangGraph skeleton into actual run execution.

### Billing/readiness guardrails

Already exists:

- `BillingService`
- native billing readiness snapshots/checks
- launch blocking logic

Interpretation:

- keep these guardrails in the live launch path.
- do not bypass them when implementing execution.

### Policy engine and tool proxies

Already exists:

- policy bundles
- enforcement hooks
- action logging callbacks
- billing callbacks

Interpretation:

- real channel execution should continue to pass through this safety layer.

### Review pipeline and simulation harness

Already exists:

- synthetic scenarios by slot
- pass-rate based review logic

Interpretation:

- use this as the initial automated quality gate for new author agents instead of inventing another review system.

### Telemetry and audit trail

Already exists:

- OTel setup
- audit log creation in multiple services

Interpretation:

- execution work should extend these paths rather than add separate observability patterns.

## What a new engineer or Codex agent should assume

Assume the following as project truth unless code changes prove otherwise:

1. The frontend startup campaign wizard is a serious implementation, not throwaway mock UI.
2. Meta is the primary real paid-channel execution candidate today.
3. Google is product-defined but still backend-incomplete.
4. LangGraph is intended to be the orchestration backbone, but it is not yet the active runtime.
5. Many author/monitoring/compliance systems are scaffolded and should be wired up, not discarded.
6. Several endpoints currently return demo/simulated outputs and should not be mistaken for production analytics.

## Suggested implementation priorities

If the goal is to make the product genuinely launch campaigns end-to-end, the recommended order is:

1. Build `PlaybookExecutionService` and wire `PlaybookRun` to LangGraph execution.
2. Finish the Meta end-to-end path first:
   run -> agent output -> launch payload -> live Meta objects -> metrics sync -> optimizer feedback.
3. Introduce persistent external campaign resource tracking.
4. Wire monitoring, audit, and readiness into the run lifecycle.
5. Implement real Google Ads service and replace Google simulation/proxy placeholders.
6. Wire agent submission to the review pipeline and make approval status affect runtime eligibility.

## Quick file map for future work

### Backend execution

- `growth-autopilot-backend/app/orchestrator/graph_builder.py`
- `growth-autopilot-backend/app/orchestrator/state.py`
- `growth-autopilot-backend/app/orchestrator/nodes/agent_node.py`
- `growth-autopilot-backend/app/orchestrator/scheduler.py`
- `growth-autopilot-backend/app/models/playbook_run.py`

### Meta

- `growth-autopilot-backend/app/services/meta_ads_service.py`
- `growth-autopilot-backend/app/routers/meta_ads.py`
- `growth-autopilot-backend/app/services/channel_connection_service.py`
- `growth-autopilot-backend/app/schemas/meta_ads.py`

### Google

- `growth-autopilot-backend/app/services/channel_connection_service.py`
- `agent-sdk/growth_agent_sdk/tools/google_ads_proxy.py`
- `agent-sdk/examples/google_search_campaign_agent.py`
- `agent-sdk/examples/google_youtube_campaign_agent.py`

### Agent/author systems

- `growth-autopilot-backend/app/services/agent_service.py`
- `growth-autopilot-backend/app/services/review_pipeline.py`
- `growth-autopilot-backend/app/services/simulation_harness.py`
- `growth-autopilot-backend/app/agents/registry.py`

### Safety/compliance/monitoring

- `growth-autopilot-backend/app/policies/engine.py`
- `growth-autopilot-backend/app/services/post_market_monitor.py`
- `growth-autopilot-backend/app/services/audit_service.py`
- `growth-autopilot-backend/app/models/risk_registry.py`

### Frontend startup launch flow

- `growth-autopilot-frontend/src/components/startup/StartupChannelActivationWizard.tsx`
- `growth-autopilot-frontend/src/lib/api.ts`

## Final note

The repo already contains the right major ingredients:

- product UX,
- backend API,
- DB schema,
- playbooks,
- agent SDK,
- policies,
- LangGraph skeleton,
- billing guardrails,
- Meta live-launch surface.

The main problem is not lack of architecture. The main problem is that the architecture is only partially connected into one real run-time path.

The best next engineering work is integration work:

- connect existing pieces,
- replace stubs with real adapters,
- persist the missing run/channel state,
- and make LangGraph actually drive campaigns.
