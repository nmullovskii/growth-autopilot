// ─── State ────────────────────────────────────────────────────────────────────

const state = {
  view: "home",
  startupStep: 0,
  authorStep: 0,
  graphActiveIndex: 0,
  form: {
    productType: "mobile_app",
    category: "Education",
    platformIos: true,
    platformAndroid: true,
    goal: "Get new users",
    appStoreUrl: "",
    playUrl: "",
    websiteUrl: "",
    signupUrl: "",
    budget: 2000,
    growthGoal: "1,000 new EU users",
    playbook: "fast_launch",
    region: "EU (Germany, France, Netherlands)",
    tone: "Friendly",
    metaDailyBudget: 1200,
    redditRequireApproval: true,
  },
  channels: { reddit: false, meta: false, email: false },
  dashboard: {
    spend: 0,
    users: 0,
    cpa: 0,
    goalTarget: 1000,
    intervalId: null,
    tick: 0,
    showHint: false,
    agentToggles: { reddit: true, meta: true, email: true },
    agentMetrics: [
      { id: "reddit", name: "Reddit Seeder", spend: 0, users: 0, cpa: 0, score: 0 },
      { id: "meta",   name: "Meta Optimizer", spend: 0, users: 0, cpa: 0, score: 0 },
      { id: "email",  name: "Lifecycle Email", spend: 0, users: 0, cpa: 0, score: 0 },
    ],
  },
};

// ─── Startup step definitions ─────────────────────────────────────────────────

const startupStepDefs = [
  { id: "basics",   label: "Product"  },
  { id: "links",    label: "Connect"  },
  { id: "goal",     label: "Budget"   },
  { id: "playbook", label: "Playbook" },
  { id: "channels", label: "Channels" },
  { id: "launch",   label: "Launch"   },
];

function productTypeLabel(t) {
  return { mobile_app: "Mobile app", web_app: "Web app", saas: "SaaS" }[t] || t;
}

function renderBasicsStep() {
  const f = state.form;
  const isMobile = f.productType === "mobile_app";
  return `
    <div class="content-block">
      <h4>Product basics</h4>
      <p>Tell us about your product so we can recommend the right launch path.</p>
      <div class="field-grid two-up">
        <div class="field-card">
          <label>Product type</label>
          <select class="real-select" data-field="productType">
            <option value="mobile_app" ${f.productType === "mobile_app" ? "selected" : ""}>Mobile app</option>
            <option value="web_app"    ${f.productType === "web_app"    ? "selected" : ""}>Web app</option>
            <option value="saas"       ${f.productType === "saas"       ? "selected" : ""}>SaaS</option>
          </select>
        </div>
        <div class="field-card">
          <label>Category</label>
          <select class="real-select" data-field="category">
            <option value="Education"   ${f.category === "Education"   ? "selected" : ""}>Education</option>
            <option value="Productivity"${f.category === "Productivity"? "selected" : ""}>Productivity</option>
            <option value="Health"      ${f.category === "Health"      ? "selected" : ""}>Health</option>
            <option value="Finance"     ${f.category === "Finance"     ? "selected" : ""}>Finance</option>
            <option value="Other"       ${f.category === "Other"       ? "selected" : ""}>Other</option>
          </select>
        </div>
        ${isMobile ? `
        <div class="field-card">
          <label>Platform</label>
          <div class="checkbox-row">
            <label class="checkbox-label"><input type="checkbox" data-field="platformIos"     ${f.platformIos     ? "checked" : ""}> iOS</label>
            <label class="checkbox-label"><input type="checkbox" data-field="platformAndroid" ${f.platformAndroid ? "checked" : ""}> Android</label>
          </div>
        </div>` : ""}
        <div class="field-card">
          <label>Primary goal</label>
          <div class="radio-group">
            <label class="radio-label"><input type="radio" name="startup-goal" value="Get new users"              ${f.goal === "Get new users"              ? "checked" : ""}> Get new users</label>
            <label class="radio-label"><input type="radio" name="startup-goal" value="Increase retention"         ${f.goal === "Increase retention"         ? "checked" : ""}> Increase retention</label>
            <label class="radio-label"><input type="radio" name="startup-goal" value="Increase paid conversions"  ${f.goal === "Increase paid conversions"  ? "checked" : ""}> Increase paid conversions</label>
          </div>
        </div>
      </div>
    </div>`;
}

