"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/shell/AppShell";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatCurrency, scoreToColor } from "@/lib/utils";
import type { AgentResponse } from "@/types";
import { Plus } from "lucide-react";

export default function MyAgentsPage() {
  const router = useRouter();
  const [agents, setAgents] = useState<AgentResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>("");

  useEffect(() => {
    api.agents.list(statusFilter ? { status: statusFilter } : undefined)
      .then(setAgents)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [statusFilter]);

  return (
    <AppShell
      title="My Agents"
      topbarActions={
        <Button variant="primary" size="sm" onClick={() => router.push("/author/onboarding")}>
          <Plus size={14} />
          Create agent
        </Button>
      }
    >
      <div className="space-y-4">
        <div className="flex gap-2">
          {["", "draft", "submitted", "in_review", "approved", "rejected"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-sm px-3 py-1.5 text-xs font-medium transition-all ${
                statusFilter === s
                  ? "bg-brand-primary text-white"
                  : "bg-bg-alt text-text-muted hover:text-text-primary border border-border-subtle"
              }`}
            >
              {s === "" ? "All" : s.replace("_", " ")}
            </button>
          ))}
        </div>

        {loading ? (
          <p className="text-sm text-text-muted">Loading agents…</p>
        ) : agents.length === 0 ? (
          <div className="rounded-md border border-border-subtle bg-bg-surface px-6 py-12 text-center">
            <p className="text-sm text-text-muted">No agents yet. Create your first agent to get started.</p>
            <Button variant="primary" className="mt-4" onClick={() => router.push("/author/onboarding")}>
              Create first agent
            </Button>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-md border border-border-subtle">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border-subtle bg-bg-alt">
                  {["Agent name", "Status", "Slot type", "Score", ""].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-text-muted">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {agents.map((agent, i) => (
                  <tr
                    key={agent.id}
                    className={`cursor-pointer border-b border-border-subtle last:border-0 hover:bg-bg-alt ${i % 2 === 0 ? "bg-bg-surface" : "bg-bg-alt/50"}`}
                    onClick={() => router.push(`/author/agents/${agent.id}`)}
                  >
                    <td className="px-4 py-3">
                      <p className="font-medium text-text-primary">{agent.name}</p>
                      <p className="text-xs text-text-muted">{agent.channels.join(", ")}</p>
                    </td>
                    <td className="px-4 py-3"><Badge label={agent.status} /></td>
                    <td className="px-4 py-3 text-text-secondary">{agent.compatible_slot_types[0]?.replace("_", " ") ?? "—"}</td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-semibold" style={{ color: scoreToColor(agent.composite_score) }}>
                        {(agent.composite_score * 100).toFixed(0)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button variant="ghost" size="sm">View</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
