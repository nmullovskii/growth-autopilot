"use client";

import type { Dispatch, ReactNode, SetStateAction } from "react";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { WizardLayout } from "@/components/wizard/WizardLayout";
import { api } from "@/lib/api";
import type {
  BillingReadinessCheckResponse,
  ChannelCreativePlanResponse,
  ChannelCreativeVariantResponse,
  ChannelReadinessResponse,
  ChannelTargetingPlan,
  ChannelType,
  OAuthStartResponse,
  PlaybookRecommendationResponse,
  Product,
} from "@/types";

const STEPS = [
  { id: "product", label: "Product" },
  { id: "reasoning", label: "Reasoning" },
  { id: "channels", label: "Channels" },
  { id: "creative", label: "Creative" },
  { id: "launch", label: "Launch" },
];

const STARTUP_PRODUCT_KEY = "ga_startup_product_id";
const STARTUP_CAMPAIGN_STEP_KEY = "ga_startup_campaign_step";

const PRODUCT_TYPES = [
  { value: "mobile_app", label: "Mobile app" },
  { value: "website", label: "Website" },
  { value: "web_app", label: "Web app" },
  { value: "saas", label: "SaaS" },
];

const PRODUCT_GOALS = [
  { value: "new_users", label: "Get new users" },
  { value: "retention", label: "Increase retention" },
  { value: "paid_conversions", label: "Increase paid conversions" },
];

const DEFAULT_YOUTUBE_SCOPES = [
  "https://www.googleapis.com/auth/youtube.readonly",
  "https://www.googleapis.com/auth/youtube.upload",
  "https://www.googleapis.com/auth/youtube",
];

const DEFAULT_META_FORM = {
  account_name: "",
  ad_account_id: "",
  page_id: "",
  pixel_id: "",
  instagram_actor_id: "",
};

const DEFAULT_GOOGLE_FORM = {
  account_name: "",
  customer_id: "",
  login_customer_id: "",
  billing_configured: false,
  conversion_actions_present: false,
  developer_token_present: true,
  billing_mode: "direct",
  available_funds_estimate: "",
  currency: "EUR",
};

const DEFAULT_YOUTUBE_FORM = {
  account_name: "",
  channel_id: "",
  startup_owned: true,
  branding_ready: false,
  requested_scopes: DEFAULT_YOUTUBE_SCOPES,
};

type ChannelGuideStep =
  | string
  | {
      textBeforeLink: string;
      linkText: string;
      textAfterLink?: string;
      href: string;
    };

const CHANNEL_SETUP_GUIDES: Record<
  "meta_ads" | "google_ads" | "youtube_channel",
  {
    intro: string;
    steps: ChannelGuideStep[];
    fields: string[];
    note: string;
    links: Array<{ label: string; href: string }>;
  }
> = {
  meta_ads: {
    intro:
      "Use this if you want Facebook or Instagram ads. The goal is to connect one real ad account and one Page with OAuth, then optionally add a Pixel for conversion optimization.",
    steps: [
      {
        textBeforeLink: "Open ",
        linkText: "Ads Manager",
        textAfterLink: ", create or select the ad account you want to use.",
        href: "https://www.facebook.com/help/messenger-app/621956575422138/",
      },
      {
        textBeforeLink: "Open ",
        linkText: "Events Manager",
        textAfterLink: " and create a Pixel if your site or app can use one.",
        href: "https://www.facebook.com/help/messenger-app/952192354843755/",
      },
      {
        textBeforeLink: "Copy the Ad Account ID, ",
        linkText: "Page ID",
        textAfterLink: ", and Pixel ID into this form after OAuth.",
        href: "https://www.facebook.com/help/1503421039731588",
      },
    ],
    fields: [
      "Ad account ID: from Ads Manager > Ad account settings, usually starts with or is shown as `act_...`",
      "Page ID: from the connected Facebook Page",
      "Pixel ID: optional, but recommended for better optimization",
      "Instagram actor ID: optional, only if you need Instagram-first identity delivery",
    ],
    note:
      "The minimum working setup is a valid OAuth token, one ad account, and one connected Facebook Page.",
    links: [
      { label: "Create a Facebook Page", href: "https://www.facebook.com/help/104002523024878" },
      { label: "Find your Facebook Page ID", href: "https://www.facebook.com/help/1503421039731588" },
      { label: "Add a payment method to an ad account", href: "https://www.facebook.com/help/messenger-app/132073386867900/" },
      { label: "Create ads in Meta Ads Manager", href: "https://www.facebook.com/help/messenger-app/621956575422138/" },
    ],
  },
  google_ads: {
    intro:
      "Use this if you want Google Search ads or YouTube Ads. The goal is to prepare one Google Ads account with billing turned on and at least one conversion action.",
    steps: [
      "Sign in to Google Ads and create the startup ad account if it does not exist yet.",
      "Open Admin, then Billing, and add a payment profile or card so the account can spend.",
      "In Goals or Conversions, create the main action you care about, such as sign up, lead, purchase, or install.",
      "If an agency or manager account controls this account, copy that manager account ID too.",
      "Copy the Google Ads Customer ID into this form and keep the billing checkbox on only after payment setup is complete.",
    ],
    fields: [
      "Customer ID: the main Google Ads account ID, usually shown as `123-456-7890`",
      "Manager account ID: optional, only if an MCC or agency controls access",
      "Conversion actions present: switch this on once at least one real conversion exists",
    ],
    note:
      "One Google Ads connection covers both Google Search and YouTube Ads in this product.",
    links: [
      { label: "Add a payment method in Google Ads", href: "https://support.google.com/google-ads/answer/2375375?hl=en" },
      { label: "Update payment methods and billing settings", href: "https://support.google.com/google-ads/answer/9282593?hl=en" },
      { label: "About Google Ads payment settings", href: "https://support.google.com/google-ads/answer/2375432?hl=en" },
    ],
  },
  youtube_channel: {
    intro:
      "Use this if your startup owns a YouTube channel and you want help publishing or managing videos. The goal is to connect a real company-owned channel, not a personal creator profile you do not control.",
    steps: [
      "Open YouTube Studio while logged in to the Google account that owns the startup channel.",
      "Confirm the channel is the official startup channel and that the business can publish from it.",
      "In Settings or channel details, copy the Channel ID that starts with `UC`.",
      "Check that the channel branding, avatar, banner, and basic description are already in place.",
      "Keep readonly access enabled at minimum; keep upload access enabled if you want the platform to publish videos.",
      "Paste the Channel ID here and mark the ownership and branding checkboxes truthfully.",
    ],
    fields: [
      "Channel ID: from YouTube Studio or the channel advanced settings page",
      "Owned by the startup: must be true for automation to work in v1",
      "Branding ready: switch on when the channel already looks presentable to visitors",
    ],
    note:
      "If the channel is not owned by the startup, keep this channel disabled and use a manual creator workflow instead.",
    links: [
      { label: "Find your YouTube channel ID", href: "https://support.google.com/youtube/answer/3250431?hl=en" },
      { label: "YouTube Studio", href: "https://studio.youtube.com/" },
    ],
  },
};

type OAuthCatalog = Partial<Record<"meta_ads" | "google_ads" | "youtube_channel", OAuthStartResponse>>;
type CreativeTab = "upload_existing" | "generate_new";

interface TuningTarget {
  id: string;
  title: string;
  scope: string;
  currentValue: string;
  placeholder: string;
}

interface TuningChatMessage {
  role: "assistant" | "user";
  content: string;
}

