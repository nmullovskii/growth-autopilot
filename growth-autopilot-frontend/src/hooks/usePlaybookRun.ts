import { useState, useCallback } from "react";
import { usePolling } from "./usePolling";
import { api } from "@/lib/api";
import type { PlaybookRunResponse } from "@/types";

export function usePlaybookRun(runId: string | null, pollIntervalMs = 30_000) {
  const [run, setRun] = useState<PlaybookRunResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    if (!runId) return;
    try {
      const data = await api.playbookRuns.get(runId);
      setRun(data);
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [runId]);

  usePolling(fetch, pollIntervalMs, !!runId);
  return { run, loading, error, refetch: fetch };
}
