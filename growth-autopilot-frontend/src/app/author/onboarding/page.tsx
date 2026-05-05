"use client";
import { useReducer, useState } from "react";
import { useRouter } from "next/navigation";
import { WizardLayout } from "@/components/wizard/WizardLayout";
import { Input } from "@/components/ui/Input";
import { api } from "@/lib/api";
import type { AgentTemplateResponse, SandboxRunResponse } from "@/types";

const STEPS = [
  { id: "role",     label: "Role"     },
  { id: "profile",  label: "Profile"  },
  { id: "template", label: "Template" },
  { id: "config",   label: "Configure"},
  { id: "sandbox",  label: "Sandbox"  },
  { id: "policy",   label: "Policy"   },
  { id: "submit",   label: "Done"     },
];

// ── Per-channel policy checks ─────────────────────────────────────────────────
const CHANNEL_POLICIES: Record<string, string[]> = {
  meta_ads: [
    "Agent will not use prohibited ad content including guaranteed returns, misleading claims, or restricted product categories.",
    "Agent will not exceed daily budget reallocation limit of ±20 % without explicit authorisation.",
    "Agent will comply with Meta Ads policies and EU GDPR / DMA advertising requirements.",
    "Agent will warn if neither Meta Pixel nor CAPI is configured before scaling budget.",
  ],
  google_ads: [
    "Agent will not use unsubstantiated superlatives or prohibited content in ad copy.",
    "Agent will not target restricted audiences without proper verification.",
    "Agent will comply with Google Ads EU policies and DMA requirements.",
    "Agent will not make budget changes exceeding 20 % per day without authorisation.",
  ],
  reddit: [
    "Agent will not scrape private subreddits or bypass access controls.",
    "Agent will not mass-DM users.",
    "Agent will respect per-subreddit rules and posting frequency limits.",
    "Agent will require manual approval for first posts if the approval flag is set.",
  ],
  email: [
    "Agent will include a working unsubscribe link in every email.",
    "Agent will comply with GDPR and CAN-SPAM regulations.",
    "Agent will not exceed the agreed sending frequency per subscriber.",
    "Agent will not send to unconfirmed or opted-out addresses.",
  ],
};

const DEFAULT_POLICIES = [
  "Agent will not exceed allocated budget without explicit authorisation.",
  "Agent will not take actions outside the configured slot type.",
  "Agent will log all API calls for audit and compliance purposes.",
  "Agent will comply with applicable platform policies and EU regulations.",
];

function getPolicyChecks(channels: string[]): string[] {
  for (const ch of channels) {
    if (CHANNEL_POLICIES[ch]) return CHANNEL_POLICIES[ch];
  }
  return DEFAULT_POLICIES;
}

// ── State ─────────────────────────────────────────────────────────────────────
interface State {
  displayName:         string;
  org:                 string;
  website:             string;
  policyAccepted:      boolean;
  selectedTemplateId:  string;
  agentName:           string;
  agentDescription:    string;
  // channel-specific config
  requireApproval:     boolean;
  targetCpa:           string;
  aggressiveness:      number;
  sendFrequency:       string;
  // internal
  agentId:             string | null;
  sandboxResult:       SandboxRunResponse | null;
  policyChecks:        Record<number, boolean>;
}

function reducer(state: State, patch: Partial<State>): State {
  return { ...state, ...patch };
}

