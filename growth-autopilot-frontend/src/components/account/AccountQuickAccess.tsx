"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearStoredToken, getStoredRole, getStoredToken } from "@/lib/auth";

export function AccountQuickAccess() {
  const router = useRouter();
  const pathname = usePathname();
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [role, setRole] = useState<string | null>(null);

  useEffect(() => {
    setIsAuthenticated(Boolean(getStoredToken()));
    setRole(getStoredRole());
  }, [pathname]);

  const handleLogout = () => {
    clearStoredToken();
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("ga_startup_product_id");
      window.localStorage.removeItem("ga_startup_campaign_step");
    }
    setIsAuthenticated(false);
    setRole(null);
    router.push("/login");
  };

  return (
    <div className="fixed right-4 top-4 z-50 flex items-center gap-2 rounded-xl border border-border-subtle bg-bg-surface/95 px-2 py-2 shadow-soft backdrop-blur">
      <Link
        href="/settings"
        className="rounded-md px-3 py-1.5 text-xs font-medium text-text-secondary transition-all hover:bg-brand-primary/10 hover:text-text-primary"
      >
        Settings
      </Link>
      {isAuthenticated ? (
        <>
          {role && (
            <span className="hidden rounded-md bg-bg-alt px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-text-muted sm:inline-flex">
              {role}
            </span>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-md border border-border-subtle bg-bg-alt px-3 py-1.5 text-xs font-medium text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
          >
            Logout
          </button>
        </>
      ) : (
        <Link
          href="/login"
          className="rounded-md border border-border-subtle bg-bg-alt px-3 py-1.5 text-xs font-medium text-text-secondary transition-all hover:border-border-strong hover:text-text-primary"
        >
          Login
        </Link>
      )}
    </div>
  );
}
