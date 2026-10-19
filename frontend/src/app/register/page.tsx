"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { ApiError } from "@/lib/api";
import { AuthShell } from "@/components/AuthShell";
import { AlertIcon, EyeIcon, EyeOffIcon, LogoMark } from "@/components/icons";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [department, setDepartment] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await register({
        email,
        password,
        full_name: fullName,
        department: department || undefined,
      });
      router.push("/chat");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create your account. Try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell>
      <div className="mb-7 flex items-center gap-3 lg:hidden">
        <LogoMark size={30} />
        <span className="text-base font-semibold tracking-tight text-ink">
          AMM<span className="text-accent">·</span>RAG
        </span>
      </div>

      <div className="mb-7">
        <h1 className="font-serif text-[26px] font-semibold leading-tight text-ink">Create your account</h1>
        <p className="mt-1.5 text-sm text-ink-soft">
          New accounts start as Employee — an admin can grant broader access later.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card flex flex-col gap-4 p-6">
        <div className="flex flex-col gap-1.5">
          <label htmlFor="full_name" className="label">Full name</label>
          <input
            id="full_name"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="input"
            placeholder="Jane Doe"
            autoComplete="name"
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="email" className="label">Email</label>
          <input
            id="email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="input"
            placeholder="you@company.com"
            autoComplete="email"
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="department" className="label">Department (optional)</label>
          <input
            id="department"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="input"
            placeholder="e.g. People Ops"
            autoComplete="organization"
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="password" className="label">Password</label>
          <div className="relative">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input pr-12"
              placeholder="At least 8 characters"
              autoComplete="new-password"
            />
            <button
              type="button"
              className="absolute inset-y-0 right-0 flex w-12 items-center justify-center text-ink-soft transition-colors hover:text-ink"
              onClick={() => setShowPassword((visible) => !visible)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
            >
              {showPassword ? <EyeOffIcon size={18} /> : <EyeIcon size={18} />}
            </button>
          </div>
        </div>

        {error && (
          <p className="flex items-start gap-2 rounded-xl bg-rust-soft px-3 py-2.5 text-sm text-rust animate-rise">
            <AlertIcon size={15} className="mt-0.5 shrink-0" />
            {error}
          </p>
        )}

        <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-1 w-full">
          {isSubmitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="mt-5 text-center text-sm text-ink-soft">
        Already have an account?{" "}
        <Link href="/login" className="font-semibold text-accent transition-colors hover:text-accent-hover">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}
