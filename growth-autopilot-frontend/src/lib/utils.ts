import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(amount: number, currency = "EUR"): string {
  return new Intl.NumberFormat("en-EU", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(amount);
}

export function formatNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toString();
}

export function scoreToColor(score: number): string {
  if (score >= 0.7) return "var(--color-success)";
  if (score >= 0.4) return "var(--color-warning)";
  return "var(--color-danger)";
}

export function statusVariant(status: string): "success" | "warning" | "danger" | "info" | "muted" {
  const map: Record<string, "success" | "warning" | "danger" | "info" | "muted"> = {
    active: "success", approved: "success", live: "success",
    paused: "warning", in_review: "info", submitted: "info",
    draft: "muted", rejected: "danger", suspended: "danger", failed: "danger",
  };
  return map[status] ?? "muted";
}
