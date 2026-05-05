import { Menu } from "lucide-react";

interface TopbarProps {
  title: string;
  subtitle?: string;
  metrics?: Array<{ label: string; value: string }>;
  actions?: React.ReactNode;
  onOpenSidebar?: () => void;
}

export function Topbar({ title, subtitle, metrics, actions, onOpenSidebar }: TopbarProps) {
  return (
    <header className="flex h-16 items-center justify-between border-b border-border-subtle bg-bg-surface/90 px-6 backdrop-blur-xl">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenSidebar}
          className="inline-flex rounded-md border border-border-subtle bg-bg-alt p-2 text-text-secondary transition-all hover:border-border-strong hover:text-text-primary lg:hidden"
          aria-label="Open menu"
        >
          <Menu size={16} />
        </button>
        <div>
        {subtitle && <p className="text-[10px] uppercase tracking-wider text-text-muted">{subtitle}</p>}
        <h2 className="text-base font-semibold text-text-primary">{title}</h2>
        </div>
      </div>
      <div className="flex items-center gap-3">
        {metrics?.map((m) => (
          <div key={m.label} className="hidden items-center gap-2 rounded-xl border border-border-subtle bg-bg-alt/80 px-3 py-2 md:flex">
            <span className="text-[10px] uppercase tracking-wider text-text-muted">{m.label}</span>
            <span className="text-xs font-semibold text-text-primary">{m.value}</span>
          </div>
        ))}
        {actions}
      </div>
    </header>
  );
}
