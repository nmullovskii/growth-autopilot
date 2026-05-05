export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: "startup" | "author" | "admin";
  billing_plan: string;
  region: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: string;
  tenant_id: string;
}

export interface Product {
  id: string;
  tenant_id: string;
  type: string;
  category: string;
  platforms: string[];
  primary_goal: string;
  product_url: string | null;
  product_description: string | null;
  store_links: Record<string, string>;
  connected_channels: string[];
  growth_goal: string | null;
  monthly_budget: number;
  onboarding_context: Record<string, unknown>;
  playbook_recommendation: Record<string, unknown>;
  created_at: string;
}

export type ChannelType = "meta_ads" | "google_ads" | "youtube_ads" | "youtube_channel";
export type ConnectionStatus =
  | "not_connected"
  | "needs_setup"
  | "connected"
  | "connected_with_warnings"
  | "unsupported_for_goal"
  | "error";
export type ExecutionMode = "api" | "browsing" | "human";

export interface ChannelConnection {
  id: string;
  tenant_id: string;
  product_id: string | null;
  channel_type: ChannelType;
  status: ConnectionStatus;
  execution_mode: ExecutionMode;
  account_name: string | null;
  external_account_id: string | null;
  auth_provider: string | null;
  scopes_granted: string[];
  warnings: string[];
  details: Record<string, unknown>;
  startup_owned: boolean;
  last_validated_at: string | null;
  last_sync_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OAuthStartResponse {
  status: string;
  channel_type: ChannelType;
  execution_mode: ExecutionMode;
  redirect_url: string;
  state: string;
  requested_scopes: string[];
}

export interface ChannelReadinessRow {
  channel: ChannelType;
  status: ConnectionStatus;
  blocking_issues: string[];
  recommended_next_step: string;
  supported_playbooks: string[];
  warnings: string[];
  account_name: string | null;
  setup_health: string;
  last_sync_at: string | null;
}

export interface ChannelReadinessResponse {
  connections: ChannelConnection[];
  readiness_matrix: ChannelReadinessRow[];
  eligible_playbooks: Array<{
    id: string;
    name: string;
    description: string;
    warnings: string[];
  }>;
}

export type BillingReadinessStatus = "ready" | "warning" | "blocked";
export type NativeBillingPlatform = "meta" | "google_ads";

export interface PlatformWallet {
  tenant_id: string;
  credit_balance: number;
  currency: string;
  updated_at: string;
}

export interface NativeBillingStatus {
  tenant_id: string;
  platform: NativeBillingPlatform;
  readiness_status: BillingReadinessStatus;
  billing_mode: string | null;
  payer_account_id: string | null;
  issue_code: string | null;
  issue_message: string | null;
  available_funds_estimate: number | null;
  currency: string | null;
  last_checked_at: string;
}

export interface SpendPlan {
  tenant_id: string;
  playbook_run_id: string;
  planned_meta_spend: number;
  planned_google_spend: number;
  planned_platform_credit_use: number;
  currency: string;
  updated_at: string;
}

export interface BillingSnapshotResponse {
  platformCredits: PlatformWallet;
  metaBilling: NativeBillingStatus;
  googleBilling: NativeBillingStatus;
}

export interface BillingReadinessCheckResponse extends BillingSnapshotResponse {
  ready_to_launch: boolean;
  blocking_issues: string[];
  warnings: string[];
  projected_platform_credit_use: number;
  checked_at: string;
  spendPlan: SpendPlan | null;
}

export interface SlotResponse {
  id: string;
  playbook_id: string;
  position: number;
  type: string;
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  metric: string;
}

export interface PlaybookResponse {
  id: string;
  name: string;
  description: string;
  target_segment: string;
  default_goal: string;
  default_budget_min: number;
  default_budget_max: number;
  enabled: boolean;
  slots: SlotResponse[];
}

export interface ProductProfileResponse {
  product_type: string;
  is_b2b: boolean;
  audience: string;
  audience_type: string;
  primary_goal_next_30_days: string;
  stage: string;
  budget_range: string;
  cta_type: string;
  primary_geo: string[];
  primary_language: string;
  monetization: string;
}

export interface GrowthObjectiveOption {
  id: string;
  label: string;
  description: string;
}

export interface ProductReasoningResponse {
  landing_page_assessment: string;
  landing_evidence: {
    url?: string | null;
    fetched?: boolean;
    title?: string;
    hero?: string;
    summary?: string;
    ctas?: string[];
    supporting_points?: string[];
    fetch_error?: string | null;
  };
  maturity: string;
  usp: string;
  positioning: string;
  target_audiences: string[];
  primary_objective: string;
  objective_options: GrowthObjectiveOption[];
  budget_assessment: string;
  creative_readiness: string;
  channel_rationale: string;
  recommended_channels: Array<{ channel: string; reason: string }>;
  risks: string[];
}

export interface ChannelTargetingPlan {
  channel: string;
  objective: string;
  audiences: string[];
  geo: string[];
  language: string;
  bidding_strategy: string;
  keyword_themes: string[];
  creative_angles: string[];
  explanation: string;
}

export interface OnboardingStepResponse {
  id: string;
  title: string;
  description: string;
  status: string;
  channels: string[];
}

export interface ChannelCampaignSetupResponse {
  channel: string;
  step_title: string;
  objective: string;
  explanation: string;
  prefill: Record<string, unknown>;
  required_inputs: string[];
  optional_inputs: string[];
  pending_user_inputs: string[];
  pending_creative_inputs: string[];
}

export interface ChannelCreativeVariantResponse {
  variant_id: string;
  format: string;
  archetype: string;
  stage: string;
  hook_type: string;
  hook_line: string;
  hook_visual?: string | null;
  main_idea: string;
  copy_blocks: Record<string, unknown>;
  production_notes: string[];
  why_this_should_work: string;
  remix_of?: string | null;
}

export interface ChannelCreativePlanResponse {
  channel: string;
  objective: string;
  explanation: string;
  asset_generation_recommendation: "text_only" | "needs_image_model" | "needs_video_model";
  recommended_model?: string | null;
  asset_brief?: string | null;
  creative_principles: string[];
  next_actions: string[];
  variants: ChannelCreativeVariantResponse[];
}

export interface PlaybookCandidateResponse {
  playbook: PlaybookResponse;
  score: number;
  eligible: boolean;
  channels: string[];
  fit_reason: string;
  blocking_issues: string[];
  warnings: string[];
}

export interface RecommendedChannelResponse {
  channel: string;
  role: string;
  objective: string;
  success_metric: string;
  explanation: string;
}

export interface RecommendedSlotResponse {
  slot_type: string;
  channel: string;
  agent_id: string;
  objective: string;
  conversion_event?: string | null;
  conversion_action?: string | null;
}

export interface TargetingRecommendationResponse {
  countries: string[];
  language: string;
  audience_scope: string;
  meta_targeting: string;
  google_keywords: string[];
  explanation: string;
}

export interface PlaybookRecommendationResponse {
  product_id: string;
  profile: ProductProfileResponse;
  reasoning: ProductReasoningResponse;
  recommended_playbook: PlaybookCandidateResponse;
  alternates: PlaybookCandidateResponse[];
  channels: RecommendedChannelResponse[];
  slots: RecommendedSlotResponse[];
  initial_budget_split: Record<string, number>;
  targeting: TargetingRecommendationResponse;
  channel_targeting: ChannelTargetingPlan[];
  onboarding_steps: OnboardingStepResponse[];
  campaign_setup: ChannelCampaignSetupResponse[];
  creative_plan: ChannelCreativePlanResponse[];
  summary: string;
  confirmation_prompt: string;
  explanations: Record<string, unknown>;
  launch_ready: boolean;
}

export interface CreativePlanGenerateResponse {
  product_id: string;
  creative_plan: ChannelCreativePlanResponse[];
  mode: "llm" | "fallback";
  model?: string | null;
}

export interface ReasoningCopilotResponse {
  mode: "question" | "edit";
  message: string;
  recommendation: PlaybookRecommendationResponse | null;
}

export interface PlaybookRunResponse {
  id: string;
  playbook_id: string;
  tenant_id: string;
  product_id: string;
  status: "active" | "paused" | "completed" | "failed" | "draft";
  goals: Record<string, unknown>;
  budget_total: number;
  budget_per_agent: Record<string, number>;
  spent_per_agent: Record<string, number>;
  agent_assignments: Record<string, string>;
  approved_content: Record<string, unknown>;
  run_metadata: Record<string, unknown>;
  started_at: string;
  updated_at: string;
}

export interface AgentResponse {
  id: string;
  version: string;
  author_id: string;
  name: string;
  description: string;
  role: "channel_actor" | "optimizer" | "evaluator";
  compatible_slot_types: string[];
  channels: string[];
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  runtime_config_schema: Record<string, unknown>;
  tools_required: string[];
  policies: string[];
  runtime_config: Record<string, unknown>;
  status: "draft" | "submitted" | "in_review" | "approved" | "rejected" | "suspended";
  review_notes: string | null;
  composite_score: number;
  created_at: string;
  updated_at: string;
}

export interface AgentTemplateResponse {
  id: string;
  name: string;
  description: string;
  slot_type: string;
  channels: string[];
  primary_metric: string;
  badge: string | null;
}

export interface SandboxRunResponse {
  run_id: string;
  agent_id: string;
  status: string;
  pass_rate: number;
  example_posts: Array<Record<string, string>>;
  simulated_metrics: Record<string, number>;
  policy_summary: Record<string, unknown>;
  violations: Array<Record<string, unknown>>;
}

export interface AgentPerformanceResponse {
  agent_id: string;
  from_date: string;
  to_date: string;
  daily_metrics: Array<{ date: string; impressions: number; installs: number; spend: number; cac: number; roas: number }>;
  by_segment: Array<{ segment: string; spend: number; installs: number; cpa: number; roas: number; reach_efficiency: number; click_efficiency: number }>;
  composite_score: { total: number; cac_component: number; roas_component: number; error_rate_component: number; approval_override_component: number; policy_violations_component: number };
  total_spend: number;
  total_installs: number;
  avg_cpa: number;
  avg_roas: number;
}
