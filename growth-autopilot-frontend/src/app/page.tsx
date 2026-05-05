import Link from "next/link";

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-bg-body px-4">
      <div className="mb-12 text-center">
        <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-brand-primary to-brand-end text-lg font-bold text-white shadow-soft">
          GA
        </div>
        <h1 className="text-4xl font-bold tracking-tight text-text-primary">Growth on autopilot.</h1>
        <p className="mt-3 text-lg text-text-muted">
          Curated AI playbooks for EU mobile apps. Press start, get users.
        </p>
      </div>

      <div className="flex w-full max-w-2xl flex-col gap-4 sm:flex-row">
        <Link
          href="/signup?role=startup"
          className="flex flex-1 flex-col gap-2 rounded-2xl border border-border-subtle bg-bg-surface p-6 transition-all hover:-translate-y-0.5 hover:border-brand-primary hover:shadow-soft"
        >
          <span className="text-xs font-semibold uppercase tracking-wider text-brand-primary">For Startups</span>
          <h2 className="text-xl font-semibold text-text-primary">I&apos;m a startup → Get users</h2>
          <p className="text-sm text-text-muted">
            Connect your app, pick a playbook, set a budget, and let AI agents run your growth.
          </p>
        </Link>

        <Link
          href="/signup?role=author"
          className="flex flex-1 flex-col gap-2 rounded-2xl border border-border-subtle bg-bg-surface p-6 transition-all hover:-translate-y-0.5 hover:border-brand-primary hover:shadow-soft"
        >
          <span className="text-xs font-semibold uppercase tracking-wider text-brand-primary">For Builders</span>
          <h2 className="text-xl font-semibold text-text-primary">I&apos;m a builder → Publish agents</h2>
          <p className="text-sm text-text-muted">
            Build slot-compatible agents. Get paid based on real performance (CPA, ROAS).
          </p>
        </Link>
      </div>

      <p className="mt-8 text-xs text-text-muted">
        EU AI Act compliant · GDPR-ready · Full audit logging
      </p>
    </main>
  );
}
