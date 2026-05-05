import { cn, formatCurrency, formatNumber } from "@/lib/utils";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import { Card } from "@/components/ui/Card";

interface MetricCardProps {
  label: string;
  value: string | number;
  unit?: string;
  trend?: number;
  trendLabel?: string;
  accent?: boolean;
  className?: string;
}

export function MetricCard({ label, value, unit, trend, trendLabel, accent, className }: MetricCardProps) {
  const displayValue =
    typeof value === "number"
      ? unit === "EUR" ? formatCurrency(value) : formatNumber(value)
      : value;

  return (
    <Card accent={accent} className={cn("flex flex-col gap-2", className)}>
      <p className="text-xs font-medium uppercase tracking-wider text-text-muted">{label}</p>
      <div className="flex items-end justify-between gap-2">
        <p className="text-2xl font-semibold leading-none text-text-primary">
          {displayValue}
          {unit && unit !== "EUR" && <span className="ml-1 text-sm font-normal text-text-muted">{unit}</span>}
        </p>
        {trend !== undefined && (
          <div
            className={cn(
              "flex items-center gap-1 text-xs font-medium",
              trend > 0 ? "text-success" : trend < 0 ? "text-danger" : "text-text-muted"
            )}
          >
            {trend > 0 ? <TrendingUp size={12} /> : trend < 0 ? <TrendingDown size={12} /> : <Minus size={12} />}
            <span>{trendLabel ?? `${Math.abs(trend)}%`}</span>
          </div>
        )}
      </div>
    </Card>
  );
}
