"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/shell/AppShell";
import { Card } from "@/components/ui/Card";
import { api } from "@/lib/api";
import { getStoredRole, getStoredToken, getStoredTenantId } from "@/lib/auth";
import type { UserProfile } from "@/types";

export default function SettingsPage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    const token = getStoredToken();
    setIsAuthenticated(Boolean(token));

    if (!token) {
      setLoading(false);
      return;
    }

    const load = async () => {
      try {
        const me = await api.auth.me();
        setProfile(me);
      } catch (err) {
        setError((err as Error).message);
      } finally {
        setLoading(false);
      }
    };

    load();
  }, []);

  if (!isAuthenticated) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-bg-body px-4">
        <Card className="w-full max-w-md space-y-3 text-center">
          <h1 className="text-xl font-semibold text-text-primary">Settings</h1>
          <p className="text-sm text-text-secondary">
            Log in to access account settings.
          </p>
          <div className="flex justify-center gap-3">
            <Link
              href="/login"
              className="rounded-md bg-gradient-to-r from-brand-primary to-brand-end px-4 py-2 text-sm font-medium text-white"
            >
              Login
            </Link>
            <Link
              href="/signup?role=startup"
              className="rounded-md border border-border-subtle bg-bg-alt px-4 py-2 text-sm font-medium text-text-secondary"
            >
              Create account
            </Link>
          </div>
        </Card>
      </main>
    );
  }

  return (
    <AppShell
      title="Settings"
      subtitle="Account"
      topbarMetrics={[
        { label: "Role", value: profile?.role ?? getStoredRole() ?? "unknown" },
        { label: "Tenant", value: getStoredTenantId() ?? "unknown" },
      ]}
    >
      <div className="max-w-2xl space-y-6">
        <Card className="space-y-3">
          <h2 className="text-sm font-semibold text-text-primary">Profile</h2>
          {loading ? (
            <p className="text-sm text-text-muted">Loading…</p>
          ) : error ? (
            <p className="text-sm text-warning">{error}</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              <SettingRow label="Name" value={profile?.name ?? "—"} />
              <SettingRow label="Email" value={profile?.email ?? "—"} />
              <SettingRow label="Role" value={profile?.role ?? "—"} />
              <SettingRow label="Billing plan" value={profile?.billing_plan ?? "—"} />
              <SettingRow label="Region" value={profile?.region ?? "—"} />
              <SettingRow label="Status" value={profile?.is_active ? "Active" : "Inactive"} />
            </div>
          )}
        </Card>

        <Card className="space-y-2">
          <h2 className="text-sm font-semibold text-text-primary">Current scope</h2>
          <p className="text-sm text-text-secondary">
            This settings page currently exposes account visibility and quick session access. Profile editing and security controls are not implemented yet.
          </p>
        </Card>
      </div>
    </AppShell>
  );
}

function SettingRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-border-subtle bg-bg-alt p-4">
      <p className="text-xs uppercase tracking-[0.16em] text-text-muted">{label}</p>
      <p className="mt-2 text-sm text-text-primary">{value}</p>
    </div>
  );
}
