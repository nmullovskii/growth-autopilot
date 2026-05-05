<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# create also product overview md instruction which creates docu explaining the product as an internal extensive wiki page

Below is the content for a `product-overview.md` file that you can use as an internal wiki page for the team.

***

# Product Overview – Growth Autopilot

_Last updated: YYYY‑MM‑DD_
_Owner: PM / Founder_

***

## 1. One‑sentence summary

Growth Autopilot is a **two‑sided, AI‑powered growth platform** where small product teams plug in their app, goal, and budget, then run curated, measurable “growth playbooks” composed of specialized agents built by vetted authors—covering channels like Reddit, Meta, email, and influencers—under a strict orchestration, safety, and performance layer.[^1]

***

## 2. Problem \& context

### 2.1 For small startups

- Early‑stage teams build good products but **struggle with distribution**—they don’t know which channels to use, lack expertise to optimize campaigns, and don’t have time to manually run experiments.[^1]
- Existing tools (Ads platforms, CRMs, automation tools) require expertise and manual setup, and they don’t provide a unified view across organic + paid + lifecycle.[^1]


### 2.2 For agent/automation authors

- Developers, agencies, and growth hackers are building **channel‑specific AI agents and scripts**, but discoverability, monetization, and standardized integration are poor.
- GPT Store and enterprise AI marketplaces show that **agent catalogs** can scale (millions of GPTs, hundreds of enterprise agents), but they are either too generic (ChatGPT “apps”) or too enterprise‑heavy for SMB growth use cases.[^2][^3][^1]


### 2.3 Market analogs

- **OpenAI GPT Store** – marketplace of custom GPTs, with categories and usage‑based builder payouts.[^2][^1]
- **Kore.ai / Google Cloud AI Agent Marketplace** – enterprise agent marketplaces integrated with safe deployment and procurement.[^3][^1]
- **Zapier, HubSpot and similar no‑code tools** – SMB‑friendly workflow automation and growth, built around templates and visual builders.[^4][^1]

These analogs validate that:

- Market understands “agents” and “templates”.
- Success comes from **outcomes (leads, conversions)**, not just tools.
- Compliance, safety, and observability are critical in agent marketplaces.[^1]

***

## 3. Our solution

### 3.1 Core idea

We provide “**growth as a service**” via:

- **Opinionated playbooks for startups**
    - Ready‑made, goal‑focused workflows (e.g., “Fast Launch (Reddit + Meta)”, “Organic only (Reddit + influencers)”).
    - Startups see: goals, budget, expected outcomes; they do not have to assemble agents manually on day one.[^1]
- **Slot‑based agent marketplace for authors**
    - Authors build agents for well‑defined slots (e.g., TOFU Reddit, TOFU Meta, Lifecycle Email), each with a strict interface (input/output schema) and performance metric (CPA, ROAS, etc.).[^1]
    - The platform orchestrates agents, evaluates them on real campaigns, and ranks/rewards them based on performance.
- **Central orchestrator “brain”**
    - Multi‑armed bandit‑style budget allocation across agents and channels, continuous experimentation, and transparent reporting to both startups and authors.[^1]


### 3.2 Value proposition

For startups:

- “Connect your app, set a goal and budget, press start, and we handle the growth experiments.”
- No need to hire in‑house growth experts to get multi‑channel campaigns running.

For authors:

- “Encode your proven playbooks as agents. Get paid based on real performance (users acquired, CPA, ROAS), not just usage.”[^1]

***

## 4. Target users \& personas (v1)

### 4.1 Startups (demand side)

Primary v1 segment:

- **Type:** Early‑stage B2C mobile apps in **education/productivity**.
- **Region:** Europe (EU markets).
- **Goals:** Installs/registrations and subscription conversions.
- **Constraints:** Small teams (1–5 people), limited growth expertise, budgets from a few hundred to a few thousand EUR per month.[^1]


### 4.2 Agent authors (supply side)

