import { Button } from "@/components/ui/Button";
import { StepIndicator } from "./StepIndicator";
import { ArrowLeft } from "lucide-react";

interface Step { id: string; label: string; }

interface WizardLayoutProps {
  steps: Step[];
  currentStep: number;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  onBack?: () => void;
  onNext: () => void;
  nextLabel?: string;
  isNextDisabled?: boolean;
  isNextLoading?: boolean;
  embedded?: boolean;
}

export function WizardLayout({
  steps, currentStep, title, subtitle, children,
  onBack, onNext, nextLabel = "Continue", isNextDisabled, isNextLoading,
  embedded = false,
}: WizardLayoutProps) {
  return (
    <div className={embedded ? "mx-auto w-full max-w-3xl px-2 py-2" : "flex min-h-screen flex-col items-center bg-bg-body px-4 py-8"}>
      <div className={embedded ? "mb-6 overflow-x-auto pb-2" : "mb-8 overflow-x-auto pb-2"}>
        <StepIndicator steps={steps} currentStep={currentStep} />
      </div>
      <div className="w-full max-w-2xl">
        <h1 className="mb-1 text-2xl font-semibold text-text-primary">{title}</h1>
        {subtitle && <p className="mb-4 text-sm text-text-muted">{subtitle}</p>}
        <div className="mb-6">{children}</div>
        <div className="flex items-center justify-between">
          {onBack ? (
            <Button variant="ghost" onClick={onBack}>
              <ArrowLeft size={14} />
              Back
            </Button>
          ) : (
            <div />
          )}
          <Button variant="primary" onClick={onNext} disabled={isNextDisabled} loading={isNextLoading}>
            {nextLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
