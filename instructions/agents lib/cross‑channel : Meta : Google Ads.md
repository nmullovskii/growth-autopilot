<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# now take the most impactful and create superdetailed step by step spec for claude code so it gets implemented within the platform

To make this actionable for Claude Code, focus v1 on **three core agents** that sit at the heart of your platform:

1. Cross‑channel Orchestration \& Budget Optimizer (the “brain”).
2. Meta Advantage+ Campaign Builder \& Optimizer.
3. Google Ads / YouTube Ads Campaign Architecture Agent.

Below is a **step‑by‑step implementation spec** Claude Code can follow inside your existing FastAPI + LangGraph backend and React frontend.[^1][^2][^3][^4]

***

## 0. Assumptions \& repo structure

Assume the repo roughly follows:

- `backend/`
    - `app/main.py` – FastAPI entrypoint.
    - `app/api/` – routers.
    - `app/models/` – Pydantic + ORM models.
    - `app/orchestration/` – LangGraph graphs and orchestration utilities.
    - `app/agents/` – agent implementations (Meta, Google, Reddit…).
    - `app/services/` – external service integrations (Meta API, Google Ads API).
- `frontend/` – React/Next app that already has basic shells for:
    - Startup onboarding, playbooks, and dashboards.

Where I say “Claude Code: …” that is an instruction you can give directly in the VS Code Claude chat.

***

## 1. Cross‑channel Orchestration \& Budget Optimizer

### 1.1 Data models

Claude Code: open `backend/app/models/` and create:

1. `playbook.py`
```python
from pydantic import BaseModel
from typing import Literal, Dict, List, Optional
from datetime import datetime

PlaybookGoal = Literal["new_users", "trials", "subscriptions"]

class Playbook(BaseModel):
    id: str
    name: str
    description: str
    goal: PlaybookGoal
    target_segment: str  # e.g. "eu_b2c_edtech"
    is_active: bool

class Slot(BaseModel):
    id: str
    playbook_id: str
    position: int
    type: Literal[
        "tofu_org",
        "tofu_paid",
        "social_influence",
        "lifecycle",
        "search_paid",
        "video_paid"
    ]
    metric: Literal["CPA", "ROAS", "CPC", "CPE"]
    input_schema: dict
    output_schema: dict
```

2. `playbook_run.py`
```python
class PlaybookRunStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

class PlaybookRun(BaseModel):
    id: str
    playbook_id: str
    tenant_id: str
    product_id: str
    status: PlaybookRunStatus
    start_date: datetime
    end_date: Optional[datetime]
    budget_total: float
    budget_allocated_per_agent: Dict[str, float]
    budget_spent_per_agent: Dict[str, float]
    target_cpa: Optional[float]
    created_at: datetime
```

3. `metrics.py`
```python
class AgentRunMetrics(BaseModel):
    agent_id: str
    slot_type: str
    tenant_segment: str
    time_window_start: datetime
    time_window_end: datetime
    impressions: int
    clicks: int
    installs: int
    revenue: float
    ad_spend: float
    compute_cost: float
    api_cost: float
    error_rate: float
    latency_p95_ms: float
    approval_override_rate: float
```


### 1.2 LangGraph PlaybookState and graph builder

Claude Code: in `backend/app/orchestration/playbook_state.py`:

```python
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime

class Event(BaseModel):
    timestamp: datetime
    type: str  # impression, click, install, purchase, etc.
    agent_id: str
    channel: str
    properties: Dict[str, Any]

class PlaybookState(BaseModel):
    tenant_id: str
    product_id: str
    playbook_id: str
    playbook_run_id: str

    goals: Dict[str, Any]
    budget_total: float
    budget_allocated_per_agent: Dict[str, float]
    budget_spent_per_agent: Dict[str, float]

    events_log: List[Event]
    agent_outputs: Dict[str, Any]
    approvals: Dict[str, bool]
    run_metadata: Dict[str, Any]
```

Claude Code: in `backend/app/orchestration/graph_builder.py`, implement:

