import type {
  TokenResponse, UserProfile, Product, PlaybookResponse, PlaybookRunResponse,
  AgentResponse, AgentTemplateResponse, SandboxRunResponse, AgentPerformanceResponse,
  ChannelConnection, ChannelReadinessResponse, OAuthStartResponse, BillingSnapshotResponse,
  BillingReadinessCheckResponse, PlatformWallet, SpendPlan, PlaybookRecommendationResponse,
  ReasoningCopilotResponse, CreativePlanGenerateResponse,
} from "@/types";
import { getStoredToken } from "./auth";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({})) as { detail?: string };
    throw new Error(err.detail ?? `API error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  auth: {
    signup: (body: { name: string; email: string; password?: string; role: string }) =>
      apiFetch<TokenResponse>("/api/auth/signup", { method: "POST", body: JSON.stringify(body) }),
    login: (body: { email: string; password: string }) =>
      apiFetch<TokenResponse>("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
    me: () => apiFetch<UserProfile>("/api/auth/me"),
  },
  products: {
    list: () => apiFetch<Product[]>("/api/products"),
    create: (body: {
      type: string;
      category: string;
      platforms: string[];
      primary_goal: string;
      product_url?: string;
      product_description?: string;
      onboarding_context?: Record<string, unknown>;
    }) =>
      apiFetch<Product>("/api/products", { method: "POST", body: JSON.stringify(body) }),
    get: (id: string) => apiFetch<Product>(`/api/products/${id}`),
    update: (id: string, body: Partial<Product>) =>
      apiFetch<Product>(`/api/products/${id}`, { method: "PUT", body: JSON.stringify(body) }),
    setGrowthPlan: (id: string, body: { growth_goal: string; monthly_budget: number }) =>
      apiFetch<Product>(`/api/products/${id}/growth-plan`, { method: "PUT", body: JSON.stringify(body) }),
  },
  playbooks: {
    recommended: (productId: string) =>
      apiFetch<PlaybookResponse[]>(`/api/playbooks/recommended?product_id=${productId}`),
    recommendation: (productId: string) =>
      apiFetch<PlaybookRecommendationResponse>(`/api/playbooks/recommendation?product_id=${productId}`),
    copilot: (productId: string, body: { target_id: string; scope: string; current_value: string; prompt: string }) =>
      apiFetch<ReasoningCopilotResponse>(`/api/playbooks/recommendation/copilot?product_id=${productId}`, {
        method: "POST",
        body: JSON.stringify(body),
      }),
    generateCreativePlan: (productId: string, body: { selected_channels?: string[]; prompt?: string }) =>
      apiFetch<CreativePlanGenerateResponse>(`/api/playbooks/creative-plan/generate?product_id=${productId}`, {
        method: "POST",
        body: JSON.stringify(body),
      }),
    get: (id: string) => apiFetch<PlaybookResponse>(`/api/playbooks/${id}`),
    prepareRun: (playbookId: string, productId: string) =>
      apiFetch<PlaybookRunResponse>(`/api/playbooks/${playbookId}/prepare-run?product_id=${productId}`, { method: "POST" }),
    listRuns: (productId: string) =>
      apiFetch<PlaybookRunResponse[]>(`/api/playbooks/runs?product_id=${productId}`),
  },
  playbookRuns: {
    list: (productId?: string) =>
      apiFetch<PlaybookRunResponse[]>(`/api/playbook-runs${productId ? `?product_id=${productId}` : ""}`),
    create: (body: { playbook_id: string; product_id: string; budget_total: number; goals?: Record<string, unknown>; budget_per_agent?: Record<string, number> }) =>
      apiFetch<PlaybookRunResponse>("/api/playbook-runs", { method: "POST", body: JSON.stringify(body) }),
    get: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}`),
    updatePreviews: (id: string, approved_content: Record<string, unknown>) =>
      apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/previews`, { method: "PUT", body: JSON.stringify({ approved_content }) }),
    updateBudget: (id: string, budget_per_agent: Record<string, number>) =>
      apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/budget`, { method: "PUT", body: JSON.stringify({ budget_per_agent }) }),
    pause: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/pause`, { method: "POST" }),
    resume: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/resume`, { method: "POST" }),
    optimize: (id: string) => apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${id}/optimize`, { method: "POST" }),
    pauseAgent: (runId: string, agentId: string) =>
      apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${runId}/agents/${agentId}/pause`, { method: "POST" }),
    resumeAgent: (runId: string, agentId: string) =>
      apiFetch<PlaybookRunResponse>(`/api/playbook-runs/${runId}/agents/${agentId}/resume`, { method: "POST" }),
  },
  agents: {
    templates: (params?: { channel?: string; slot_type?: string }) =>
      apiFetch<AgentTemplateResponse[]>(`/api/agent/templates?${new URLSearchParams(params as Record<string, string>)}`),
    create: (body: { name: string; description: string; role: string; compatible_slot_types: string[]; channels: string[]; template_id?: string }) =>
      apiFetch<AgentResponse>("/api/agents", { method: "POST", body: JSON.stringify(body) }),
    list: (params?: { status?: string; channel?: string }) =>
      apiFetch<AgentResponse[]>(`/api/agents?${new URLSearchParams(params as Record<string, string>)}`),
    get: (id: string) => apiFetch<AgentResponse>(`/api/agents/${id}`),
    update: (id: string, body: { name?: string; description?: string }) =>
      apiFetch<AgentResponse>(`/api/agents/${id}`, { method: "PUT", body: JSON.stringify(body) }),
    updateConfig: (id: string, runtime_config: Record<string, unknown>) =>
      apiFetch<AgentResponse>(`/api/agents/${id}/config`, { method: "PUT", body: JSON.stringify({ runtime_config }) }),
    submit: (id: string) =>
      apiFetch<{ agent_id: string; status: string; message: string }>(`/api/agents/${id}/submit`, { method: "POST" }),
    sandboxRun: (id: string, body: { mode?: string; scenario_overrides?: Record<string, unknown> }) =>
      apiFetch<SandboxRunResponse>(`/api/agents/${id}/sandbox-runs`, { method: "POST", body: JSON.stringify(body) }),
    performance: (id: string, from: string, to: string) =>
      apiFetch<AgentPerformanceResponse>(`/api/agents/${id}/performance?from=${from}&to=${to}`),
  },
  channels: {
    required: (playbookId: string) => apiFetch<string[]>(`/api/channels/required?playbook_id=${playbookId}`),
    status: (productId: string) => apiFetch<Record<string, string>>(`/api/channels/status?product_id=${productId}`),
  },
  channelConnections: {
    list: (productId?: string) =>
      apiFetch<ChannelConnection[]>(`/api/channel-connections${productId ? `?product_id=${productId}` : ""}`),
    startMetaOAuth: (body: { product_id?: string; redirect_uri?: string; requested_scopes?: string[] }) =>
      apiFetch<OAuthStartResponse>("/api/channel-connections/meta/start-oauth", { method: "POST", body: JSON.stringify(body) }),
    metaCallback: (body: Record<string, unknown>) =>
      apiFetch<ChannelConnection>("/api/channel-connections/meta/callback", { method: "POST", body: JSON.stringify(body) }),
    startGoogleOAuth: (body: { product_id?: string; redirect_uri?: string; requested_scopes?: string[] }) =>
      apiFetch<OAuthStartResponse>("/api/channel-connections/google/start-oauth", { method: "POST", body: JSON.stringify(body) }),
    googleCallback: (body: Record<string, unknown>) =>
      apiFetch<ChannelConnection>("/api/channel-connections/google/callback", { method: "POST", body: JSON.stringify(body) }),
    startYouTubeOAuth: (body: { product_id?: string; redirect_uri?: string; requested_scopes?: string[] }) =>
      apiFetch<OAuthStartResponse>("/api/channel-connections/youtube/start-oauth", { method: "POST", body: JSON.stringify(body) }),
    youtubeCallback: (body: Record<string, unknown>) =>
      apiFetch<ChannelConnection>("/api/channel-connections/youtube/callback", { method: "POST", body: JSON.stringify(body) }),
    validate: (id: string, body: { product_id?: string; goal?: string }) =>
      apiFetch<ChannelConnection>(`/api/channel-connections/${id}/validate`, { method: "POST", body: JSON.stringify(body) }),
    readiness: (params?: { product_id?: string; goal?: string }) =>
      apiFetch<ChannelReadinessResponse>(`/api/channel-readiness${params ? `?${new URLSearchParams(Object.entries(params).filter(([, value]) => value != null) as Array<[string, string]>).toString()}` : ""}`),
  },
  billing: {
    platformWallet: () => apiFetch<PlatformWallet>("/api/billing/platform-wallet"),
    nativeStatus: (productId?: string) =>
      apiFetch<BillingSnapshotResponse>(`/api/billing/native-status${productId ? `?product_id=${productId}` : ""}`),
    spendPlan: (playbookRunId: string) => apiFetch<SpendPlan>(`/api/billing/spend-plan/${playbookRunId}`),
    checkReadiness: (body: { playbook_id?: string; playbook_run_id?: string; product_id?: string; budget_total?: number }) =>
      apiFetch<BillingReadinessCheckResponse>("/api/billing/check-readiness", { method: "POST", body: JSON.stringify(body) }),
  },
};
