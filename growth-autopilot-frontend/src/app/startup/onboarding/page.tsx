import { AppShell } from "@/components/shell/AppShell";
import { StartupChannelActivationWizard } from "@/components/startup/StartupChannelActivationWizard";

export default function StartupOnboardingPage() {
  return (
    <AppShell title="Campaign Setup" subtitle="Set up product, reasoning, channels, and launch.">
      <StartupChannelActivationWizard />
    </AppShell>
  );
}