export function StartupChannelActivationWizard() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [productHydrated, setProductHydrated] = useState(false);
  const [stepRestored, setStepRestored] = useState(false);
  const [activeGuideChannel, setActiveGuideChannel] = useState<"meta_ads" | "google_ads" | "youtube_channel" | null>(null);
  const [activeTuningTarget, setActiveTuningTarget] = useState<TuningTarget | null>(null);
  const [tuningNotes, setTuningNotes] = useState<Record<string, string[]>>({});
  const [tuningThreads, setTuningThreads] = useState<Record<string, TuningChatMessage[]>>({});
  const [tuningPending, setTuningPending] = useState(false);

  const [productId, setProductId] = useState<string | null>(null);
  const [savedProducts, setSavedProducts] = useState<Product[]>([]);
  const [productType, setProductType] = useState("mobile_app");
  const [productCategory, setProductCategory] = useState("education");
  const [productGoal, setProductGoal] = useState("new_users");
  const [iosUrl, setIosUrl] = useState("");
  const [androidUrl, setAndroidUrl] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");

  const [enabledChannels, setEnabledChannels] = useState<Record<ChannelType, boolean>>({
    meta_ads: true,
    google_ads: false,
    youtube_ads: false,
    youtube_channel: false,
  });
  const [oauthCatalog, setOAuthCatalog] = useState<OAuthCatalog>({});

  const [growthGoal, setGrowthGoal] = useState("Launch the first Meta acquisition campaign.");
  const [budget, setBudget] = useState(1500);
  const [selectedPlaybookId, setSelectedPlaybookId] = useState("");
  const [readiness, setReadiness] = useState<ChannelReadinessResponse | null>(null);
  const [billingCheck, setBillingCheck] = useState<BillingReadinessCheckResponse | null>(null);
  const [recommendation, setRecommendation] = useState<PlaybookRecommendationResponse | null>(null);
  const [creativeTab, setCreativeTab] = useState<CreativeTab>("upload_existing");
  const [creativePrompt, setCreativePrompt] = useState("");
  const [generatedCreativePlan, setGeneratedCreativePlan] = useState<ChannelCreativePlanResponse[] | null>(null);
  const [creativeGenerationMode, setCreativeGenerationMode] = useState<"llm" | "fallback" | null>(null);
  const [creativeGenerationModel, setCreativeGenerationModel] = useState<string | null>(null);
  const [creativeGenerating, setCreativeGenerating] = useState(false);
  const [creativeGuidePlan, setCreativeGuidePlan] = useState<ChannelCreativePlanResponse | null>(null);
  const [uploadedCreativeFiles, setUploadedCreativeFiles] = useState<Record<string, File[]>>({});
  const [uploadedCreativeNotes, setUploadedCreativeNotes] = useState<Record<string, string>>({});

  const [metaForm, setMetaForm] = useState(DEFAULT_META_FORM);
  const [googleForm, setGoogleForm] = useState(DEFAULT_GOOGLE_FORM);
  const [youtubeForm, setYoutubeForm] = useState(DEFAULT_YOUTUBE_FORM);

  const autosaveSignatureRef = useRef("");
  const hydratedChannelFormsProductIdRef = useRef<string | null>(null);
  const channelAutosaveSignatureRef = useRef("");

  const isMobile = productType === "mobile_app";
  const primaryUrl = isMobile ? iosUrl || androidUrl : websiteUrl;

  const openTuningTarget = (target: TuningTarget) => {
    setActiveTuningTarget(target);
    setTuningThreads((current) => ({
      ...current,
      [target.id]: current[target.id] ?? [
        {
          role: "assistant",
          content: buildTuningWelcome(target),
        },
      ],
    }));
  };

  const applyRecommendationState = (nextRecommendation: PlaybookRecommendationResponse) => {
    setRecommendation(nextRecommendation);
    setGeneratedCreativePlan(null);
    setCreativeGenerationMode(null);
    setCreativeGenerationModel(null);
    setSelectedPlaybookId(nextRecommendation.recommended_playbook.playbook.id);
    setEnabledChannels((current) => {
      const recommended = new Set(
        nextRecommendation.reasoning.recommended_channels.map((item) => item.channel as ChannelType),
      );
      return {
        ...current,
        meta_ads: recommended.has("meta_ads"),
        google_ads: recommended.has("google_ads"),
        youtube_ads: recommended.has("youtube_ads"),
        youtube_channel: recommended.has("youtube_channel"),
      };
    });
    setActiveTuningTarget((current) =>
      current
        ? {
            ...current,
            currentValue: getTuningTargetCurrentValue(nextRecommendation, current.id),
          }
        : current,
    );
  };

  const sendTuningPrompt = async (targetId: string, note: string) => {
    const trimmed = note.trim();
    if (!trimmed || !productId || !activeTuningTarget) {
      return;
    }
    setTuningPending(true);
    setTuningNotes((current) => ({
      ...current,
      [targetId]: [...(current[targetId] ?? []), trimmed],
    }));
    setTuningThreads((current) => {
      const nextThread = [...(current[targetId] ?? [])];
      nextThread.push({ role: "user", content: trimmed });
      return {
        ...current,
        [targetId]: nextThread,
      };
    });

    try {
      const response = await api.playbooks.copilot(productId, {
        target_id: activeTuningTarget.id,
        scope: activeTuningTarget.scope,
        current_value: activeTuningTarget.currentValue,
        prompt: trimmed,
      });

      if (response.recommendation) {
        applyRecommendationState(response.recommendation);
      }

      setTuningThreads((current) => ({
        ...current,
        [targetId]: [
          ...(current[targetId] ?? []),
          { role: "assistant", content: response.message },
        ],
      }));
    } catch (err) {
      setTuningThreads((current) => ({
        ...current,
        [targetId]: [
          ...(current[targetId] ?? []),
          {
            role: "assistant",
            content: (err as Error).message || "The copilot request failed.",
          },
        ],
      }));
    } finally {
      setTuningPending(false);
    }
  };

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    const savedStep = Number(window.localStorage.getItem(STARTUP_CAMPAIGN_STEP_KEY));
    if (Number.isInteger(savedStep) && savedStep >= 0 && savedStep < STEPS.length) {
      setStep(savedStep);
    }
    setStepRestored(true);

    const savedProductId = window.localStorage.getItem(STARTUP_PRODUCT_KEY);
    if (!savedProductId) {
      window.localStorage.removeItem(STARTUP_CAMPAIGN_STEP_KEY);
      setProductHydrated(true);
      return;
    }

    const hydrate = async () => {
      try {
        const products = await api.products.list();
        setSavedProducts(products);
        const product = await api.products.get(savedProductId);
        applyProduct(product);
        setProductId(product.id);
      } catch {
        window.localStorage.removeItem(STARTUP_PRODUCT_KEY);
        window.localStorage.removeItem(STARTUP_CAMPAIGN_STEP_KEY);
      } finally {
        setProductHydrated(true);
      }
    };

    hydrate();
  }, []);

  useEffect(() => {
    if (!productHydrated) {
      return;
    }

    const loadProducts = async () => {
      try {
        const products = await api.products.list();
        setSavedProducts(products);
      } catch {
        // Keep this non-blocking for onboarding.
      }
    };

    loadProducts();
  }, [productHydrated, productId]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    if (productId) {
      window.localStorage.setItem(STARTUP_PRODUCT_KEY, productId);
    }
  }, [productId]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    if (!stepRestored) {
      return;
    }

    window.localStorage.setItem(STARTUP_CAMPAIGN_STEP_KEY, String(step));
  }, [step, stepRestored]);

  useEffect(() => {
    if (!productHydrated || !primaryUrl) {
      return;
    }

    const signature = JSON.stringify({
      productType,
      productCategory,
      productGoal,
      iosUrl,
      androidUrl,
      websiteUrl,
    });

    if (signature === autosaveSignatureRef.current) {
      return;
    }

    const timeout = window.setTimeout(async () => {
      try {
        const pid = await upsertProduct();
        autosaveSignatureRef.current = signature;
        setProductId(pid);
      } catch {
        // Keep autosave best-effort to avoid interrupting typing.
      }
    }, 600);

    return () => window.clearTimeout(timeout);
  }, [productHydrated, productType, productCategory, productGoal, iosUrl, androidUrl, websiteUrl, primaryUrl]);

  useEffect(() => {
    if (step !== 2) {
      return;
    }

    const loadOptions = async () => {
      try {
        const [meta, google, youtube] = await Promise.all([
          api.channelConnections.startMetaOAuth({ product_id: productId ?? undefined }),
          api.channelConnections.startGoogleOAuth({ product_id: productId ?? undefined }),
          api.channelConnections.startYouTubeOAuth({ product_id: productId ?? undefined }),
        ]);
        setOAuthCatalog({
          meta_ads: meta,
          google_ads: google,
          youtube_channel: youtube,
        });
      } catch (err) {
        setError((err as Error).message);
      }
    };

    loadOptions();
  }, [step, productId]);

  useEffect(() => {
    if (!productHydrated || !productId || step < 2) {
      return;
    }
    if (hydratedChannelFormsProductIdRef.current === productId) {
      return;
    }

    const loadSavedChannels = async () => {
      try {
        const connections = await api.channelConnections.list(productId);
        hydrateChannelForms(connections, {
          setMetaForm,
          setGoogleForm,
          setYoutubeForm,
          setEnabledChannels,
        });
        hydratedChannelFormsProductIdRef.current = productId;
      } catch {
        // Keep channel hydration non-blocking; user can still re-enter data.
      }
    };

    void loadSavedChannels();
  }, [productHydrated, productId, step]);

  useEffect(() => {
    if (!productHydrated || step !== 2) {
      return;
    }

    const metaPayload = buildMetaChannelPayload(metaForm);
    const googlePayload = buildGoogleChannelPayload(googleForm);
    const youtubePayload = buildYouTubeChannelPayload(youtubeForm);
    const signature = JSON.stringify({
      productId,
      enabledChannels,
      meta: metaPayload,
      googlePayload,
      youtubePayload,
    });

    if (signature === channelAutosaveSignatureRef.current) {
      return;
    }

    const timeout = window.setTimeout(async () => {
      try {
        const pid = await upsertProduct();
        setProductId(pid);

        if (shouldSaveMetaChannel(enabledChannels.meta_ads, metaForm)) {
          await api.channelConnections.metaCallback({
            product_id: pid,
            ...metaPayload,
          });
        }

        if (shouldSaveGoogleChannel(enabledChannels.google_ads, googleForm)) {
          await api.channelConnections.googleCallback({
            product_id: pid,
            ...googlePayload,
          });
        }

        if (shouldSaveYouTubeChannel(enabledChannels.youtube_channel, youtubeForm)) {
          await api.channelConnections.youtubeCallback({
            product_id: pid,
            ...youtubePayload,
          });
        }

        channelAutosaveSignatureRef.current = signature;
      } catch {
        // Keep autosave best-effort to avoid interrupting typing.
      }
    }, 600);

    return () => window.clearTimeout(timeout);
  }, [productHydrated, step, productId, enabledChannels, metaForm, googleForm, youtubeForm]);

  useEffect(() => {
    if (!productHydrated || !productId || step === 0 || recommendation) {
      return;
    }

    const restoreRecommendation = async () => {
      try {
        await loadRecommendation(productId);
      } catch (err) {
        setError((err as Error).message);
        setStep(0);
      }
    };

    void restoreRecommendation();
  }, [productHydrated, productId, step, recommendation]);

  useEffect(() => {
    if (step !== 4 || !productId) {
      return;
    }

    const refresh = async () => {
      try {
        const readinessResponse = await api.channelConnections.readiness({ product_id: productId });
        setReadiness(readinessResponse);

        const nextPlaybookId =
          readinessResponse.eligible_playbooks.find((playbook) => playbook.id === selectedPlaybookId)?.id ??
          readinessResponse.eligible_playbooks[0]?.id ??
          "";

        if (nextPlaybookId !== selectedPlaybookId) {
          setSelectedPlaybookId(nextPlaybookId);
        }
      } catch (err) {
        setError((err as Error).message);
      }
    };

    refresh();
  }, [step, productId, selectedPlaybookId]);

  useEffect(() => {
    if (step !== 4 || !productId || !selectedPlaybookId) {
      return;
    }

    const refreshBilling = async () => {
      try {
        const response = await api.billing.checkReadiness({
          product_id: productId,
          playbook_id: selectedPlaybookId,
          budget_total: budget,
        });
        setBillingCheck(response);
      } catch (err) {
        setError((err as Error).message);
      }
    };

    refreshBilling();
  }, [step, productId, selectedPlaybookId, budget]);

  const applyProduct = (product: Product) => {
    setProductType(product.type);
    setProductCategory(product.category);
    setProductGoal(product.primary_goal);
    setIosUrl(product.store_links.ios ?? product.product_url ?? "");
    setAndroidUrl(product.store_links.android ?? "");
    setWebsiteUrl(product.store_links.web ?? product.product_url ?? "");
    if (product.growth_goal) {
      setGrowthGoal(product.growth_goal);
    }
    if (product.monthly_budget > 0) {
      setBudget(product.monthly_budget);
    }
  };

  const buildPlatforms = () => {
    if (!isMobile) {
      return ["web"];
    }
    return [...(iosUrl ? ["ios"] : []), ...(androidUrl ? ["android"] : [])];
  };

  const buildStoreLinks = () => {
    const links: Record<string, string> = {};
    if (isMobile) {
      if (iosUrl) links.ios = normalizeUrlInput(iosUrl);
      if (androidUrl) links.android = normalizeUrlInput(androidUrl);
      return links;
    }
    if (websiteUrl) {
      links.web = normalizeUrlInput(websiteUrl);
    }
    return links;
  };

  const upsertProduct = async () => {
    const normalizedPrimaryUrl = primaryUrl ? normalizeUrlInput(primaryUrl) : primaryUrl;
    const payload = {
      type: productType,
      category: productCategory,
      platforms: buildPlatforms(),
      primary_goal: productGoal,
      product_url: normalizedPrimaryUrl,
    };
    const storeLinks = buildStoreLinks();

    if (productId) {
      await api.products.update(productId, {
        product_url: normalizedPrimaryUrl,
        store_links: storeLinks,
        growth_goal: growthGoal,
        monthly_budget: budget,
      });
      return productId;
    }

    const product = await api.products.create(payload);
    await api.products.update(product.id, {
      store_links: storeLinks,
      growth_goal: growthGoal,
      monthly_budget: budget,
    });
    return product.id;
  };

  const refreshLaunchReadiness = async (pid: string) => {
    const readinessResponse = await api.channelConnections.readiness({ product_id: pid });
    setReadiness(readinessResponse);
    setSelectedPlaybookId((current) => {
      if (readinessResponse.eligible_playbooks.some((playbook) => playbook.id === current)) {
        return current;
      }
      return readinessResponse.eligible_playbooks[0]?.id ?? "";
    });
    return readinessResponse;
  };

  const selectSavedProduct = async (product: Product) => {
    setError(null);
    setLoading(true);
    applyProduct(product);
    setProductId(product.id);
    hydratedChannelFormsProductIdRef.current = null;
    channelAutosaveSignatureRef.current = "";
    setRecommendation(null);
    setReadiness(null);
    setBillingCheck(null);
    autosaveSignatureRef.current = JSON.stringify({
      productType: product.type,
      productCategory: product.category,
      productGoal: product.primary_goal,
      iosUrl: product.store_links.ios ?? product.product_url ?? "",
      androidUrl: product.store_links.android ?? "",
      websiteUrl: product.store_links.web ?? product.product_url ?? "",
    });
    try {
      const nextRecommendation = await loadRecommendation(product.id);
      setRecommendation(nextRecommendation);
      setStep(1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const saveChannels = async () => {
    const pid = await upsertProduct();
    setProductId(pid);
    const metaPayload = buildMetaChannelPayload(metaForm);
    const googlePayload = buildGoogleChannelPayload(googleForm);
    const youtubePayload = buildYouTubeChannelPayload(youtubeForm);

    if (shouldSaveMetaChannel(enabledChannels.meta_ads, metaForm)) {
      await api.channelConnections.metaCallback({
        product_id: pid,
        ...metaPayload,
      });
    }

    if (shouldSaveGoogleChannel(enabledChannels.google_ads, googleForm)) {
      await api.channelConnections.googleCallback({
        product_id: pid,
        ...googlePayload,
      });
    }

    if (shouldSaveYouTubeChannel(enabledChannels.youtube_channel, youtubeForm)) {
      await api.channelConnections.youtubeCallback({
        product_id: pid,
        ...youtubePayload,
      });
    }

    await refreshLaunchReadiness(pid);
    setStep(3);
  };

  const loadRecommendation = async (pid: string) => {
    const nextRecommendation = await api.playbooks.recommendation(pid);
    applyRecommendationState(nextRecommendation);

    if (!growthGoal.trim() || growthGoal === "Launch the first Meta acquisition campaign.") {
      setGrowthGoal(nextRecommendation.summary);
    }

    return nextRecommendation;
  };

  const generateCreativePlan = async () => {
    if (!productId || !recommendation) {
      return;
    }
    setCreativeGenerating(true);
    setError(null);
    try {
      const response = await api.playbooks.generateCreativePlan(productId, {
        selected_channels: recommendation.creative_plan.map((item) => item.channel),
        prompt: creativePrompt,
      });
      setGeneratedCreativePlan(response.creative_plan);
      setCreativeGenerationMode(response.mode);
      setCreativeGenerationModel(response.model ?? null);
      setCreativeTab("generate_new");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setCreativeGenerating(false);
    }
  };

  const next = async () => {
    setLoading(true);
    setError(null);
    try {
      if (step === 0) {
        const pid = await upsertProduct();
        setProductId(pid);
        await loadRecommendation(pid);
        autosaveSignatureRef.current = JSON.stringify({
          productType,
          productCategory,
          productGoal,
          iosUrl,
          androidUrl,
          websiteUrl,
        });
        setStep(1);
        return;
      }

      if (step === 1) {
        if (!recommendation) {
          throw new Error("Product reasoning is not ready yet.");
        }
        setStep(2);
        return;
      }

      if (step === 2) {
        await saveChannels();
        return;
      }

      if (step === 3) {
        if (!productId) {
          throw new Error("Product context is missing.");
        }
        await refreshLaunchReadiness(productId);
        setStep(4);
        return;
      }

      if (!productId) {
        throw new Error("Product context is missing.");
      }
      if (!selectedPlaybookId) {
        throw new Error("No launch-ready playbook is available yet.");
      }

      const readinessCheck = await api.billing.checkReadiness({
        product_id: productId,
        playbook_id: selectedPlaybookId,
        budget_total: budget,
      });
      setBillingCheck(readinessCheck);

      if (!readinessCheck.ready_to_launch) {
        throw new Error(readinessCheck.blocking_issues[0] ?? "Launch is blocked.");
      }

      await api.products.setGrowthPlan(productId, {
        growth_goal: growthGoal,
        monthly_budget: budget,
      });

      const run = await api.playbookRuns.create({
        playbook_id: selectedPlaybookId,
        product_id: productId,
        budget_total: budget,
        goals: { description: growthGoal },
      });

      if (typeof window !== "undefined") {
        window.localStorage.removeItem(STARTUP_CAMPAIGN_STEP_KEY);
      }
      router.push(`/startup/dashboard?run_id=${run.id}`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const back = step > 0 ? () => setStep((current) => current - 1) : undefined;

  return (
    <>
      <WizardLayout
        steps={STEPS}
        currentStep={step}
        title={getTitle(step)}
        subtitle={getSubtitle(step)}
        embedded
        onBack={back}
        onNext={next}
        nextLabel={
          step === 4 ? "Launch campaign" : step === 2 ? "Save channel setup" : "Continue"
        }
        isNextLoading={loading}
        isNextDisabled={
          !productHydrated ||
          (step === 0 && !primaryUrl) ||
          (step === 1 && !recommendation) ||
          (step === 2 && !isChannelStepValid(enabledChannels, metaForm, googleForm, youtubeForm)) ||
          (step === 3 && !recommendation?.creative_plan.length) ||
          (step === 4 && (!selectedPlaybookId || !growthGoal.trim()))
        }
      >
        {error && <p className="mb-4 rounded-sm bg-danger/10 px-3 py-2 text-xs text-danger">{error}</p>}

      {step === 0 && (
        <div className="space-y-5">
          {savedProducts.some((product) => product.product_url || product.store_links.web) && (
            <Card className="space-y-3">
              <p className="text-sm font-medium text-text-primary">Existing websites</p>
              <div className="grid gap-3">
                {savedProducts
                  .filter((product) => product.product_url || product.store_links.web)
                  .slice(0, 5)
                  .map((product) => {
                    const siteUrl = product.store_links.web ?? product.product_url ?? "Untitled site";
                    const reasoning = product.playbook_recommendation?.reasoning as Record<string, unknown> | undefined;
                    const evidence = reasoning?.landing_evidence as Record<string, unknown> | undefined;
                    return (
                      <button
                        key={product.id}
                        type="button"
                        onClick={() => void selectSavedProduct(product)}
                        className={`rounded-lg border p-4 text-left transition-all ${
                          productId === product.id
                            ? "border-brand-primary bg-brand-primary/10"
                            : "border-border-subtle bg-bg-surface hover:border-border-strong"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-3">
                          <p className="truncate text-sm font-semibold text-text-primary">{siteUrl}</p>
                          {evidence?.fetched ? <Badge label="saved" status="success" /> : null}
                        </div>
                        <p className="mt-1 text-xs text-text-secondary">
                          {product.category} · {product.type.replace("_", " ")}
                        </p>
                      </button>
                    );
                  })}
              </div>
            </Card>
          )}

          <Card className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-text-secondary">Product type</label>
              <div className="grid gap-2 sm:grid-cols-2">
                {PRODUCT_TYPES.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setProductType(option.value)}
                    className={`rounded-lg border px-4 py-3 text-left text-sm transition-all ${
                      productType === option.value
                        ? "border-brand-primary bg-brand-primary/10 text-text-primary"
                        : "border-border-subtle bg-bg-surface text-text-secondary hover:border-border-strong"
                    }`}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                id="product_category"
                label="Category"
                value={productCategory}
                onChange={(e) => setProductCategory(e.target.value)}
                placeholder="education"
              />
              <div className="flex flex-col gap-1.5">
                <label htmlFor="product_goal" className="text-sm font-medium text-text-secondary">
                  Primary goal
                </label>
                <select
                  id="product_goal"
                  value={productGoal}
                  onChange={(e) => setProductGoal(e.target.value)}
                  className="rounded-sm border border-border-subtle bg-bg-alt px-3 py-2 text-sm text-text-primary focus:border-brand-primary focus:outline-none"
                >
                  {PRODUCT_GOALS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {isMobile ? (
              <div className="grid gap-4">
                <Input
                  id="ios_url"
                  label="App Store URL"
                  value={iosUrl}
                  onChange={(e) => setIosUrl(e.target.value)}
                  placeholder="https://apps.apple.com/..."
                />
                <Input
                  id="android_url"
                  label="Google Play URL"
                  value={androidUrl}
                  onChange={(e) => setAndroidUrl(e.target.value)}
                  placeholder="https://play.google.com/store/apps/details?id=..."
                />
              </div>
            ) : (
              <Input
                id="website_url"
                label="Website URL"
                value={websiteUrl}
                onChange={(e) => setWebsiteUrl(e.target.value)}
                placeholder="https://yourstartup.com"
              />
            )}
          </Card>

          <Card className="border-info/30">
            <p className="text-xs text-text-secondary">Autosaved as you type.</p>
          </Card>
        </div>
      )}

      {step === 1 && recommendation && (
        <div className="space-y-5">
          <Card className="overflow-hidden border-border-subtle bg-bg-surface p-0">
            <div className="space-y-6 bg-[linear-gradient(180deg,rgba(92,124,255,0.12),transparent_34%)] p-5 lg:p-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm font-medium text-text-primary">Product</p>
                  <TuneButton
                    count={tuningNotes.product?.length ?? 0}
                    onClick={() =>
                      openTuningTarget({
                        id: "product",
                        title: "Tune product",
                        scope: "Product",
                        currentValue: [buildRetrievedReasoningText(recommendation.reasoning), recommendation.reasoning.usp]
                          .filter(Boolean)
                          .join("\n\n"),
                        placeholder: "Add product detail, correct the message, or ask why this product framing was chosen.",
                      })
                    }
                  />
                </div>
                <p className="max-w-3xl text-sm leading-7 text-text-secondary">
                  {buildRetrievedReasoningText(recommendation.reasoning)}
                </p>
                <p className="max-w-3xl text-sm leading-7 text-text-secondary">
                  {recommendation.reasoning.usp}
                </p>
                <div className="flex flex-wrap gap-2">
                  <Badge label={`maturity: ${recommendation.reasoning.maturity}`} status="muted" />
                  <Badge label={`objective: ${recommendation.reasoning.primary_objective}`} status="success" />
                  <Badge label={`creative: ${recommendation.reasoning.creative_readiness}`} status="muted" />
                </div>
              </div>

              <details className="rounded-lg border border-border-subtle bg-bg-alt/70">
                <summary className="cursor-pointer list-none px-4 py-3 text-sm font-medium text-text-secondary marker:content-none">
                  Review notes
                </summary>
                <div className="space-y-4 border-t border-border-subtle px-4 py-4">
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Why this path</p>
                    <p className="max-w-4xl text-sm leading-7 text-text-secondary">
                      {recommendation.reasoning.positioning}
                    </p>
                  </div>
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Signals used</p>
                    <p className="max-w-4xl text-sm leading-7 text-text-secondary">
                      {recommendation.reasoning.landing_page_assessment}
                    </p>
                  </div>
                </div>
              </details>
            </div>
          </Card>

          <Card className="space-y-4 border-border-subtle bg-bg-surface-alt/80">
            <div className="flex items-center justify-between gap-3">
              <SectionEyebrow>Recommended channels</SectionEyebrow>
              <div className="flex items-center gap-3">
                <p className="text-xs text-text-muted">
                  {recommendation.reasoning.recommended_channels.length} selected
                </p>
                <TuneButton
                  count={tuningNotes.recommended_channels?.length ?? 0}
                  onClick={() =>
                    openTuningTarget({
                      id: "recommended_channels",
                      title: "Tune recommended channels",
                      scope: "Recommended channels",
                      currentValue: recommendation.reasoning.recommended_channels
                        .map((item) => `${formatChannelName(item.channel as ChannelType)}: ${item.reason}`)
                        .join("\n\n"),
                      placeholder: "Ask why these channels were chosen, remove one, add one, or refine the mix.",
                    })
                  }
                />
              </div>
            </div>
            <div className="space-y-3">
              {recommendation.reasoning.recommended_channels.map((item, index) => (
                <div
                  key={item.channel}
                  className={`rounded-lg border p-4 ${
                    index === 0
                      ? "border-brand-primary/40 bg-brand-primary/10"
                      : "border-border-subtle bg-bg-surface"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-semibold text-text-primary">
                      {formatChannelName(item.channel as ChannelType)}
                    </p>
                    {index === 0 && <Badge label="Best fit" status="info" />}
                  </div>
                  <p className="mt-2 text-xs leading-6 text-text-secondary">{item.reason}</p>
                </div>
              ))}
            </div>
          </Card>

          {(recommendation.reasoning.risks.length > 0 || recommendation.reasoning.budget_assessment) && (
            <Card className="space-y-3 border-warning/20 bg-bg-surface-alt/70">
              <details>
                <summary className="cursor-pointer list-none text-sm font-medium text-text-primary marker:content-none">
                  Constraints
                  <span className="ml-2 text-xs text-text-muted">
                    {recommendation.reasoning.risks.length
                      ? `${recommendation.reasoning.risks.length} notes`
                      : "budget note"}
                  </span>
                </summary>
                <div className="mt-3 space-y-3">
                  {recommendation.reasoning.budget_assessment ? (
                    <p className="text-sm leading-7 text-text-secondary">{recommendation.reasoning.budget_assessment}</p>
                  ) : null}
                  {recommendation.reasoning.risks.slice(0, 3).map((risk) => (
                    <div key={risk} className="rounded-lg border border-warning/20 bg-warning/10 px-3 py-2">
                      <p className="text-xs leading-6 text-warning">{risk}</p>
                    </div>
                  ))}
                </div>
              </details>
            </Card>
          )}

          <Card className="space-y-4 border-border-subtle">
            <div className="flex items-center justify-between gap-3">
              <SectionEyebrow>Audience focus</SectionEyebrow>
              <div className="flex items-center gap-3">
                <p className="text-xs text-text-muted">
                  {recommendation.reasoning.target_audiences.length} segments
                </p>
                <TuneButton
                  count={tuningNotes.audience_focus?.length ?? 0}
                  onClick={() =>
                    openTuningTarget({
                      id: "audience_focus",
                      title: "Tune audience focus",
                      scope: "Audience focus",
                      currentValue: recommendation.reasoning.target_audiences.join(", "),
                      placeholder: "Add missing segments, narrow the audience, or ask why these audiences were selected.",
                    })
                  }
                />
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {recommendation.reasoning.target_audiences.map((audience) => (
                <Badge key={audience} label={audience} status="muted" className="bg-bg-surface-alt text-text-secondary" />
              ))}
            </div>
          </Card>

          <Card className="space-y-3 border-white/5">
            <div className="flex items-center justify-between gap-3">
              <SectionEyebrow>Targeting by channel</SectionEyebrow>
              <p className="text-xs text-text-muted">{recommendation.channel_targeting.length} plans</p>
            </div>
            <div className="space-y-3">
              {recommendation.channel_targeting.map((plan) => (
                <TargetingPlanCard
                  key={plan.channel}
                  plan={plan}
                  onOpenTune={openTuningTarget}
                  tuningNotes={tuningNotes}
                />
              ))}
            </div>
          </Card>
        </div>
      )}

      {step === 2 && (
        <div className="space-y-5">
          {recommendation?.campaign_setup?.length ? (
            <Card className="space-y-3 border-border-subtle bg-bg-surface-alt/70">
              <p className="text-sm font-medium text-text-primary">What we will set up automatically</p>
              <p className="text-sm leading-7 text-text-secondary">
                After you connect the channels, Growth Autopilot will prefill the campaign objective, targeting, budget defaults, and launch settings for you. You only need to confirm the essentials below.
              </p>
              <div className="grid gap-3 md:grid-cols-3">
                {recommendation.campaign_setup.map((item) => (
                  <div key={item.channel} className="rounded-lg border border-border-subtle bg-bg-surface p-4">
                    <p className="text-sm font-semibold text-text-primary">
                      {formatChannelName(item.channel as ChannelType)}
                    </p>
                    <p className="mt-1 text-xs leading-6 text-text-secondary">{item.explanation}</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Badge label={item.objective} status="muted" />
                      {item.pending_creative_inputs.length > 0 ? (
                        <Badge label="creative comes next" status="info" />
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          ) : null}

          <ChannelSetupCard
            title="Meta Ads"
            badge="Default"
            enabled={enabledChannels.meta_ads}
            onToggle={() =>
              setEnabledChannels((current) => ({
                ...current,
                meta_ads: !current.meta_ads,
              }))
            }
            oauth={oauthCatalog.meta_ads}
            guideChannel="meta_ads"
            onOpenGuide={setActiveGuideChannel}
          >
            <Input
              id="meta_account_name"
              label="Ad account name"
              value={metaForm.account_name}
              onChange={(e) => setMetaForm((current) => ({ ...current, account_name: e.target.value }))}
              placeholder="Your Meta ads account"
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                id="meta_ad_account_id"
                label="Meta ad account ID"
                value={metaForm.ad_account_id}
                onChange={(e) => setMetaForm((current) => ({ ...current, ad_account_id: e.target.value }))}
                placeholder="act_1234567890"
              />
              <Input
                id="meta_page_id"
                label="Facebook Page ID"
                value={metaForm.page_id}
                onChange={(e) => setMetaForm((current) => ({ ...current, page_id: e.target.value }))}
                placeholder="1234567890"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                id="meta_pixel_id"
                label="Meta Pixel ID"
                value={metaForm.pixel_id}
                onChange={(e) => setMetaForm((current) => ({ ...current, pixel_id: e.target.value }))}
                placeholder="Recommended for stronger optimization"
              />
              <Input
                id="meta_instagram_actor_id"
                label="Instagram actor ID"
                value={metaForm.instagram_actor_id}
                onChange={(e) => setMetaForm((current) => ({ ...current, instagram_actor_id: e.target.value }))}
                placeholder="Optional for Instagram-first delivery"
              />
            </div>
            <Checklist
              items={[
                {
                  label: "Meta account connected",
                  checked: Boolean(metaForm.ad_account_id && metaForm.page_id),
                  disabled: true,
                },
                {
                  label: "Website tracking ready",
                  checked: Boolean(metaForm.pixel_id),
                  disabled: true,
                },
              ]}
            />
            <p className="text-xs leading-6 text-text-muted">
              For live Meta API launch we save your OAuth connection plus the ad account ID and Facebook Page ID here. Pixel ID is strongly recommended for better conversion optimization.
            </p>
          </ChannelSetupCard>

          <OptionalToggleCard
            title="Google Ads"
            enabled={enabledChannels.google_ads}
            onToggle={() =>
              setEnabledChannels((current) => ({
                ...current,
                google_ads: !current.google_ads,
                youtube_ads: !current.google_ads,
              }))
            }
            oauth={oauthCatalog.google_ads}
            guideChannel="google_ads"
            onOpenGuide={setActiveGuideChannel}
          >
            <Input
              id="google_account_name"
              label="Account name"
              value={googleForm.account_name}
              onChange={(e) => setGoogleForm((current) => ({ ...current, account_name: e.target.value }))}
              placeholder="Startup Google Ads account"
            />
            <Input
              id="google_customer_id"
              label="Google Ads account ID"
              value={googleForm.customer_id}
              onChange={(e) => setGoogleForm((current) => ({ ...current, customer_id: e.target.value }))}
              placeholder="123-456-7890"
            />
            <Checklist
              items={[
                {
                  label: "Billing is set up in Google Ads",
                  checked: googleForm.billing_configured,
                  onChange: () =>
                    setGoogleForm((current) => ({
                      ...current,
                      billing_configured: !current.billing_configured,
                    })),
                },
                {
                  label: "Conversion tracking is ready",
                  checked: googleForm.conversion_actions_present,
                  onChange: () =>
                    setGoogleForm((current) => ({
                      ...current,
                      conversion_actions_present: !current.conversion_actions_present,
                    })),
                },
              ]}
            />
            <p className="text-xs leading-6 text-text-muted">
              We will handle bidding, targeting, and campaign structure automatically after this step.
            </p>
          </OptionalToggleCard>

          <OptionalToggleCard
            title="YouTube Channel"
            enabled={enabledChannels.youtube_channel}
            onToggle={() =>
              setEnabledChannels((current) => ({
                ...current,
                youtube_channel: !current.youtube_channel,
              }))
            }
            oauth={oauthCatalog.youtube_channel}
            guideChannel="youtube_channel"
            onOpenGuide={setActiveGuideChannel}
          >
            <Input
              id="youtube_account_name"
              label="Channel name"
              value={youtubeForm.account_name}
              onChange={(e) => setYoutubeForm((current) => ({ ...current, account_name: e.target.value }))}
              placeholder="Startup YouTube channel"
            />
            <Input
              id="youtube_channel_id"
              label="YouTube channel ID"
              value={youtubeForm.channel_id}
              onChange={(e) => setYoutubeForm((current) => ({ ...current, channel_id: e.target.value }))}
              placeholder="UC..."
            />
            <Checklist
              items={[
                {
                  label: "Owned by the startup",
                  checked: youtubeForm.startup_owned,
                  onChange: () =>
                    setYoutubeForm((current) => ({
                      ...current,
                      startup_owned: !current.startup_owned,
                    })),
                },
                {
                  label: "Channel branding is ready",
                  checked: youtubeForm.branding_ready,
                  onChange: () =>
                    setYoutubeForm((current) => ({
                      ...current,
                      branding_ready: !current.branding_ready,
                    })),
                },
              ]}
            />
            <p className="text-xs leading-6 text-text-muted">
              We request the right access automatically. You only need the official startup channel and a brand-ready profile.
            </p>
          </OptionalToggleCard>
        </div>
      )}

      {step === 3 && recommendation && (
        <div className="space-y-5">
          <Card className="space-y-3 border-border-subtle bg-bg-surface-alt/70">
            <p className="text-sm font-medium text-text-primary">Create creatives per selected channel</p>
            <p className="text-sm leading-7 text-text-secondary">
              Use the upload tab if you already have assets, or generate new channel-native creative directions with the LLM tab.
            </p>
          </Card>

          <div className="flex gap-2">
            {[
              { id: "upload_existing", label: "Upload existing" },
              { id: "generate_new", label: "Generate new" },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setCreativeTab(tab.id as CreativeTab)}
                className={`rounded-full border px-4 py-2 text-sm transition-all ${
                  creativeTab === tab.id
                    ? "border-brand-primary bg-brand-primary/10 text-text-primary"
                    : "border-border-subtle bg-bg-surface text-text-secondary"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {creativeTab === "upload_existing" ? (
            <div className="space-y-4">
              {recommendation.creative_plan.map((plan) => (
                <UploadCreativeCard
                  key={plan.channel}
                  plan={plan}
                  files={uploadedCreativeFiles[plan.channel] ?? []}
                  notes={uploadedCreativeNotes[plan.channel] ?? ""}
                  onFilesChange={(files) =>
                    setUploadedCreativeFiles((current) => ({
                      ...current,
                      [plan.channel]: files,
                    }))
                  }
                  onNotesChange={(notes) =>
                    setUploadedCreativeNotes((current) => ({
                      ...current,
                      [plan.channel]: notes,
                    }))
                  }
                  onOpenGuide={() => setCreativeGuidePlan(plan)}
                />
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              <Card className="space-y-4 border-border-subtle bg-bg-surface">
                <div className="space-y-2">
                  <p className="text-sm font-medium text-text-primary">Generate new creatives with AI</p>
                  <p className="text-sm leading-7 text-text-secondary">
                    Add any extra direction for the creative engine. For visual-first channels, the generator will also say when an image or video model is the right next tool.
                  </p>
                </div>
                <textarea
                  value={creativePrompt}
                  onChange={(event) => setCreativePrompt(event.target.value)}
                  placeholder="Example: lean harder into founder-led UGC for Meta, make Google Search more direct-response, and create a demo-led YouTube hook."
                  className="min-h-[120px] w-full rounded-lg border border-border-subtle bg-bg-alt px-4 py-3 text-sm text-text-primary outline-none transition-all placeholder:text-text-muted focus:border-brand-primary"
                />
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs text-text-muted">
                    {creativeGenerationMode
                      ? `Last run: ${creativeGenerationMode}${creativeGenerationModel ? ` using ${creativeGenerationModel}` : ""}`
                      : "No AI generation run yet."}
                  </p>
                  <button
                    type="button"
                    onClick={() => void generateCreativePlan()}
                    disabled={creativeGenerating}
                    className="rounded-full bg-gradient-to-r from-brand-primary to-brand-end px-4 py-2 text-sm font-medium text-white transition-all hover:shadow-soft disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {creativeGenerating ? "Generating..." : "Generate new creatives"}
                  </button>
                </div>
              </Card>

              <div className="space-y-4">
                {(generatedCreativePlan ?? recommendation.creative_plan).map((plan) => (
                  <CreativePlanCard key={plan.channel} plan={plan} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {step === 4 && (
        <div className="space-y-5">
          <Card className="space-y-3">
            <p className="text-sm font-medium text-text-primary">Growth goal</p>
            <Input
              id="growth_goal"
              label="Goal for the first 30 days"
              value={growthGoal}
              onChange={(e) => setGrowthGoal(e.target.value)}
              placeholder="Acquire the first 500 qualified users from Meta."
            />
            <div>
              <label className="mb-1.5 block text-sm font-medium text-text-secondary">
                Monthly budget (EUR)
              </label>
              <input
                type="range"
                min={500}
                max={10000}
                step={100}
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
                className="w-full accent-brand-primary"
              />
              <p className="mt-2 text-sm text-text-primary">EUR {budget.toLocaleString()}</p>
            </div>
          </Card>

          <Card className="space-y-3">
            <p className="text-sm font-medium text-text-primary">Reasoning summary</p>
            {recommendation ? (
              <>
            <p className="text-sm text-text-secondary">{recommendation.summary}</p>
                <div className="flex flex-wrap gap-2">
                  {recommendation.channels.map((channel) => (
                    <Badge key={channel.channel} label={formatChannelName(channel.channel as ChannelType)} status="muted" />
                  ))}
                </div>
              </>
            ) : (
              <p className="text-sm text-text-secondary">No product reasoning loaded yet.</p>
            )}
          </Card>

          <Card className="space-y-3">
            <p className="text-sm font-medium text-text-primary">Channel readiness</p>
            {readiness?.readiness_matrix.length ? (
              readiness.readiness_matrix.map((row) => (
                <div key={row.channel} className="rounded-lg border border-border-subtle bg-bg-alt p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-semibold text-text-primary">{formatChannelName(row.channel)}</p>
                    <Badge label={row.status} status={row.channel === "meta_ads" ? "success" : "muted"} />
                  </div>
                  <p className="mt-2 text-sm text-text-secondary">{row.setup_health}</p>
                  {row.blocking_issues[0] && (
                    <p className="mt-2 text-xs text-warning">{row.blocking_issues[0]}</p>
                  )}
                </div>
              ))
            ) : (
              <p className="text-sm text-text-secondary">Checking readiness…</p>
            )}
          </Card>

          <Card className="space-y-3">
            <p className="text-sm font-medium text-text-primary">Launch-ready playbooks</p>
            {readiness?.eligible_playbooks.length ? (
              readiness.eligible_playbooks.map((playbook) => (
                <button
                  key={playbook.id}
                  type="button"
                  onClick={() => setSelectedPlaybookId(playbook.id)}
                  className={`w-full rounded-lg border p-4 text-left transition-all ${
                    selectedPlaybookId === playbook.id
                      ? "border-brand-primary bg-brand-primary/10"
                      : "border-border-subtle bg-bg-surface hover:border-border-strong"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-semibold text-text-primary">{playbook.name}</p>
                    {selectedPlaybookId === playbook.id && <Badge label="selected" status="success" />}
                  </div>
                    <p className="mt-1 text-xs text-text-secondary">{playbook.description}</p>
                  {playbook.warnings[0] && (
                    <p className="mt-2 text-xs text-warning">{playbook.warnings[0]}</p>
                  )}
                </button>
              ))
            ) : (
              <p className="text-sm text-text-secondary">
                No launch-ready playbook yet. Clear the blocking channel setup items first.
              </p>
            )}
          </Card>

          {billingCheck && (
            <Card className="space-y-2 border-info/30">
              <p className="text-sm font-medium text-text-primary">Billing guardrails</p>
              <div className="grid gap-2 sm:grid-cols-2">
                <p className="text-sm text-text-secondary">
                  Credits: {billingCheck.platformCredits.credit_balance.toFixed(0)} {billingCheck.platformCredits.currency}
                </p>
                <p className="text-sm text-text-secondary">
                  Meta: {billingCheck.metaBilling.readiness_status}
                </p>
                <p className="text-sm text-text-secondary">
                  Google: {billingCheck.googleBilling.readiness_status}
                </p>
                <p className="text-sm text-text-secondary">
                  Spend: M {billingCheck.spendPlan?.planned_meta_spend ?? 0} / G {billingCheck.spendPlan?.planned_google_spend ?? 0}
                </p>
              </div>
              {billingCheck.blocking_issues[0] && (
                <p className="text-xs text-warning">{billingCheck.blocking_issues[0]}</p>
              )}
            </Card>
          )}
        </div>
      )}
      </WizardLayout>
      <CreativeGuideModal plan={creativeGuidePlan} onClose={() => setCreativeGuidePlan(null)} />
      <SetupGuideModal channel={activeGuideChannel} onClose={() => setActiveGuideChannel(null)} />
      <TuningSidebar
        target={activeTuningTarget}
        thread={activeTuningTarget ? tuningThreads[activeTuningTarget.id] ?? [] : []}
        pending={tuningPending}
        onClose={() => setActiveTuningTarget(null)}
        onSave={sendTuningPrompt}
      />
    </>
  );
}

function getTitle(step: number) {
  if (step === 0) return "Set up your product";
  if (step === 1) return "Review product reasoning";
  if (step === 2) return "Connect channels";
  if (step === 3) return "Create creatives";
  return "Review and launch";
}

function getSubtitle(step: number) {
  if (step === 0) {
    return "Basic inputs only.";
  }
  if (step === 1) {
    return "Quick recommendation before setup.";
  }
  if (step === 2) {
    return "Connect channels and confirm the minimum setup needed to launch.";
  }
  if (step === 3) {
    return "Build channel-native creatives from the recommended briefs.";
  }
  return "Final checks, then launch.";
}

function formatChannelName(channel: ChannelType) {
  if (channel === "meta_ads") return "Meta Ads";
  if (channel === "google_ads") return "Google Ads";
  if (channel === "youtube_ads") return "YouTube Ads";
  return "YouTube Channel";
}

function UploadCreativeCard({
  plan,
  files,
  notes,
  onFilesChange,
  onNotesChange,
  onOpenGuide,
}: {
  plan: ChannelCreativePlanResponse;
  files: File[];
  notes: string;
  onFilesChange: (files: File[]) => void;
  onNotesChange: (notes: string) => void;
  onOpenGuide: () => void;
}) {
  const accept = plan.channel === "youtube_ads" ? "video/*" : "image/*,video/*";
  return (
    <Card className="space-y-4 border-border-subtle bg-bg-surface">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-text-primary">{formatChannelName(plan.channel as ChannelType)}</p>
          <p className="mt-1 text-sm text-text-secondary">{plan.explanation}</p>
        </div>
        <button
          type="button"
          onClick={onOpenGuide}
          className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
        >
          Open guide
        </button>
      </div>
      <div className="rounded-lg border border-dashed border-border-subtle bg-bg-alt p-4">
        <label className="block text-sm font-medium text-text-primary">Upload existing creatives</label>
        <p className="mt-1 text-xs text-text-muted">
          {plan.channel === "youtube_ads"
            ? "Upload finished video assets or rough cuts for YouTube."
            : "Upload images, short videos, or existing ad assets for this channel."}
        </p>
        <input
          type="file"
          multiple
          accept={accept}
          onChange={(event) => onFilesChange(Array.from(event.target.files ?? []))}
          className="mt-3 block w-full text-sm text-text-secondary"
        />
        {files.length > 0 ? (
          <div className="mt-3 space-y-2">
            {files.map((file) => (
              <div key={`${file.name}-${file.size}`} className="rounded-md border border-border-subtle bg-bg-surface px-3 py-2 text-xs text-text-secondary">
                {file.name}
              </div>
            ))}
          </div>
        ) : null}
      </div>
      <div className="space-y-2">
        <label className="text-sm font-medium text-text-primary">Notes for this upload</label>
        <textarea
          value={notes}
          onChange={(event) => onNotesChange(event.target.value)}
          placeholder="Example: top-performing UGC from last month, testimonial cut, or static image from the app store launch."
          className="min-h-[96px] w-full rounded-lg border border-border-subtle bg-bg-alt px-4 py-3 text-sm text-text-primary outline-none transition-all placeholder:text-text-muted focus:border-brand-primary"
        />
      </div>
    </Card>
  );
}

function CreativeGuideModal({
  plan,
  onClose,
}: {
  plan: ChannelCreativePlanResponse | null;
  onClose: () => void;
}) {
  if (!plan) {
    return null;
  }
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 py-6" onClick={onClose}>
      <div
        className="max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-2xl border border-border-subtle bg-bg-surface p-5 shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <p className="text-lg font-semibold text-text-primary">{formatChannelName(plan.channel as ChannelType)} creative guide</p>
            <p className="mt-1 text-sm text-text-secondary">{plan.explanation}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
          >
            Close
          </button>
        </div>
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <MiniList title="Creative principles" items={plan.creative_principles} tone="muted" />
            <MiniList title="Next actions" items={plan.next_actions} tone="info" />
          </div>
          {plan.asset_generation_recommendation !== "text_only" ? (
            <Card className="space-y-2 border-info/20 bg-info/5">
              <p className="text-sm font-medium text-text-primary">Recommended generation mode</p>
              <p className="text-sm text-text-secondary">
                {plan.asset_generation_recommendation === "needs_video_model"
                  ? "This channel needs real video asset production, not just text output."
                  : "This channel benefits from generated or edited image assets, not just text output."}
              </p>
              <p className="text-xs text-text-muted">
                {plan.recommended_model ? `Recommended model: ${plan.recommended_model}. ` : ""}
                {plan.asset_brief ?? ""}
              </p>
            </Card>
          ) : null}
          {plan.variants.map((variant) => (
            <CreativeVariantCard key={variant.variant_id} variant={variant} />
          ))}
        </div>
      </div>
    </div>
  );
}

function CreativePlanCard({ plan }: { plan: ChannelCreativePlanResponse }) {
  return (
    <Card className="space-y-4 border-border-subtle bg-bg-surface">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-text-primary">{formatChannelName(plan.channel as ChannelType)}</p>
          <p className="mt-1 text-sm text-text-secondary">{plan.explanation}</p>
        </div>
        <Badge label={plan.objective} status="info" />
      </div>
      {plan.asset_generation_recommendation !== "text_only" ? (
        <div className="rounded-lg border border-info/20 bg-info/5 px-4 py-3">
          <p className="text-sm font-medium text-text-primary">
            {plan.asset_generation_recommendation === "needs_video_model" ? "Video generation recommended" : "Image generation recommended"}
          </p>
          <p className="mt-1 text-xs leading-6 text-text-secondary">
            {plan.recommended_model ? `Use ${plan.recommended_model}. ` : ""}
            {plan.asset_brief ?? "This concept needs a visual generation step beyond text planning."}
          </p>
        </div>
      ) : null}
      <div className="grid gap-4 lg:grid-cols-2">
        <MiniList title="Creative principles" items={plan.creative_principles} tone="muted" />
        <MiniList title="Next actions" items={plan.next_actions} tone="info" />
      </div>
      <div className="space-y-4">
        {plan.variants.map((variant) => (
          <CreativeVariantCard key={variant.variant_id} variant={variant} />
        ))}
      </div>
    </Card>
  );
}

function CreativeVariantCard({ variant }: { variant: ChannelCreativeVariantResponse }) {
  const copyEntries = Object.entries(variant.copy_blocks ?? {});
  return (
    <div className="rounded-lg border border-border-subtle bg-bg-alt p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge label={variant.format} status="muted" />
        <Badge label={variant.archetype} status="muted" />
        <Badge label={variant.stage} status="muted" />
        <Badge label={variant.hook_type} status="muted" />
        {variant.remix_of ? <Badge label={`remix of ${variant.remix_of}`} status="info" /> : null}
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div className="space-y-3">
          <InfoRow label="Hook line" value={variant.hook_line} />
          <InfoRow label="Hook visual" value={variant.hook_visual ?? "Not specified"} />
          <InfoRow label="Main idea" value={variant.main_idea} />
          <InfoRow label="Why this should work" value={variant.why_this_should_work} />
        </div>
        <div className="space-y-3">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Copy blocks</p>
          <div className="space-y-2">
            {copyEntries.map(([key, value]) => (
              <div key={key} className="rounded-md border border-border-subtle bg-bg-surface px-3 py-2">
                <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-text-muted">{key}</p>
                <p className="mt-1 whitespace-pre-wrap text-xs leading-6 text-text-secondary">
                  {typeof value === "string" ? value : JSON.stringify(value, null, 2)}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
      {variant.production_notes.length > 0 ? (
        <div className="mt-4">
          <MiniList title="Production notes" items={variant.production_notes} tone="warning" />
        </div>
      ) : null}
    </div>
  );
}

function MiniList({
  title,
  items,
  tone,
}: {
  title: string;
  items: string[];
  tone: "warning" | "info" | "muted";
}) {
  const toneClass =
    tone === "warning"
      ? "border-warning/20 bg-warning/10 text-warning"
      : tone === "info"
        ? "border-info/20 bg-info/10 text-info"
        : "border-border-subtle bg-bg-alt text-text-secondary";

  return (
    <div className="space-y-3 rounded-lg border border-border-subtle bg-bg-surface p-4">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">{title}</p>
      {items.length > 0 ? (
        <div className="space-y-2">
          {items.map((item) => (
            <div key={item} className={`rounded-md border px-3 py-2 text-xs leading-6 ${toneClass}`}>
              {item}
            </div>
          ))}
        </div>
      ) : (
        <p className="text-xs text-text-muted">None.</p>
      )}
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-border-subtle bg-bg-surface px-3 py-2">
      <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-text-muted">{label}</p>
      <p className="mt-1 text-xs leading-6 text-text-secondary">{value}</p>
    </div>
  );
}

function buildRetrievedReasoningText(reasoning: PlaybookRecommendationResponse["reasoning"]) {
  const hero = reasoning.landing_evidence?.hero?.trim();
  const summary = reasoning.landing_evidence?.summary?.trim();
  const title = reasoning.landing_evidence?.title?.trim();

  if (hero && summary && hero !== summary) {
    return `${hero} ${summary}`;
  }
  if (hero) return hero;
  if (summary) return summary;
  if (title) return title;
  return reasoning.landing_page_assessment;
}

function buildTuningWelcome(target: TuningTarget) {
  return `You are editing ${target.scope.toLowerCase()}. Ask why this input was chosen, or describe the adjustment you want and I will log it as a tuning direction for the reasoning flow.`;
}

function getTuningTargetCurrentValue(recommendation: PlaybookRecommendationResponse, targetId: string) {
  if (targetId === "product") {
    return [buildRetrievedReasoningText(recommendation.reasoning), recommendation.reasoning.usp]
      .filter(Boolean)
      .join("\n\n");
  }
  if (targetId === "recommended_channels") {
    return recommendation.reasoning.recommended_channels
      .map((item) => `${formatChannelName(item.channel as ChannelType)}: ${item.reason}`)
      .join("\n\n");
  }
  if (targetId === "audience_focus") {
    return recommendation.reasoning.target_audiences.join(", ");
  }

  const matchingPlan = recommendation.channel_targeting.find((plan) => {
    if (targetId.endsWith("_audience")) return targetId === `${plan.channel}_audience`;
    if (targetId.endsWith("_geo")) return targetId === `${plan.channel}_geo`;
    if (targetId.endsWith("_signal")) return targetId === `${plan.channel}_signal`;
    return false;
  });

  if (!matchingPlan) {
    return "";
  }
  if (targetId.endsWith("_audience")) {
    return matchingPlan.audiences.join(", ");
  }
  if (targetId.endsWith("_geo")) {
    return `${matchingPlan.geo.join(", ")} · ${matchingPlan.language}`;
  }
  return matchingPlan.keyword_themes.slice(0, 3).join(", ") || matchingPlan.creative_angles.join(", ");
}

function isChannelStepValid(
  enabledChannels: Record<ChannelType, boolean>,
  metaForm: {
    ad_account_id: string;
    page_id: string;
  },
  googleForm: {
    customer_id: string;
    billing_configured: boolean;
  },
  youtubeForm: {
    channel_id: string;
  },
) {
  if (!enabledChannels.meta_ads && !enabledChannels.google_ads && !enabledChannels.youtube_channel) {
    return false;
  }
  if (enabledChannels.meta_ads && (!metaForm.ad_account_id || !metaForm.page_id)) {
    return false;
  }
  if (enabledChannels.google_ads && (!googleForm.customer_id || !googleForm.billing_configured)) {
    return false;
  }
  if (enabledChannels.youtube_channel && !youtubeForm.channel_id) {
    return false;
  }
  return true;
}

function normalizeUrlInput(value: string) {
  const candidate = value.trim();
  if (!candidate) return candidate;
  if (candidate.startsWith("http://") || candidate.startsWith("https://")) {
    return candidate;
  }
  if (candidate.startsWith("//")) {
    return `https:${candidate}`;
  }
  if (candidate.includes(".") && !candidate.includes(" ")) {
    return `https://${candidate}`;
  }
  return candidate;
}

function hydrateChannelForms(
  connections: Array<{
    channel_type: ChannelType;
    account_name: string | null;
    scopes_granted: string[];
    startup_owned: boolean;
    details: Record<string, unknown>;
  }>,
  setters: {
    setMetaForm: Dispatch<SetStateAction<typeof DEFAULT_META_FORM>>;
    setGoogleForm: Dispatch<SetStateAction<typeof DEFAULT_GOOGLE_FORM>>;
    setYoutubeForm: Dispatch<SetStateAction<typeof DEFAULT_YOUTUBE_FORM>>;
    setEnabledChannels: Dispatch<SetStateAction<Record<ChannelType, boolean>>>;
  },
) {
  const meta = connections.find((connection) => connection.channel_type === "meta_ads");
  const google = connections.find((connection) => connection.channel_type === "google_ads");
  const youtube = connections.find((connection) => connection.channel_type === "youtube_channel");

  if (meta) {
    setters.setMetaForm({
      account_name: meta.account_name ?? "",
      ad_account_id: asString(meta.details.ad_account_id),
      page_id: asString(meta.details.page_id),
      pixel_id: asString(meta.details.pixel_id),
      instagram_actor_id: asString(meta.details.instagram_actor_id),
    });
  }

  if (google) {
    setters.setGoogleForm({
      account_name: google.account_name ?? "",
      customer_id: asString(google.details.customer_id),
      login_customer_id: asString(google.details.login_customer_id),
      billing_configured: asBoolean(google.details.billing_configured),
      conversion_actions_present: asBoolean(google.details.conversion_actions_present),
      developer_token_present:
        google.details.developer_token_present === undefined
          ? true
          : asBoolean(google.details.developer_token_present),
      billing_mode: asString(google.details.billing_mode) || "direct",
      available_funds_estimate: asNumberString(google.details.available_funds_estimate),
      currency: asString(google.details.currency) || "EUR",
    });
  }

  if (youtube) {
    setters.setYoutubeForm({
      account_name: youtube.account_name ?? "",
      channel_id: asString(youtube.details.channel_id),
      startup_owned: youtube.startup_owned,
      branding_ready: asBoolean(youtube.details.branding_ready),
      requested_scopes: youtube.scopes_granted.length ? youtube.scopes_granted : DEFAULT_YOUTUBE_SCOPES,
    });
  }

  setters.setEnabledChannels((current) => ({
    ...current,
    meta_ads: current.meta_ads || Boolean(meta),
    google_ads: current.google_ads || Boolean(google),
    youtube_ads: current.youtube_ads || Boolean(google),
    youtube_channel: current.youtube_channel || Boolean(youtube),
  }));
}

function buildMetaChannelPayload(metaForm: typeof DEFAULT_META_FORM) {
  return {
    account_name: metaForm.account_name || null,
    ad_account_id: metaForm.ad_account_id || null,
    page_id: metaForm.page_id || null,
    pixel_id: metaForm.pixel_id || null,
    instagram_actor_id: metaForm.instagram_actor_id || null,
  };
}

function buildGoogleChannelPayload(googleForm: typeof DEFAULT_GOOGLE_FORM) {
  return {
    account_name: googleForm.account_name || null,
    customer_id: googleForm.customer_id || null,
    login_customer_id: googleForm.login_customer_id || null,
    billing_configured: googleForm.billing_configured,
    conversion_actions_present: googleForm.conversion_actions_present,
    developer_token_present: googleForm.developer_token_present,
    billing_mode: googleForm.billing_mode,
    available_funds_estimate: googleForm.available_funds_estimate
      ? Number(googleForm.available_funds_estimate)
      : null,
    currency: googleForm.currency || null,
  };
}

function buildYouTubeChannelPayload(youtubeForm: typeof DEFAULT_YOUTUBE_FORM) {
  return {
    account_name: youtubeForm.account_name || null,
    channel_id: youtubeForm.channel_id || null,
    startup_owned: youtubeForm.startup_owned,
    branding_ready: youtubeForm.branding_ready,
    requested_scopes: youtubeForm.requested_scopes,
  };
}

function asString(value: unknown) {
  return typeof value === "string" ? value : "";
}

function asBoolean(value: unknown) {
  return value === true;
}

function asNumberString(value: unknown) {
  return typeof value === "number" ? String(value) : "";
}

function hasTypedValue(value: string) {
  return value.trim().length > 0;
}

function shouldSaveGoogleChannel(
  enabled: boolean,
  googleForm: {
    account_name: string;
    customer_id: string;
    login_customer_id: string;
    billing_configured: boolean;
    conversion_actions_present: boolean;
    available_funds_estimate: string;
  },
) {
  return (
    enabled ||
    hasTypedValue(googleForm.account_name) ||
    hasTypedValue(googleForm.customer_id) ||
    hasTypedValue(googleForm.login_customer_id) ||
    hasTypedValue(googleForm.available_funds_estimate) ||
    googleForm.billing_configured ||
    googleForm.conversion_actions_present
  );
}

function shouldSaveMetaChannel(
  _enabled: boolean,
  metaForm: {
    account_name: string;
    ad_account_id: string;
    page_id: string;
    pixel_id: string;
    instagram_actor_id: string;
  },
) {
  return (
    hasTypedValue(metaForm.account_name) ||
    hasTypedValue(metaForm.ad_account_id) ||
    hasTypedValue(metaForm.page_id) ||
    hasTypedValue(metaForm.pixel_id) ||
    hasTypedValue(metaForm.instagram_actor_id)
  );
}

function shouldSaveYouTubeChannel(
  enabled: boolean,
  youtubeForm: {
    account_name: string;
    channel_id: string;
    branding_ready: boolean;
  },
) {
  return (
    enabled ||
    hasTypedValue(youtubeForm.account_name) ||
    hasTypedValue(youtubeForm.channel_id) ||
    youtubeForm.branding_ready
  );
}

function SectionEyebrow({ children }: { children: ReactNode }) {
  return (
    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-text-muted">
      {children}
    </p>
  );
}

function TuneButton({
  onClick,
  count = 0,
}: {
  onClick: () => void;
  count?: number;
}) {
  return (
    <div className="flex items-center gap-1">
      {count > 0 && (
        <span className="inline-flex min-w-5 items-center justify-center rounded-full bg-brand-primary/15 px-1.5 py-0.5 text-[10px] font-medium text-text-primary">
          {count}
        </span>
      )}
      <button
        type="button"
        onClick={onClick}
        aria-label="Edit tuning"
        className="rounded-full border border-border-subtle bg-bg-alt p-2 text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
      >
        <Pencil size={14} />
      </button>
    </div>
  );
}

function TargetingPlanCard({
  plan,
  onOpenTune,
  tuningNotes,
}: {
  plan: ChannelTargetingPlan;
  onOpenTune: (target: TuningTarget) => void;
  tuningNotes: Record<string, string[]>;
}) {
  return (
    <div className="rounded-lg border border-border-subtle bg-bg-alt p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold text-text-primary">{formatChannelName(plan.channel as ChannelType)}</p>
        <Badge label={plan.objective} status="success" />
      </div>
      <div className="mt-3 grid gap-3 sm:grid-cols-3">
        <div>
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Audience</p>
            <TuneButton
              count={tuningNotes[`${plan.channel}_audience`]?.length ?? 0}
              onClick={() =>
                onOpenTune({
                  id: `${plan.channel}_audience`,
                  title: `Tune ${formatChannelName(plan.channel as ChannelType)} audience`,
                  scope: `${formatChannelName(plan.channel as ChannelType)} audience`,
                  currentValue: plan.audiences.join(", "),
                  placeholder: "Adjust who this channel should target, add exclusions, or ask why this audience was chosen.",
                })
              }
            />
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {plan.audiences.slice(0, 3).map((audience) => (
              <Badge key={audience} label={audience} status="muted" />
            ))}
          </div>
        </div>
        <div>
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Geo</p>
            <TuneButton
              count={tuningNotes[`${plan.channel}_geo`]?.length ?? 0}
              onClick={() =>
                onOpenTune({
                  id: `${plan.channel}_geo`,
                  title: `Tune ${formatChannelName(plan.channel as ChannelType)} geography`,
                  scope: `${formatChannelName(plan.channel as ChannelType)} geo`,
                  currentValue: `${plan.geo.join(", ")} · ${plan.language}`,
                  placeholder: "Change countries, language, regional priority, or ask why this geo setup was chosen.",
                })
              }
            />
          </div>
          <p className="mt-2 text-sm text-text-secondary">
            {plan.geo.join(", ")} · {plan.language}
          </p>
        </div>
        <div>
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Signal</p>
            <TuneButton
              count={tuningNotes[`${plan.channel}_signal`]?.length ?? 0}
              onClick={() =>
                onOpenTune({
                  id: `${plan.channel}_signal`,
                  title: `Tune ${formatChannelName(plan.channel as ChannelType)} signal`,
                  scope: `${formatChannelName(plan.channel as ChannelType)} signal`,
                  currentValue: plan.keyword_themes.slice(0, 3).join(", ") || plan.creative_angles.join(", "),
                  placeholder: "Refine keyword themes, creative angles, or ask why this signal mix was selected.",
                })
              }
            />
          </div>
          <p className="mt-2 text-sm text-text-secondary">{plan.keyword_themes.slice(0, 3).join(", ") || plan.creative_angles[0]}</p>
        </div>
      </div>
    </div>
  );
}

function TuningSidebar({
  target,
  thread,
  pending,
  onClose,
  onSave,
}: {
  target: TuningTarget | null;
  thread: TuningChatMessage[];
  pending: boolean;
  onClose: () => void;
  onSave: (targetId: string, note: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState("");

  useEffect(() => {
    setDraft("");
  }, [target?.id]);

  if (!target) {
    return null;
  }

  return (
    <>
      <button type="button" className="fixed inset-0 z-40 bg-black/60" onClick={onClose} aria-label="Close assistant" />
      <aside className="fixed inset-y-0 right-0 z-50 flex w-full max-w-[460px] flex-col border-l border-border-subtle bg-bg-surface shadow-2xl">
        <div className="border-b border-border-subtle px-5 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-text-muted">Reasoning copilot</p>
              <p className="text-lg font-semibold text-text-primary">{target.title}</p>
              <p className="text-sm text-text-secondary">
                Ask why this was chosen or describe the adjustment you want for {target.scope.toLowerCase()}.
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
            >
              Close
            </button>
          </div>
        </div>

        <div className="border-b border-border-subtle px-5 py-4">
          <div className="rounded-lg border border-border-subtle bg-bg-alt p-4">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-text-muted">Current input</p>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-7 text-text-secondary">{target.currentValue}</p>
          </div>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto px-5 py-4">
          {thread.map((message, index) => (
            <div
              key={`${target.id}-${index}`}
              className={`max-w-[92%] rounded-2xl px-4 py-3 ${
                message.role === "assistant"
                  ? "border border-border-subtle bg-bg-alt text-text-secondary"
                  : "ml-auto bg-brand-primary/12 text-text-primary"
              }`}
            >
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-text-muted">
                {message.role === "assistant" ? "Copilot" : "You"}
              </p>
              <p className="whitespace-pre-wrap text-sm leading-7">{message.content}</p>
            </div>
          ))}
        </div>

        <div className="border-t border-border-subtle px-5 py-4">
          <div className="space-y-2">
            <label className="text-sm font-medium text-text-primary">Message</label>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder={target.placeholder}
              disabled={pending}
              className="min-h-[140px] w-full rounded-lg border border-border-subtle bg-bg-alt px-4 py-3 text-sm text-text-primary outline-none transition-all placeholder:text-text-muted focus:border-brand-primary"
            />
            <p className="text-xs text-text-muted">
              Example: “Why did you choose this audience?” or “Shift this toward DACH founders and remove students.”
            </p>
          </div>

          <div className="mt-3 flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              disabled={pending}
              className="rounded-full border border-border-subtle px-4 py-2 text-sm text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
            >
              Close
            </button>
            <button
              type="button"
              disabled={pending || !draft.trim()}
              onClick={async () => {
                await onSave(target.id, draft);
                setDraft("");
              }}
              className="rounded-full bg-gradient-to-r from-brand-primary to-brand-end px-4 py-2 text-sm font-medium text-white transition-all hover:shadow-soft disabled:cursor-not-allowed disabled:opacity-60"
            >
              {pending ? "Sending..." : "Send"}
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}

function Checklist({
  items,
}: {
  items: Array<{ label: string; checked: boolean; onChange?: () => void; disabled?: boolean }>;
}) {
  return (
    <div className="space-y-2">
      {items.map((item) => (
        <label key={item.label} className="flex items-center gap-2 text-sm text-text-secondary">
          <input
            type="checkbox"
            checked={item.checked}
            onChange={item.onChange}
            disabled={item.disabled}
          />
          {item.label}
        </label>
      ))}
    </div>
  );
}

function ChannelSetupGuide({
  channel,
}: {
  channel: "meta_ads" | "google_ads" | "youtube_channel";
}) {
  const guide = CHANNEL_SETUP_GUIDES[channel];

  return (
    <div className="rounded-lg border border-info/20 bg-info/5 p-4">
      <p className="text-sm font-medium text-text-primary">Setup guide</p>
      <p className="mt-2 text-sm text-text-secondary">{guide.intro}</p>

      <div className="mt-4 space-y-2">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Steps</p>
        <ol className="space-y-2 text-sm text-text-secondary">
          {guide.steps.map((step, index) => (
            <li
              key={
                typeof step === "string"
                  ? step
                  : `${step.textBeforeLink}${step.linkText}${step.textAfterLink ?? ""}`
              }
              className="flex gap-3"
            >
              <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-info/30 text-[11px] text-text-primary">
                {index + 1}
              </span>
              <span>
                {typeof step === "string" ? (
                  step
                ) : (
                  <>
                    {step.textBeforeLink}
                    <a
                      href={step.href}
                      target="_blank"
                      rel="noreferrer"
                      className="text-info underline-offset-4 transition-all hover:text-text-primary hover:underline"
                    >
                      {step.linkText}
                    </a>
                    {step.textAfterLink ?? ""}
                  </>
                )}
                {typeof step === "string" ? null : (
                  null
                )}
              </span>
            </li>
          ))}
        </ol>
      </div>

      <div className="mt-4 space-y-2">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">What to copy here</p>
        <div className="space-y-1">
          {guide.fields.map((field) => (
            <p key={field} className="text-sm text-text-secondary">
              {field}
            </p>
          ))}
        </div>
      </div>

      <div className="mt-4 space-y-2">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-text-muted">Official links</p>
        <div className="space-y-2">
          {guide.links.map((link) => (
            <a
              key={link.href}
              href={link.href}
              target="_blank"
              rel="noreferrer"
              className="block text-sm text-info underline-offset-4 transition-all hover:text-text-primary hover:underline"
            >
              {link.label}
            </a>
          ))}
        </div>
      </div>

      <p className="mt-4 text-xs text-info">{guide.note}</p>
    </div>
  );
}

function SetupGuideModal({
  channel,
  onClose,
}: {
  channel: "meta_ads" | "google_ads" | "youtube_channel" | null;
  onClose: () => void;
}) {
  if (!channel) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 py-6" onClick={onClose}>
      <div
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-border-subtle bg-bg-surface p-5 shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between gap-3">
          <p className="text-lg font-semibold text-text-primary">{formatChannelName(channel)} setup guide</p>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
          >
            Close
          </button>
        </div>
        <ChannelSetupGuide channel={channel} />
      </div>
    </div>
  );
}

function ChannelSetupCard({
  title,
  badge,
  enabled,
  onToggle,
  oauth,
  guideChannel,
  onOpenGuide,
  children,
}: {
  title: string;
  badge?: string;
  enabled: boolean;
  onToggle: () => void;
  oauth?: OAuthStartResponse;
  guideChannel?: "meta_ads" | "google_ads" | "youtube_channel";
  onOpenGuide?: (channel: "meta_ads" | "google_ads" | "youtube_channel") => void;
  children: React.ReactNode;
}) {
  return (
    <Card className="space-y-4 border-info/20">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <p className="text-sm font-medium text-text-primary">{title}</p>
            {badge && <Badge label={badge} status="success" />}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {guideChannel && onOpenGuide && (
            <button
              type="button"
              onClick={() => onOpenGuide(guideChannel)}
              className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
            >
              Setup guide
            </button>
          )}
          <button
            type="button"
            onClick={onToggle}
            className={`rounded-full border px-3 py-1 text-xs transition-all ${
              enabled
                ? "border-brand-primary bg-brand-primary/10 text-text-primary"
                : "border-border-subtle bg-bg-alt text-text-secondary"
            }`}
          >
            {enabled ? "Enabled" : "Enable"}
          </button>
        </div>
      </div>
      {oauth && (
        <div className="space-y-2">
          <p className="text-xs text-text-muted">
            {oauth.status === "pending" ? "OAuth scopes" : "Manual setup scopes"}
          </p>
          <div className="flex flex-wrap gap-2">
            {oauth.requested_scopes.map((scope) => (
              <Badge key={scope} label={scope} status="muted" />
            ))}
          </div>
          {oauth.redirect_url ? (
            <a
              href={oauth.redirect_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
            >
              Connect with Meta OAuth
            </a>
          ) : null}
        </div>
      )}
      {enabled && children}
    </Card>
  );
}

function OptionalToggleCard({
  title,
  enabled,
  onToggle,
  oauth,
  guideChannel,
  onOpenGuide,
  children,
}: {
  title: string;
  enabled: boolean;
  onToggle: () => void;
  oauth?: OAuthStartResponse;
  guideChannel?: "meta_ads" | "google_ads" | "youtube_channel";
  onOpenGuide?: (channel: "meta_ads" | "google_ads" | "youtube_channel") => void;
  children: React.ReactNode;
}) {
  return (
    <Card className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-text-primary">{title}</p>
        <div className="flex items-center gap-2">
          {guideChannel && onOpenGuide && (
            <button
              type="button"
              onClick={() => onOpenGuide(guideChannel)}
              className="rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
            >
              Setup guide
            </button>
          )}
          <button
            type="button"
            onClick={onToggle}
            className={`rounded-full border px-3 py-1 text-xs transition-all ${
              enabled
                ? "border-brand-primary bg-brand-primary/10 text-text-primary"
                : "border-border-subtle bg-bg-alt text-text-secondary"
            }`}
          >
            {enabled ? "Enabled" : "Enable"}
          </button>
        </div>
      </div>
      {enabled && (
        <>
          {oauth && (
            <div className="space-y-2">
              <p className="text-xs text-text-muted">
                {oauth.status === "pending" ? "OAuth scopes" : "Manual setup scopes"}
              </p>
              <div className="flex flex-wrap gap-2">
                {oauth.requested_scopes.map((scope) => (
                  <Badge key={scope} label={scope} status="muted" />
                ))}
              </div>
              {oauth.redirect_url ? (
                <a
                  href={oauth.redirect_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex rounded-full border border-border-subtle px-3 py-1 text-xs text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
                >
                  Connect with OAuth
                </a>
              ) : null}
            </div>
          )}
          {children}
        </>
      )}
    </Card>
  );
}
