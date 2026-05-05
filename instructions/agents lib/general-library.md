<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# create one master md file which aggregates all the generated ideas above and ranks them by the most impactful ones

```markdown
# Growth Autopilot – Master Agent Idea Catalogue (Ranked by Impact)

_Last updated: YYYY‑MM‑DD_  
_Scope: Reddit, Discord, Meta, LinkedIn, YouTube, Google + Pro‑User Outreach_

This document aggregates all agent ideas we’ve discussed and ranks them by expected impact on **new users / revenue** for early‑stage products, assuming:

- EU B2C mobile apps (education/productivity) as v1 ICP.  
- Limited budget and headcount.  
- Need for measurable, scalable growth.

Ranking criteria:

1. Direct impact on acquisition / revenue (CPA, ROAS, volume).  
2. Scalability and repeatability across many products.  
3. Compliance and sustainability (low risk of bans / penalties).  
4. Ease of implementation on our platform.

---

## Tier S – Highest‑impact “brain” & core paid channels

### 1. Cross‑channel Orchestration & Budget Optimizer (All Platforms)

**Type:** Platform “brain” agent (Meta, Google, LinkedIn, YouTube, Reddit slots)  
**Why it’s top‑1:**  
This is the core value: **multi‑armed bandit orchestration** that allocates budget across agents and channels based on live CPA/ROAS and learning phase status.[file:59]

**Responsibilities:**

- Build and run LangGraph workflows per playbook, with slots for Reddit, Meta, LinkedIn, YouTube, Google, email, etc.[web:38][web:29]  
- Continuously:
  - Test multiple agents per slot (e.g., 2 Reddit seeding agents, 3 Meta optimizers).  
  - Shift budget toward best performers given CPA/ROAS/frequency caps.[file:59][web:178][web:181]  
- Provide transparent attribution and reporting to startups and authors.

**Impact:**  
Determines how efficiently *all* other agents convert budget into users; every € saved on CPA compounds across the system.[file:59]

---

### 2. Meta Advantage+ Campaign Builder & Optimizer

**Type:** Paid acquisition agent (Meta slot)  
**Why:** Meta is still one of the most scalable acquisition channels; Advantage+ and AI‑first campaigns maximize efficiency when correctly configured.[web:177][web:180][web:181][web:184]

**Responsibilities:**

- Map goals (installs, trials, subscriptions) to Meta objectives and conversion events.[web:178][web:184]  
- Set up Advantage+ Shopping/Sales or app‑focused campaigns via Marketing API:
  - Advantage placements & audiences where appropriate.  
  - Multiple creatives for AI testing.  
- Enforce kill criteria and budget scaling rules.  

**Impact:**  
Can often drive the bulk of paid installs with strong ROAS when signals and creative are good.[web:181][web:175]

---

### 3. Google Ads + YouTube Ads Campaign Architecture Agent

**Type:** Paid acquisition agent (Google slot)  
**Why:** Captures intent (Search) and demand (YouTube) with massive reach; still critical for discovery.[web:194][web:201][web:200]

**Responsibilities:**

- Choose campaign types (Search, Performance Max, YouTube) and bidding strategies (tCPA/tROAS) based on data volume.[web:201][web:194]  
- Structure campaigns with responsive search ads and asset groups, aligned with Google’s 2026 AI‑heavy playbook.[web:201]  
- Enforce Google Ads content & sector policies to avoid disapprovals.[web:194][web:185]

**Impact:**  
High‑intent traffic + strong remarketing; complementary to Meta and lifts overall funnel performance.

---

## Tier A – High‑impact, channel‑specific organic + paid

### 4. Reddit Launch & Weekly Update Agent

**Type:** Organic top‑of‑funnel agent (Reddit slot)  
**Why:** Reddit threads can yield highly engaged early adopters; done right, they provide both installs and feedback.[file:59]

**Responsibilities:**

- Analyze subreddit rules and find where self‑promotion is allowed (weekly threads, show‑and‑tell, etc.).[web:152][web:156]  
- Compose high‑effort launch and weekly update posts tailored to each sub.  
- Respect 90/10 and per‑sub frequency limits; push posts via HITL approval to avoid spam.[web:147][web:157]

**Impact:**  
Low‑cost, high‑leverage channel; particularly strong for dev‑friendly and niche products.[file:59]

---

### 5. Pro‑User / Influencer Discovery & Outreach Agent (Cross‑platform)

**Type:** “Pro users & creators” slot agent  
**Why:** Getting a few right creators to genuinely try and talk about your product can outperform raw ad spend, especially early.[web:169][web:172][web:161]

**Responsibilities:**

- Discover relevant creators/pro users on YouTube, X, LinkedIn, Reddit, and inside our own user base using public signals.  
- Segment by fit and generate **highly personalized, low‑volume outreach** emails/DM drafts (for channels that allow it).[web:169][web:161][web:172]  
- Propose clear offer packages (free access, optional paid review, affiliate rev share) and enforce honest‑review + disclosure clauses per FTC and platform rules.[web:170][web:162][web:173]

**Impact:**  
Strong asymmetric upside if even a handful of high‑fit creators adopt and recommend the product.

---

### 6. YouTube Sponsorship Brief & Compliance Agent

**Type:** Creator collaboration slot agent (YouTube + FTC)  
**Why:** YouTube reviews and tutorials are a key discovery channel; they must be compliant and credible.[web:192][web:193][web:199]

**Responsibilities:**

- Generate creator briefs for sponsored or “free product” reviews:
  - Key value props and demo flows.  
  - Clear instructions for verbal and tag‑level disclosure (“includes paid promotion”).[web:192][web:199][web:170]  
- Scan scripts/descriptions to:
  - Ensure claims are substantiated and not exaggerated.  
  - Enforce dual disclosure (YouTube toggle + verbal) and proper placement.[web:192][web:193][web:170]

**Impact:**  
Turns pro‑user outreach into scalable, compliant, high‑trust content, amplifying your paid and organic efforts.

---

### 7. LinkedIn Sponsored Content & Thought‑Leadership Agent

**Type:** B2B/B2Prosumer slot agent (LinkedIn ads + organic)  
**Why:** For prosumer or B2B‑ish apps, LinkedIn is ideal for targeted awareness and lead generation.[web:191][web:190][web:204]

**Responsibilities:**

- Build Sponsored Content + Lead Gen campaigns based on role/title/company targeting (where allowed).[web:191][web:198]  
- Draft high‑value posts and carousels that anchor the founder as a thought leader, with subtle product mentions.  
- Maintain safe outreach volumes and avoid spammy automation.

**Impact:**  
High‑quality leads and trials from professional audiences; particularly strong for productivity/knowledge tools.

---

## Tier B – Enablement & quality‑of‑signal agents

### 8. Meta Pixel + Conversions API Setup & Sanity Checker

**Type:** Signal quality agent (Meta slot)  
**Why:** Garbage in → garbage out. Good tracking is essential for Meta’s AI to work well.[web:175][web:181][web:178]

**Responsibilities:**

- Guide Pixel + CAPI installation; verify key events and parameters.  
- Check event match rates and deduplication; warn when signal quality is too low.[web:175][web:181]  
- Ensure the optimized event aligns with business goals (Purchase / Subscription, not mere clicks).[web:178][web:184]

**Impact:**  
Huge indirect gains by enabling efficient Meta optimization; also reduces noisy measurement and poor decisions.

---

### 9. Policy & Account Health Guardians (Meta, Google, LinkedIn, YouTube)

**Type:** Cross‑channel safety slots  
**Why:** A banned or throttled ads account kills growth; prevention is cheaper than cure.[web:176][web:179][web:198][web:185][web:193]

**Responsibilities:**

- Channel‑specific PolicyBundles:
  - Meta Ads (content & targeting restrictions).[web:176][web:179][web:188]  
  - Google Ads (prohibited & restricted content).[web:194][web:185]  
  - LinkedIn Ads (professional community & ad policy).[web:198]  
  - YouTube Ads & sponsorships (content & disclosure).[web:193][web:199]  
- Pre‑flight checks on creatives and landing pages; highlight violations.  
- Monitor disapprovals and account quality and suggest safe adjustments.

**Impact:**  
Preserves account integrity and reduces downtime; also builds trust with more conservative or enterprise‑minded users.

---

### 10. Search & Landing‑Page Quality Agent (Google + SEO)

**Type:** Organic + paid effectiveness agent (Google slot)  
**Why:** Both ads and organic now rely heavily on **helpful, non‑spammy content** under Google’s recent spam updates.[web:202][web:195]

**Responsibilities:**

- Analyze landing pages for:
  - Thin or duplicate content.  
  - Over‑optimized, link‑scheme‑like patterns.  
- Suggest improvements aligned with Google’s “helpful content” and link spam guidance.[web:202][web:195]  

**Impact:**  
Improves conversion rates and organic discoverability; reduces risk under Google’s anti‑spam algorithms.

---

## Tier C – Community & lifecycle accelerators

### 11. Discord Community & Announcement Bot (Own Server)

**Type:** Engagement & retention agent (Discord slot)  
**Why:** Turns new users into a community; increases retention and word‑of‑mouth.

**Responsibilities:**

- Onboard users into your official Discord with welcome flows and FAQ commands.  
- Manage role‑based announcements so only opt‑in roles get pinged (no DM spam).[web:153][web:149][web:159]  

**Impact:**  
Stronger relationship with early adopters; secondary growth via community chatter.

---

### 12. Reddit Q&A Assistant (Human‑in‑the‑Loop)

**Type:** Organic engagement agent (Reddit slot)  
**Why:** Answering relevant questions with helpful content + product mention is powerful and low‑risk.

**Responsibilities:**

- Monitor relevant subreddits and keywords.  
- Draft answers that genuinely solve the problem, with subtle product mention where appropriate.  
- Let human founder approve and post.

**Impact:**  
High‑quality organic touchpoints; builds reputation while adding incremental installs.

---

### 13. Trial Onboarding & Pro‑User Support Agent

**Type:** Lifecycle & success agent (all channels)  
**Why:** If pro users and creators don’t get quickly to value, outreach and sponsorship spend is wasted.

**Responsibilities:**

- Auto‑set up tailored workspaces for pro users/creators who agree to test.  
- Send a short, personalized onboarding guide and optional call invite.  
- Nudge them with relevant workflows based on usage.

**Impact:**  
Increases probability that high‑leverage users become genuine advocates and produce strong testimonials.

---

## Tier D – Governance, CRM & compliance glue

### 14. Outreach CRM & Frequency‑Cap Agent

**Type:** Governance agent (Outreach slot)  
**Why:** Prevents burning relationships via over‑contacting and keeps you compliant with anti‑spam norms.

**Responsibilities:**

- Maintain per‑contact history (channels, outreach, responses, preferences).  
- Enforce global caps (e.g., max 2 follow‑ups, no multi‑channel harassment).

**Impact:**  
Protects brand and deliverability, improves response rates, and keeps outreach sustainable.

---

### 15. Disclosure & Regulatory Compliance Agent (FTC + Platforms)

**Type:** RAI & compliance agent  
**Why:** Paid/comped reviews and affiliate content are heavily scrutinized; compliance is non‑optional.[web:170][web:162][web:166][web:173]

**Responsibilities:**

- Generate platform‑specific disclosure templates (YouTube, Instagram, blogs, LinkedIn).  
- Check that any paid or affiliate content clearly discloses material connections and avoids misleading edits to quotes.[web:170][web:162][web:173]  

**Impact:**  
Reduces legal/regulatory risk and ensures long‑term viability of the creator‑based growth channel.

---

## How to use this ranking

- **MVP focus:**  
  - Implement Tier S + top of Tier A:  
    - Orchestrator, Meta Advantage+ agent, core Google Ads agent, Reddit launch, and pro‑user outreach.  
- **Phase 2:**  
  - Add LinkedIn and YouTube sponsorship agents, Pixel/CAPI setup, and policy guardians.  
- **Phase 3:**  
  - Layer in Discord/community, SEO quality, outreach CRM, and full disclosure/compliance tooling.

This document should sit in `instructions/agent-catalogue.md` and be the **single reference** Codex/agents use when generating or prioritizing new agent implementations.
```