function renderLinksStep() {
  const f = state.form;
  const isMobile = f.productType === "mobile_app";
  const isWeb = f.productType === "web_app" || f.productType === "saas";
  return `
    <div class="content-block">
      <h4>${isMobile ? "Connect your app" : "Connect your product"}</h4>
      <p>${isMobile
        ? "Store links help generate creatives, validate positioning, and anchor reporting."
        : "URLs let agents scrape your copy, validate positioning, and set the right conversion destination for ads."}</p>
      <div class="field-grid">
        ${isMobile ? `
        <div class="field-card">
          <label>iOS App Store URL</label>
          <input class="real-input" type="url" data-field="appStoreUrl" placeholder="https://apps.apple.com/app/id..." value="${f.appStoreUrl}">
        </div>
        <div class="field-card">
          <label>Google Play URL</label>
          <input class="real-input" type="url" data-field="playUrl" placeholder="https://play.google.com/store/apps/details?id=..." value="${f.playUrl}">
        </div>` : `
        <div class="field-card">
          <label>Marketing site URL</label>
          <input class="real-input" type="url" data-field="websiteUrl" placeholder="https://your-product.com" value="${f.websiteUrl}">
          <div class="hint-text">Agents scrape this to generate ad copy and validate your positioning.</div>
        </div>
        <div class="field-card">
          <label>Sign-up / trial URL <span class="optional-tag">optional</span></label>
          <input class="real-input" type="url" data-field="signupUrl" placeholder="https://your-product.com/signup" value="${f.signupUrl}">
          <div class="hint-text">The page ads and organic posts will drive traffic to. Defaults to your marketing site if left blank.</div>
        </div>`}
        ${isMobile ? `
        <div class="field-card">
          <label>Optional: skip for now</label>
          <div class="hint-text">You can add links later. Connecting improves creative quality and store CVR estimates.</div>
        </div>` : ""}
      </div>
    </div>`;
}

function renderGoalStep() {
  const f = state.form;
  return `
    <div class="content-block">
      <h4>Growth target and budget</h4>
      <p>One clear target, one budget envelope, one 30-day window.</p>
      <div class="field-grid two-up">
        <div class="field-card">
          <label>30-day goal</label>
          <input class="real-input" type="text" data-field="growthGoal" placeholder="e.g. 1,000 new EU users" value="${f.growthGoal}">
        </div>
        <div class="field-card">
          <label>Total budget — €<span id="budget-display">${f.budget.toLocaleString()}</span></label>
          <input class="budget-slider" type="range" min="500" max="10000" step="100" data-field="budget" value="${f.budget}">
          <div class="budget-ticks"><span>€500</span><span>€5,000</span><span>€10,000</span></div>
        </div>
      </div>
    </div>`;
}

function renderPlaybookStep() {
  const f = state.form;
  const isMobile = f.productType === "mobile_app";
  const playbooks = [
    {
      id: "fast_launch",
      tag: "Recommended",
      name: "Fast Launch",
      sub: isMobile ? "Reddit + Meta + Lifecycle email" : "Content seeding + Meta + Email nurture",
      desc: "Balanced organic and paid. Fastest ramp for most EU apps.",
      cpa: "Typical CPA €2–4 for similar products.",
      slots: isMobile ? ["TOFU organic", "TOFU paid", "Lifecycle"] : ["Content seeding", "Paid social", "Email nurture"],
    },
    {
      id: "organic_only",
      tag: null,
      name: "Organic only",
      sub: isMobile ? "Reddit + Influencers" : "Content seeding + SEO signals",
      desc: "Lower cost, longer ramp. Good for community-led growth.",
      cpa: "Typical CPA €1–3, 4–6 week ramp.",
      slots: ["TOFU organic", "Social influence"],
    },
    {
      id: "paid_only",
      tag: null,
      name: "Paid sprint",
      sub: isMobile ? "Meta acquisition sprint" : "Meta + Google paid sprint",
      desc: "Fastest user acquisition. Best with a proven landing page.",
      cpa: "Typical CPA €3–6. Scale with ROAS.",
      slots: ["TOFU paid", "Retargeting"],
    },
  ];
  return `
    <div class="content-block">
      <h4>Choose a playbook</h4>
      <p>Pre-configured growth strategies for your product type. You won't see raw agents — just outcomes.</p>
      <div class="playbook-cards">
        ${playbooks.map(p => `
          <div class="playbook-card ${f.playbook === p.id ? "selected" : ""}" data-playbook="${p.id}">
            ${p.tag ? `<div class="playbook-tag">${p.tag}</div>` : ""}
            <strong>${p.name}</strong>
            <span class="playbook-sub">${p.sub}</span>
            <p>${p.desc}</p>
            <div class="cpa-hint">${p.cpa}</div>
            <div class="playbook-slots">${p.slots.map(s => `<span>${s}</span>`).join("")}</div>
          </div>
        `).join("")}
      </div>
    </div>`;
}

