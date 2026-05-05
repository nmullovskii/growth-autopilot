import { cn, statusVariant } from "@/lib/utils";

interface BadgeProps {
  label: string;
  status?: "success" | "warning" | "danger" | "info" | "muted";
  className?: string;
}

const styles: Record<string, string> = {
  success: "bg-success/10 text-success",
  warning: "bg-warning/10 text-warning",
  danger: "bg-danger/10 text-danger",
  info: "bg-info/10 text-info",
  muted: "bg-border-subtle text-text-muted",
};

export function Badge({ label, status, className }: BadgeProps) {
  const variant = status ?? statusVariant(label.toLowerCase());
  return (
    <span className={cn("inline-flex items-center rounded-sm px-2 py-0.5 text-xs font-medium", styles[variant] ?? styles.muted, className)}>
      {label.replace(/_/g, " ")}
    </span>
  );
}