- A function `build_playbook_graph(playbook: Playbook, slots: List[Slot]) -> Graph` using LangGraph, where nodes are:
    - `load_context` – load product, goals, budgets into `PlaybookState`.
    - For each slot:
        - `run_slot_<slot_type>` – calls the appropriate agent (e.g., MetaAgent for `tofu_paid`, GoogleAgent for `search_paid`, RedditAgent for `tofu_org`).
    - Optional `optimizer_node` that runs AFTER agents and updates `budget_allocated_per_agent` based on CPA/ROAS.

Pseudo‑code:

```python
from langgraph.graph import StateGraph

def build_playbook_graph(playbook, slots, agent_registry) -> StateGraph:
    graph = StateGraph(PlaybookState)

    graph.add_node("load_context", load_context_node)

    last_node = "load_context"
    for slot in sorted(slots, key=lambda s: s.position):
        node_name = f"slot_{slot.position}_{slot.type}"
        graph.add_node(node_name, make_slot_node(slot, agent_registry))
        graph.add_edge(last_node, node_name)
        last_node = node_name

    graph.add_node("optimizer", optimizer_node)
    graph.add_edge(last_node, "optimizer")

    graph.set_entry_point("load_context")
    return graph
```

Refer to FastAPI + LangGraph patterns for structuring the graph and exposing it as an API.[^2][^3][^5][^4][^1]

### 1.3 Budget optimization logic (multi‑armed bandit lite)

Claude Code: implement `optimizer_node(state: PlaybookState) -> PlaybookState`:

- For each agent with recent metrics:
    - Calculate CPA and ROAS from `AgentRunMetrics`.
- Use simple epsilon‑greedy or softmax:
    - Let `score = w1*(normalized ROAS) – w2*(normalized CPA)`; update `budget_allocated_per_agent` to slightly favor higher scores but maintain some exploration.
- Clamp changes (e.g., max ±20% change per day) to avoid volatility.

***

## 2. Meta Advantage+ Campaign Builder \& Optimizer

### 2.1 Meta service integration skeleton

Claude Code: in `backend/app/services/meta_service.py`:

- Define a `MetaClient` wrapper around the Marketing API:

```python
class MetaClient:
    def __init__(self, access_token: str, app_id: str, app_secret: str):
        ...

    def create_advantage_plus_app_campaign(self, params: dict) -> str:
        """Create Advantage+ App campaign and return campaign_id."""
        ...

    def update_campaign_budget(self, campaign_id: str, daily_budget: float) -> None:
        ...

    def fetch_insights(self, campaign_id: str, date_range: dict) -> dict:
        ...
```

Make sure you target the current API versions and Advantage+ setup that Meta is unifying around for AI‑driven campaigns.[^6][^7][^8]

### 2.2 MetaAgentSpec and runtime

Claude Code: in `backend/app/agents/meta_agent.py`:

1. Define `MetaAgentSpec`:
```python
from pydantic import BaseModel
from typing import List, Literal, Dict, Any

class MetaAgentSpec(BaseModel):
    id: str
    compatible_slot_types: List[Literal["tofu_paid"]]
    channels: List[Literal["meta_ads"]]
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    runtime_config_schema: Dict[str, Any]
    policies: List[str]  # e.g. ["meta_ads_policy"]
```

2. Implement `MetaAdvantagePlusAgent`:
```python
class MetaAdvantagePlusAgent(BaseAgent):
    spec = MetaAgentSpec(
        id="meta_advantage_plus_app_installs",
        compatible_slot_types=["tofu_paid"],
        channels=["meta_ads"],
        input_schema={...},
        output_schema={...},
        runtime_config_schema={...},
        policies=["meta_ads_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        # 1. Extract goal, budget, and product info from context.state_snapshot
        # 2. If campaign_id not in state, create Advantage+ App campaign
        # 3. Upload creatives (images/videos/text) via MetaClient
        # 4. Ensure Advantage+ Creative enhancements are enabled by default
        #    and creative diversity is high.[web:209][web:206][web:180]
        # 5. Return AgentOutput with campaign_id and any created asset_ids
        ...
```

Use current best practices:

- Consolidate campaigns, use broad Advantage+ audience, rely on creative diversity as the main lever.[^9][^10][^6]
- Make sure Pixel+CAPI events are already set or warn otherwise.[^11][^10][^12]