function renderChannelsStep() {
  const f = state.form;
  const ch = state.channels;
  const isMobile = f.productType === "mobile_app";
  const channels = f.playbook === "organic_only"
    ? [{ id: "reddit", name: "Reddit", desc: isMobile ? "Organic posts in relevant communities" : "Community seeding and content" }]
    : f.playbook === "paid_only"
    ? [
        { id: "meta", name: "Meta Ads", desc: "Facebook + Instagram paid acquisition" },
      ]
    : [
        { id: "reddit", name: "Reddit", desc: isMobile ? "Organic posts in relevant communities" : "Community seeding and content" },
        { id: "meta",   name: "Meta Ads", desc: "Facebook + Instagram paid acquisition" },
        { id: "email",  name: "Email", desc: "Lifecycle onboarding and reactivation (optional)" },
      ];
  return `
    <div class="content-block">
      <h4>Connect channels</h4>
      <p>Each connection goes through a policy-aware proxy — agents never touch your raw credentials.</p>
      <div class="channel-cards">
        ${channels.map(c => `
          <div class="channel-card">
            <div class="channel-info">
              <strong>${c.name}</strong>
              <span>${c.desc}</span>
            </div>
            <div class="channel-right">
              ${ch[c.id]
                ? `<span class="status-chip connected">Connected</span>`
                : `<button class="connect-btn" data-channel="${c.id}">Connect</button>`}
              ${c.id === "email" && !ch.email ? `<span class="skip-link" data-skip="${c.id}">Skip</span>` : ""}
            </div>
          </div>
        `).join("")}
        <div class="field-card">
          <label>Approval gate</label>
          <label class="toggle-label">
            <input type="checkbox" id="require-approval" ${f.redditRequireApproval ? "checked" : ""}>
            <span>Require approval for first 5 posts</span>
          </label>
        </div>
      </div>
    </div>`;
}

function renderLaunchStep() {
  const f = state.form;
  const isMobile = f.productType === "mobile_app";
  const productName = f.category === "Education"
    ? (isMobile ? "LumenLang" : "LumenLearn")
    : f.category;
  return `
    <div class="content-block">
      <h4>Preview and launch</h4>
      <p>Generated from your inputs. Edit before going live — nothing executes until you confirm.</p>
      <div class="field-grid">
        <div class="field-card">
          <label>Reddit post preview</label>
          <textarea class="real-textarea" data-field="redditPreview">Trying to stay consistent with ${f.category.toLowerCase()} around work? We built a ${isMobile ? "mobile" : "web"} flow for 8-minute practice streaks with EU learners in mind. ${isMobile ? "(iOS + Android)" : "No download needed."}</textarea>
        </div>
        <div class="field-card">
          <label>Meta creative angle</label>
          <textarea class="real-textarea" data-field="metaPreview">Finally keep your ${f.category.toLowerCase()} streak alive without evening burnout. Start with 8-minute lessons built for ${isMobile ? "commuting and lunch breaks" : "any browser, anywhere"}.</textarea>
        </div>
        <div class="field-card">
          <label>Launch configuration</label>
          <div class="launch-summary">
            <div class="ls-row"><span>Product</span><strong>${productTypeLabel(f.productType)} · ${f.category}</strong></div>
            <div class="ls-row"><span>Goal</span><strong>${f.growthGoal}</strong></div>
            <div class="ls-row"><span>Budget</span><strong>€${Number(f.budget).toLocaleString()} / 30 days</strong></div>
            <div class="ls-row"><span>Playbook</span><strong>${f.playbook === "fast_launch" ? "Fast Launch" : f.playbook === "organic_only" ? "Organic only" : "Paid sprint"}</strong></div>
          </div>
        </div>
      </div>
    </div>`;
}

function getStartupStepContent(stepId) {
  switch (stepId) {
    case "basics":   return renderBasicsStep();
    case "links":    return renderLinksStep();
    case "goal":     return renderGoalStep();
    case "playbook": return renderPlaybookStep();
    case "channels": return renderChannelsStep();
    case "launch":   return renderLaunchStep();
    default: return "";
  }
}

// ─── Startup summary ──────────────────────────────────────────────────────────

function getStartupSummary() {
  const f = state.form;
  const isMobile = f.productType === "mobile_app";
  const rows = [
    ["Type",     productTypeLabel(f.productType)],
    ["Category", f.category],
  ];
  if (isMobile) rows.push(["Platform", [f.platformIos && "iOS", f.platformAndroid && "Android"].filter(Boolean).join(" + ") || "—"]);
  rows.push(
    ["Goal",     f.growthGoal],
    ["Budget",   `€${Number(f.budget).toLocaleString()}`],
    ["Playbook", f.playbook === "fast_launch" ? "Fast Launch" : f.playbook === "organic_only" ? "Organic only" : "Paid sprint"],
  );
  return rows;
}

// ─── Author steps (unchanged data, kept clean) ────────────────────────────────

