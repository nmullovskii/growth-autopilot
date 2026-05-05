import { cn } from "@/lib/utils";
import { Check } from "lucide-react";

interface Step { id: string; label: string; }

export function StepIndicator({ steps, currentStep }: { steps: Step[]; currentStep: number }) {
  return (
    <div className="flex items-center">
      {steps.map((step, i) => {
        const done = i < currentStep;
        const active = i === currentStep;
        return (
          <div key={step.id} className="flex items-center">
            <div className="flex flex-col items-center gap-1">
              <div
                className={cn(
                  "flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold transition-all",
                  done && "bg-brand-primary text-white",
                  active && "border-2 border-brand-primary bg-brand-primary/10 text-brand-primary",
                  !done && !active && "border border-border-subtle bg-bg-alt text-text-muted"
                )}
              >
                {done ? <Check size={12} /> : i + 1}
              </div>
              <span className={cn("whitespace-nowrap text-xs", active ? "font-medium text-text-primary" : "text-text-muted")}>
                {step.label}
              </span>
            </div>
            {i < steps.length - 1 && (
              <div className={cn("mb-4 mx-1 h-px w-10", i < currentStep ? "bg-brand-primary" : "bg-border-subtle")} />
            )}
          </div>
        );
      })}
    </div>
  );
}
