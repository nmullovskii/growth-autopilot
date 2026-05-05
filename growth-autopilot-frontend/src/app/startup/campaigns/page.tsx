"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/shell/AppShell";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { formatCurrency } from "@/lib/utils";
import { Pause, Play, Plus, Zap } from "lucide-react";
import { api } from "@/lib/api";
import type { PlaybookRunResponse } from "@/types";

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-text-muted">{label}</p>
      <p className="mt-0.5 text-sm font-semibold text-text-primary">{value}</p>
    </div>
  );
}

export default function CampaignsPage() {
  const router = useRouter();
  const [runs, setRuns]     = useState<PlaybookRunResponse[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.playbookRuns.list()
      .then(setRuns)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const toggle = async (id: string, current: string) => {
    try {
      if (current === "active") {
        await api.playbookRuns.pause(id);
      } else {
        await api.playbookRuns.resume(id);
      }
      setRuns((prev) =>
        prev.map((r) =>
          r.id === id ? { ...r, status: current === "active" ? "paused" : "active" } : r
        )
      );
    } catch {
      // silent – badge will stay as-is until next refresh
    }
  };

  const activeCnt  = runs.filter((r) => r.status === "active").length;
  const totalSpent = runs.reduce((s, r) => s + Object.values(r.spent_per_agent ?? {}).reduce((a, b) => a + b, 0), 0);

  return (
    <AppShell
      title="My Campaigns"
      subtitle={`${activeCnt} active`}
      topbarMetrics={[
        { label: "Total spend", value: formatCurrency(totalSpent) },
        { label: "Campaigns",   value: String(runs.length) },
      ]}
      topbarActions={
        <Button variant="primary" size="sm" onClick={() => router.push("/startup/campaigns/new")}>
          <Plus size={13} className="-ml-0.5 mr-1" />
          New Campaign
        </Button>
      }
    >
      {loading ? (
        <p className="text-sm text-text-muted">Loading campaigns…</p>
      ) : (
        <div className="space-y-3">
          {runs.map((run) => {
            const spent  = Object.values(run.spent_per_agent ?? {}).reduce((a, b) => a + b, 0);
            const pct    = Math.min(100, Math.round((spent / Math.max(run.budget_total, 1)) * 100));
            const agents = Object.values(run.agent_assignments ?? {});

            return (
              <div
                key={run.id}
                className="rounded-lg border border-border-subtle bg-bg-surface p-5 shadow-soft"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <h3 className="truncate font-semibold text-text-primary font-mono text-sm">
                        {run.id.slice(0, 8)}…
                      </h3>
                      <Badge label={run.status} />
                    </div>
                    <p className="mt-0.5 text-xs text-text-muted">
                      Started {new Date(run.started_at).toLocaleDateString("en-GB")}
                    </p>
                    {agents.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {agents.slice(0, 4).map((a) => (
                          <span
                            key={a}
                            className="rounded-sm border border-border-subtle bg-bg-alt px-2 py-0.5 text-[10px] text-text-muted"
                          >
                            {a}
                          </span>
                        ))}
                        {agents.length > 4 && (
                          <span className="text-[10px] text-text-muted">+{agents.length - 4} more</span>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex flex-shrink-0 items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => toggle(run.id, run.status)}
                    >
                      {run.status === "active" ? (
                        <><Pause size={13} className="-ml-0.5 mr-1" />Pause</>
                      ) : (
                        <><Play size={13} className="-ml-0.5 mr-1" />Resume</>
                      )}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => router.push(`/startup/dashboard?run_id=${run.id}`)}
                    >
                      View
                    </Button>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-4 border-t border-border-subtle pt-4 lg:grid-cols-5">
                  <Metric label="Spent"  value={formatCurrency(spent)} />
                  <Metric label="Budget" value={formatCurrency(run.budget_total)} />
                  <Metric label="Goal"   value={(run.goals as Record<string, string>)?.description ?? "—"} />
                  <div className="col-span-2">
                    <p className="mb-1 text-[10px] uppercase tracking-wider text-text-muted">
                      Budget used · {pct}%
                    </p>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-bg-alt">
                      <div
                        className="h-full rounded-full bg-brand-primary transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}

          {runs.length === 0 && (
            <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border-subtle py-20 text-center">
              <Zap size={32} className="mb-3 text-text-muted" />
              <p className="font-medium text-text-primary">No campaigns yet</p>
              <p className="mt-1 text-sm text-text-muted">Launch your first AI-powered growth campaign.</p>
              <Button variant="primary" size="sm" className="mt-4" onClick={() => router.push("/startup/campaigns/new")}>
                <Plus size={13} className="-ml-0.5 mr-1" />
                New Campaign
              </Button>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