const authorSteps = [
  { id: "profile",  label: "Profile",  title: "Set up your author profile",            description: "Keep onboarding fast while collecting enough trust data for marketplace review.",              content: `<div class="content-block"><h4>Builder profile</h4><div class="field-grid two-up"><div class="field-card"><label>Display name</label><input class="real-input" type="text" placeholder="Studio North Growth" value="Studio North Growth"></div><div class="field-card"><label>Organization</label><input class="real-input" type="text" placeholder="Studio North" value="Studio North"></div><div class="field-card"><label>Portfolio URL</label><input class="real-input" type="url" placeholder="https://yoursite.com" value=""></div><div class="field-card"><label>Author terms</label><div class="choice-pill selected">Accepted marketplace and policy terms</div></div></div></div>` },
  { id: "template", label: "Template", title: "Pick a slot-compatible template",        description: "Use a GPT-store-like discovery model, but with slots, metrics, and policy bundles.",        content: `<div class="content-block"><h4>Template gallery</h4><div class="field-grid"><div class="field-card"><label>Selected template</label><div class="choice-pill selected">Reddit Launch Seeder – EdTech EU</div></div><div class="field-card"><label>Slot type</label><div class="fake-select">tofu_org</div></div><div class="field-card"><label>Primary metric</label><div class="fake-select">CPA for installs</div></div></div></div>` },
  { id: "config",   label: "Config",   title: "Configure behavior and runtime controls", description: "Authors tune behavior through constrained controls before opening any advanced code surface.", content: `<div class="content-block"><h4>Behavior controls</h4><div class="field-grid two-up"><div class="field-card"><label>Agent name</label><input class="real-input" type="text" value="Reddit Seeder – EU EdTech v1"></div><div class="field-card"><label>Primary goal</label><select class="real-select"><option selected>Installs and signups</option><option>Signups only</option><option>Clicks</option></select></div><div class="field-card"><label>Posting aggressiveness</label><select class="real-select"><option selected>Conservative</option><option>Moderate</option><option>Aggressive</option></select></div><div class="field-card"><label>Approval requirement</label><div class="choice-pill selected">Tenant approval for first 5 posts</div></div></div></div>` },
  { id: "sandbox",  label: "Sandbox",  title: "Run sandbox simulations",               description: "Test against synthetic product inputs and policy-sensitive scenarios before publication.",   content: `<div class="content-block"><h4>Simulation harness</h4><div class="field-grid"><div class="field-card"><label>Scenario</label><div class="fake-select">EU education app launch, €2,000 budget, English-speaking audience</div></div><div class="field-card"><label>Outputs</label><div class="choice-row"><div class="choice-pill selected">4 compliant post drafts</div><div class="choice-pill selected">3 subreddit recommendations</div><div class="choice-pill selected">Predicted CPA €2.89</div></div></div></div></div>` },
  { id: "policy",   label: "Policy",   title: "Review policy and trust checks",         description: "Channel ToS, platform rules, and EU compliance expectations in one visible gate.",           content: `<div class="content-block"><h4>Review gates</h4><div class="field-grid"><div class="field-card"><label>Reddit posting policy</label><div class="choice-pill selected">Pass – frequency and disclosure rules satisfied</div></div><div class="field-card"><label>PII and safety scan</label><div class="choice-pill selected">Pass – no sensitive data leakage</div></div><div class="field-card"><label>Runtime isolation</label><div class="choice-pill selected">Container sandbox and tool proxy restrictions enabled</div></div></div></div>` },
  { id: "submit",   label: "Submit",   title: "Submit for review and ranking",          description: "Publication ends with measurable performance expectations, not just a successful upload.",    content: `<div class="content-block"><h4>Submission package</h4><div class="field-grid two-up"><div class="field-card"><label>Status</label><div class="fake-select">Submitted for review</div></div><div class="field-card"><label>Version</label><div class="fake-select">1.0.0</div></div><div class="field-card"><label>Expected rank driver</label><input class="real-input" type="text" value="Low CPA, zero policy violations, stable approval-free execution"></div><div class="field-card"><label>Revenue share eligibility</label><div class="choice-pill selected">Enabled after approval</div></div></div></div>` },
];

const authorSummary = [
  ["Template",    "Reddit Launch Seeder – EdTech EU"],
  ["Slot",        "tofu_org"],
  ["Channel",     "Reddit"],
  ["Predicted CPA","€2.89"],
  ["Policy score","100% in sandbox"],
  ["Status",      "Ready for review"],
];

// ─── Orchestrator data ────────────────────────────────────────────────────────

const playbookNodes = [
  { name: "Load context",    detail: "Tenant, product, goals, and budget hydrate PlaybookState." },
  { name: "TOFU organic",    detail: "Reddit Seeder agent discovers subreddits and drafts posts." },
  { name: "TOFU paid",       detail: "Meta Optimizer creates ad set, creative, and first-day split." },
  { name: "Lifecycle",       detail: "Email agent prepares onboarding nudges for activated users." },
  { name: "Budget optimizer",detail: "Bandit logic reallocates spend using CAC and reach efficiency." },
];