- **Growth agencies / freelancers** specializing in:
    - Reddit seeding and community launch.
    - Meta Ads performance marketing.
    - Lifecycle email/push marketing.
- **Technical marketers / indie developers** building channel automations and optimizers.

***

## 5. Core concepts \& vocabulary

### 5.1 Playbook

A **playbook** is a pre‑built growth strategy tailored to a certain type of product and goal, e.g.:

- “Fast Launch (Reddit + Meta)”
- “Organic only (Reddit + Influencers)”

It is implemented as a **LangGraph graph**: a stateful, multi‑step workflow connecting slots and agents.[^5][^6][^1]

### 5.2 Slot

A **slot** is a position in the funnel with a specific role and metric, such as:[^1]

- `tofu_org` – Top‑of‑funnel organic (e.g., Reddit seeding).
- `tofu_paid` – Top‑of‑funnel paid (e.g., Meta Ads).
- `social_influence` – Influencer and social mentions.
- `lifecycle` – Email/push sequences.

Each slot has:

- A **contract**:
    - Inputs: product profile, audience, creatives, constraints.
    - Outputs: standardized events (impressions, clicks, signups, revenue).
    - Metric: e.g., CPA, ROAS, CPE.

Agents plugged into the same slot must conform to this contract so they are interchangeable and comparable.[^1]

### 5.3 Agent

An **agent** is a unit of logic, built by an author, that implements one slot role (e.g., “Reddit Launch Seeder – EN” for `tofu_org`).[^1]

Properties:

- Declared via `AgentSpec` manifest (id, slot types, channels, input/output schema, tools, policies).
- Runs inside our sandboxed environment, only accessing channels through platform‑provided tool proxies.
- Evaluated on real campaigns and ranked by a composite performance score (CAC, ROAS, reliability, policy violations, etc.).[^1]


### 5.4 Orchestrator (“brain”)

The **orchestrator** is the platform layer that:

- Builds and runs LangGraph workflows for each playbook.
- Allocates budget between agents using multi‑armed bandit algorithms, experiments with different agents in the same slot, and shifts budget to top performers.[^1]
- Normalizes events and metrics from all channels into a unified schema.
- Provides observability: full logging, tracing, and transparent reporting.

***

## 6. Product experience (high‑level UX)

### 6.1 Startup experience

Typical v1 path for a startup:

1. **Onboard** – sign up → define product type, category, and goal → connect app (App Store / Play Store / URL).
2. **Set goal \& budget** – e.g., “1,000 new EU users in 30 days with 2,000 EUR budget”.
3. **Choose playbook** – pick from 2–3 recommended options for that product segment.
4. **Connect channels** – connect Reddit, Meta, and (optionally) email provider.
5. **Configure basics** – fill a single multi‑section form: app description, targeting, tone, budget split.
6. **Preview and approve** – review AI‑generated Reddit posts, Meta creatives, and email copy; edit/approve.
7. **Launch** – confirm campaign; orchestrator starts playbook runs.
8. **Monitor \& optimize** – dashboard shows spend, installs, CPA, and per‑agent performance; user can pause agents or accept AI suggestions to shift budget.

UX is strongly opinionated: focus on “Launch and see CPA \& users” instead of exposing raw agent marketplace complexity.[^1]

### 6.2 Author experience

Typical v1 path for an agent builder:

1. **Onboard** – sign up as “agent builder”, set profile.
2. **Pick template** – choose from slot templates (Reddit Seeder, Meta Optimizer, Email Lifecycle).
3. **Define agent** – name, description, goal, slot, channel; configure behavior via structured controls (aggressiveness, approval requirements).
4. **Test in sandbox** – run simulations with sample product data; view example posts and simulated metrics.
5. **Confirm policies** – agree to channel‑specific usage rules and platform policies.
6. **Submit for review** – automatic static checks + sandbox tests; possible manual review.
7. **Monitor performance** – once live, see which products use the agent, spend managed, CPA/ROAS, and rank within its slot; iterate with new versions.

This mirrors GPT builder / template‑first patterns but with stricter contracts and compliance gates.[^7][^8][^1]

