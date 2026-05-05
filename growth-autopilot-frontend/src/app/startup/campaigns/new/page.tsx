import { AppShell } from "@/components/shell/AppShell";
import { StartupChannelActivationWizard } from "@/components/startup/StartupChannelActivationWizard";

export default function NewCampaignPage() {
  return (
    <AppShell title="New Campaign" subtitle="Create and tune your launch setup.">
      <StartupChannelActivationWizard />
    </AppShell>
  );
}
