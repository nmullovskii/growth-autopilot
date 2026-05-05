import { cn, formatCurrency } from "@/lib/utils";
import { Check } from "lucide-react";
import type { PlaybookResponse } from "@/types";

interface PlaybookCardProps {
  playbook: PlaybookResponse;
  isSelected?: boolean;
  isRecommended?: boolean;
  onSelect: (id: string) => void;
}

export function PlaybookCard({ playbook, isSelected, isRecommended, onSelect }: PlaybookCardProps) {
  return (
    <div
      className={cn(
        "relative cursor-pointer rounded-lg border p-5 transition-all",
        isSelected ? "border-brand-primary bg-brand-primary/5 shadow-focus" : "border-border-subtle bg-bg-surface hover:border-border-strong"
      )}
      onClick={() => onSelect(playbook.id)}
    >
      {isRecommended && (
        <span className="absolute -top-2.5 left-4 rounded-sm bg-brand-primary px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-white">
          Recommended
        </span>
      )}
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold text-text-primary">{playbook.name}</h3>
          <p className="mt-1 text-sm text-text-muted">{playbook.description}</p>
        </div>
        {isSelected && (
          <div className="flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-full bg-brand-primary">
            <Check size={10} className="text-white" />
          </div>
        )}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {playbook.slots.map((slot) => (
          <span key={slot.id} className="rounded-sm border border-border-subtle bg-bg-alt px-2 py-0.5 text-xs text-text-muted">
            {slot.type.replace("_", " ")} · {slot.metric}
          </span>
        ))}
      </div>
      <p className="mt-3 text-xs text-text-muted">
        Budget: {formatCurrency(playbook.default_budget_min)} – {formatCurrency(playbook.default_budget_max)} / mo
      </p>
    </div>
  );
}
