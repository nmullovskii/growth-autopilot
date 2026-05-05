"use client";
import { cn } from "@/lib/utils";
import { clearStoredToken, getStoredRole, getStoredToken } from "@/lib/auth";
import { useTheme } from "@/components/theme/ThemeProvider";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  LayoutDashboard, Zap, BarChart3, CreditCard,
  Bot, ShieldAlert, AlertTriangle, Settings, X, Moon, Sun,
} from "lucide-react";

interface NavItem { href: string; label: string; icon: React.ReactNode; }

const startupNav: NavItem[] = [
  { href: "/startup/dashboard", label: "Overview", icon: <LayoutDashboard size={16} /> },
  { href: "/startup/campaigns", label: "My Campaigns", icon: <Zap size={16} /> },
  { href: "/startup/analytics", label: "Analytics", icon: <BarChart3 size={16} /> },
  { href: "/startup/billing", label: "Billing", icon: <CreditCard size={16} /> },
];

const authorNav: NavItem[] = [
  { href: "/author/dashboard", label: "Overview", icon: <LayoutDashboard size={16} /> },
  { href: "/author/agents", label: "My Agents", icon: <Bot size={16} /> },
  { href: "/author/performance", label: "Performance", icon: <BarChart3 size={16} /> },
  { href: "/author/billing", label: "Billing", icon: <CreditCard size={16} /> },
];

const adminNav: NavItem[] = [
  { href: "/admin/overview", label: "Overview", icon: <LayoutDashboard size={16} /> },
  { href: "/admin/agents", label: "Agents", icon: <Bot size={16} /> },
  { href: "/admin/incidents", label: "Incidents", icon: <AlertTriangle size={16} /> },
  { href: "/admin/risk-registry", label: "Risk Registry", icon: <ShieldAlert size={16} /> },
];

export function Sidebar({
  isOpen = false,
  onClose,
}: {
  isOpen?: boolean;
  onClose?: () => void;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { theme, setTheme } = useTheme();
  const [role, setRole] = useState<string | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    setRole(getStoredRole());
    setIsAuthenticated(Boolean(getStoredToken()));
  }, [pathname]);

  useEffect(() => {
    onClose?.();
  }, [pathname, onClose]);

  const nav = role === "author" ? authorNav : role === "admin" ? adminNav : startupNav;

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
    <>
      {isOpen && <button type="button" className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={onClose} aria-label="Close menu" />}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex h-screen w-64 flex-shrink-0 flex-col border-r border-border-subtle bg-bg-surface/95 backdrop-blur-xl transition-transform lg:static lg:z-auto lg:translate-x-0",
          isOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
      <div className="relative flex items-center gap-3 border-b border-border-subtle px-5 py-5">
        <div className="absolute inset-x-5 bottom-0 h-px bg-gradient-to-r from-transparent via-brand-primary/40 to-transparent" />
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-primary to-brand-end text-xs font-bold text-white shadow-soft">
          GA
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-text-muted">Growth OS</p>
          <p className="text-sm font-semibold text-text-primary">Growth Autopilot</p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="ml-auto inline-flex rounded-md border border-border-subtle bg-bg-alt p-2 text-text-secondary transition-all hover:border-border-strong hover:text-text-primary lg:hidden"
          aria-label="Close menu"
        >
          <X size={14} />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-5">
        {nav.map((item) => {
          const isActive = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-all duration-200",
                isActive
                  ? "bg-brand-primary/10 font-medium text-text-primary shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]"
                  : "text-text-secondary hover:bg-bg-alt hover:text-text-primary"
              )}
            >
              {isActive && <span className="absolute left-0 top-2 bottom-2 w-0.5 rounded-full bg-brand-primary" />}
              {item.icon}
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border-subtle px-3 py-4">
        <div className="rounded-2xl border border-border-subtle bg-bg-alt/80 p-1">
          <div className="grid grid-cols-2 gap-1">
            {[
              { value: "light" as const, label: "Light", icon: <Sun size={14} /> },
              { value: "dark" as const, label: "Dark", icon: <Moon size={14} /> },
            ].map((option) => {
              const active = theme === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setTheme(option.value)}
                  className={cn(
                    "inline-flex items-center justify-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition-all",
                    active
                      ? "bg-bg-surface text-text-primary shadow-soft"
                      : "text-text-secondary hover:bg-bg-surface/70 hover:text-text-primary"
                  )}
                  aria-pressed={active}
                >
                  {option.icon}
                  {option.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="mt-4 flex items-center gap-3 rounded-xl px-3 py-2.5">
          <div className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-brand-primary/20 text-xs font-semibold text-brand-primary">
            U
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-medium text-text-primary">My Account</p>
            <p className="text-[10px] capitalize text-text-muted">{role ?? "user"}</p>
          </div>
          <Settings size={14} className="flex-shrink-0 text-text-muted" />
        </div>
        <div className="mt-2 space-y-1 px-3">
          <Link
            href="/settings"
            className="block rounded-md px-2 py-1.5 text-xs font-medium text-text-secondary transition-all hover:bg-bg-alt hover:text-text-primary"
          >
            Settings
          </Link>
          {isAuthenticated ? (
            <button
              type="button"
              onClick={handleLogout}
              className="w-full rounded-md px-2 py-1.5 text-left text-xs font-medium text-text-secondary transition-all hover:bg-bg-alt hover:text-text-primary"
            >
              Logout
            </button>
          ) : (
            <Link
              href="/login"
              className="block rounded-md px-2 py-1.5 text-xs font-medium text-text-secondary transition-all hover:bg-bg-alt hover:text-text-primary"
            >
              Login
            </Link>
          )}
        </div>
      </div>
      </aside>
    </>
  );
}