let budgets = [
  { name: "Reddit Seeder",   value: 500,  pct: 25 },
  { name: "Meta Optimizer",  value: 1200, pct: 60 },
  { name: "Lifecycle Email", value: 300,  pct: 15 },
];

let actionLog = [
  "Context loaded for LumenLang, segment EU education mobile.",
  "Reddit Seeder selected r/languagelearning and r/productivity.",
  "Meta Optimizer proposed 3 ad variants with commuter-focused angle.",
  "Lifecycle agent queued welcome email for activated installs.",
];

let scoreboardData = [
  ["Reddit Seeder",   "€2.89 CAC", "143 imp / €", "0 violations"],
  ["Meta Optimizer",  "€3.74 CAC", "119 imp / €", "0 violations"],
  ["Lifecycle Email", "€1.12 reactivation", "31 opens / €", "0 violations"],
];

const riskRegistry = [
  ["High",   "Minor-targeting sensitivity",  "Force human review if product targets minors or age bracket is under 18."],
  ["Medium", "Channel reputation damage",    "Throttle posting frequency and enforce subreddit allowlists."],
  ["Low",    "Performance drift",            "Reduce traffic share when CAC worsens beyond baseline."],
];

const policyBundles = [
  ["Low",    "Reddit policy bundle",   "Posting cadence, community eligibility, disclosure checks, banned subreddit list."],
  ["Low",    "Meta Ads policy bundle", "Budget caps, sensitive category restrictions, audience compliance."],
  ["Medium", "Email policy bundle",    "Consent verification, suppression list checks, send-rate controls."],
];

const monitoringItems = [
  ["Good", "OpenTelemetry traces",  "Each playbook run is a trace and every agent call is a child span."],
  ["Info", "Economic denominator",  "CAC, reach efficiency, ROAS, and policy overrides computed per agent and sequence."],
  ["Good", "Drift detection",       "Recent CAC and override rates compared against historical segment baselines."],
];

const hitlItems = [
  ["Medium", "First 5 Reddit posts", "Human approval required for early launch actions."],
  ["Medium", "Sensitive sectors",    "Health, finance, and minors routes pause the graph for review."],
  ["Low",    "Policy uncertainty",   "Low-confidence outputs route to compliance review before execution."],
];

// ─── Render helpers ───────────────────────────────────────────────────────────

function renderStepCards(container, defs, activeIndex) {
  container.innerHTML = defs.map((s, i) => `
    <div class="step-card ${i === activeIndex ? "active" : ""}">
      <strong>${i + 1}. ${s.label}</strong>
    </div>`).join("");
}

function renderSummary(container, rows) {
  container.innerHTML = rows.map(([label, value]) => `
    <div class="summary-item">
      <div><strong>${label}</strong><span>${value}</span></div>
    </div>`).join("");
}

// ─── Startup render ───────────────────────────────────────────────────────────

function renderStartup() {
  const stepDef = startupStepDefs[state.startupStep];
  renderStepCards(document.getElementById("startup-stepper"), startupStepDefs, state.startupStep);
  document.getElementById("startup-content").innerHTML = getStartupStepContent(stepDef.id);
  document.getElementById("startup-progress").textContent = `Step ${state.startupStep + 1} of ${startupStepDefs.length}`;
  renderSummary(document.getElementById("startup-summary"), getStartupSummary());
  document.getElementById("startup-back").style.visibility = state.startupStep === 0 ? "hidden" : "visible";
  document.getElementById("startup-next").textContent = state.startupStep === startupStepDefs.length - 1 ? "Launch playbook" : "Continue";

  // Attach event listeners after render
  attachStartupInputs();
}

function applyFieldValue(el) {
  const field = el.dataset.field;
  if (!field) return;
  if (el.type === "checkbox") {
    state.form[field] = el.checked;
  } else if (el.type === "range") {
    state.form[field] = Number(el.value);
    const display = document.getElementById("budget-display");
    if (display) display.textContent = Number(el.value).toLocaleString();
  } else if (el.type === "radio") {
    if (el.checked) state.form[field] = el.value;
  } else {
    state.form[field] = el.value;
  }
}

function attachStartupInputs() {
  // Playbook card click
  document.querySelectorAll("[data-playbook]").forEach(card => {
    card.addEventListener("click", () => {
      state.form.playbook = card.dataset.playbook;
      renderStartup();
    });
  });

  // Channel connect simulation
  document.querySelectorAll(".connect-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const ch = btn.dataset.channel;
      state.channels[ch] = true;
      renderStartup();
    });
  });

  document.querySelectorAll(".skip-link").forEach(link => {
    link.addEventListener("click", () => {
      renderStartup();
    });
  });

  // Approval toggle
  const approvalCheck = document.getElementById("require-approval");
  if (approvalCheck) {
    approvalCheck.addEventListener("change", () => {
      state.form.redditRequireApproval = approvalCheck.checked;
    });
  }
}

