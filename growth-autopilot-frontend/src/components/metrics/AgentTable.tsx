"use client";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { formatCurrency, formatNumber, scoreToColor } from "@/lib/utils";
import { Pause, Play } from "lucide-react";

export interface AgentRow {
  id: string;
  name: string;
  channel: string;
  status: string;
  spend: number;
  installs: number;
  cpa: number;
  score: number;
}

interface AgentTableProps {
  agents: AgentRow[];
  onPause?: (id: string) => void;
  onResume?: (id: string) => void;
}

export function AgentTable({ agents, onPause, onResume }: AgentTableProps) {
  return (
    <div className="overflow-x-auto rounded-md border border-border-subtle">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border-subtle bg-bg-alt">
            {["Agent / Channel", "Status", "Spend", "Users", "CPA", "Score", ""].map((h) => (
              <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-text-muted">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {agents.map((row, i) => (
            <tr key={row.id} className={`border-b border-border-subtle last:border-0 ${i % 2 === 0 ? "bg-bg-surface" : "bg-bg-alt"}`}>
              <td className="px-4 py-3">
                <p className="font-medium text-text-primary">{row.name}</p>
                <p className="text-xs text-text-muted capitalize">{row.channel.replace("_", " ")}</p>
              </td>
              <td className="px-4 py-3"><Badge label={row.status} /></td>
              <td className="px-4 py-3 tabular-nums text-right text-text-primary">{formatCurrency(row.spend)}</td>
              <td className="px-4 py-3 tabular-nums text-right text-text-primary">{formatNumber(row.installs)}</td>
              <td className="px-4 py-3 tabular-nums text-right text-text-primary">{formatCurrency(row.cpa)}</td>
              <td className="px-4 py-3 text-right">
                <span className="text-sm font-semibold" style={{ color: scoreToColor(row.score) }}>
                  {(row.score * 100).toFixed(0)}
                </span>
              </td>
              <td className="px-4 py-3 text-right">
                {row.status === "active" ? (
                  <Button variant="ghost" size="sm" onClick={() => onPause?.(row.id)}><Pause size={14} /></Button>
                ) : (
                  <Button variant="ghost" size="sm" onClick={() => onResume?.(row.id)}><Play size={14} /></Button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