### 2.3 Meta optimization loop

Claude Code: inside `MetaAdvantagePlusAgent` or a separate `MetaOptimizationAgent`:

- Fetch daily insights for the campaign: spend, installs, CPA, ROAS, learning phase, breakdowns.[^10][^12]
- Logic:
    - If CPA < target and conversions > N: recommend or auto‑apply a small budget increase (e.g., +20%).
    - If CPA > 2x target or ROAS < threshold: flag for budget decrease or pause; feed metrics into PlaybookState and the orchestrator’s optimizer.
- Always obey Meta’s recommended patience in learning phase before making drastic changes.[^13][^6][^10]

***

## 3. Google Ads / YouTube Ads Campaign Architecture Agent

### 3.1 Google Ads client setup

Claude Code: in `backend/app/services/google_ads_service.py`:

- Wrap the official Google Ads API client:

```python
from google.ads.googleads.client import GoogleAdsClient

class GoogleAdsService:
    def __init__(self, customer_id: str):
        self.client = GoogleAdsClient.load_from_storage(version="v23")
        self.customer_id = customer_id

    def create_search_campaign(self, config: dict) -> str:
        ...

    def create_youtube_campaign(self, config: dict) -> str:
        ...

    def fetch_metrics(self, campaign_id: str, date_range: dict) -> dict:
        ...
```

Follow Google’s Ads API structure guidance for campaign/ad group/criterion relationships and batched mutates.[^14][^15]

### 3.2 Search campaign structurer agent

Claude Code: in `backend/app/agents/google_agent.py`:

1. A `GoogleSearchCampaignAgent` that:

- Converts product goal + budget into a simple but strong search campaign:
    - Uses a concise account structure as per 2026 best practices: limited campaigns/ad groups, high‑intent keywords, responsive search ads.[^16][^17][^18]
- Steps:

1. Build **atomic keyword lists** from seed keywords (if provided) or generate them from product description.[^17]
2. Filter for **transactional intent** terms (learn / info keywords filtered out).[^16][^17]
3. Create 1–2 campaigns:
        - Campaign 1: Exact match.
        - Campaign 2: Phrase match.
Use shared budgets to balance.[^17]
4. Create ad groups with tightly themed keyword clusters and RSAs.
5. Set bidding to Maximize Conversions with tCPA if enough data; otherwise Maximize Clicks with the goal of seeding data.[^18][^16]

2. A `GoogleYouTubeCampaignAgent` that:

- Sets up skippable in‑stream or in‑feed ads for the same product, tying to the same conversion goals where possible.[^19][^20]


### 3.3 Google Ads quality \& policy checker

Claude Code: in `backend/app/agents/google_policy_agent.py`:

- Before creating campaigns:
    - Check ad copy and landing pages for violations against Google Ads policies (dangerous products, unsubstantiated superlatives, etc.).[^20]
    - (Optional advanced) Use v23.1 `text_guidelines` to restrict AI‑generated copy from using banned patterns when we let Google auto‑generate assets.[^21]

***

## 4. Wiring into the platform API

### 4.1 Orchestrator endpoints

Claude Code: in `backend/app/api/playbooks.py`:

Add:

- `POST /api/playbooks/{id}/runs` – create `PlaybookRun`, build LangGraph graph using `build_playbook_graph`, and schedule execution (e.g., via background task or job queue).
- `GET /api/playbook-runs/{run_id}` – return:
    - State summary (budget, status).
    - Aggregated `AgentRunMetrics` per agent + slot, for the frontend dashboard.

Use FastAPI + LangGraph integration examples as pattern.[^3][^5][^4][^1][^2]

### 4.2 Agent registry

Claude Code: add `backend/app/agents/registry.py`:

```python
AGENT_REGISTRY = {
    "meta_advantage_plus_app_installs": MetaAdvantagePlusAgent(),
    "google_search_core": GoogleSearchCampaignAgent(),
    "google_youtube_core": GoogleYouTubeCampaignAgent(),
    # later: reddit_launch_agent, linkedin_sponsored_agent, etc.
}

def resolve_agent_for_slot(slot: Slot) -> BaseAgent:
    # For now, simple mapping from slot.type and channel to agent
    ...
```