// ─── Author render ────────────────────────────────────────────────────────────

function renderAuthor() {
  const step = authorSteps[state.authorStep];
  renderStepCards(document.getElementById("author-stepper"), authorSteps, state.authorStep);
  document.getElementById("author-content").innerHTML = step.content;
  document.getElementById("author-progress").textContent = `Step ${state.authorStep + 1} of ${authorSteps.length}`;
  renderSummary(document.getElementById("author-summary"), authorSummary);
  document.getElementById("author-back").style.visibility = state.authorStep === 0 ? "hidden" : "visible";
  document.getElementById("author-next").textContent = state.authorStep === authorSteps.length - 1 ? "Submit agent" : "Continue";
}

// ─── Orchestrator render ──────────────────────────────────────────────────────

function renderGraph() {
  document.getElementById("graph-stack").innerHTML = playbookNodes.map((node, i) => `
    <div class="graph-node ${i === state.graphActiveIndex ? "active" : ""}">
      <strong>${node.name}</strong><span>${node.detail}</span>
    </div>`).join("");

  document.getElementById("budget-panel").innerHTML = budgets.map(b => `
    <div class="field-card">
      <strong>${b.name}</strong><span>€${b.value} allocated</span>
      <div class="budget-bar"><div class="budget-fill" style="width:${b.pct}%"></div></div>
    </div>`).join("");

  document.getElementById("action-log").innerHTML = actionLog.map(entry => `
    <div class="log-item"><div class="monitor-dot monitor-info"></div><span>${entry}</span></div>`).join("");

  document.getElementById("scoreboard").innerHTML = scoreboardData.map(([name, cac, eff, pol]) => `
    <div class="score-row">
      <strong>${name}</strong><span>${cac}</span><span>${eff}</span><span>${pol}</span>
    </div>`).join("");
}

// ─── Trust layer render ───────────────────────────────────────────────────────

function renderTrust() {
  document.getElementById("risk-list").innerHTML = riskRegistry.map(([level, title, detail]) => `
    <div class="risk-item">
      <div class="risk-dot risk-${level.toLowerCase()}"></div>
      <div><strong>${title}</strong><span>${detail}</span></div>
    </div>`).join("");

  document.getElementById("policy-list").innerHTML = policyBundles.map(([level, title, detail]) => `
    <div class="policy-item">
      <div class="policy-dot policy-${level.toLowerCase()}"></div>
      <div><strong>${title}</strong><span>${detail}</span></div>
    </div>`).join("");

  document.getElementById("monitor-list").innerHTML = monitoringItems.map(([level, title, detail]) => `
    <div class="monitor-item">
      <div class="monitor-dot monitor-${level.toLowerCase()}"></div>
      <div><strong>${title}</strong><span>${detail}</span></div>
    </div>`).join("");

  document.getElementById("hitl-list").innerHTML = hitlItems.map(([level, title, detail]) => `
    <div class="policy-item">
      <div class="policy-dot policy-${level.toLowerCase()}"></div>
      <div><strong>${title}</strong><span>${detail}</span></div>
    </div>`).join("");
}

// ─── Live dashboard ───────────────────────────────────────────────────────────

function startDashboard() {
  const d = state.dashboard;
  d.spend = 0; d.users = 0; d.tick = 0; d.showHint = false;
  d.goalTarget = parseInt(state.form.growthGoal.replace(/\D/g, "")) || 1000;

  d.agentMetrics = [
    { id: "reddit", name: "Reddit Seeder",   spend: 0, users: 0, cpa: 0, score: 0.0 },
    { id: "meta",   name: "Meta Optimizer",  spend: 0, users: 0, cpa: 0, score: 0.0 },
    { id: "email",  name: "Lifecycle Email", spend: 0, users: 0, cpa: 0, score: 0.0 },
  ];

  const budgetLabel = document.getElementById("kpi-budget-label");
  if (budgetLabel) budgetLabel.textContent = Number(state.form.budget).toLocaleString();

  if (d.intervalId) clearInterval(d.intervalId);
  d.intervalId = setInterval(tickDashboard, 1400);
  renderDashboard();
}

