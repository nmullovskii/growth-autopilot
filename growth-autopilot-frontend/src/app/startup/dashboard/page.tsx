"use client";
import { useState, useEffect, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { AppShell } from "@/components/shell/AppShell";
import { Badge } from "@/components/ui/Badge";
import { MetricCard } from "@/components/metrics/MetricCard";
import { AgentTable, type AgentRow } from "@/components/metrics/AgentTable";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatCurrency } from "@/lib/utils";
import { Zap, Plus } from "lucide-react";
import type { BillingSnapshotResponse, ChannelReadinessResponse, PlaybookRunResponse, SpendPlan } from "@/types";

function runToAgentRows(run: PlaybookRunResponse): AgentRow[] {
  const assignments = run.agent_assignments ?? {};
  const spent       = run.spent_per_agent   ?? {};
  const budget      = run.budget_per_agent  ?? {};

  return Object.entries(assignments).map(([slotType, agentId]) => ({
    id:       agentId,
    name:     agentId,
    channel:  slotType.replace("_", " "),
    status:   run.status === "active" ? "active" : "paused",
    spend:    spent[agentId]  ?? 0,
    installs: 0,   // not yet available from run state; shown as –
    cpa:      0,
    score:    0,
  }));
}

function DashboardContent() {
  const searchParams = useSearchParams();
  const nav          = useRouter();
  const runIdParam   = searchParams.get("run_id");

  const [run, setRun]         = useState<PlaybookRunResponse | null>(null);
  const [readiness, setReadiness] = useState<ChannelReadinessResponse | null>(null);
  const [billing, setBilling] = useState<BillingSnapshotResponse | null>(null);
  const [spendPlan, setSpendPlan] = useState<SpendPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);

  // Load: use run_id from URL, else fetch latest active run
  useEffect(() => {
    const load = async () => {
      try {
        if (runIdParam) {
          const r = await api.playbookRuns.get(runIdParam);
          setRun(r);
          const readinessResponse = await api.channelConnections.readiness({ product_id: r.product_id });
          const billingResponse = await api.billing.nativeStatus(r.product_id);
          const spendPlanResponse = await api.billing.spendPlan(r.id);
          setReadiness(readinessResponse);
          setBilling(billingResponse);
          setSpendPlan(spendPlanResponse);
        } else {
          const runs = await api.playbookRuns.list();
          const active = runs.find((r) => r.status === "active") ?? runs[0] ?? null;
          setRun(active);
          if (active) {
            const readinessResponse = await api.channelConnections.readiness({ product_id: active.product_id });
            const billingResponse = await api.billing.nativeStatus(active.product_id);
            const spendPlanResponse = await api.billing.spendPlan(active.id);
            setReadiness(readinessResponse);
            setBilling(billingResponse);
            setSpendPlan(spendPlanResponse);
          }
        }
      } catch (e) {
        setError((e as Error).message);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [runIdParam]);

  const handlePauseRun = async () => {
    if (!run) return;
    try {
      await api.playbookRuns.pause(run.id);
      setRun((r) => r ? { ...r, status: "paused" } : r);
    } catch { /* silent */ }
  };

  const handleResumeRun = async () => {
    if (!run) return;
    try {
      await api.playbookRuns.resume(run.id);
      setRun((r) => r ? { ...r, status: "active" } : r);
    } catch { /* silent */ }
  };

  const handlePauseAgent = async (agentId: string) => {
    if (!run) return;
    try {
      await api.playbookRuns.pauseAgent(run.id, agentId);
    } catch { /* silent */ }
  };

  const handleResumeAgent = async (agentId: string) => {
    if (!run) return;
    try {
      await api.playbookRuns.resumeAgent(run.id, agentId);
    } catch { /* silent */ }
  };

  if (loading) {
    return (
      <AppShell title="Live Dashboard">
        <p className="text-sm text-text-muted">Loading…</p>
      </AppShell>
    );
  }

  if (!run) {
    return (
      <AppShell title="Live Dashboard">
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <Zap size={36} className="mb-3 text-text-muted" />
          <p className="font-semibold text-text-primary">No active campaigns</p>
          <p className="mt-1 text-sm text-text-muted">
            {error ?? "Launch a campaign to start tracking performance here."}
          </p>
          <Button
            variant="primary"
            size="sm"
            className="mt-5"
            onClick={() => nav.push("/startup/campaigns/new")}
          >
            <Plus size={13} className="-ml-0.5 mr-1" />
            Launch first campaign
          </Button>
        </div>
      </AppShell>
    );
  }

  const agents      = runToAgentRows(run);
  const totalSpent  = agents.reduce((s, a) => s + a.spend, 0);
  const budgetTotal = run.budget_total;
  const goal        = (run.goals as Record<string, string>)?.description ?? "—";
  const blockingRows = readiness?.readiness_matrix.filter((row) => row.blocking_issues.length > 0) ?? [];
  const financialStrip = billing ? [
    { label: "Platform credits", value: `${billing.platformCredits.credit_balance.toFixed(0)} ${billing.platformCredits.currency}` },
    { label: "Meta billing", value: billing.metaBilling.readiness_status },
    { label: "Google billing", value: billing.googleBilling.readiness_status },
    { label: "Planned paid spend", value: spendPlan ? formatCurrency(spendPlan.planned_meta_spend + spendPlan.planned_google_spend) : "—" },
  ] : [];

  return (
    <AppShell
      title="Live Dashboard"
      subtitle={`Run ${run.id.slice(0, 8)}…`}
      topbarMetrics={[
        { label: "Status",  value: run.status },
        { label: "Agents",  value: String(agents.length) },
        ...financialStrip,
      ]}
      topbarActions={
        run.status === "active" ? (
          <Button variant="secondary" size="sm" onClick={handlePauseRun}>Pause all</Button>
        ) : (
          <Button variant="secondary" size="sm" onClick={handleResumeRun}>Resume</Button>
        )
      }
    >
      <div className="space-y-6">
        {billing && (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Platform Credits"
              value={`${billing.platformCredits.credit_balance.toFixed(0)} ${billing.platformCredits.currency}`}
              accent
            />
            <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
              <p className="text-sm font-semibold text-text-primary">Meta Billing</p>
              <p className="mt-3 text-sm text-text-secondary">{billing.metaBilling.readiness_status}</p>
              <p className="mt-1 text-xs text-text-muted">Billed by Meta</p>
              {billing.metaBilling.issue_message && <p className="mt-2 text-xs text-warning">{billing.metaBilling.issue_message}</p>}
            </div>
            <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
              <p className="text-sm font-semibold text-text-primary">Google Ads Billing</p>
              <p className="mt-3 text-sm text-text-secondary">{billing.googleBilling.readiness_status}</p>
              <p className="mt-1 text-xs text-text-muted">Billed by Google</p>
              {billing.googleBilling.issue_message && <p className="mt-2 text-xs text-warning">{billing.googleBilling.issue_message}</p>}
            </div>
            <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
              <p className="text-sm font-semibold text-text-primary">Spend Plan</p>
              <p className="mt-3 text-sm text-text-secondary">Meta: {formatCurrency(spendPlan?.planned_meta_spend ?? 0)}</p>
              <p className="mt-1 text-sm text-text-secondary">Google: {formatCurrency(spendPlan?.planned_google_spend ?? 0)}</p>
              <p className="mt-1 text-xs text-text-muted">Platform credits: {spendPlan?.planned_platform_credit_use ?? 0} {billing.platformCredits.currency}</p>
            </div>
          </div>
        )}

        {readiness && (
          <>
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
              {readiness.readiness_matrix.map((row) => (
                <div key={row.channel} className="rounded-md border border-border-subtle bg-bg-surface p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-text-primary">{row.channel.replace(/_/g, " ")}</p>
                    <Badge label={row.status} />
                  </div>
                  <p className="mt-3 text-sm text-text-secondary">{row.account_name ?? "No account selected"}</p>
                  <p className="mt-1 text-xs text-text-muted">{row.setup_health}</p>
                  <p className="mt-3 text-xs text-text-muted">
                    Supported playbooks: {row.supported_playbooks.length ? row.supported_playbooks.join(", ") : "None yet"}
                  </p>
                </div>
              ))}
            </div>

            <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
              <h3 className="text-sm font-semibold text-text-primary">Launch guardrails</h3>
              <p className="mt-2 text-sm text-text-secondary">
                Your ad spend stays in your connected ad accounts. Platform credits cover Growth Autopilot orchestration and agent execution.
              </p>
              {blockingRows.length === 0 ? (
                <p className="mt-2 text-sm text-text-secondary">All current channel blockers are cleared for the active playbook path.</p>
              ) : (
                <div className="mt-2 space-y-2">
                  {blockingRows.map((row) => (
                    <p key={row.channel} className="text-sm text-warning">
                      {row.channel.replace(/_/g, " ")}: {row.blocking_issues[0]}
                    </p>
                  ))}
                </div>
              )}
            </div>
          </>
        )}

        {/* Metrics row */}
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <MetricCard label="Spend (total)"  value={totalSpent}  unit="EUR" accent />
          <MetricCard label="Budget"         value={budgetTotal} unit="EUR" />
          <MetricCard label="Budget used"    value={`${Math.min(100, Math.round((totalSpent / Math.max(budgetTotal, 1)) * 100))}%`} />
          <MetricCard label="Goal"           value={goal} />
        </div>

        {/* Budget allocation per agent */}
        {Object.keys(run.budget_per_agent ?? {}).length > 0 && (
          <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
            <h3 className="mb-3 text-sm font-semibold text-text-primary">Budget allocation</h3>
            <div className="space-y-2">
              {Object.entries(run.budget_per_agent ?? {}).map(([agentId, budget]) => {
                const spent = (run.spent_per_agent ?? {})[agentId] ?? 0;
                const pct   = Math.min(100, Math.round((spent / Math.max(budget, 1)) * 100));
                return (
                  <div key={agentId}>
                    <div className="flex justify-between text-xs text-text-muted mb-0.5">
                      <span className="truncate max-w-[70%]">{agentId}</span>
                      <span>{formatCurrency(spent)} / {formatCurrency(budget)}</span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-bg-alt">
                      <div className="h-full rounded-full bg-brand-primary" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Agent table */}
        {agents.length > 0 ? (
          <div>
            <h3 className="mb-3 text-sm font-semibold text-text-primary">Agents & Channels</h3>
            <AgentTable
              agents={agents}
              onPause={handlePauseAgent}
              onResume={handleResumeAgent}
            />
          </div>
        ) : (
          <div className="rounded-md border border-border-subtle bg-bg-surface px-6 py-10 text-center">
            <p className="text-sm text-text-muted">No agent assignments yet. The orchestrator will assign agents once the run starts.</p>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function StartupDashboardPage() {
  return (
    <Suspense fallback={
      <AppShell title="Live Dashboard">
        <p className="text-sm text-text-muted">Loading…</p>
      </AppShell>
    }>
      <DashboardContent />
    </Suspense>
  );
}