***

## 7. Architecture overview

### 7.1 High‑level components

Backend:

- **API layer (FastAPI)** – exposes REST/GraphQL endpoints for startups, authors, and admin.
- **Orchestration layer (LangGraph)** – builds and executes playbook graphs with stateful `PlaybookState`.[^6][^9][^5]
- **Agent runtime sandbox** – Kubernetes‑style pods running agent code with strict network and resource policies.[^10][^1]
- **Tool proxies** – safe connectors for Reddit, Meta, email, etc., enforcing policies before calling external APIs.[^1]
- **Policy \& RAI services** – PolicyEngine, RiskRegistry, PostMarketMonitoring for safety and EU AI Act‑style compliance.[^11][^12][^13][^1]
- **Metrics \& billing** – Monitoring store for events and metrics; billing/credits service for monetization.

Frontend:

- React/Next web app with:
    - Shell layout (sidebar + top bar).
    - **Startup flows** (onboarding wizard, playbook selection, live dashboard).
    - **Author flows** (agent creation wizard, sandbox results, performance analytics).
    - Brand and UI governed by `brandbook.md` design system.


### 7.2 Data \& events

Key entities:

- Tenant, Product, Playbook, Slot, AgentSpec, PlaybookRun, AgentRunMetrics, PlaybookRunMetrics, BillingEvents.

Events:

- Campaign events: impressions, clicks, installs, conversions, revenue.
- System events: agent executions, tool calls, policy violations, approvals.

All events are normalized and attributed to specific agents and playbooks, enabling cross‑slot comparisons and fair author rewards.[^1]

***

## 8. Safety, compliance \& governance

### 8.1 Channel policies

- Each channel has a **PolicyBundle** that encodes allowed actions, frequency limits, and content rules (e.g., Reddit rules, Meta ad policies).[^1]
- Tool proxies enforce these policies at runtime; any attempted violation is blocked and logged.


### 8.2 EU AI Act \& RAI mindset

We treat the orchestration as a high‑risk system candidate and incorporate RAI best practices:[^12][^13][^14][^11]

- **RiskRegistry** – track identified risks per agent/playbook and mitigation status.
- **Logging \& audit** – thorough logs of agent actions, inputs/outputs, policy decisions.
- **Post‑market monitoring** – detect anomalies, incidents, and drift; auto‑suspend problematic agents and sequences.


### 8.3 Human‑in‑the‑loop

- For high‑risk content and first runs in new channels, playbooks include **approval nodes** (HITL) where the startup must approve content before publication.[^5][^6][^1]

***

## 9. Metrics \& economics

### 9.1 For startups

Primary metrics:

- New users/installs per period.
- CPA (cost per acquisition).
- Retention and revenue (later).

The app surfaces these in dashboards per playbook and per agent.

### 9.2 For agents/authors

For each agent and segment we compute:[^15][^16][^17][^18][^1]

- ReachEfficiency = impressions / total cost.
- ClickEfficiency = clicks / total cost.
- CAC = total cost / new customers.
- ROAS = revenue / total cost.
- Reliability metrics: error rate, approval override rate, policy violations.

These feed into a **CompositePerformanceScore** that powers:

- Marketplace ranking within slots.
- Visibility badges (“Top performer in EU EdTech Reddit”).
- Revenue share calculations for author payouts.[^1]

***

## 10. v1 scope \& non‑goals

### 10.1 In‑scope (v1)

- One primary segment: EU B2C mobile apps (EdTech/Productivity).
- Channels:
    - Reddit (organic TOFU agent).
    - Meta Ads (paid TOFU agent).
    - Email (basic lifecycle).
- Features:
    - Startup onboarding wizard.
    - 2–3 pre‑defined playbooks.
    - Basic LangGraph‑based orchestration in daily batches.
    - Agent creation and submission for authors (starting with code‑first authors).
    - Core policy \& sandbox layer.
    - Basic performance dashboards for startups and authors.


### 10.2 Out‑of‑scope (v1)