function tickDashboard() {
  const d = state.dashboard;
  d.tick += 1;

  const redditAgent = d.agentMetrics[0];
  const metaAgent   = d.agentMetrics[1];
  const emailAgent  = d.agentMetrics[2];

  if (d.agentToggles.reddit) {
    redditAgent.spend += Math.round(15 + Math.random() * 8);
    redditAgent.users += Math.round(4 + Math.random() * 3);
  }
  if (d.agentToggles.meta) {
    metaAgent.spend += Math.round(38 + Math.random() * 12);
    metaAgent.users += Math.round(7 + Math.random() * 4);
  }
  if (d.agentToggles.email && d.tick > 3) {
    emailAgent.spend += Math.round(5 + Math.random() * 3);
    emailAgent.users += Math.round(2 + Math.random() * 2);
  }

  d.agentMetrics.forEach(a => {
    a.cpa = a.users > 0 ? (a.spend / a.users).toFixed(2) : "—";
    const baseCPA = a.id === "reddit" ? 2.9 : a.id === "meta" ? 3.7 : 1.1;
    const violationPenalty = 0;
    a.score = a.users > 0 ? Math.min(1, Math.max(0, 1 - (a.spend / a.users - baseCPA) / 8 - violationPenalty)).toFixed(2) : "—";
  });

  d.spend = d.agentMetrics.reduce((s, a) => s + a.spend, 0);
  d.users = d.agentMetrics.reduce((s, a) => s + a.users, 0);
  d.cpa   = d.users > 0 ? (d.spend / d.users).toFixed(2) : "—";

  if (d.tick === 8) d.showHint = true;

  if (d.users >= d.goalTarget) {
    clearInterval(d.intervalId);
    d.intervalId = null;
  }

  renderDashboard();
}

function renderDashboard() {
  const d = state.dashboard;
  const goalPct = Math.min(100, Math.round((d.users / d.goalTarget) * 100));
  const budget = Number(state.form.budget);

  document.getElementById("dash-spend").textContent   = `€${d.spend.toLocaleString()}`;
  document.getElementById("dash-users").textContent   = d.users.toLocaleString();
  document.getElementById("dash-cpa").textContent     = d.cpa !== "—" ? `€${d.cpa}` : "—";
  document.getElementById("dash-goal").textContent    = `${d.users.toLocaleString()} / ${d.goalTarget.toLocaleString()}`;
  document.getElementById("dash-goal-bar").style.width = goalPct + "%";
  document.getElementById("dash-budget-bar").style.width = Math.min(100, Math.round((d.spend / budget) * 100)) + "%";

  // Chart bars (7 simulated days)
  const chartBars = document.getElementById("dash-chart-bars");
  if (chartBars) {
    const dayData = [];
    for (let i = 0; i < 7; i++) {
      const base = Math.max(0, d.users - (6 - i) * Math.round(d.users / 9 + 2));
      const next = Math.max(0, d.users - (5 - i) * Math.round(d.users / 9 + 2));
      dayData.push(Math.max(0, next - base));
    }
    const maxDay = Math.max(...dayData, 1);
    chartBars.innerHTML = dayData.map((v, i) => {
      const days = ["M","T","W","T","F","S","S"];
      return `<div class="chart-col">
        <div class="chart-bar-wrap">
          <div class="chart-bar" style="height:${Math.round((v / maxDay) * 100)}%"></div>
        </div>
        <span class="chart-label">${days[i]}</span>
      </div>`;
    }).join("");
  }

  // Agent table
  document.getElementById("dash-agent-table").innerHTML = d.agentMetrics.map(a => `
    <div class="agent-row">
      <div class="agent-name">
        <span class="agent-dot ${d.agentToggles[a.id] ? "dot-running" : "dot-paused"}"></span>
        <strong>${a.name}</strong>
      </div>
      <span class="agent-status">${d.agentToggles[a.id] ? "Running" : "Paused"}</span>
      <span>€${a.spend.toLocaleString()}</span>
      <span>${a.users.toLocaleString()}</span>
      <span>${a.cpa !== "—" ? "€" + a.cpa : "—"}</span>
      <span class="score-badge ${a.score >= 0.8 ? "score-good" : a.score >= 0.5 ? "score-mid" : "score-low"}">${a.score}</span>
      <label class="agent-toggle">
        <input type="checkbox" data-agent="${a.id}" ${d.agentToggles[a.id] ? "checked" : ""}>
        <span class="toggle-track"><span class="toggle-thumb"></span></span>
      </label>
    </div>`).join("");

  // Wire toggle events
  document.querySelectorAll("[data-agent]").forEach(el => {
    el.addEventListener("change", () => {
      state.dashboard.agentToggles[el.dataset.agent] = el.checked;
      renderDashboard();
    });
  });

  // Optimization hint
  const hint = document.getElementById("dash-hint");
  if (hint) {
    hint.style.display = d.showHint ? "flex" : "none";
  }
}

// ─── Navigation ───────────────────────────────────────────────────────────────