The `make_slot_node(slot, agent_registry)` in `graph_builder.py` should:

- Look up the agent.
- Call `agent.run(context)` and merge the resulting `AgentOutput` into `PlaybookState.agent_outputs` + `events_log`.

***

## 5. Data collection \& optimization feedback loop

Claude Code: implement a `MetricsCollector` service:

- For Meta:
    - Pull insights daily per campaign: impressions, clicks, installs, spend, purchases.[^12][^22][^10]
- For Google:
    - Pull reports via Google Ads API for target campaigns.[^15][^14]

Write to `AgentRunMetrics` table, then:

- A cron or scheduled job recalculates:
    - CPA, ROAS, ReachEfficiency, CompositePerformanceScore.
- Update `PlaybookState.budget_allocated_per_agent` using the optimizer node each day.

This closes the loop between real performance and orchestration decisions.

***

## 6. Frontend expectations (brief)

To let Claude Code generate frontend wiring later, keep API contracts simple:

- Startup dashboard expects from `/api/playbook-runs/{id}`:
    - `spend`, `installs`, `cpa`, and `goalProgress`.
    - `agents` array with `{ agentId, channel, slotType, spend, installs, cpa, compositeScore, status }`.
- “Optimization hints” endpoint (optional):
    - `GET /api/playbook-runs/{id}/suggestions` – returns propositions like “shift 20% from Meta to Google” based on optimizer outputs.

***

If you like, next step I can turn this into **explicit Claude Code chat prompts** (copy‑paste scripts) for each major step: orchestrator skeleton, Meta agent, Google agent, metrics pipeline, so you can iteratively paste them into your VS Code Claude panel and get code generated in the right files.
<span style="display:none">[^23]</span>

<div align="center">⁂</div>

[^1]: https://www.reddit.com/r/FastAPI/comments/1s7ynzw/built_a_productionready_fastapi_langgraph/

[^2]: https://www.zestminds.com/blog/build-ai-workflows-fastapi-langgraph/

[^3]: https://www.youtube.com/watch?v=vilLtDjjWUU

[^4]: https://offline.ramybrook.com/social-beat/langgraph-with-fastapi-a-beginners-guide-1764798104

[^5]: https://forum.langchain.com/t/has-anyone-integrated-a-multi-agentic-system-in-langgraph-with-fastapi/648

[^6]: https://cloudixdigital.com/meta-advantage-campaigns-a-guide-to-ai-driven-ad-automation-2026-update/

[^7]: https://www.socialmediatoday.com/news/meta-updates-marketing-api-to-align-with-latest-ad-shifts/812648/

[^8]: https://www.facebook.com/business/ads/meta-advantage-plus

[^9]: https://www.admove.ai/blog/meta-advantage-creative-best-practices-for-2026

[^10]: https://leadsync.me/blog/meta-ads-best-practices/

[^11]: https://www.conversios.io/blog/meta-advantage-audience-vs-detailed-targeting-2026-guide/

[^12]: https://silverspoonagency.com/facebook-ads-best-practices/

[^13]: https://giovanniperilli.com/en/blog/meta-ads-2026-how-to-launch-effective-campaigns-step-by-step/

[^14]: https://developers.google.com/google-ads/api/docs/best-practices/overview

[^15]: https://developers.google.com/google-ads/api/docs/concepts/api-structure

[^16]: https://twominutereports.com/blog/google-ads-best-practices

[^17]: https://www.wonderads.org/knowledge-base/perfect-google-ads-campaign-structure

[^18]: https://www.symphonicdigital.com/blog/google-ads-playbook-for-2026

[^19]: https://www.mbadv.agency/youtube-ads/understanding-youtube-ads-content-policies

[^20]: https://koanthic.com/en/google-advertising-policies/

[^21]: https://www.digitalapplied.com/blog/google-ads-api-v23-management-april-2026-core-update

[^22]: https://adlibrary.com/guides/meta-campaign-planning-best-practices-guide

[^23]: https://www.youtube.com/watch?v=Y9bau6XcReg

