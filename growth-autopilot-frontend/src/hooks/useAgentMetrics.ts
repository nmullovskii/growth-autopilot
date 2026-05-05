import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { AgentPerformanceResponse } from "@/types";

export function useAgentMetrics(agentId: string | null, from: string, to: string) {
  const [data, setData] = useState<AgentPerformanceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!agentId) return;
    setLoading(true);
    api.agents
      .performance(agentId, from, to)
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [agentId, from, to]);

  return { data, loading, error };
}