- Drag‑and‑drop workflow builder for startups (advanced custom workflows).
- Full no‑code agent builder for non‑technical authors.
- Deep integrations with more channels (TikTok, YouTube, LinkedIn, etc.).
- Multi‑language copy generation beyond English (may be partial).

***

## 11. Roadmap hints (post‑v1)

- Add more channels and slots (influencers, search, landing page optimization).
- Launch a **no‑code agent builder** for pre‑defined slot types.
- Introduce **self‑serve A/B testing controls** and more advanced reporting.
- Expand beyond EU B2C apps into SaaS and B2B segments.

***

## 12. Links \& artifacts

- **Design system:** `brandbook.md`
- **Architecture \& infra spec:** `product-spec.md`
- **Author user flows:** `author-flow.md`
- **Startup user flows:** `startup-flow.md`
- **Market analogs \& context:** “Analogi-i-rynochnyi-kontekst.pdf”[^1]

This page should be the single reference for **what we are building and why**.
Detailed technical specs (API, data models, infrastructure) live in dedicated documents and repos referenced above.
<span style="display:none">[^19][^20][^21][^22][^23][^24][^25][^26][^27][^28][^29][^30][^31][^32][^33]</span>

<div align="center">⁂</div>

[^1]: Analogi-i-rynochnyi-kontekst.pdf

[^2]: https://openai.com/index/introducing-the-gpt-store/

[^3]: https://cloud.google.com/blog/topics/partners/google-cloud-ai-agent-marketplace

[^4]: https://www.knack.com/blog/no-code-tools-guide-2025/

[^5]: https://www.langchain.com/langgraph

[^6]: https://openagent.bot/agents/langgraph/

[^7]: https://help.openai.com/en/articles/8554397-creating-and-editing-gpts

[^8]: https://help.openai.com/en/articles/8770868-gpt-builder

[^9]: https://langfuse.com/blog/2025-03-19-ai-agent-comparison

[^10]: https://www.sysdig.com/learn-cloud-native/top-8-ai-security-best-practices

[^11]: https://www.pearlcohen.com/new-guidance-under-the-eu-ai-act-ahead-of-its-next-enforcement-date/

[^12]: https://www.legalithm.com/en/blog/eu-ai-act-compliance-checklist-2026

[^13]: https://ecosire.com/blog/eu-ai-act-compliance-2026

[^14]: https://artificialintelligenceact.eu/article/26/

[^15]: https://blog.sentry.io/ai-agent-observability-developers-guide-to-agent-monitoring/

[^16]: https://blog.thinkpol.ai/posts/07-ai-monitoring-roi-business-value/

[^17]: https://www.mindstudio.ai/blog/calculating-ai-agent-roi

[^18]: https://dev.to/kuldeep_paul/top-10-metrics-to-monitor-for-reliable-ai-agent-performance-4b36

[^19]: https://www.ideaplan.io/templates/internal-wiki-template

[^20]: https://figr.design/blog/product-requirements-document-example

[^21]: https://www.softr.io/blog/wiki-examples

[^22]: https://www.aha.io/roadmapping/guide/what-is-product-documentation

[^23]: https://slab.com/blog/internal-wiki/

[^24]: https://www.altexsoft.com/blog/product-requirements-document/

[^25]: https://slite.com/nl/learn/how-to-create-a-private-wiki

[^26]: https://www.chatprd.ai/learn/product-requirements-document-example

[^27]: https://www.craft.do/templates/category/wiki

[^28]: https://www.wrike.com/product-management-guide/product-requirements-documents/

[^29]: https://www.notion.com/templates/product-wiki

[^30]: https://www.zoho.com/show/templates/marketing/product-overview.html

[^31]: https://www.zoom.com/gallery/categories/work/wiki

[^32]: https://productschool.com/blog/product-strategy/product-template-requirements-document-prd

[^33]: https://www.reddit.com/r/smallbusiness/comments/1goq8h5/has_anyone_created_an_internal_wiki_for_their/