// ── Sandbox example renderer ──────────────────────────────────────────────────
function SandboxExample({ example }: { example: Record<string, string> }) {
  // Reddit format: title + body
  if (example.title && example.body) {
    return (
      <div className="mb-3 rounded-sm border border-border-subtle bg-bg-alt p-3 text-sm">
        <p className="font-medium text-text-primary">{example.title}</p>
        <p className="text-xs text-text-muted mt-1">{example.body}</p>
        {example.simulated_ctr && (
          <p className="text-xs text-success mt-1">Simulated CTR: {example.simulated_ctr}</p>
        )}
      </div>
    );
  }
  // Generic format: render key-value pairs, skip empty values
  const entries = Object.entries(example).filter(([, v]) => v);
  return (
    <div className="mb-3 rounded-sm border border-border-subtle bg-bg-alt p-3 text-sm space-y-1">
      {entries.map(([k, v]) => (
        <div key={k} className="flex gap-2">
          <span className="text-text-muted capitalize flex-shrink-0">{k.replace(/_/g, " ")}:</span>
          <span className="text-text-primary break-all">{v}</span>
        </div>
      ))}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function AuthorOnboardingPage() {
  const router  = useRouter();
  const [step, setStep]     = useState(0);
  const [templates, setTemplates] = useState<AgentTemplateResponse[]>([]);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState<string | null>(null);
  const [state, dispatch] = useReducer(reducer, {
    displayName: "", org: "", website: "", policyAccepted: false,
    selectedTemplateId: "", agentName: "", agentDescription: "",
    requireApproval: true, targetCpa: "", aggressiveness: 0.5, sendFrequency: "",
    agentId: null, sandboxResult: null, policyChecks: {},
  });

  const selectedTemplate = templates.find((t) => t.id === state.selectedTemplateId);
  const channels         = selectedTemplate?.channels ?? [];
  const policyChecks     = getPolicyChecks(channels);
  const allPolicyChecked = policyChecks.every((_, i) => state.policyChecks[i]);
  const isMetaGoogle     = channels.some((c) => ["meta_ads", "google_ads"].includes(c));
  const isReddit         = channels.includes("reddit");
  const isEmail          = channels.includes("email");

  const next = async () => {
    setLoading(true);
    setError(null);
    try {
      if (step === 1 && templates.length === 0) {
        const tpls = await api.agents.templates();
        setTemplates(tpls);
      }
      if (step === 3) {
        const agent = await api.agents.create({
          name:                  state.agentName  || selectedTemplate?.name        || "My Agent",
          description:           state.agentDescription || selectedTemplate?.description || "",
          role:                  "channel_actor",
          compatible_slot_types: [selectedTemplate?.slot_type ?? "tofu_org"],
          channels,
          template_id:           state.selectedTemplateId || undefined,
        });
        dispatch({ agentId: agent.id });
        const result = await api.agents.sandboxRun(agent.id, { mode: "sample" });
        dispatch({ sandboxResult: result });
      }
      if (step === 5 && state.agentId) {
        await api.agents.submit(state.agentId);
        setStep(6);
        return;
      }
      setStep((s) => s + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  // ── Success screen ──────────────────────────────────────────────────────────
  if (step === 6) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg-body px-4">
        <div className="text-center py-8">
          <div className="mb-4 text-4xl">✓</div>
          <h3 className="text-xl font-semibold text-text-primary">Agent submitted for review</h3>
          <p className="mt-2 text-sm text-text-muted">
            Typical review time: &lt; 24 hours. We&apos;ll notify you when it&apos;s approved.
          </p>
          <button
            onClick={() => router.push("/author/agents")}
            className="mt-6 text-sm font-medium text-brand-primary hover:underline"
          >
            View my agents →
          </button>
        </div>
      </div>
    );
  }

  const renderStep = () => {
    switch (step) {
      // ── Step 0: role ──────────────────────────────────────────────────────
      case 0:
        return (
          <div className="space-y-3">
            {["Build & publish agents", "Run growth for my product", "Both"].map((opt) => (
              <label
                key={opt}
                className="flex items-center gap-3 cursor-pointer rounded-md border border-border-subtle bg-bg-surface p-3 hover:border-border-strong"
              >
                <input type="radio" name="role" className="accent-brand-primary" />
                <span className="text-sm text-text-secondary">{opt}</span>
              </label>
            ))}
          </div>
        );

      // ── Step 1: profile ───────────────────────────────────────────────────
      case 1:
        return (
          <div className="space-y-4">
            <Input id="name" label="Display name" value={state.displayName}
              onChange={(e) => dispatch({ displayName: e.target.value })} />
            <Input id="org" label="Organization (optional)" value={state.org}
              onChange={(e) => dispatch({ org: e.target.value })} />
            <Input id="site" label="Website (optional)" value={state.website}
              onChange={(e) => dispatch({ website: e.target.value })} />
            <label className="flex items-center gap-2 cursor-pointer text-sm text-text-secondary">
              <input
                type="checkbox"
                checked={state.policyAccepted}
                onChange={(e) => dispatch({ policyAccepted: e.target.checked })}
                className="accent-brand-primary"
              />
              I agree to the Author Terms and Marketplace Policies.
            </label>
          </div>
        );

      // ── Step 2: template ──────────────────────────────────────────────────
      case 2:
        return (
          <div className="space-y-3">
            {templates.length === 0 && <p className="text-sm text-text-muted">Loading templates…</p>}
            {templates.map((t) => (
              <div
                key={t.id}
                onClick={() => dispatch({ selectedTemplateId: t.id })}
                className={`cursor-pointer rounded-md border p-4 transition-all ${
                  state.selectedTemplateId === t.id
                    ? "border-brand-primary bg-brand-primary/5"
                    : "border-border-subtle bg-bg-surface hover:border-border-strong"
                }`}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-sm font-semibold text-text-primary">{t.name}</p>
                    <p className="mt-0.5 text-xs text-text-muted line-clamp-2">{t.description}</p>
                  </div>
                  {t.badge && (
                    <span className="flex-shrink-0 rounded-sm bg-warning/10 px-2 py-0.5 text-[10px] font-medium text-warning">
                      {t.badge}
                    </span>
                  )}
                </div>
                <div className="mt-2 flex gap-2 text-[10px] text-text-muted">
                  <span>{t.channels.join(", ")}</span>
                  <span>·</span>
                  <span>{t.slot_type}</span>
                  <span>·</span>
                  <span>{t.primary_metric}</span>
                </div>
              </div>
            ))}
          </div>
        );

      // ── Step 3: configure (channel-aware) ─────────────────────────────────
      case 3:
        return (
          <div className="space-y-4">
            <Input
              id="agentName"
              label="Agent name"
              placeholder={selectedTemplate?.name ?? "My Agent"}
              value={state.agentName}
              onChange={(e) => dispatch({ agentName: e.target.value })}
            />
            <Input
              id="agentDesc"
              label="Short description"
              value={state.agentDescription}
              onChange={(e) => dispatch({ agentDescription: e.target.value })}
            />

            {/* Meta / Google Ads config */}
            {isMetaGoogle && (
              <>
                <Input
                  id="targetCpa"
                  label="Target CPA (EUR)"
                  placeholder="e.g. 3.00"
                  value={state.targetCpa}
                  onChange={(e) => dispatch({ targetCpa: e.target.value })}
                  hint="Agent will scale budget when CPA is 20 % below this and pause at 2×."
                />
                <label className="flex items-center gap-2 cursor-pointer text-sm text-text-secondary">
                  <input
                    type="checkbox"
                    checked={state.requireApproval}
                    onChange={(e) => dispatch({ requireApproval: e.target.checked })}
                    className="accent-brand-primary"
                  />
                  Require manual approval before first campaign launch
                </label>
              </>
            )}

            {/* Reddit config */}
            {isReddit && (
              <>
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-text-secondary">
                    Posting aggressiveness
                  </label>
                  <input
                    type="range" min={0} max={1} step={0.1}
                    value={state.aggressiveness}
                    onChange={(e) => dispatch({ aggressiveness: Number(e.target.value) })}
                    className="w-full accent-brand-primary"
                  />
                  <div className="flex justify-between text-xs text-text-muted mt-1">
                    <span>Conservative</span><span>Aggressive</span>
                  </div>
                </div>
                <label className="flex items-center gap-2 cursor-pointer text-sm text-text-secondary">
                  <input
                    type="checkbox"
                    checked={state.requireApproval}
                    onChange={(e) => dispatch({ requireApproval: e.target.checked })}
                    className="accent-brand-primary"
                  />
                  Require approval for first 5 posts
                </label>
              </>
            )}

            {/* Email config */}
            {isEmail && (
              <>
                <Input
                  id="sendFreq"
                  label="Max send frequency"
                  placeholder="e.g. 2 per week"
                  value={state.sendFrequency}
                  onChange={(e) => dispatch({ sendFrequency: e.target.value })}
                  hint="Agent will not exceed this frequency per subscriber."
                />
                <label className="flex items-center gap-2 cursor-pointer text-sm text-text-secondary">
                  <input
                    type="checkbox"
                    checked={state.requireApproval}
                    onChange={(e) => dispatch({ requireApproval: e.target.checked })}
                    className="accent-brand-primary"
                  />
                  Require approval before sending to new segments
                </label>
              </>
            )}

            {/* Default / optimizer: name + description only */}
            {!isMetaGoogle && !isReddit && !isEmail && (
              <p className="text-xs text-text-muted">
                No additional configuration required for this agent type.
              </p>
            )}
          </div>
        );

      // ── Step 4: sandbox ───────────────────────────────────────────────────
      case 4:
        if (!state.sandboxResult) {
          return <p className="text-sm text-text-muted">Running sandbox simulation…</p>;
        }
        return (
          <div className="space-y-4">
            {/* Pass / fail summary */}
            <div className="flex items-center gap-2 text-sm">
              <span className={state.sandboxResult.pass_rate >= 0.7 ? "text-success" : "text-warning"}>
                {state.sandboxResult.pass_rate >= 0.7 ? "✓" : "⚠"}
              </span>
              <span className="text-text-secondary">
                Pass rate:{" "}
                <strong className="text-white">
                  {(state.sandboxResult.pass_rate * 100).toFixed(0)}%
                </strong>{" "}
                across {String(state.sandboxResult.policy_summary.total ?? "?")} scenarios
              </span>
            </div>

            {/* Violations */}
            {state.sandboxResult.violations.length > 0 && (
              <div className="rounded-sm border border-danger/30 bg-danger/5 p-3 text-xs text-danger space-y-1">
                <p className="font-semibold">Policy violations found:</p>
                {state.sandboxResult.violations.map((v, i) => (
                  <p key={i}>· {String(v.message ?? v)}</p>
                ))}
              </div>
            )}

            {/* Simulated metrics */}
            {Object.keys(state.sandboxResult.simulated_metrics).length > 0 && (
              <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-2">
                  Simulated metrics
                </p>
                <div className="grid grid-cols-2 gap-2">
                  {Object.entries(state.sandboxResult.simulated_metrics)
                    .filter(([, v]) => v !== 0 && v !== undefined)
                    .map(([k, v]) => (
                      <div key={k}>
                        <p className="text-[10px] uppercase tracking-wider text-text-muted">
                          {k.replace(/_/g, " ")}
                        </p>
                        <p className="text-sm font-semibold text-text-primary">
                          {typeof v === "number" ? v.toFixed(v % 1 === 0 ? 0 : 2) : String(v)}
                          {k.includes("pct") || k.includes("rate") ? "%" : ""}
                        </p>
                      </div>
                    ))}
                </div>
              </div>
            )}

            {/* Example outputs */}
            {state.sandboxResult.example_posts.length > 0 && (
              <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-2">
                  Example outputs
                </p>
                {state.sandboxResult.example_posts.slice(0, 2).map((ex, i) => (
                  <SandboxExample key={i} example={ex} />
                ))}
              </div>
            )}
          </div>
        );

      // ── Step 5: policy checklist (channel-aware) ──────────────────────────
      case 5:
        return (
          <div className="space-y-3">
            <p className="text-xs text-text-muted">
              Confirm that your agent complies with all policies below before submitting.
            </p>
            {policyChecks.map((check, i) => (
              <label
                key={i}
                className="flex items-start gap-3 cursor-pointer rounded-md border border-border-subtle bg-bg-surface p-3"
              >
                <input
                  type="checkbox"
                  checked={!!state.policyChecks[i]}
                  onChange={(e) =>
                    dispatch({ policyChecks: { ...state.policyChecks, [i]: e.target.checked } })
                  }
                  className="mt-0.5 accent-brand-primary flex-shrink-0"
                />
                <span className="text-sm text-text-secondary">{check}</span>
              </label>
            ))}
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <WizardLayout
      steps={STEPS}
      currentStep={step}
      title={[
        "How will you use the platform?",
        "Your author profile",
        "Choose a template",
        "Configure your agent",
        "Sandbox test",
        "Policy checklist",
        "Done",
      ][step]}
      onBack={step > 0 ? () => setStep((s) => s - 1) : undefined}
      onNext={next}
      nextLabel={step === 5 ? "Submit for review" : "Continue"}
      isNextDisabled={
        (step === 2 && !state.selectedTemplateId) ||
        (step === 5 && !allPolicyChecked)
      }
      isNextLoading={loading}
    >
      {error && <p className="mb-4 rounded-sm bg-danger/10 px-3 py-2 text-xs text-danger">{error}</p>}
      {renderStep()}
    </WizardLayout>
  );
}
