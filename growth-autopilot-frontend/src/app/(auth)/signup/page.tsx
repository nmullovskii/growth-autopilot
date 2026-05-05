"use client";
import { useState, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { setStoredToken, setStoredRole, setStoredTenantId } from "@/lib/auth";

function SignupForm() {
  const router = useRouter();
  const params = useSearchParams();
  const role = (params.get("role") as "startup" | "author") ?? "startup";
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.auth.signup({ ...form, role });
      setStoredToken(res.access_token);
      setStoredRole(res.role);
      setStoredTenantId(res.tenant_id);
      router.push(role === "author" ? "/author/onboarding" : "/startup/onboarding");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg-body px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-brand-primary to-brand-end text-sm font-bold text-white">
            GA
          </div>
          <h1 className="text-2xl font-semibold text-text-primary">Create your account</h1>
          <p className="mt-1 text-sm text-text-muted">
            {role === "author" ? "Start building agents" : "Start growing your app"}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <Input id="name" label="Display name" placeholder="Jane Doe" value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <Input id="email" label="Email" type="email" placeholder="you@company.com" value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <Input id="password" label="Password" type="password" placeholder="Min. 8 characters" value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })} required />

          {error && <p className="rounded-sm bg-danger/10 px-3 py-2 text-xs text-danger">{error}</p>}

          <Button type="submit" variant="primary" loading={loading} className="mt-2 w-full">
            Create account
          </Button>

          <p className="text-center text-xs text-text-muted">
            By signing up you agree to our{" "}
            <span className="cursor-pointer text-brand-primary">Terms</span>{" "}and{" "}
            <span className="cursor-pointer text-brand-primary">Privacy Policy</span>.
          </p>

          <p className="text-center text-xs text-text-muted">
            Already have an account?{" "}
            <Link href="/login" className="text-brand-primary hover:underline">
              Log in
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}

export default function SignupPage() {
  return (
    <Suspense fallback={
      <div className="flex min-h-screen items-center justify-center bg-bg-body">
        <p className="text-sm text-text-muted">Loading…</p>
      </div>
    }>
      <SignupForm />
    </Suspense>
  );
}