function setActiveView(view) {
  state.view = view;
  document.querySelectorAll(".view").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".nav-link").forEach(el => el.classList.remove("active"));
  document.getElementById(`view-${view}`).classList.add("active");
  document.querySelector(`.nav-link[data-view="${view}"]`).classList.add("active");
  document.getElementById("view-title").textContent =
    document.querySelector(`.nav-link[data-view="${view}"]`).textContent;
}

document.querySelectorAll(".nav-link").forEach(btn => {
  btn.addEventListener("click", () => setActiveView(btn.dataset.view));
});

document.querySelectorAll("[data-jump]").forEach(btn => {
  btn.addEventListener("click", () => setActiveView(btn.dataset.jump));
});

// ─── Startup navigation ───────────────────────────────────────────────────────

document.getElementById("startup-next").addEventListener("click", () => {
  // Sync all visible form fields into state before advancing
  document.querySelectorAll("#startup-content [data-field]").forEach(applyFieldValue);
  if (state.startupStep < startupStepDefs.length - 1) {
    state.startupStep += 1;
    renderStartup();
    return;
  }
  // Final step → launch
  setActiveView("dashboard");
  startDashboard();
});

document.getElementById("startup-back").addEventListener("click", () => {
  if (state.startupStep > 0) {
    state.startupStep -= 1;
    renderStartup();
  }
});

// ─── Author navigation ────────────────────────────────────────────────────────

document.getElementById("author-next").addEventListener("click", () => {
  if (state.authorStep < authorSteps.length - 1) {
    state.authorStep += 1;
    renderAuthor();
    return;
  }
  setActiveView("trust");
});

document.getElementById("author-back").addEventListener("click", () => {
  if (state.authorStep > 0) {
    state.authorStep -= 1;
    renderAuthor();
  }
});

// ─── Orchestrator ─────────────────────────────────────────────────────────────

document.getElementById("simulate-run").addEventListener("click", () => {
  state.graphActiveIndex = (state.graphActiveIndex + 1) % playbookNodes.length;
  budgets[0].value = 560; budgets[0].pct = 28;
  budgets[1].value = 1110; budgets[1].pct = 55;
  budgets[2].value = 330; budgets[2].pct = 17;
  actionLog = [
    "Bandit allocator shifted 5% budget from Meta to Reddit after lower blended CAC.",
    "Two Reddit drafts were auto-approved after clean first-post history.",
    "Lifecycle email captured 17 reactivations from first cohort.",
    ...actionLog.slice(0, 3),
  ];
  scoreboardData = [
    ["Reddit Seeder",   "€2.61 CAC", "156 imp / €", "0 violations"],
    ["Meta Optimizer",  "€3.88 CAC", "117 imp / €", "0 violations"],
    ["Lifecycle Email", "€1.03 reactivation", "36 opens / €", "0 violations"],
  ];
  renderGraph();
});

// ─── Dashboard controls ───────────────────────────────────────────────────────

document.getElementById("dash-pause-all").addEventListener("click", () => {
  const d = state.dashboard;
  const anyRunning = Object.values(d.agentToggles).some(Boolean);
  ["reddit", "meta", "email"].forEach(k => { d.agentToggles[k] = !anyRunning; });
  document.getElementById("dash-pause-all").textContent = anyRunning ? "Resume all" : "Pause all activity";
  renderDashboard();
});

document.getElementById("dash-hint-apply").addEventListener("click", () => {
  budgets[0].value = Math.round(budgets[0].value * 1.2);
  budgets[0].pct   = Math.min(50, budgets[0].pct + 5);
  budgets[1].value = Math.round(budgets[1].value * 0.8);
  budgets[1].pct   = Math.max(30, budgets[1].pct - 5);
  state.dashboard.showHint = false;
  renderDashboard();
  renderGraph();
});

document.getElementById("dash-hint-dismiss").addEventListener("click", () => {
  state.dashboard.showHint = false;
  renderDashboard();
});

// ─── Startup field delegation (one-time, survives DOM replacement) ────────────

(function () {
  const view = document.getElementById("view-startup");

  view.addEventListener("change", e => {
    const el = e.target;
    if (!el.dataset.field) return;
    applyFieldValue(el);
    if (el.dataset.field === "productType") {
      renderStartup();
    } else {
      renderSummary(document.getElementById("startup-summary"), getStartupSummary());
    }
  });

  view.addEventListener("input", e => {
    const el = e.target;
    if (!el.dataset.field) return;
    if (el.type !== "range" && el.type !== "text" && el.type !== "url" && el.tagName !== "TEXTAREA") return;
    applyFieldValue(el);
    renderSummary(document.getElementById("startup-summary"), getStartupSummary());
  });
})();

// ─── Boot ─────────────────────────────────────────────────────────────────────

renderStartup();
renderAuthor();
renderGraph();
renderTrust();
